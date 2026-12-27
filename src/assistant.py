"""Catalog retrieval in English, Hindi and Hinglish. No external calls by default."""

import re
import streamlit as st
from src.career import ROLES

WORDS = {
    "पाइथन": "python",
    "पायथन": "python",
    "एसक्यूएल": "sql",
    "डेटा साइंस": "data science",
    "मशीन लर्निंग": "machine learning",
    "मुफ्त": "free",
    "मुफ़्त": "free",
    "फ्री": "free",
    "शुरुआती": "beginner",
    "रोडमैप": "roadmap",
    "कोर्स": "course",
    "वेब डेवलपमेंट": "web development",
    "डेटा एनालिस्ट": "data analyst",
    "पेड": "paid",
}


def interpret(question, previous=""):
    q = question.casefold()
    hindi = bool(
        re.search(
            r"[ऀ-ॿ]|\b(mujhe|dikhao|batao|chahiye|seekhna|kaise|karo|sirf|banao)\b", q
        )
    )
    for word, token in WORDS.items():
        q = q.replace(word, token)
    q = re.sub("[ऀ-ॿ]+", " ", q)
    role = next((r for r in ROLES if r.lower() in q), None)
    q = re.sub(
        r"\b(mujhe|ke|liye|ka|ki|mein|se|aur|kya|hai|karo|banao|dikhao|batao|sirf|chahiye|seekhna|kaise|ones|them|these|those|it|that|instead|now|also|about|what|career|become)\b",
        " ",
        q,
    )
    topic = re.sub(
        r"\b(i|want|to|learn|me|show|recommend|suggest|some|good|best|top|find|please|a|the|for|in|on|as|courses?|classes|free|paid|only|beginners?|intermediate|advanced|roadmap|plan|path|learning|give|make|create|zero|no|cost|can|you|how|do|start|with)\b",
        " ",
        q,
    )
    topic = " ".join(topic.split()).strip(" ?.! ")
    if role:
        topic = ROLES[role][0].split("|")[0]
    if not topic:
        topic = previous
    return q, topic, role, hindi


def reply(question, catalog, model_loader, previous=""):
    from sklearn.metrics.pairwise import cosine_similarity

    q, topic, role, hi = interpret(question, previous)
    level = next(
        (x for x in ("Beginner", "Intermediate", "Advanced") if x.lower() in q), None
    )
    fee = (
        "Free"
        if re.search(r"\b(free|zero cost|no cost)\b", q)
        else "Paid" if re.search(r"\bpaid\b", q) else None
    )
    plan = bool(re.search(r"\b(roadmap|plan|path)\b", q))
    rows = catalog
    if fee:
        rows = rows[rows.fee == fee]
    if level:
        rows = rows[rows.difficulty.isin([level, "All"])]
    if topic in ("hi", "hello", "help", "hey") or not (topic or fee or plan or level):
        return (
            (
                "कोई विषय लिखें, जैसे मुफ्त पाइथन कोर्स।"
                if hi
                else "Try “Free Python for beginners” or “SQL roadmap”."
            ),
            [],
            previous,
        )
    if topic and len(rows):
        v, m = model_loader()
        scores = cosine_similarity(v.transform([topic]), m[rows.index])[0]
        rows = (
            rows.assign(match=scores)
            .query("match > 0")
            .sort_values("match", ascending=False)
        )
    if rows.empty:
        return (
            (
                "कोई कोर्स नहीं मिला। फ़िल्टर बदलें।"
                if hi
                else "No match. Try another topic or fewer filters."
            ),
            [],
            topic,
        )
    picks = rows.drop_duplicates("title").head(3)
    answer = (
        "फीस की पुष्टि कोर्स की वेबसाइट पर करें।"
        if hi
        else "Check current pricing on the provider’s site."
    )
    if plan:
        picks = picks.sort_values(
            "difficulty",
            key=lambda x: x.map(
                {"Beginner": 0, "All": 1, "Intermediate": 2, "Advanced": 3}
            ),
        )
        answer = (
            "पहला सप्ताह • मूल बातें सीखें। दूसरा • अभ्यास करें। तीसरा • प्रोजेक्ट बनाएं। चौथा • समीक्षा करें।"
            if hi
            else "Week 1 · Study the first course’s fundamentals. Week 2 · Complete guided exercises. Week 3 · Build a small project. Week 4 · Review and improve it. Open My roadmap for a course-specific schedule."
        )
    if role:
        skills, project = ROLES[role]
        answer = (
            role
            + " • "
            + skills.replace("|", " → ")
            + (
                "\n\nविस्तृत सुझाव के लिए Career advisor खोलें।"
                if hi
                else "\n\n" + project
            )
            + "\n\n"
            + answer
        )
    return answer, list(picks.index), topic


def coach(question, titles, key):
    import json, urllib.request

    data = {
        "model": "gpt-4o-mini",
        "store": False,
        "max_tokens": 180,
        "messages": [
            {
                "role": "system",
                "content": "Give a brief study tip in the learner's language. Use only the provided course titles. No links or claims about prices.",
            },
            {"role": "user", "content": json.dumps([question, titles])},
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    with urllib.request.urlopen(req, timeout=7) as response:
        return json.load(response)["choices"][0]["message"]["content"]
