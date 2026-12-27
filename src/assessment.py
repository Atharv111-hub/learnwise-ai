import streamlit as st
from src.career import suggest

# Each entry has a prompt, three options, correct index and rationale.
BANK = {
    "Python": [
        (
            "Which collection is immutable?",
            "list|tuple|set",
            1,
            "Tuples cannot be edited in place.",
        ),
        ("What is len(set([1,1,2]))?", "2|1|3", 0, "A set keeps distinct items."),
        (
            "Which comparison checks object identity?",
            "==|in|is",
            2,
            "is checks identity, while == checks equality.",
        ),
        (
            "When is a generator body first run?",
            "At definition|At first iteration|At import",
            1,
            "Calling a generator returns an iterator. Advancing it starts execution.",
        ),
    ],
    "SQL": [
        (
            "Which clause sorts rows?",
            "ORDER BY|GROUP BY|WHERE",
            0,
            "ORDER BY controls result order.",
        ),
        (
            "Which join retains unmatched left rows?",
            "INNER|CROSS|LEFT",
            2,
            "LEFT JOIN adds nulls for missing right rows.",
        ),
        (
            "Which clause filters grouped totals?",
            "WHERE|HAVING|LIMIT",
            1,
            "HAVING filters after grouping.",
        ),
        (
            "Which function preserves ties with no rank gaps?",
            "DENSE_RANK|ROW_NUMBER|RANK",
            0,
            "DENSE_RANK gives consecutive ranks to distinct values.",
        ),
    ],
    "Machine Learning": [
        (
            "Which method groups unlabeled examples?",
            "Linear regression|K-Means|Logistic regression",
            1,
            "K-Means groups points around centroids.",
        ),
        (
            "Fit the scaler on which data?",
            "Training only|All records|Test only",
            0,
            "Training-only statistics prevent test leakage.",
        ),
        (
            "What does high training but low validation performance suggest?",
            "Underfitting|Perfect fit|Overfitting",
            2,
            "The model fits training details that fail to generalize.",
        ),
        (
            "Which metric measures the share of actual positives found?",
            "Precision|Recall|Specificity",
            1,
            "Recall divides true positives by all actual positives.",
        ),
    ],
    "Data Science": [
        (
            "Which center is robust to extreme values?",
            "Median|Mean|Range",
            0,
            "The median depends on order rather than magnitudes.",
        ),
        (
            "Which chart compares two numeric variables?",
            "Pie|Scatter|Donut",
            1,
            "A scatter plot shows paired numeric values.",
        ),
        (
            "Correlation alone establishes what?",
            "Causation|Independence|Association",
            2,
            "An association may be driven by confounding.",
        ),
        (
            "What does a bootstrap sample usually use?",
            "Sampling with replacement|Sorted values only|A single mean",
            0,
            "Repeated sampling with replacement approximates sampling variation.",
        ),
    ],
    "Web Development": [
        (
            "Which describes document structure?",
            "CSS|HTML|SQL",
            1,
            "HTML defines semantic elements.",
        ),
        (
            "Which CSS unit is relative to the root font size?",
            "rem|em|px",
            0,
            "rem follows the root font size.",
        ),
        (
            "Which HTTP status means resource not found?",
            "200|301|404",
            2,
            "404 signals a missing resource.",
        ),
        (
            "Which browser API can make asynchronous requests?",
            "alert|fetch|localStorage",
            1,
            "fetch returns a promise for an HTTP response.",
        ),
    ],
}


def quiz():
    s = st.session_state
    st.title("Skill assessment")
    topic = st.selectbox("Quiz topic", list(BANK))
    bank = BANK[topic]
    st.caption(
        "Four questions per topic. Your level is a study suggestion based on this short quiz."
    )
    with st.form("quiz_" + topic):
        answers = [
            st.radio(q, opts.split("|"), index=None, key=f"{topic}:{i}")
            for i, (q, opts, _, _) in enumerate(bank)
        ]
        submit = st.form_submit_button("Check answers", type="primary")
    scores = s.setdefault("scores", {})
    if submit:
        if None in answers:
            st.warning("Answer every question before submitting.")
        else:
            checks = [
                a == opts.split("|")[idx] for a, (_, opts, idx, _) in zip(answers, bank)
            ]
            scores[topic] = sum(checks)
            from src.database import award

            s.db.put("scores", scores)
            award(s.db, "quiz." + topic)
            if all(checks):
                award(s.db, "master." + topic)
            for ok, (q, opts, idx, why) in zip(checks, bank):
                (st.success if ok else st.info)(
                    q + "  " + opts.split("|")[idx] + " — " + why
                )
    if topic in scores:
        n = scores[topic]
        level = "Advanced" if n == 4 else "Intermediate" if n >= 2 else "Beginner"
        st.progress(n / 4, text=f"Last score · {n}/4 · {level}")
        suggest(topic, level)
