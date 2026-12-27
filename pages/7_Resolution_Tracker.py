import streamlit as st
from src.database import marked, update, save_plans

s = st.session_state
st.title("Progress")
st.caption("Check off a week here or in My roadmap. Progress is saved to your account.")
if not s.tracked:
    st.info("Build a roadmap and click Track this resolution to begin.")
    st.page_link(
        "pages/5_Resolution_Planner.py",
        label="Create My Roadmap",
        icon=":material/route:",
    )
    st.stop()
labels = {key: entry[0] for key, entry in s.tracked.items()}
p = st.selectbox("Your resolutions", list(labels)[::-1], format_func=labels.get)
name, b = s.tracked[p]
b = b.copy()
st.link_button("Open course", b.url.iloc[0])
summary = st.empty()
for r in b.itertuples():
    done = st.checkbox(
        f"Week {r.week} · {r.objective}",
        str(r.week) in marked(s.db, p),
        key="track" + p + str(r.week),
    )
    update(s.db, p, r.week, done)
    st.caption(r.assignment)
    if r.milestone:
        st.write(r.milestone)
b["done"] = b.week.astype(str).isin(marked(s.db, p))
hours = b.lesson_hours + b.practice_hours
with summary.container():
    cols = st.columns(3)
    cols[0].metric("Weeks complete", f"{b.done.sum()} / {len(b)}")
    cols[1].metric("Planned hours remaining", f"{hours[~b.done].sum():g}")
    milestones = b.milestone.ne("")
    cols[2].metric(
        "Milestone weeks complete",
        f"{(b.done & milestones).sum()} / {milestones.sum()}",
    )
    st.progress(float(b.done.mean()), text=f"{b.done.mean():.0%} complete")
    if b.done.all():
        st.success("Resolution complete! Add your final project to your portfolio.")
    else:
        st.info("Next assignment · " + b.loc[~b.done, "assignment"].iloc[0])
st.download_button(
    "Download progress CSV",
    b.to_csv(index=False).encode("utf-8-sig"),
    "progress.csv",
    "text/csv",
)
if st.button("Stop tracking this plan"):
    del s.tracked[p]
    save_plans(s)
    st.rerun()
