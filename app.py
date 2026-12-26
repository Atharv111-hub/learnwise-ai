"""LearnWise AI. All pages keep the same URLs, with a shorter learner navigation."""

import logging
from pathlib import Path
import pandas as pd
import streamlit as st

from src.database import connect, marked
from src.free_courses import extend_catalog, extend_model, select
from src.home import home

logger = logging.getLogger(__name__)

st.set_page_config(page_title="LearnWise AI", page_icon="🎓", layout="wide")
st.html(Path("assets/theme.css"))


@st.cache_resource
def load():
    return extend_catalog(pd.read_csv("data/processed/catalog.csv"))


@st.cache_resource(show_spinner="Loading course matching…")
def matching_model():
    import joblib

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
try:
    S.catalog = load()
except (OSError, ValueError, ImportError):
    st.error(
        "Run python build.py from the project folder to rebuild the catalog and model."
    )
    st.stop()
if "db" not in S:
    S.db = connect()
S.setdefault("tracked", {})


# Group less frequent research tasks without losing bookmarked routes.
def route(path, title, icon):
    return st.Page("pages/" + path + ".py", title=title, icon=f":material/{icon}:")


discover = [
    st.Page(home, title="Home", icon=":material/home:"),
    route("4_Recommendations", "Find courses", "search"),
    route("10_Free_Courses", "Free courses", "school"),
]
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


if page.title in ["Find courses", "My roadmap", "Learner groups"]:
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
        st.caption("Saved in this session only. Download progress before closing.")


with st.sidebar:
    st.html(
        '<div class="brand"><span class="mark" aria-hidden="true"></span>LearnWise <em>AI</em></div>'
    )
    with st.container(key="menu"):
        st.html('<div class="section-name">Explore</div>')
        for item in discover:
            nav_link(item)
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

if d.empty and page.title != "Home":
    st.info("No matches. Open Catalog settings to clear a filter or your search.")
    st.stop()
page.run()
