"""thyrsa-journal: the command line for the project journal.

  thyrsa-journal init
  thyrsa-journal add <table> key=value ...        add requests quote="make dusk warmer" area=sky
  thyrsa-journal set <table> <id> key=value ...   set issues 4 status=fixed fixed=0.3.2 fix="clamp the blend"
  thyrsa-journal list <table> [key=value ...]     list issues status=open
  thyrsa-journal search <words>                   search instancing stripped
  thyrsa-journal score <piece> [build]            the average of the newest score per axis (and whether all were seen)
  thyrsa-journal export [file.md]                 a readable Markdown copy of everything

Tables: requests builds issues lessons assets tools evidence scores. There is no delete (mark rows instead).
"""
import sys, json
from . import db as J


def kv(args):
    out = {}
    for a in args:
        if "=" not in a:
            raise SystemExit(f"expected key=value, got {a!r}")
        k, v = a.split("=", 1)
        out[k] = v
    return out


def export(con, fn):
    with open(fn, "w") as f:
        f.write("# Project journal\n\n")
        for t in J.TABLES:
            rs = J.rows(con, t, limit=100000)
            f.write(f"## {t} ({len(rs)})\n\n")
            for r in reversed(rs):
                f.write("- " + " | ".join(f"**{k}** {v}" for k, v in r.items() if v not in (None, "")) + "\n")
            f.write("\n")
    return fn


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    con = J.connect()
    cmd = a.pop(0)
    if cmd == "init":
        print("journal ready:", J.path())
    elif cmd == "add":
        print("added", a[0], J.add(con, a[0], **kv(a[1:])))
    elif cmd == "set":
        print("updated", J.update(con, a[0], int(a[1]), **kv(a[2:])), "row(s)")
    elif cmd == "list":
        f = kv(a[1:])
        where = " AND ".join(f"{k}=?" for k in f) or None
        for r in J.rows(con, a[0], where, tuple(f.values())):
            print(json.dumps(r, ensure_ascii=False))
    elif cmd == "search":
        for r in J.search(con, " ".join(a)):
            print(f"{r['tbl']}#{r['rid']}  {r['title']}\n    {r['hit']}")
    elif cmd == "score":
        print(json.dumps(J.average(con, a[0], a[1] if len(a) > 1 else None), indent=1))
    elif cmd == "export":
        print("wrote", export(con, a[0] if a else "JOURNAL.md"))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
