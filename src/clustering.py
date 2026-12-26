import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.metrics import silhouette_score, davies_bouldin_score
from src.preprocessing import rules


def train():
    # Simulate overlapping scenarios. Scenario IDs never enter the estimator.
    r = np.random.default_rng(49)
    rows = []
    for goal, level, h, b, topics in [
        ("Explore", "Beginner", 3, 0, ["Python", "Web Development"]),
        ("Change careers", "Beginner", 12, 6000, ["Data Analytics", "SQL & Databases"]),
        ("Certify", "Intermediate", 6, 11000, ["Cloud", "DevOps"]),
        ("Specialize", "Advanced", 9, 8500, ["Machine Learning", "Generative AI"]),
    ]:
        for i in range(100):
            rows.append(
                [
                    r.choice(topics if r.random() < 0.8 else list(rules)),
                    goal if r.random() < 0.83 else "Explore",
                    level if r.random() < 0.85 else "Intermediate",
                    max(1, round(r.normal(h, 2))),
                    max(0, round(r.normal(b, 1800))),
                ]
            )
    d = pd.DataFrame(rows, columns=["interest", "goal", "level", "weekly", "budget"])
    enc = ColumnTransformer(
        [
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                ["interest", "goal", "level"],
            ),
            ("num", StandardScaler(), ["weekly", "budget"]),
        ]
    )
    x = enc.fit_transform(d)
    scores = []
    models = []
    for k in range(2, 10):
        m = KMeans(k, n_init=15, random_state=49).fit(x)
        scores.append(
            [
                k,
                m.inertia_,
                silhouette_score(x, m.labels_),
                davies_bouldin_score(
                    x.toarray() if hasattr(x, "toarray") else x, m.labels_
                ),
            ]
        )
        models.append(m)
    table = pd.DataFrame(scores, columns=["k", "inertia", "silhouette", "DB"])
    table.to_csv("reports/clusters.csv", index=False)
    best = models[table.silhouette.idxmax()]
    d["segment"] = best.labels_
    d.to_csv("data/processed/synthetic.csv", index=False)
    return enc, best
