"""A small starting point for learners. Detailed data stays available on request."""

from datetime import date
from html import escape

import streamlit as st

from src.database import marked

FEATURED = [
    ("python", "Python Programming"),
    ("sql", "SQL & Databases"),
    ("cybersecurity", "Cybersecurity"),
    ("ai", "Artificial Intelligence"),
]


def welcome():
    with st.container(key="welcome"):
        name = st.session_state.get("learner", "").strip() or st.session_state.username
        greeting = (
            f"Welcome, {escape(name)}"
            if name
            else f"New Year Resolutions　 /　 {date.today().year}"
        )
        st.html(
            f'<div class="overline">✦　{greeting}</div><h1 class="question">What will you learn<br><span>this year?</span></h1>'
        )
        l, r = st.columns(2)
        l.page_link(
            "pages/4_Recommendations.py",
            label="Find a course",
            icon=":material/search:",
            use_container_width=True,
        )
        r.page_link(
            "pages/5_Resolution_Planner.py",
            label="Build a roadmap",
            icon=":material/route:",
            use_container_width=True,
        )


def continue_plan():
    s = st.session_state
    if not s.tracked:
        return
    key = next(
        (k for k in reversed(s.tracked) if len(marked(s.db, k)) < len(s.tracked[k][1])),
        next(reversed(s.tracked)),
    )
    name, plan = s.tracked[key]
    done = len(marked(s.db, key))
    with st.container(key="resume", border=True):
        l, r = st.columns([3, 1], vertical_alignment="center")
        l.write(plan.course.iloc[0])
        l.progress(done / len(plan), text=f"{done} of {len(plan)} weeks complete")
        r.page_link(
            "pages/7_Resolution_Tracker.py",
            label="My progress",
            icon=":material/task_alt:",
        )


def featured():
    with st.container(key="freeHeading"):
        l, r = st.columns([3, 1], vertical_alignment="center")
        l.html('<h2 class="group-title">Free courses from Harvard</h2>')
        r.page_link(
            "pages/10_Free_Courses.py",
            label="View all",
            icon=":material/arrow_forward:",
            use_container_width=True,
        )
    catalog = st.session_state.catalog.set_index("id")
    cards = []
    for slug, label in FEATURED:
        row = catalog.loc["cs50-" + slug]
        cards.append(
            f"""<a class="course-tile" href="{escape(row.url,quote=True)}" target="_blank" rel="noopener noreferrer" aria-label="Open {escape(row.title)} in a new tab">
          <span class="cover {slug}"></span>
          <span class="tile-info"><strong>{escape(label)}</strong>
          <small>{escape(row.difficulty)} &nbsp;·&nbsp; {int(row.weeks)} weeks</small></span>
        </a>"""
        )
    st.html('<div class="featured">' + "".join(cards) + "</div>")


@st.dialog("Catalog overview", width="large")
def stats(d):
    import plotly.express as px
    from src.visualization import tags, plot

    st.caption(
        st.session_state.snapshot
        + " catalog · Use Catalog settings for filters and downloads."
    )
    t = tags(d)
    top = (
        t.groupby("skill").students_count.sum(min_count=1).idxmax()
        if t.students_count.count()
        else "—"
    )
    stats = [
        ("Courses", f"{len(d):,}"),
        (
            "Enrollments",
            f"{d.students_count.sum():,.0f}" if d.students_count.count() else "—",
        ),
        ("Mean rating", f"{d.rating.mean():.2f}" if d.rating.count() else "—"),
        ("Free courses", int(d.fee.eq("Free").sum())),
        ("Categories", d.category.nunique()),
        ("Platforms", d.source.nunique()),
    ]
    for group in [stats[:3], stats[3:]]:
        for col, (label, value) in zip(st.columns(3), group):
            col.metric(label, value)
    st.page_link(
        "pages/2_Trending_Skills.py",
        label=f"Top skill by enrollment · {top}",
        icon=":material/trending_up:",
    )
    counts = d.fee.value_counts()
    st.markdown(
        f"""**Free ({counts.get('Free',0):,})** · Access costs nothing according to the source. Some credentials may cost extra.

**Paid ({counts.get('Paid',0):,})** · The source reports a positive fee or marks the listing as paid.

**Unknown ({counts.get('Unknown',0):,})** · The source lacks reliable price information. Check with the provider."""
    )
    left, right = st.container(), st.container()
    with left:
        donut = px.pie(
            counts.reset_index(),
            names="fee",
            values="count",
            hole=0.72,
            color="fee",
            color_discrete_map={
                "Paid": "#7965F7",
                "Free": "#1EC8A3",
                "Unknown": "#9AAAC7",
            },
        )
        donut.update_traces(textinfo="percent", textposition="inside")
        donut.update_layout(
            legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.03),
            annotations=[
                dict(
                    text=f"<b>{len(d):,}</b><br>courses", showarrow=False, font_size=18
                )
            ],
        )
        plot(donut, "Listed prices")
    with right:
        if d.students_count.count():
            g = (
                d.dropna(subset=["students_count"])
                .groupby("category")
                .students_count.sum()
                .nlargest(6)
                .sort_values()
                .reset_index()
            )
            plot(
                px.bar(
                    g,
                    x="students_count",
                    y="category",
                    orientation="h",
                    labels={"students_count": "", "category": ""},
                    text_auto=".3s",
                ),
                "Enrollments by category",
            )
        else:
            plot(
                px.bar(
                    d.category.value_counts().reset_index(),
                    x="count",
                    y="category",
                    orientation="h",
                ),
                "Courses by category",
            )
    st.caption(
        "Totals use reported values. A learner may enroll in multiple courses. Price units vary by source."
    )


def home():
    welcome()
    s = st.session_state
    prefs = s.get("profile_" + s.snapshot, {})
    st.subheader("Your learning")
    achievements(s)
    if not prefs and s.get("career_role"):
        from src.career import ROLES, suggest

        requirements = ROLES[s.career_role][0].split("|")
        with st.expander("Recommended for your goal"):
            suggest(
                next(
                    (t for t in requirements if t not in s.get("confirmed", [])),
                    requirements[-1],
                )
            )
    elif prefs:
        st.text(
            (prefs.get("goal") or prefs["interest"])
            + f" · {prefs['weekly']} hours per week"
        )
        from src.profile import matches

        if "model" in s and not s.view.empty:
            with st.expander("Recommended for you"):
                results = matches(s.view, s.model, prefs)
                if results.empty:
                    st.info("Adjust your preferences in Find courses.")
                for row in results.head(3).itertuples():
                    st.link_button(row.title, row.url)
    else:
        st.caption(
            "Set your goals in Find courses to personalize these recommendations."
        )
    continue_plan()
    featured()
    d = st.session_state.view
    if d.empty:
        st.info("No catalog matches. Change your search in Catalog settings.")
        return
    with st.container(key="details"):
        left, right = st.columns(2)
        if left.button(
            f"Catalog overview · {len(d):,} courses",
            icon=":material/insert_chart_outlined:",
            use_container_width=True,
        ):
            stats(d)
        if right.button(
            "Search the catalog", icon=":material/menu_book:", use_container_width=True
        ):
            directory(d)


@st.dialog("Course directory", width="large")
def directory(d):
    q = st.text_input(
        "Search the directory",
        placeholder="Course title or skill",
        label_visibility="collapsed",
    )
    subset = d[d.text.str.contains(q.lower(), regex=False)] if q else d
    if subset.empty:
        st.info("No matches. Try another title or skill.")
        return
    st.dataframe(
        subset[["title", "source", "difficulty", "rating", "hours", "fee", "url"]],
        column_config={
            "url": st.column_config.LinkColumn("Course", display_text="Open")
        },
        hide_index=True,
        use_container_width=True,
    )


def achievements(s):
    from src.database import stats

    days, active, xp = stats(s.db)
    saved = marked(s.db, "favorites")
    completed = {
        frame.url.iloc[0]
        for plan_id, (label, frame) in s.tracked.items()
        if all(str(i) in marked(s.db, plan_id) for i in frame.week)
    }
    cols = st.columns(4)
    for col, label, value in zip(
        cols,
        ["Saved courses", "Courses finished", "Day streak", "XP"],
        [len(saved), len(completed), days, xp],
    ):
        col.metric(label, str(value), border=True)
    st.progress(
        min(1.0, active / 3),
        text=f"Weekly challenge · study on 3 different days · {active} active this week",
    )
    badges = []
    if xp:
        badges.append("First step")
    if active >= 3:
        badges.append("Consistent learner")
    if completed:
        badges.append("Course finisher")
    if any(k.startswith("master.") for k in marked(s.db, "earned")):
        badges.append("Perfect quiz")
    st.caption(
        "Badges · "
        + (
            "  /  ".join(badges)
            or "Complete a study week or quiz to earn your first badge."
        )
    )
    with st.expander("Skills and activity"):
        st.caption(
            "Earn 10 XP per new plan week, first quiz per topic and first perfect score. Activity days use the server date. Finished courses count fully checked tracked plans, not provider certifications."
        )
        if s.get("career_role"):
            st.text("Target · " + s.career_role)
        for topic, n in s.get("scores", {}).items():
            st.progress(n / 4, text=f"{topic} · {n}/4 correct")
        if not s.get("scores"):
            st.caption("Take a skill assessment to see your results here.")
        if saved:
            for r in s.catalog[s.catalog.id.isin(saved)].head(3).itertuples():
                st.link_button(r.title, r.url)
