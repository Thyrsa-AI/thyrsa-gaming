"""Player API rules: the publishable game key, session tokens, saves with a revision check, input cleaners, limits.

Players are not studio users: a player belongs to ONE game and can reach nothing else. Docs: docs/studio/players.md.
"""
import hashlib, json, re, secrets

GAME_KEY_RE = re.compile(r"^thp_[A-Za-z0-9_-]{16,80}$")     # publishable: ships inside the build, opens only the player doors
SESSION_RE = re.compile(r"^pst_[A-Za-z0-9_-]{32,80}$")      # a player's session, 1 hour
REFRESH_RE = re.compile(r"^prt_[A-Za-z0-9_-]{32,80}$")      # trades for a new pair, 30 days; each use replaces both
SESSION_SECONDS, REFRESH_SECONDS = 3600, 30 * 86400
SLOT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
SAVE_MAX_BYTES, MAX_SLOTS = 262144, 10
LIMITS = {"key_per_minute": 600, "ip_per_minute": 120, "auth_per_ip_per_minute": 10, "body_bytes": 300000}

# (name, method, path, needs, is a sign-in door). needs "key" = the game key alone; "session" = the game key AND a player session.
DOORS = (
    ("auth_device", "POST", "auth/device", "key", True),
    ("auth_email_register", "POST", "auth/email/register", "key", True),
    ("auth_email_login", "POST", "auth/email/login", "key", True),
    ("auth_refresh", "POST", "auth/refresh", "key", True),
    ("auth_logout", "POST", "auth/logout", "session", False),
    ("me", "GET", "me", "session", False),
    ("export_me", "GET", "me/export", "session", False),
    ("delete_me", "DELETE", "me", "session", False),
    ("list_saves", "GET", "saves", "session", False),
    ("get_save", "GET", "saves/:slot", "session", False),
    ("put_save", "PUT", "saves/:slot", "session", False),
    ("delete_save", "DELETE", "saves/:slot", "session", False),
    ("config", "GET", "config", "key", False),
)


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def new_game_key():
    """(key, hash). Show the key once; store only the hash."""
    key = "thp_" + secrets.token_urlsafe(32)
    return key, sha256(key)


def new_session_tokens():
    """{"session", "refresh", "session_hash", "refresh_hash"}: opaque random tokens, stored only as sha256."""
    s, r = "pst_" + secrets.token_urlsafe(32), "prt_" + secrets.token_urlsafe(32)
    return {"session": s, "refresh": r, "session_hash": sha256(s), "refresh_hash": sha256(r)}


def game_key_of(header):
    """The game key from the X-Game-Key header, or None. Anything that is not exactly a game key (a studio key, junk) is None."""
    v = (header or "").strip()
    return v if GAME_KEY_RE.match(v) else None


def session_of(header):
    """The session token from "Authorization: Bearer pst_...", or None."""
    m = re.match(r"^Bearer\s+(\S+)\s*$", header or "", re.I)
    return m.group(1) if m and SESSION_RE.match(m.group(1)) else None


def door_for(method, path):
    """(door name, needs, is sign-in door, slot) for a method + the path after /player/v1/<game>/, or None."""
    segs = [p for p in path.split("/") if p]
    for name, m, p, needs, auth in DOORS:
        if m != method.upper(): continue
        if p == "/".join(segs): return name, needs, auth, None
        if p == "saves/:slot" and len(segs) == 2 and segs[0] == "saves" and SLOT_RE.match(segs[1]): return name, needs, auth, segs[1]
    return None


def gate_refusal(found, revoked, key_game, url_game, enabled):
    """One ordered decision before any door runs; None = go on. A key for game A asking for game B and a game whose players are
    switched off get the SAME 404 a stranger gets: nothing says the game exists. The game always comes from the key's own row."""
    if not found: return {"status": 401, "code": "bad_key", "error": "That game key is not valid."}
    if revoked: return {"status": 401, "code": "revoked", "error": "That game key was revoked."}
    if url_game != key_game or not enabled: return {"status": 404, "code": "not_found", "error": "Not found."}
    return None


def limit_buckets(key_id, ip, sign_in):
    """The rate-limit buckets one call takes, in order: the whole key, this IP on this key, and (sign-in doors) this IP's attempts."""
    who = ip or "unknown"
    out = [(f"k:{key_id}", LIMITS["key_per_minute"]), (f"i:{key_id}:{who}", LIMITS["ip_per_minute"])]
    return out + ([(f"a:{key_id}:{who}", LIMITS["auth_per_ip_per_minute"])] if sign_in else [])


def save_size(data):
    """(True, bytes) or (False, code, why). A save is a JSON object of at most 256 KB as text."""
    if not isinstance(data, dict): return False, "invalid", "data must be a JSON object"
    try: text = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError): return False, "invalid", "data must be plain JSON"
    n = len(text.encode("utf-8"))
    if n > SAVE_MAX_BYTES: return False, "too_big", f"a save is at most {SAVE_MAX_BYTES} bytes of JSON (this one is {n})"
    return True, n


def revision_check(current, sent):
    """The optimistic lock. current = the stored revision (None = the slot is empty); sent = the revision the game last read
    (0 for a new slot). A match writes current + 1. Anything else is a conflict that names the stored revision, so the game can
    read again, merge and retry. There is no force write: two devices can never silently overwrite each other.
    Returns (True, next) or (False, "invalid" | "conflict", current)."""
    cur = current or 0
    if isinstance(sent, bool) or not isinstance(sent, int) or sent < 0: return False, "invalid", cur
    return (True, cur + 1) if sent == cur else (False, "conflict", cur)


def clean_device_id(v):
    """A device id is the player's only secret on the device path, so it must be long and unguessable: 16-128 of A-Z a-z 0-9 . _ : -"""
    return v if isinstance(v, str) and re.match(r"^[A-Za-z0-9._:-]{16,128}$", v) else None


def clean_name(v):
    """A display name is untrusted text shown in the studio: control characters and angle brackets go, spaces collapse, 40 characters."""
    if not isinstance(v, str): return ""
    return re.sub(r"\s+", " ", re.sub(r"[<>]", "", re.sub(r"[\x00-\x1f\x7f]", " ", v))).strip()[:40]
