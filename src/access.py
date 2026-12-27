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


@st.cache_data(show_spinner=False)
def summit_cover():
    """Keep the landing illustration small and independent of GitHub's CDN."""
    from base64 import b64encode
    from io import BytesIO
    from PIL import Image

    with Image.open("static/summit.png") as image:
        image.thumbnail((1440, 720))
        buf = BytesIO()
        image.save(buf, "WEBP", quality=78)
    return b64encode(buf.getvalue()).decode("ascii")


def gate():
    def brand():
        st.html(
            '<div class="brand"><span class="mark"></span>LearnWise <em>AI</em></div>'
        )

    def landing():
        try:
            cover = summit_cover()
        except (OSError, KeyError):
            cover = ""
        if cover:
            st.html(
                "<style>.st-key-introHero{--summit:url(data:image/webp;base64,"
                + cover
                + ")}</style>"
            )
        from src.landing import navigation, tour

        st.html('<span id="top"></span>')
        with st.container(key="introHeader"):
            a, b = st.columns([5, 1], vertical_alignment="center")
            with a:
                brand()
            if b.button("Log in", key="header_login", use_container_width=True):
                st.switch_page(login)
        navigation()
        with st.container(key="introHero"):
            st.html(
                """<div class="overline">✦　YOUR LEARNING PLAN</div>
                <h1 class="question">Learn Smarter.<br><span>Grow Faster.</span></h1>
                <p class="intro">Discover the right courses, identify missing skills and build a personalized learning roadmap powered by AI.</p>"""
            )
            a, b = st.columns(2)
            if a.button(
                "Sign up",
                icon=":material/arrow_forward:",
                type="primary",
                use_container_width=True,
            ):
                st.switch_page(register)
            if b.button("How it works", use_container_width=True):
                explain()

        st.html("""
        <h2 id="steps">How it works</h2><div class="lwSteps">
          <div><b>01</b><strong>Find a match</strong><p>Filter by skill level, budget and topic.</p></div>
          <div><b>02</b><strong>Build a roadmap</strong><p>Turn your available hours into weekly tasks.</p></div>
          <div><b>03</b><strong>Track progress</strong><p>Check off tasks as you finish them.</p></div>
        </div>""")

        tour(register)

    @st.dialog("How it works")
    def explain():
        st.write(
            "For example, if you have three hours a week to learn Python, start with a free beginner course in **Find courses**."
        )
        st.write(
            "Open **My roadmap**, enter your weekly hours and choose a time frame. Use **Progress** to mark completed tasks."
        )
        if st.button("Create an account", type="primary"):
            st.switch_page(register)

    def form(create=False):
        brand()
        with st.container(key="account"):
            if st.button("← Back to home"):
                st.switch_page(start)
            title = "Create account" if create else "Log in"
            with st.container(border=True):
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
                if create and password:
                    points = sum(
                        [
                            len(password) >= 10,
                            len(password) >= 14,
                            len(password) >= 18,
                            len(set(password)) >= 10,
                        ]
                    )
                    st.progress(
                        points / 4,
                        text="Password strength estimate · "
                        + (
                            "Long" if points == 4 else "Fair" if points >= 2 else "Weak"
                        ),
                    )
                submit = st.button(title, type="primary", use_container_width=True)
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
            alternate = (
                "Already registered? Log in" if create else "New here? Create account"
            )
            if st.button(alternate, use_container_width=True):
                st.switch_page(login if create else register)

    def signup():
        form(True)

    start = st.Page(landing, title="LearnWise AI", default=True)
    login = st.Page(form, title="Log in", url_path="login")
    register = st.Page(signup, title="Create account", url_path="signup")
    st.navigation([start, login, register], position="hidden").run()
    st.stop()
