import os, unittest, tempfile, secrets
from pathlib import Path
from unittest.mock import patch
from src import access
from src.database import connect, update, marked, stats, restore, save_plans
import pandas as pd
from types import SimpleNamespace


class Storage(unittest.TestCase):
    def exercises(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            access, "ROOT", Path(tmp)
        ):
            name = "tester_" + secrets.token_hex(6)
            pw = secrets.token_hex(16)
            uid, error = access.authenticate(name, pw, True)
            self.assertIsNone(error)
            code = access.recovery_key(uid)
            self.assertFalse(access.reset(name, "bad", pw))
            self.assertTrue(access.reset(name, code, pw + "a"))
            self.assertFalse(access.reset(name, code, pw))
            self.assertEqual(access.authenticate(name, pw + "a", False)[0], uid)

            def db_for(u):
                return connect(Path(tmp) / (u + ".db"), u)

            db = db_for(uid)
            db.put("scores", {"SQL": 3})
            save_plans(
                SimpleNamespace(
                    db=db, tracked={"wk": ("test", pd.DataFrame({"week": [1]}))}
                )
            )
            update(db, "wk", 1, True)
            update(db, "wk", 1, False)
            update(db, "wk", 1, True)
            db.close()
            db = db_for(uid)
            self.assertEqual(stats(db), (1, 1, 10))
            self.assertEqual(db.get("scores"), {"SQL": 3})
            self.assertEqual(db.get("plans")["wk"][1][0]["week"], 1)
            other = db_for(secrets.token_hex(16))
            self.assertFalse(marked(other, "wk"))
            self.assertIsNone(other.get("scores"))
            db.close()
            other.close()

    def test_sqlite(self):
        with patch.dict(os.environ, LEARNWISE_DATABASE_URL=""):
            self.exercises()

    @unittest.skipUnless(
        os.getenv("LW_TEST_POSTGRES"), "Set LW_TEST_POSTGRES to a disposable database"
    )
    def test_pg(self):
        with patch.dict(
            os.environ, LEARNWISE_DATABASE_URL=os.environ["LW_TEST_POSTGRES"]
        ):
            self.exercises()
