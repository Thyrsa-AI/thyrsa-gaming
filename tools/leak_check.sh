#!/usr/bin/env bash
# leak_check.sh - run before EVERY commit and push. Fails (exit 1) if anything secret or private is in the tree.
#   1. gitleaks: API keys, tokens, private keys, passwords (working tree, and git history when there is one)
#   2. your private denylist: names, client names, hostnames, paths, private projects - one case-insensitive regex per line.
#      Keep it OUTSIDE the repo (default ~/.config/thyrsa-public/denylist.txt, or $THYRSA_DENYLIST). The denylist itself is private.
#   3. size / type: no file over 5 MB, no 3D models, archives, databases or env files.
# A line may carry the marker "leak-ok" only after a human checked it (e.g. a .gitignore pattern). Usage: tools/leak_check.sh [dir]
set -u
ROOT="${1:-$(cd "$(dirname "$0")/.." && pwd)}"; DENY="${THYRSA_DENYLIST:-$HOME/.config/thyrsa-public/denylist.txt}"; bad=0
cd "$ROOT" || exit 2
files() { if [ -d .git ]; then git ls-files -co --exclude-standard; else find . -type f -not -path "./.git/*" | sed 's|^\./||'; fi; }
echo "leak_check: $ROOT"
if command -v gitleaks >/dev/null; then
  gitleaks detect --no-git --source . --no-banner --redact -c .gitleaks.toml >/tmp/leak_gitleaks.txt 2>&1 || { echo "FAIL gitleaks (working tree):"; tail -20 /tmp/leak_gitleaks.txt; bad=1; }
  if [ -d .git ] && git rev-parse HEAD >/dev/null 2>&1; then
    gitleaks detect --source . --no-banner --redact -c .gitleaks.toml >/tmp/leak_gitleaks_h.txt 2>&1 || { echo "FAIL gitleaks (history):"; tail -20 /tmp/leak_gitleaks_h.txt; bad=1; }
  fi
else echo "FAIL gitleaks is not installed (https://github.com/gitleaks/gitleaks)"; bad=1; fi
if [ -f "$DENY" ]; then
  # python, not grep -P (grep -P silently ignores multi-pattern files). Any error here BLOCKS - a scanner that fails must never say clean.
  files > /tmp/leak_files.txt
  python3 - "$DENY" /tmp/leak_files.txt <<'PY' || bad=1
import re, sys
pats = [l.rstrip("\n") for l in open(sys.argv[1], encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")]
rx = [(p, re.compile(p, re.I)) for p in pats]
hits = []
for f in [l.strip() for l in open(sys.argv[2]) if l.strip()]:
    for p, r in rx:
        if r.search(f): hits.append(f"{f}: file NAME matches /{p}/")
    try: text = open(f, encoding="utf-8", errors="replace").read()
    except (IsADirectoryError, FileNotFoundError): continue
    for n, line in enumerate(text.splitlines(), 1):
        if "leak-ok" in line: continue
        for p, r in rx:
            if r.search(line): hits.append(f"{f}:{n}: /{p}/  {line.strip()[:120]}")
if hits:
    print("FAIL private denylist (%d):" % len(hits)); print("\n".join(hits[:60])); sys.exit(1)
print("denylist: %d patterns, no hits" % len(rx))
PY
else echo "WARN no private denylist at $DENY (set THYRSA_DENYLIST). Maintainers: this is required before pushing."; [ -n "${THYRSA_REQUIRE_DENYLIST:-}" ] && bad=1; fi
big=$(files | while read -r f; do [ -f "$f" ] && [ "$(stat -c %s "$f")" -gt 5242880 ] && echo "$f"; done)
typ=$(files | grep -iE '\.(fbx|blend|obj|glb|gltf|zip|7z|tar|gz|rar|db|sqlite|sqlite3|env|pem|key|p12|pfx|unitypackage)$' || true)
[ -n "$big" ] && { echo "FAIL files over 5 MB:"; echo "$big"; bad=1; }
[ -n "$typ" ] && { echo "FAIL file types that never go public here:"; echo "$typ"; bad=1; }
[ $bad -eq 0 ] && echo "leak_check: CLEAN ($(files | wc -l) files)" || echo "leak_check: BLOCKED - fix the above before committing"
exit $bad
