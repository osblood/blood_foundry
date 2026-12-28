"""Looks into a SQLite file with SQLite itself: index.py ok|rows|drop|late FILE. See run.sh."""
import sqlite3
import sys

what, path = sys.argv[1:]
db = sqlite3.connect(path, timeout=30)
if what == "ok":
    said = db.execute("PRAGMA integrity_check").fetchone()[0]
    print("sqlite:", said)
    sys.exit(said != "ok")
elif what == "drop":
    for table in ["event", "plink", "tagxref", "tag", "mlink", "filename", "leaf", "sigxref"]:
        db.execute(f"DELETE FROM {table}")
    db.commit()
elif what == "late":
    # As if the ten minutes in which new blocks are safe had passed.
    db.execute("UPDATE producer_fence SET delete_after = 0")
    db.commit()
elif what == "rows":
    # Without row numbers: those depend on who came first. A tag that was taken off is only here.
    for sql in [
        "SELECT 'event', e.type, b.uuid, e.mtime, e.user, e.comment FROM event e JOIN blob b ON b.rid = e.objid",
        "SELECT 'parent', p.uuid, c.uuid, l.isprim, l.mtime FROM plink l JOIN blob p ON p.rid = l.pid JOIN blob c ON c.rid = l.cid",
        "SELECT 'leaf', b.uuid FROM leaf l JOIN blob b ON b.rid = l.rid",
        "SELECT 'file', b.uuid, f.name, c.uuid FROM mlink m JOIN blob b ON b.rid = m.mid JOIN filename f ON f.fnid = m.fnid JOIN blob c ON c.rid = m.fid",
        "SELECT 'tag', b.uuid, t.tagname, x.tagtype, x.value, x.mtime FROM tagxref x JOIN tag t ON t.tagid = x.tagid JOIN blob b ON b.rid = x.rid WHERE x.tagtype > 0",
    ]:
        for row in sorted(map(repr, db.execute(sql))):
            print(row)
