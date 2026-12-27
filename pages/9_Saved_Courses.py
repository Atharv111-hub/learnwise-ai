import streamlit as st
from src.database import marked, update

s = st.session_state
st.title("Saved Courses")
a = s.catalog[s.catalog.id.isin(marked(s.db, "favorites"))]
if a.empty:
    st.info("Save courses from Find courses or Compare courses to see them here.")
    st.page_link("pages/4_Recommendations.py", label="Find My Course")
    st.stop()
st.caption(f"{len(a)} favorites across both catalogs in your account.")
st.download_button(
    "Download saved courses",
    a.to_csv(index=False).encode("utf-8-sig"),
    "favorites.csv",
    "text/csv",
)
q = st.text_input("Search favorites")
a = a[a.text.str.contains(q.lower(), regex=False)]
if a.empty:
    st.info("No matches. Clear the search to see your saved courses.")
if len(a) >= 2 and st.button(
    "Compare first four results" if len(a) > 4 else "Compare these courses"
):
    s.picks = a.id.tolist()[:4]
    st.switch_page("pages/8_Compare_Courses.py")
for r in a.itertuples():
    with st.container(border=True):
        st.subheader(r.title)
        st.write(f"{r.source} · {r.difficulty} · {r.fee}")
        st.caption(r.skills)
        l, right = st.columns(2)
        l.link_button("Open course", r.url)
        if right.button("Remove favorite", key=r.id):
            update(s.db, "favorites", r.id, False)
            st.rerun()
