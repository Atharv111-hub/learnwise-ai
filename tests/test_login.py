import tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from src import access
from src.database import connect, marked, update


class LoginTest(unittest.TestCase):
    def test_login(self):
        with patch.dict(
            "os.environ", LEARNWISE_DATABASE_URL=""
        ), tempfile.TemporaryDirectory() as folder, patch.object(
            access, "ROOT", Path(folder)
        ):
            user, error = access.authenticate("demo", "example-test-password", True)
            self.assertIsNone(error)
            self.assertIsNone(
                access.authenticate("DEMO", "example-test-password", True)[0]
            )
            self.assertIsNone(access.authenticate("demo", "wrong-password", False)[0])
            self.assertEqual(
                user, access.authenticate("demo", "example-test-password", False)[0]
            )
            other, _ = access.authenticate("another", "example-test-password", True)

            def open_db(uid):
                return connect(access.ROOT / (uid + ".db"))

            a = open_db(user)
            update(a, "favorites", "python", True)
            a.close()
            self.assertEqual(marked(open_db(user), "favorites"), {"python"})
            self.assertFalse(marked(open_db(other), "favorites"))
