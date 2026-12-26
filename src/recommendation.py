import pandas as pd, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def fit(d):
    v = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), min_df=2, sublinear_tf=True
    )
    return v, v.fit_transform(d.text + " " + d.skills + " " + d.category)


def rank(
    d,
    model,
    interest="",
    goal="",
    level="Beginner",
    known="",
    education="",
    platform="Any",
    budget=None,
    limit=None,
    cert=False,
    language="Any",
    format="Any",
    n=10,
    strict=False,
):
    if (
        n < 1
        or (budget is not None and budget < 0)
        or (limit is not None and limit <= 0)
    ):
        raise ValueError("Check budget, duration and result count.")
    v, x = model
    q = " ".join([interest] * 3 + [goal, education, known])
    query = v.transform([q])
    a = d.copy()
    if budget is not None:
        a = a[a.price <= budget]
    if limit is not None:
        a = a[a.hours <= limit]
    if platform != "Any":
        a = a[a.source == platform]
    if language != "Any":
        a = a[a.language == language]
    if cert:
        a = a[a.certificate == "True"]
    if a.empty:
        return a
    a["topic"] = a.skills.str.split(", ").map(
        lambda z: bool(interest) and interest in z
    )
    if strict and interest:
        a = a[a.topic].copy()
    if a.empty:
        return a
    a["similarity"] = cosine_similarity(query, x[a.index]).ravel()
    a["level_fit"] = a.difficulty.isin([level, "All"])
    a["format_fit"] = (
        False
        if format == "Any"
        else a.text.str.contains(
            {"Projects": "project|hands.on|проект", "Exam prep": "exam|test|экзамен"}[
                format
            ]
        )
    )
    a["quality"] = (
        (a.rating.fillna(4) * a.reviews_count.fillna(0) + 80)
        / (a.reviews_count.fillna(0) + 20)
    ) / 5
    a["score"] = 100 * (
        0.36 * a.similarity
        + 0.30 * a.topic
        + 0.14 * a.level_fit
        + 0.09 * a.quality
        + 0.06 * a.popularity.fillna(0)
        + 0.05 * a.format_fit
    )
    if not query.nnz and not interest:
        a.score = 100 * a.popularity.fillna(0)
    return a.sort_values(["score", "reviews_count"], ascending=False).head(n)


def evaluate(d, model):
    rows = []
    from src.preprocessing import rules

    for name in ["Content", "Popularity"]:
        ids = set()
        div = []
        hits = []
        for topic in rules:
            a = rank(d, model, interest=topic if name == "Content" else "")
            ids.update(a.id)
            sim = cosine_similarity(model[1][a.index])
            div.append(1 - sim[np.triu_indices(len(a), 1)].mean())
            hits.append(a.skills.str.split(", ").map(lambda z: topic in z).mean())
        rows.append([name, len(ids) / len(d), np.mean(div), np.mean(hits)])
    return pd.DataFrame(rows, columns=["model", "coverage", "diversity", "tag_overlap"])
