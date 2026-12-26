from src.visualization import *
from src.recommendation import rank

st.title("Learner segmentation")
st.warning(
    "Simulation only · 400 generated responses. Changing the catalog affects suggestions only."
)
d = pd.read_csv("data/processed/synthetic.csv")
m = pd.read_csv("reports/clusters.csv")
plot(
    px.scatter(
        d,
        x="weekly",
        y="budget",
        color=d.segment.astype(str),
        hover_data=["interest", "goal", "level"],
        labels={"weekly": "Hours per week", "color": "Segment"},
    ),
    "Simulated time and spending limits",
)
plot(
    px.line(m, x="k", y="inertia", markers=True, hover_data=["silhouette", "DB"]),
    "Elbow diagnostic · hover for validation metrics",
)
st.dataframe(m, hide_index=True)
for i, g in d.groupby("segment"):
    goal, level, topic = [g[x].mode()[0] for x in ["goal", "level", "interest"]]
    with st.expander(f"{i} · {level} / {goal} · {len(g)} profiles"):
        st.write(
            f"Modal topic: {topic} · Median weekly hours: {g.weekly.median()} · Median budget: {g.budget.median()}"
        )
        plot(
            px.bar(
                g.interest.value_counts(),
                labels={"value": "Responses", "interest": "Topic"},
            ),
            f"Interests · group {i}",
        )
        a = rank(
            st.session_state.view,
            st.session_state.model,
            topic,
            goal,
            level,
            budget=g.budget.median(),
            n=3,
            strict=True,
            limit=g.weekly.median() * 7.2,
        )
        if len(a):
            st.dataframe(
                a[["title", "price", "hours", "url"]],
                column_config={"url": st.column_config.LinkColumn()},
            )
        else:
            st.info("No verified duration and price fit the median 90-day scenario.")
