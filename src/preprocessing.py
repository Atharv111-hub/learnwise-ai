import pandas as pd, numpy as np, re
from sklearn.preprocessing import MinMaxScaler

rules = {
    "Prompt Engineering": "prompt engineering|промпт",
    "Generative AI": "generative ai|chatgpt|llms?|langchain|gpt|rag|genai|генеративн\\w*",
    "Full Stack": "full[ -]?stack|mern",
    "BI": "power bi|tableau|business intelligence",
    "SQL & Databases": "sql|mysql|postgresql|mongodb|database|баз\\w* данных",
    "Machine Learning": "machine learning|deep learning|pytorch|tensorflow|машинн\\w+ обучен\\w*|нейросет\\w*",
    "AI": "ai|artificial intelligence|ии|искусственн\\w+ интеллект\\w*",
    "Data Science": "data science|наук\\w+ о данных",
    "Data Analytics": "data analy\\w*|excel|аналитик\\w*|анализ данных",
    "Cybersecurity": "cybersecurity|ethical hacking|кибербезопасност\\w*",
    "DevOps": "devops|docker|kubernetes|ci/cd",
    "Cloud": "cloud|aws|azure|gcp",
    "Blockchain": "blockchain|блокчейн|solidity",
    "Mobile": "android|ios|flutter|mobile",
    "IoT": "iot|internet of things|arduino",
    "UI/UX": "ui|ux|figma",
    "Web Development": "web|html5?|css3?|javascript|react|django|веб|node.js",
    "Python": "python|питон",
}
extra = "Java Pandas NumPy Spark Linux Git C++ Rust TypeScript Tableau Excel PowerBI Hadoop R".split()


def prepare():
    path = "data/raw/"
    u, s, w, a = [
        pd.read_csv(path + f + ".csv")
        for f in [
            "udemy_courses_data",
            "stepik_courses_data",
            "web_source",
            "durations",
        ]
    ]
    u["url"] = "/course/" + u["index"]
    u = u.merge(a.drop_duplicates("url"), how="left")
    u.url = "https://www.udemy.com" + u.url
    u["hours"] = pd.to_numeric(
        u.duration.str.extract(r"([\d.]+)")[0], errors="coerce"
    ) / np.where(u.duration.str.contains("min", na=False), 60, 1)
    u["students_count"] = u.students.str.replace(r"\D", "", regex=True)
    s = s[s.source.eq("stepik") & s["index"].astype(str).str.fullmatch("[0-9]+")].copy()
    s["url"] = "https://stepik.org/course/" + s["index"].astype(str)
    d = pd.concat([u, s], ignore_index=True)
    d["sample"] = "Programming"
    d["fee"] = "Unknown"
    w = (
        w[w.subject == "Web Development"]
        .rename(
            columns=dict(
                course_title="title",
                num_subscribers="students_count",
                content_duration="hours",
                num_reviews="reviews_count",
                level="difficulty",
                subject="course",
                published_timestamp="published",
                course_id="index",
            )
        )
        .copy()
    )
    w["source"] = "udemy"
    w["sample"] = "Web archive"
    w["fee"] = np.where(w.is_paid, "Paid", "Free")
    w.url = w.url.str.replace(r"udemy.com/(?!course/)", "udemy.com/course/", regex=True)
    d = (
        pd.concat([d, w], ignore_index=True)
        .drop_duplicates(["sample", "source", "index"])
        .copy()
    )
    d.loc[d.price.astype(str).str.fullmatch(r"[1-9]\d*(\.0)?"), "fee"] = "Paid"
    d["id"] = d["sample"] + "-" + d.source + "-" + d["index"].astype(str)
    d.difficulty = (
        d.difficulty.fillna("Unknown")
        .str.split()
        .str[0]
        .replace(
            {
                "Все": "All",
                "Начальный": "Beginner",
                "Средний": "Intermediate",
                "Продвинутый": "Advanced",
                "Профессиональный": "Advanced",
                "Expert": "Advanced",
            }
        )
    )
    for col in ["rating", "reviews_count", "students_count", "price", "hours"]:
        v = pd.to_numeric(d[col].astype(str).str.replace(",", "."), errors="coerce")
        d[col] = v.where(v >= 0)
    d.rating = d.rating.where(d.rating.between(1, 5))
    d.hours = d.hours.where(d.hours > 0)
    d["text"] = (
        (d.title + " " + d.description.fillna(""))
        .str.lower()
        .str.replace(r"[^\w +#./-]", " ", regex=True)
    )
    patterns = {
        k: re.compile(r"(?<!\w)(?:" + v + r")(?!\w)", re.I)
        for k, v in {**rules, **{x: re.escape(x) for x in extra}}.items()
    }

    def tags(t):
        return [k for k, p in patterns.items() if p.search(t)]

    d["skills"] = d.text.map(lambda t: ", ".join(tags(t)) or "Unclassified")
    d["category"] = [
        next((k for k in tags(t) + skills.split(", ") if k in rules), "Other")
        for t, skills in zip(d.title, d.skills)
    ]
    d["language"] = d.title.map(
        lambda t: (
            "Cyrillic"
            if re.search("[а-яА-Я]", t)
            else "Latin" if re.search("[a-zA-Z]", t) else "Other"
        )
    )
    d["certificate"] = d.certificate_available.fillna("Unknown").astype(str)
    d["popularity"] = d.groupby(["sample", "source"]).students_count.rank(pct=True)
    for c in ["students_count", "price", "hours"]:
        x = d[c]
        d[c + "_tail"] = x > x.quantile(0.99)
        d[c + "_scaled"] = MinMaxScaler().fit_transform(
            np.log1p(x.clip(upper=x.quantile(0.99))).to_frame()
        )
    d = d[
        "id sample source title description url course category skills text language difficulty certificate price fee hours rating reviews_count students_count created published instructors_id popularity".split()
        + [x for x in d if x.endswith(("_tail", "_scaled"))]
    ]
    d.to_csv("data/processed/catalog.csv", index=False)
    return d.reset_index(drop=True)


if __name__ == "__main__":
    prepare()
