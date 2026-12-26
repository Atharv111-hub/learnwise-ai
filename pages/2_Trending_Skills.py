from src.visualization import *

d = st.session_state.view
st.title("Trending skills")
st.info(
    "These are catalog signals. Overlapping tags count a course more than once. No enrollment timeline or hiring demand is available."
)
t = tags(d)
if t.empty:
    st.warning("No recognized tags. Broaden the selection.")
    st.stop()
g = (
    t.groupby("skill")
    .agg(courses=("id", "size"), enrollments=("students_count", lambda x:x.sum(min_count=1)))
    .reset_index()
)
c = st.radio("Rank skills by", (["enrollments", "courses"] if t.students_count.count() else ["courses"]), horizontal=True)
plot(
    px.bar(
        g.nlargest(15, c).sort_values(c),
        x=c,
        y="skill",
        orientation="h",
        hover_data=["courses", "enrollments"],
    ),
    "Most represented skills",
)
cloud(t)
plot(
    px.treemap(t, path=["category", "skill"]), "Category → skill · area counts mentions"
)
st.subheader("Topics to watch")
st.dataframe(
    g[
        g.skill.isin(
            ["Generative AI", "Prompt Engineering", "IoT", "Blockchain", "Cloud"]
        )
    ],
    hide_index=True,
)
st.caption(
    "Selected themes for exploration. Growth rates cannot be inferred from a single catalog."
)
if d.published.count():
    b = (
        pd.to_datetime(d.published, utc=True, errors="coerce")
        .dt.year.value_counts()
        .sort_index()
    )
    plot(
        px.line(
            x=b.index, y=b.values, markers=True, labels={"x": "Year", "y": "Courses"}
        ),
        "Web archive · launches by year, including partial years",
    )
