import sqlite3
import json
from datetime import date, timedelta
from src.storage import transaction, remote


class Store:
    def __init__(self, path, uid):
        self.uid = uid
        self.online = bool(remote() and uid)
        self.local = None
        if not self.online:
            self.local = sqlite3.connect(path, check_same_thread=False)
            self.local.execute(
                "create table if not exists marks(kind text,item text,primary key(kind,item))"
            )
            self.local.execute(
                "create table if not exists prefs(k text primary key,v text)"
            )
        else:
            with transaction() as run:
                run(
                    "CREATE TABLE IF NOT EXISTS lw_marks(uid text, kind text,item text,primary key(uid,kind,item))"
                )
                run(
                    "CREATE TABLE IF NOT EXISTS lw_prefs(uid text,k text,v text,primary key(uid,k))"
                )
        self.refresh()

    def refresh(self):
        if self.online:
            with transaction() as run:
                rows = run(
                    "select kind,item from lw_marks where uid=?", (self.uid,)
                ).fetchall()
                prefs = run(
                    "select k,v from lw_prefs where uid=?", (self.uid,)
                ).fetchall()
        else:
            rows = self.local.execute("select kind,item from marks").fetchall()
            prefs = self.local.execute("select k,v from prefs").fetchall()
        self.marks = {}
        for kind, item in rows:
            self.marks.setdefault(kind, set()).add(item)
        self.prefs = dict(prefs)

    def close(self):
        if self.local is not None:
            self.local.close()

    def put(self, k, value):
        v = json.dumps(value, ensure_ascii=False, default=str)
        if self.prefs.get(k) == v:
            return
        if self.online:
            with transaction() as run:
                run(
                    "insert into lw_prefs(uid,k,v) values(?,?,?) on conflict(uid,k) do update set v=excluded.v",
                    (self.uid, k, v),
                )
        else:
            with self.local:
                self.local.execute("insert or replace into prefs values(?,?)", (k, v))
        self.prefs[k] = v

    def get(self, k, default=None):
        return json.loads(self.prefs[k]) if k in self.prefs else default


def connect(path=":memory:", uid=None):
    return Store(path, uid)


def marked(db, kind):
    return db.marks.get(kind, set()).copy()


def update(db, kind, item, on):
    item = str(item)
    entries = db.marks.setdefault(kind, set())
    if (item in entries) == on:
        return
    if db.online:
        with transaction() as run:
            run(
                (
                    "insert into lw_marks values(?,?,?) on conflict do nothing"
                    if on
                    else "delete from lw_marks where uid=? and kind=? and item=?"
                ),
                (db.uid, kind, item),
            )
    else:
        with db.local:
            db.local.execute(
                (
                    "insert or ignore into marks values(?,?)"
                    if on
                    else "delete from marks where kind=? and item=?"
                ),
                (kind, item),
            )
    if on:
        entries.add(item)
    else:
        entries.discard(item)
    if on and kind not in ("favorites", "activity", "earned"):
        award(db, kind + "." + item)


def award(db, event):
    if event not in marked(db, "earned"):
        update(db, "earned", event, True)
        update(db, "activity", date.today().isoformat(), True)


def save_plans(s):
    s.db.put(
        "plans",
        {
            k: [label, frame.to_dict("records")]
            for k, (label, frame) in s.tracked.items()
        },
    )


def restore(s):
    import pandas as pd

    s.tracked = {
        k: (label, pd.DataFrame(rows))
        for k, (label, rows) in s.db.get("plans", {}).items()
    }
    for key in s.db.prefs:
        if key.startswith("profile_") or key in (
            "career_role",
            "confirmed",
            "scores",
            "learner",
            "snapshot",
        ):
            s[key] = s.db.get(key)


def stats(db, today=None):
    today = today or date.today()
    days = marked(db, "activity")
    end = today if today.isoformat() in days else today - timedelta(days=1)
    streak = 0
    while (end - timedelta(days=streak)).isoformat() in days:
        streak += 1
    monday = today - timedelta(days=today.weekday())
    active = sum(monday.isoformat() <= x <= today.isoformat() for x in days)
    return streak, active, len(marked(db, "earned")) * 10
