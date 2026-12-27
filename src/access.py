"""Local accounts for the LearnWise demo. No default passwords."""

import hashlib, hmac, os, re, secrets, sqlite3, time
from contextlib import closing
from pathlib import Path
import streamlit as st

ROOT = Path(os.getenv("LEARNWISE_STORE", Path.home() / ".learnwise"))


def authenticate(name, password, signup):
    name = name.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,30}", name):
        return None, "Use 3–30 letters, numbers or underscores for your username."
    if not 10 <= len(password) <= 128:
        return None, "Use a password with 10–128 characters."
    ROOT.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(ROOT / "accounts.db")) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS accounts(name TEXT PRIMARY KEY, uid TEXT UNIQUE, salt BLOB, digest BLOB, failures INTEGER DEFAULT 0, until REAL DEFAULT 0)"
        )
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT uid,salt,digest,failures,until FROM accounts WHERE name=?", (name,)
        ).fetchone()
        if row and row[4] > time.time():
            return None, "Too many attempts. Try again in one minute."
        salt = row[1] if row else secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
        if signup:
            if row:
                return None, "Username taken. Choose another or log in."
            uid = secrets.token_hex(16)
            db.execute(
                "INSERT INTO accounts(name,uid,salt,digest) VALUES(?,?,?,?)",
                (name, uid, salt, digest),
            )
            return uid, None
        if row and hmac.compare_digest(row[2], digest):
            db.execute("UPDATE accounts SET failures=0,until=0 WHERE name=?", (name,))
            return row[0], None
        if row:
            fails = row[3] + 1
            db.execute(
                "UPDATE accounts SET failures=?,until=? WHERE name=?",
                (fails % 5, time.time() + 60 if fails >= 5 else 0, name),
            )
        return None, "Incorrect username or password."


def logout():
    if "db" in st.session_state:
        st.session_state.db.close()
    st.session_state.clear()


def gate():
    def brand():
        st.html(
            '<div class="brand"><span class="mark"></span>LearnWise <em>AI</em></div>'
        )

    def landing():
        a, b = st.columns([4, 1], vertical_alignment="center")
        with a:
            brand()
        b.page_link(login, label="Log in", icon=":material/login:")
        with st.container(key="welcome"):
            st.html(
                '<div class="overline">✦　YOUR LEARNING PLAN</div><h1 class="question">Find a course.<br><span>Make time for it.</span></h1><p class="intro">Choose a skill and tell us how many hours you have. Get a weekly plan with time to practice.</p>'
            )
            a, b = st.columns(2)
            a.page_link(
                register,
                label="Sign up",
                icon=":material/arrow_forward:",
                use_container_width=True,
            )
            b.page_link(
                login, label="Log in", icon=":material/login:", use_container_width=True
            )

    def form(create=False):
        brand()
        with st.container(key="account"):
            st.page_link(start, label="Back to home", icon=":material/arrow_back:")
            title = "Create account" if create else "Log in"
            with st.form("signup" if create else "signin", clear_on_submit=True):
                st.title("Join LearnWise" if create else "Welcome back")
                st.caption(
                    "Demo accounts and saved courses may reset when Streamlit restarts."
                    if create
                    else "Log in to open your dashboard."
                )
                name = st.text_input(
                    "Username", max_chars=30, placeholder="Your username"
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    max_chars=128,
                    placeholder="At least 10 characters",
                )
                if create:
                    confirm = st.text_input(
                        "Confirm password", type="password", max_chars=128
                    )
                    st.caption(
                        "Use a unique demo password. Account recovery is unavailable."
                    )
                submit = st.form_submit_button(
                    title, type="primary", use_container_width=True
                )
                if submit:
                    if create and password != confirm:
                        st.error("Passwords do not match.")
                    else:
                        try:
                            uid, error = authenticate(name, password, create)
                        except (OSError, sqlite3.Error):
                            uid, error = (
                                None,
                                "Account storage unavailable. Please try again.",
                            )
                        if error:
                            st.error(error)
                        else:
                            st.session_state.account = uid
                            st.session_state.username = name.strip().lower()
                            st.switch_page(start)
            st.page_link(
                login if create else register,
                label=(
                    "Already registered? Log in"
                    if create
                    else "New here? Create account"
                ),
            )

    def signup():
        form(True)

    start = st.Page(landing, title="LearnWise AI", default=True)
    login = st.Page(form, title="Log in", url_path="login")
    register = st.Page(signup, title="Create account", url_path="signup")
    st.navigation([start, login, register], position="hidden").run()
    st.stop()
