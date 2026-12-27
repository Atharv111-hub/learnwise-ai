"""Public catalog summary. Only published course data is cached."""

from collections import Counter
import csv
from html import escape
import streamlit as st


@st.cache_data(show_spinner=False)
def totals():
    count = free = 0
    topics = Counter()
    for path in ("data/processed/catalog.csv", "data/raw/cs50.csv"):
        with open(path, encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                count += 1
                free += row.get("fee", "Free") == "Free"
                topics[row["category"]] += 1
    return count, free, topics


def navigation():
    st.html(
        """<nav class="lwNav" aria-label="Page sections">
    <a href="#top">Home</a><a href="#features">Features</a>
    <a href="#steps">How it works</a><a href="#about">About</a><a href="#faq">FAQ</a></nav>"""
    )


def tour(register):
    try:
        count, free, topics = totals()
    except (KeyError, OSError, csv.Error):
        st.caption("Catalog totals temporarily unavailable.")
    else:
        st.html(
            '<div class="lwCounts">'
            + "".join(
                f"<div><strong>{n:,}</strong>{label}</div>"
                for n, label in [
                    (count, "Course listings"),
                    (free, "Listed free"),
                    (len(topics), "Categories"),
                ]
            )
            + "</div>"
        )
        tags = [
            f"<span>{escape(t)} · {n:,}</span>"
            for t, n in topics.most_common()
            if t not in {"Other", "Uncategorized"}
        ]
        st.html(
            '<h2>Popular skills by course count</h2><div class="lwTags">'
            + "".join(tags[:5])
            + "</div>"
        )
    st.html("""<h2 id="features">Explore LearnWise</h2>
    <div class="lwSteps">
    <div><b>✦</b><strong>Ask LearnWise</strong><p>Try “Free Python for beginners” and open a course directly.</p></div>
    <div><b>⇄</b><strong>Compare courses</strong><p>See the time, level and price of up to four choices side by side.</p></div>
    <div><b>↗</b><strong>Keep your plan</strong><p>Download weekly assignments and milestones as a PDF.</p></div></div>
    <div class="lwSteps">
    <div><b>◎</b><strong>Career advisor</strong><p>See which skills to learn next for seven technical roles.</p></div>
    <div><b>✓</b><strong>Skill assessment</strong><p>Check your understanding and get course suggestions.</p></div>
    <div><b>▤</b><strong>Resume review</strong><p>Compare skills found in a PDF with your target role.</p></div></div>
    <h2 id="about">About LearnWise</h2><p>We match your interests to course descriptions from historical catalogs and Harvard CS50. Check current fees and availability with the provider.</p>
    <h2 id="faq">Frequently asked questions</h2>""")
    for q, a in [
        (
            "What counts as free?",
            "Only listings with explicit free access. Certificates can cost extra. A missing price is unknown.",
        ),
        (
            "How do matches work?",
            "We compare your goals with course text and weigh topic, level, quality, popularity and format.",
        ),
        (
            "Can I change my plan?",
            "Yes. Adjust your weekly hours and plan length in My roadmap, then track the revised plan.",
        ),
    ]:
        with st.expander(q):
            st.write(a)
    if st.button("Get started", type="primary", key="footer_signup"):
        st.switch_page(register)
    st.divider()
    st.caption(
        "LearnWise AI   ·   Learning and career planning   ·   Use Settings → Theme to switch between light and dark."
    )
