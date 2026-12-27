"""LearnWise AI. All pages keep the same URLs, with a shorter learner navigation."""

import logging
from pathlib import Path
import streamlit as st

from src.access import ROOT, gate, logout, recovery_key, google_session
from src.storage import ERRORS
from src.database import restore
from src.database import connect, marked
from src.home import home

logger = logging.getLogger(__name__)

st.set_page_config(page_title="LearnWise AI", page_icon="🎓", layout="wide")
st.html(Path("assets/theme.css"))


@st.cache_resource
def load():
    import pandas as pd
    from src.free_courses import extend_catalog

    return extend_catalog(pd.read_csv("data/processed/catalog.csv"))


@st.cache_resource(show_spinner="Loading course matching…")
def matching_model():
    import joblib
    from src.free_courses import extend_model

    return extend_model(load(), joblib.load("models/content.joblib"))


@st.cache_data(max_entries=12, show_spinner=False)
def exports(d, sample):
    from src.visualization import pdf

    top = d.dropna(subset=["students_count"]).nlargest(10, "students_count")
    total = (
        f"{d.students_count.sum():,.0f} reported enrollments"
        if len(top)
        else "Enrollments unavailable"
    )
    lines = [sample + " catalog", f"{len(d):,} courses · " + total]
    if len(top):
        lines += ["Top courses by enrollment"] + [
            f"{r.students_count:,.0f}   {r.title}" for r in top.itertuples()
        ]
    else:
        lines += [str(title) for title in d.title.head(10)]
    lines += [
        "Cumulative counts exclude missing values. Check current terms with the provider."
    ]
    return d.to_csv(index=False).encode("utf-8-sig"), pdf(lines)


S = st.session_state
if "account" not in S:
    google_session()
if "account" not in S:
    gate()

from src.free_courses import select

try:
    if "catalog" not in S:
        loading = st.empty()
        loading.html(
            '<div class="lwLoading" role="status">Preparing your course catalog…</div>'
        )
        S.catalog = load()
        loading.empty()
except (OSError, ValueError, ImportError):
    st.error(
        "Run python build.py from the project folder to rebuild the catalog and model."
    )
    st.stop()
if "db" not in S:
    try:
        S.db = connect(ROOT / (S.account + ".db"), S.account)
        restore(S)
    except ERRORS:
        S.pop("db", None)
        st.error(
            "Account storage unavailable. Check your database connection and retry."
        )
        st.stop()
S.setdefault("tracked", {})


# Group less frequent research tasks without losing bookmarked routes.
def route(path, title, icon):
    return st.Page("pages/" + path + ".py", title=title, icon=f":material/{icon}:")


discover = [
    st.Page(home, title="Home", icon=":material/home:"),
    route("4_Recommendations", "Find courses", "search"),
    route("10_Free_Courses", "Free courses", "school"),
]


def advisor():
    from src.career import advisor as show

    show()


def assessment():
    from src.assessment import quiz

    quiz()


discover.extend(
    [
        st.Page(advisor, title="Career advisor", icon=":material/work_outline:"),
        st.Page(assessment, title="Skill assessment", icon=":material/quiz:"),
    ]
)
learn = [
    route("5_Resolution_Planner", "My roadmap", "route"),
    route("7_Resolution_Tracker", "Progress", "task_alt"),
    route("9_Saved_Courses", "Saved courses", "bookmark_border"),
]
tools = [
    route("8_Compare_Courses", "Compare courses", "compare_arrows"),
    route("1_Course_Analytics", "Course analytics", "bar_chart"),
    route("2_Trending_Skills", "Trending skills", "trending_up"),
    route("3_Learner_Segmentation", "Learner groups", "people"),
    route("6_Insights", "Insights & sources", "lightbulb"),
]
page = st.navigation(discover + learn + tools, position="hidden")


if page.title in [
    "Find courses",
    "My roadmap",
    "Learner groups",
    "Career advisor",
    "Skill assessment",
] or (
    page.title == "Home"
    and (S.get("career_role") or any(k.startswith("profile_") for k in S))
):
    try:
        S.model = matching_model()
    except (OSError, ValueError, ImportError):
        logger.exception("Failed to load the recommendation model and catalog")
        st.error("Rebuild the model and catalog together with python build.py.")
        st.stop()


@st.dialog("Export catalog")
def export_dialog(d, sample):
    st.caption(f"{sample} · {len(d):,} courses")
    csv, brief = exports(d, sample)
    st.download_button(
        "Export catalog CSV",
        csv,
        "catalog.csv",
        "text/csv",
        use_container_width=True,
        on_click="ignore",
    )
    st.download_button(
        "Download brief PDF",
        brief,
        "brief.pdf",
        "application/pdf",
        use_container_width=True,
        on_click="ignore",
    )


def nav_link(item):
    if page.title == item.title:
        with st.container(key="currentPage"):
            st.page_link(item, icon=item.icon, use_container_width=True)
    else:
        st.page_link(item, icon=item.icon, use_container_width=True)


def private_profile():
    with st.expander("My profile", icon=":material/person_outline:"):
        st.text_input("Display name", key="learner", max_chars=32)
        info = S.get("profile_" + S.get("snapshot", "Programming"), {})
        if info:
            st.write(f"{info['interest']} · {info['level']}")
            st.write(f"{info['weekly']} hours per week · {info['horizon']}")
            if info["goal"]:
                st.text(info["goal"])
        st.page_link(discover[1], label="Edit preferences", icon=":material/tune:")
        st.caption(
            f"{len(marked(S.db,'favorites'))} saved courses · {len(S.tracked)} tracked plans"
        )
        try:
            S.db.put("learner", S.learner)
        except ERRORS:
            st.error("Display name could not be saved.")
        st.caption(
            "PostgreSQL storage"
            if S.db.online
            else "Local storage may reset on cloud restart."
        )
        if not S.get("google") and st.button("Generate replacement recovery key"):
            st.caption("Store this one-time key privately. Any earlier key is invalid.")
            try:
                st.code(recovery_key(S.account))
            except ERRORS:
                st.error("Cannot generate a key right now.")


with st.sidebar:
    st.html(
        '<div class="brand"><span class="mark" aria-hidden="true"></span>LearnWise <em>AI</em></div>'
    )
    st.caption("Signed in as " + S.username)
    st.button("Log out", icon=":material/logout:", on_click=logout)
    with st.container(key="menu"):
        st.html('<div class="section-name">Explore</div>')
        for item in discover:
            nav_link(item)
        sidebar_chat = st.button(
            "Ask LearnWise",
            key="sidebar_chat",
            icon=":material/chat:",
            use_container_width=True,
        )
        st.html('<div class="section-name">My learning</div>')
        for item in learn:
            nav_link(item)
        st.divider()
        with st.expander(
            "More tools",
            icon=":material/apps:",
            expanded=page.title in [p.title for p in tools],
        ):
            for item in tools:
                nav_link(item)
        private_profile()
    with st.expander("Catalog settings", icon=":material/tune:"):
        sample = st.selectbox(
            "Catalog snapshot",
            ["Programming", "Free courses", "Web archive"],
            key="snapshot",
        )
        try:
            S.db.put("snapshot", sample)
        except ERRORS:
            st.error("Catalog preference could not be saved.")
        d = select(S.catalog, sample)
        if sample == "Free courses":
            st.caption(
                "Includes historical Udemy listings. Check current fees before enrolling."
            )
        if page.title in ["Home", "Course analytics", "Trending skills"]:
            for c, label in [
                ("source", "Platform"),
                ("category", "Category"),
                ("difficulty", "Level"),
                ("fee", "Price type"),
            ]:
                options = st.multiselect(label, sorted(d[c].unique()), key=c + sample)
                if options:
                    d = d[d[c].isin(options)]
            q = st.text_input(
                "Search courses", key="search", placeholder="Title or skill"
            )
            if q:
                d = d[d.text.str.contains(q.lower(), regex=False)]
        st.caption(
            "Catalog filters apply to Home, Course analytics and Trending skills. Free courses and favorites have their own search."
        )
        if len(d) and st.button(
            "Export catalog", icon=":material/download:", use_container_width=True
        ):
            export_dialog(d, sample)
    S.view = d
    if sample != "Programming":
        st.caption(f"Selected catalog · {sample}")


@st.dialog("LearnWise Assistant")
def course_chat():
    history = S.setdefault("course_chat_history", [])
    st.caption(
        "Search the full catalog by topic, level or price. Try “Free Python for beginners” or “SQL roadmap”."
    )
    from src.assistant import reply, coach

    hint = st.pills(
        "Try a question",
        ["Free Python", "SQL roadmap", "Data Analyst", "मुफ्त पाइथन कोर्स"],
        key="suggestion",
        label_visibility="collapsed",
    )
    try:
        key = st.secrets.get("OPENAI_API_KEY")
    except FileNotFoundError:
        key = None
    external = key and st.checkbox(
        "Send this question and matching titles to OpenAI for an extra study tip"
    )
    with st.form("course_question", clear_on_submit=True):
        question = st.text_input("What would you like to learn?", max_chars=200)
        sent = st.form_submit_button("Ask", type="primary")
    question = question.strip() or hint or ""
    if st.button("Clear chat"):
        S.pop("chat_topic", None)
        history.clear()
    elif sent and question.strip():
        try:
            answer, ids, S.chat_topic = reply(
                question, S.catalog, matching_model, S.get("chat_topic", "")
            )
            if external and ids:
                try:
                    tip = coach(question, list(S.catalog.loc[ids, "title"]), key)
                    answer += "\n\nAI study tip · " + tip
                except Exception:
                    st.caption("Extra tip unavailable. Showing local matches.")
        except (OSError, ValueError, ImportError):
            st.error("Course search is unavailable. Try again later.")
        else:
            history.insert(0, (question, answer, ids))
            del history[10:]
    for question, answer, ids in history:
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            st.text(answer)
            for i in ids:
                row = S.catalog.loc[i]
                st.text(str(row.title))
                st.caption(f"{row.difficulty} · {row.fee} · {row.source}")
                if str(row.url).startswith(("https://", "http://")):
                    st.link_button("Open course ↗", row.url)


st.html("""<style>
.st-key-courseChatLauncher {position:fixed!important;bottom:5rem;right:1rem;
width:auto!important;z-index:990}
.st-key-courseChatLauncher button {border-radius:2rem!important;color:white!important;
background:linear-gradient(120deg,#5144cd,#7041b5)!important;
box-shadow:0 5px 18px #21176a55;padding:.65rem 1.2rem!important}
</style>""")
with st.container(key="courseChatLauncher"):
    floating_chat = st.button("Ask LearnWise", icon=":material/chat:")
if sidebar_chat or floating_chat:
    course_chat()

if d.empty and page.title not in ["Home", "Career advisor", "Skill assessment"]:
    st.info("No matches. Open Catalog settings to clear a filter or your search.")
    st.stop()
try:
    page.run()
except ERRORS:
    st.error("Could not access storage. Retry before closing this tab.")
