import sqlite3


def connect():
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.execute("create table marks(kind text,item text,primary key(kind,item))")
    return db


def marked(db, kind):
    return {r[0] for r in db.execute("select item from marks where kind=?", (kind,))}


def update(db, kind, item, on):
    with db:
        db.execute(
            (
                "insert or ignore into marks values (?,?)"
                if on
                else "delete from marks where kind=? and item=?"
            ),
            (kind, str(item)),
        )
