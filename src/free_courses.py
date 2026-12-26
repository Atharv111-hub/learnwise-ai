"""Add first-party listings without changing historical model benchmarks."""

import pandas as pd


def extend_catalog(catalog):
    extra = pd.read_csv("data/raw/cs50.csv")
    extra["id"] = "cs50-" + extra.slug
    extra["url"] = "https://cs50.harvard.edu/" + extra.slug + "/"
    extra["description"] = (
        extra.weeks.astype(str)
        + " weeks of open course material. Free CS50 certificate subject to assessment requirements."
    )
    extra["text"] = (
        extra.title + " " + extra.skills + " " + extra.description
    ).str.lower()
    extra["sample"] = "CS50"
    extra["source"] = "Harvard CS50"
    extra["price"] = 0
    extra["fee"] = "Free"
    extra["certificate"] = "True"
    extra["language"] = "Latin"
    extra["course"] = extra.category
    return pd.concat([catalog, extra.drop(columns="slug")], ignore_index=True)


def extend_model(catalog, model):
    from scipy.sparse import vstack

    v, x = model
    extra = catalog.iloc[x.shape[0] :]
    if extra.empty or not extra["sample"].eq("CS50").all():
        raise ValueError("Catalog and model rows do not match")
    vectors = v.transform(extra.text + " " + extra.skills + " " + extra.category)
    return v, vstack([x, vectors], format="csr")


def extend(catalog, model):
    d = extend_catalog(catalog)
    return d, extend_model(d, model)


def select(catalog, snapshot):
    if snapshot == "Programming":
        return catalog[catalog["sample"].isin(["Programming", "CS50"])]
    if snapshot == "Free courses":
        return catalog[catalog.fee == "Free"]
    return catalog[catalog["sample"] == snapshot]
