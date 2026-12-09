"""Thyrsa Journal - the project's memory: every request, build, issue, lesson, asset, tool, piece of evidence and score.

One SQLite file per project (default ./journal.db, or $THYRSA_JOURNAL). Plain SQL, full-text search, no server needed.
The journal is append-and-update only: there is no delete. A wrong row is marked (status='dropped', verdict='failed'), never erased,
so an AI working on the project can add and correct but cannot destroy history.
"""
import os, sqlite3, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY, date TEXT, quote TEXT NOT NULL, area TEXT, status TEXT DEFAULT 'open',
  build TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS builds (id INTEGER PRIMARY KEY, build INTEGER, version TEXT, date TEXT, result TEXT, restore_tag TEXT,
  content TEXT, seen TEXT, reported TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS issues (id INTEGER PRIMARY KEY, title TEXT NOT NULL, area TEXT, status TEXT DEFAULT 'open', opened TEXT,
  fixed TEXT, details TEXT, rejected TEXT, fix TEXT);
CREATE TABLE IF NOT EXISTS lessons (id INTEGER PRIMARY KEY, area TEXT, title TEXT NOT NULL, body TEXT, tags TEXT, build TEXT, date TEXT);
CREATE TABLE IF NOT EXISTS assets (id INTEGER PRIMARY KEY, name TEXT UNIQUE, kind TEXT, source TEXT, license TEXT, path TEXT,
  role TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT UNIQUE, path TEXT, purpose TEXT, usage TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS evidence (id INTEGER PRIMARY KEY, build TEXT, kind TEXT, path TEXT, shows TEXT,
  verdict TEXT CHECK (verdict IN ('seen','reported','failed')), date TEXT);
CREATE TABLE IF NOT EXISTS scores (id INTEGER PRIMARY KEY, piece TEXT NOT NULL, axis TEXT NOT NULL, score REAL NOT NULL, build TEXT,
  basis TEXT CHECK (basis IN ('seen','reported')), next_step TEXT, date TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(tbl, rid UNINDEXED, title, body);
"""
TABLES = ("requests", "builds", "issues", "lessons", "assets", "tools", "evidence", "scores")
# what full-text search indexes per table: (title column, body expression)
SEARCHABLE = {
    "requests": ("quote", "coalesce(area,'')||' '||coalesce(notes,'')"),
    "issues": ("title", "coalesce(area,'')||' '||coalesce(details,'')||' '||coalesce(rejected,'')||' '||coalesce(fix,'')"),
    "lessons": ("title", "coalesce(area,'')||' '||coalesce(body,'')||' '||coalesce(tags,'')"),
    "assets": ("name", "coalesce(kind,'')||' '||coalesce(source,'')||' '||coalesce(role,'')||' '||coalesce(notes,'')"),
    "tools": ("name", "coalesce(purpose,'')||' '||coalesce(usage,'')||' '||coalesce(notes,'')"),
}


def path():
    return os.environ.get("THYRSA_JOURNAL", os.path.abspath("journal.db"))


def connect(p=None):
    db = sqlite3.connect(p or path())
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def _cols(db, table):
    return [r[1] for r in db.execute(f"PRAGMA table_info({table})")]


def _check(db, table, fields):
    if table not in TABLES:
        raise ValueError(f"unknown table {table!r}; tables: {', '.join(TABLES)}")
    bad = [k for k in fields if k not in _cols(db, table)]
    if bad:
        raise ValueError(f"{table} has no column(s) {bad}; columns: {_cols(db, table)}")


def _reindex(db, table, rid):
    if table not in SEARCHABLE:
        return
    t, b = SEARCHABLE[table]
    db.execute("DELETE FROM search WHERE tbl=? AND rid=?", (table, rid))
    db.execute(f"INSERT INTO search (tbl, rid, title, body) SELECT ?, id, {t}, {b} FROM {table} WHERE id=?", (table, rid))


def add(db, table, **fields):
    _check(db, table, fields)
    if "date" in _cols(db, table) and not fields.get("date"):
        fields["date"] = datetime.date.today().isoformat()
    keys = list(fields)
    cur = db.execute(f"INSERT INTO {table} ({','.join(keys)}) VALUES ({','.join('?' * len(keys))})", [fields[k] for k in keys])
    _reindex(db, table, cur.lastrowid)
    db.commit()
    return cur.lastrowid


def update(db, table, rid, **fields):
    """Change a row. There is deliberately no delete: mark it instead (status='dropped' / verdict='failed')."""
    _check(db, table, fields)
    if not fields:
        return 0
    n = db.execute(f"UPDATE {table} SET {', '.join(k + '=?' for k in fields)} WHERE id=?", [*fields.values(), rid]).rowcount
    _reindex(db, table, rid)
    db.commit()
    return n


def rows(db, table, where=None, params=(), limit=50):
    if table not in TABLES:
        raise ValueError(f"unknown table {table!r}")
    sql = f"SELECT * FROM {table}" + (f" WHERE {where}" if where else "") + " ORDER BY id DESC LIMIT ?"
    return [dict(r) for r in db.execute(sql, (*params, limit))]


def search(db, words, limit=20):
    q = " ".join(f'"{w}"' for w in words.replace('"', " ").split())
    if not q:
        return []
    return [dict(r) for r in db.execute(
        "SELECT tbl, rid, title, snippet(search, 3, '[', ']', ' ... ', 12) AS hit FROM search WHERE search MATCH ? ORDER BY rank LIMIT ?",
        (q, limit))]


def average(db, piece, build=None):
    """The piece's score: the mean of the newest score per axis (optionally for one build), and whether all of them were SEEN."""
    sql = ("SELECT axis, score, basis FROM scores s WHERE piece=? AND id=(SELECT max(id) FROM scores WHERE piece=s.piece AND axis=s.axis"
           + (" AND build=?" if build else "") + ")")
    r = db.execute(sql, (piece, build) if build else (piece,)).fetchall()
    if not r:
        return None
    return {"piece": piece, "axes": {x["axis"]: x["score"] for x in r}, "average": round(sum(x["score"] for x in r) / len(r), 2),
            "all_seen": all(x["basis"] == "seen" for x in r)}
