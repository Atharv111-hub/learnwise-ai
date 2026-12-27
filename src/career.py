"""Curated starter sequences. Each skill counts once, in the listed order."""

from io import BytesIO
import math, re
import streamlit as st

ROLES = {
    "Data Scientist": (
        "Python|SQL|Statistics|Pandas|Machine Learning|Data Visualization",
        "Use a public dataset to predict demand. Compare your model with a baseline and chart errors.",
    ),
    "Data Analyst": (
        "Excel|SQL|Statistics|Python|Data Visualization|Power BI",
        "Build a sales dashboard and explain three changes in revenue.",
    ),
    "Machine Learning Engineer": (
        "Python|Git|Statistics|Machine Learning|Docker|Cloud",
        "Package a classifier and document its accuracy and latency.",
    ),
    "Python Developer": (
        "Python|Git|SQL|Testing|Django|Docker",
        "Publish a tested library inventory app with a database.",
    ),
    "Full Stack Developer": (
        "HTML|CSS|JavaScript|React|SQL|Node.js",
        "Build a responsive task board with persistent lists.",
    ),
    "Cybersecurity Analyst": (
        "Networking|Linux|Python|Cybersecurity|Log Analysis|Cloud",
        "Summarize authentication events in sample logs and write a defensive incident report.",
    ),
    "Cloud Engineer": (
        "Linux|Networking|Git|Cloud|Docker|Kubernetes",
        "Deploy a small status page with health checks and a rollback guide.",
    ),
}
ALIASES = {
    "SQL": ["PostgreSQL", "MySQL", "SQLite"],
    "Cloud": ["AWS", "Azure", "GCP"],
    "Machine Learning": ["ML", "scikit-learn"],
    "Node.js": ["nodejs"],
    "JavaScript": ["JS"],
    "Testing": ["pytest"],
    "Data Visualization": ["Tableau", "Matplotlib", "Plotly"],
    "Power BI": ["PowerBI"],
    "Cybersecurity": ["Cyber security"],
    "HTML": ["HTML5"],
    "CSS": ["CSS3"],
}
SKILLS = sorted({x for path, _ in ROLES.values() for x in path.split("|")})


def pattern(skill):
    return (
        r"(?<!\w)(?:"
        + "|".join(re.escape(x) for x in [skill] + ALIASES.get(skill, []))
        + r")(?!\w)"
    )


def detect(text):
    return [x for x in SKILLS if re.search(pattern(x), text, re.I)]


def pdf_skills(data):
    if len(data) > 3_000_000 or not data.startswith(b"%PDF-"):
        raise ValueError
    from pypdf import PdfReader

    doc = PdfReader(BytesIO(data), strict=True)
    if doc.is_encrypted or not 1 <= len(doc.pages) <= 5:
        raise ValueError
    text = " ".join((p.extract_text() or "")[:30000] for p in doc.pages)
    if not text.strip():
        raise ValueError
    return detect(text)


def suggest(topic, level="Beginner"):
    from src.recommendation import rank
    from src.preprocessing import rules

    s = st.session_state
    d = s.catalog
    mask = (d.title + " " + d.skills + " " + d.category).str.contains(
        pattern(topic), case=False, na=False
    )
    if not mask.any():
        st.info(
            "No direct match for " + topic + ". Try the next skill in the sequence."
        )
        return
    picks = rank(
        d[mask],
        s.model,
        interest=topic if topic in rules else "",
        goal=topic,
        level=level,
        n=3,
    )
    st.subheader("Courses for " + topic)
    for row in picks.itertuples():
        st.link_button(str(row.title), row.url)
        st.caption(
            f"{row.source} · {row.fee} · {row.difficulty} · matches {topic} in the title or tags"
            + (" and fits your level" if row.level_fit else "")
        )


def advisor():
    import plotly.graph_objects as go

    s = st.session_state
    st.title("Career advisor")
    st.caption("Select a role, check your skills and pick the next one to practise.")
    target = st.selectbox(
        "Target role",
        list(ROLES),
        index=list(ROLES).index(s.get("career_role", "Data Analyst")),
    )
    s.career_role = target
    s.db.put("career_role", target)
    required, project = ROLES[target]
    sequence = required.split("|")
    with st.expander("Analyze a PDF resume"):
        st.caption(
            "Text PDFs only · 3 MB · up to 5 pages. Processed in memory. Remove the upload to release it. Only skills you confirm are saved."
        )
        f = st.file_uploader("Resume", type=["pdf"])
        if f and st.button("Detect skills"):
            try:
                if f.size > 3000000:
                    raise ValueError
                found = pdf_skills(f.getvalue())
            except Exception:
                st.warning(
                    "Use a small, unencrypted PDF with selectable text, or add skills below."
                )
            else:
                st.write("Detected mentions · " + (", ".join(found) or "None"))
                st.caption(
                    "Review the suggestions below. A mention alone does not establish proficiency."
                )
                s["reviewed_skills"] = sorted(
                    set(s.get("reviewed_skills", s.get("confirmed", []))) | set(found)
                )
    known = st.multiselect(
        "Review your skills",
        SKILLS,
        default=s.get("confirmed", []) if "reviewed_skills" not in s else None,
        key="reviewed_skills",
    )
    if st.button("Save skills"):
        s.confirmed = list(known)
        s.db.put("confirmed", s.confirmed)
        st.success("Skills confirmed.")
    gaps = [x for x in sequence if x not in known]
    hits = [x for x in sequence if x in known]
    left, right = st.columns([1, 1])
    with left:
        st.metric("Skill coverage", f"{len(hits)/len(sequence):.0%}")
        st.write("Matched · " + (", ".join(hits) or "None yet"))
        st.write("Missing · " + (", ".join(gaps) or "All covered"))
        st.caption(
            "Equal weight per skill in this curated starter guide. This measures coverage, not job readiness."
        )
        hours = st.slider("Hours per week for career prep", 1, 30, 5)
        st.write(
            f"Allow about {math.ceil((len(gaps)*12+10)/hours)} weeks at this pace."
        )
        st.caption(
            "Planning estimate · 12 hours per missing skill and 10 hours for a portfolio project."
        )
    with right:
        fig = go.Figure()
        for name, v in [
            ("Target", [1] * len(sequence)),
            ("You", [int(x in hits) for x in sequence]),
        ]:
            fig.add_scatterpolar(
                theta=sequence + sequence[:1], r=v + v[:1], name=name, fill="toself"
            )
        fig.update_layout(
            height=320,
            margin=dict(t=30, b=30, l=70, r=70),
            legend_orientation="h",
            polar_radialaxis=dict(visible=False, range=[0, 1]),
        )
        st.plotly_chart(fig, use_container_width=True)
    st.subheader("Preparation roadmap")
    for i, x in enumerate(sequence, 1):
        st.write(f"{i}. {'✓' if x in hits else '○'} {x}")
    st.info(
        project
        + " Add your work to a portfolio and practise explaining two design decisions."
    )
    focus = st.selectbox("Study next", gaps + hits)
    suggest(focus)
    st.page_link("pages/5_Resolution_Planner.py", label="Plan weekly assignments")
