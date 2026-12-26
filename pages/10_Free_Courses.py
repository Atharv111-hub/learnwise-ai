import streamlit as st
from src.database import marked, update

s = st.session_state
st.title("Free courses")
tab = st.radio(
    "Source",
    ["Harvard CS50", "Udemy archive"],
    horizontal=True,
    label_visibility="collapsed",
)
harvard = tab == "Harvard CS50"
courses = s.catalog[
    s.catalog.fee.eq("Free") & s.catalog.source.eq(tab if harvard else "udemy")
]
if harvard:
    st.caption(
        "Earn a free CS50 certificate by completing the required work. The optional edX verified certificate may cost extra."
    )
else:
    st.warning(
        "Udemy listed these courses as free in an archive through 2017. Check availability and current fees. Certificate details are unknown."
    )
q = st.text_input(
    "Search free courses",
    placeholder="Search by subject or skill",
    key="free_search_" + tab,
    label_visibility="collapsed",
)
courses = courses[courses.text.str.contains(q.lower(), regex=False)]
if courses.empty:
    st.info("No results. Clear the search or try the other source.")
    st.stop()
l, r = st.columns([2, 1], vertical_alignment="center")
l.write(f"**{len(courses)} courses**" if len(courses) != 1 else "**1 course**")
with r:
    page = (
        st.selectbox("Page", range(1, (len(courses) + 9) // 10 + 1))
        if len(courses) > 10
        else 1
    )
saved = marked(s.db, "favorites")
for r in courses.iloc[10 * (page - 1) : 10 * page].itertuples():
    with st.container(border=True):
        st.subheader(r.title)
        duration = f"{int(r.weeks)} weeks" if harvard else f"{r.hours:g} hours"
        st.caption(f"{r.difficulty} · {duration} · {r.skills}")
        c = st.columns(3 if harvard else 2)
        c[0].link_button(
            "Open course",
            r.url,
            icon=":material/open_in_new:",
            use_container_width=True,
        )
        if harvard:
            c[1].link_button(
                "Certificate rules", r.url + "certificate/", use_container_width=True
            )
        c[-1].button(
            "Remove favorite" if r.id in saved else "Save favorite",
            key="free" + r.id,
            icon=(
                ":material/bookmark:" if r.id in saved else ":material/bookmark_border:"
            ),
            use_container_width=True,
            on_click=update,
            args=(s.db, "favorites", r.id, r.id not in saved),
        )
st.download_button(
    "Download free listings",
    courses[["title", "source", "skills", "difficulty", "weeks", "hours", "url"]]
    .to_csv(index=False)
    .encode("utf-8-sig"),
    "free.csv",
)
