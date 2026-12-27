from streamlit.testing.v1 import AppTest
from tempfile import TemporaryDirectory
import os

os.environ["LEARNWISE_DATABASE_URL"] = ""
store = TemporaryDirectory()
os.environ["LEARNWISE_STORE"] = store.name


def signed_app():
    a = AppTest.from_file("app.py", default_timeout=90)
    a.session_state["account"] = "test"
    a.session_state["username"] = "test"
    return a.run()
