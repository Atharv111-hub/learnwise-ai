import pandas as pd

plans = {"30 days": 4, "90 days": 12, "6 months": 26, "12 months": 52}


def schedule(row, weeks, weekly, topic, goal, known):
    if (
        weekly < 1
        or weeks < 1
        or not pd.notna(row.hours)
        or row.hours > weeks * weekly * 0.6
    ):
        raise ValueError("Allow 40% or more of your plan for practice.")
    tasks = [
        "Set up tools and reproduce one worked example",
        "Build a small example from scratch",
        "Test a new input and document one failure",
        "Publish a mini project with instructions and a screenshot",
    ]
    stages = ["Foundations", "Applied exercises", "Independent build", "Portfolio"]
    projects = {
        "Python": "a CSV study-log summarizer",
        "Web Development": "an accessible course search page",
        "Full Stack": "a course bookmarking app",
        "AI": "a rule-based learning assistant",
        "Machine Learning": "a classifier with a held-out test set",
        "SQL & Databases": "a normalized enrollment database",
        "BI": "an enrollment dashboard",
        "Cloud": "a local deployment simulation",
        "DevOps": "a tested build pipeline",
        "Data Science": "a reproducible course analysis",
        "Data Analytics": "a catalog comparison report",
        "Generative AI": "a grounded FAQ demo",
        "Prompt Engineering": "a prompt comparison rubric",
        "Mobile": "a study reminder prototype",
        "UI/UX": "a tested planner mockup",
        "Cybersecurity": "a secure settings checklist",
        "IoT": "a simulated sensor dashboard",
        "Blockchain": "a ledger visualization",
    }
    project = projects.get(topic, "a small " + topic + " demonstration")
    steps = [
        "first working example",
        "input validation",
        "second use case",
        "comparison with a baseline",
        "error handling",
        "visual summary",
        "accessibility review",
        "performance measurement",
        "privacy review",
        "reproducibility",
        "peer testing",
        "revision from feedback",
        "release preparation",
    ]
    data = []
    for i in range(weeks):
        block = i // 4 + 1
        stage = stages[4 * i // weeks]
        study = min(weekly * 0.6, max(0, row.hours - i * weekly * 0.6))
        task = tasks[i % 4] + " · focus on " + steps[block - 1] + " for " + project
        if i == weeks - 1:
            task = f'Publish {project} for {goal or "your target role"} with tests, results and a README'
        data.append(
            dict(
                week=i + 1,
                objective=f"{stage} · {topic} / {steps[block-1]}",
                lesson_hours=round(study, 3),
                practice_hours=round(weekly - study, 3),
                assignment=task,
                milestone="",
                course=row.title,
                url=row.url,
                prerequisites=(
                    "Basic computer use"
                    if row.difficulty in ["Beginner", "All"]
                    else f"Prior {topic} fundamentals"
                )
                + " · review "
                + (known or "key vocabulary"),
                certificate=(
                    "Check provider assessment and fees"
                    if str(row.certificate) == "True"
                    else "Use portfolio evidence"
                ),
                price=row.price,
            )
        )
    for m in range(1, {4: 1, 12: 3, 26: 6, 52: 12}.get(weeks, 1) + 1):
        months = {4: 1, 12: 3, 26: 6, 52: 12}.get(weeks, 1)
        data[round(m * weeks / months) - 1][
            "milestone"
        ] = f"Month {m} · demonstrate a new feature and record feedback"
    return pd.DataFrame(data)
