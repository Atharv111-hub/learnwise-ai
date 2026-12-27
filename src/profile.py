from src.visualization import *
from src.preprocessing import rules
from src.recommendation import rank
from src.database import marked, update, save_plans
from src.roadmap import schedule, plans
import hashlib


def profile(planner=False):
    S = st.session_state
    d = S.view
    p = S.get("profile_" + S.snapshot, {})

    def choice(label, opts, key):
        return st.selectbox(
            label, opts, index=opts.index(p[key]) if p.get(key) in opts else 0
        )

    default_interest = "Web Development" if S.snapshot == "Web archive" else "Python"
    topics = [default_interest] + [x for x in rules if x != default_interest] + ["Any"]
    with st.form("preferences"):
        l, r = st.columns(2)
        with l:
            interest = choice("What do you want to learn?", topics, "interest")
        with r:
            level = choice(
                "Current level", ["Beginner", "Intermediate", "Advanced"], "level"
            )

        def time_fields():
            left, right = st.columns(2)
            with left:
                horizon = choice("Plan length", list(plans), "horizon")
            with right:
                weekly = st.slider("Hours per week", 1, 40, p.get("weekly", 5))
            return horizon, weekly

        def price_fields():
            left, right = st.columns(2, vertical_alignment="bottom")
            with left:
                budget = st.number_input(
                    "Maximum price",
                    min_value=0,
                    value=p.get("budget"),
                    placeholder="Any price · enter 0 for free",
                    help="0 selects free access. Positive limits use the original listing units. The catalogs do not specify a shared currency.",
                )
            with right:
                cert = st.checkbox(
                    "Require listed certificate",
                    p.get("cert", False),
                    help="A certificate may have additional costs or requirements.",
                )
            return budget, cert

        if planner:
            horizon, weekly = time_fields()
        budget, cert = price_fields()
        with st.expander("More preferences", icon=":material/tune:"):
            if not planner:
                horizon, weekly = time_fields()
            l, r = st.columns(2)
            with l:
                goal = st.text_input("Career goal", p.get("goal", ""))
                education = st.text_input("Education or field", p.get("education", ""))
                known = st.text_input("Existing skills", p.get("known", ""))
                duration = st.number_input(
                    "Maximum course hours",
                    min_value=1,
                    value=p.get("duration"),
                    placeholder="Any length",
                    help="A limit excludes courses with unknown hours. Leave blank for CS50 recommendations.",
                )
            with r:
                fee = choice("Access", ["Any", "Free", "Paid"], "fee")
                stars = st.slider(
                    "Minimum rating", 0.0, 5.0, float(p.get("stars", 0)), 0.5
                )
                platform = choice(
                    "Preferred platform",
                    ["Any"] + sorted(d.source.unique()),
                    "platform",
                )
                language = choice(
                    "Title script", ["Any", "Latin", "Cyrillic", "Other"], "language"
                )
                format = choice(
                    "Preferred format", ["Any", "Projects", "Exam prep"], "format"
                )
                st.caption(
                    "Title script cannot confirm spoken language. Format uses keywords. Older listings may have changed."
                )
        st.form_submit_button(
            "Build plan" if planner else "Find courses",
            type="primary",
            icon=":material/route:" if planner else ":material/search:",
        )
    S.profile = dict(
        interest=interest,
        level=level,
        education=education,
        known=known,
        goal=goal,
        weekly=weekly,
        platform=platform,
        language=language,
        format=format,
        budget=budget,
        duration=duration,
        cert=cert,
        horizon=horizon,
        fee=fee,
        stars=stars,
    )
    S["profile_" + S.snapshot] = S.profile
    S.db.put("profile_" + S.snapshot, S.profile)
    weeks = plans[horizon]
    cap = weekly * weeks * 0.6 if planner else weekly * weeks
    if planner and d.source.eq("Harvard CS50").any():
        with st.expander(
            "Include Harvard CS50 courses",
            expanded=budget == 0
            or platform == "Harvard CS50"
            or S.snapshot == "Free courses",
        ):
            st.caption(
                "CS50 lists weeks. Estimate your total lesson hours to include it in the plan. At least 40% of study time stays available for practice."
            )
            estimate = st.number_input(
                "Estimated lesson hours",
                min_value=1,
                value=None,
                placeholder="Whole course",
            )
        if estimate:
            d = d.copy()
            d.loc[d.source.eq("Harvard CS50"), "hours"] = estimate
    if planner:
        d = d[d.price.notna() & d.difficulty.isin([level, "All"])]
    elif not duration:
        d = d[d.hours.isna() | (d.hours <= cap)]
    d = filters(d, S.profile)
    a = rank(
        d,
        S.model,
        "" if interest == "Any" else interest,
        goal,
        level,
        known,
        education,
        platform,
        budget,
        min(duration or cap, cap) if duration or planner else None,
        cert,
        language,
        format,
        strict=planner,
    )
    fav = marked(S.db, "favorites")
    if not planner and fav:
        with st.expander(f"Saved courses ({len(fav)})"):
            st.dataframe(
                S.catalog[S.catalog.id.isin(fav)][["title", "url"]],
                column_config={
                    "url": st.column_config.LinkColumn("Course", display_text="Open")
                },
                hide_index=True,
            )
            if st.button("Clear saved courses"):
                for k in fav:
                    update(S.db, "favorites", k, False)
                st.rerun()
    if a.empty:
        if budget == 0 or S.snapshot == "Free courses":
            st.warning(
                "No free course matches all filters. For CS50, leave the duration limit blank in search. For a roadmap, provide your own lesson estimate and choose a compatible level."
            )
            st.page_link("pages/10_Free_Courses.py", label="See all free courses")
            return
        st.info(
            "No eligible course. Try more weeks, a broader topic or fewer restrictions. The planner requires a listed price, compatible level and known hours."
        )
        return
    if planner:
        st.subheader("Your study plan")
        duplicates = set(a.loc[a.title.duplicated(keep=False), "title"])
        labels = {row.id: (f"{row.title} · {row.id}" if row.title in duplicates else row.title)
                  for row in a.itertuples()}
        k = st.selectbox(
            "Course",
            list(a.id),
            format_func=labels.get,
        )
        row = a[a.id == k].iloc[0]
        b = schedule(
            row,
            weeks,
            weekly,
            interest if interest != "Any" else row.category,
            goal,
            known,
        )
        if row.source == "Harvard CS50":
            st.info(
                f"CS50 provides {int(row.weeks)} weeks of material. The hours below are your estimate."
            )
            b["duration_source"] = "Learner estimate"
            b["certificate"] = (
                "Free CS50 certificate subject to assessment requirements. "
                + row.url
                + "certificate/"
            )
        st.link_button("Check course and current fees", row.url)
        st.write(
            f"{weeks} weeks · {weeks*weekly} hours total · {row.hours:g} lesson hours · "
            + ("Free" if row.fee == "Free" else f"{row.price:g} price units")
        )
        with st.expander("Prerequisites and certificate"):
            st.write(b.prerequisites[0])
            st.write(b.certificate[0])
        key = hashlib.sha256(
            (
                str(S.profile)
                + k
                + (str(row.hours) if row.source == "Harvard CS50" else "")
            ).encode()
        ).hexdigest()
        if key not in S.tracked and st.button("Track this resolution", type="primary"):
            S.tracked[key] = (
                f"{len(S.tracked)+1}. {row.title} · {horizon} · {weekly} h/week",
                b.copy(),
            )
            save_plans(S)
        if key in S.tracked:
            st.page_link(
                "pages/7_Resolution_Tracker.py",
                label="Open Resolution Tracker",
                icon=":material/event_available:",
            )
        from datetime import date, timedelta

        finish = date.today() + timedelta(weeks=weeks)
        st.caption(f"Starting today · estimated finish {finish:%d %b %Y}")
        st.html(
            '<div class="lwTags">'
            + "".join(
                f"<span>Week {r.week} · {r.objective.split(' · ')[0]}</span>"
                for r in b.itertuples()
                if r.milestone
            )
            + "</div>"
        )
        bar = st.empty()
        for r in b.itertuples():
            if r.milestone:
                st.markdown("**" + r.milestone + "**")
            done = st.checkbox(
                f"Week {r.week} · {r.objective} · {r.lesson_hours:g} h lessons + {r.practice_hours:g} h practice",
                str(r.week) in marked(S.db, key),
                key=key + str(r.week),
            )
            update(S.db, key, r.week, done)
            st.caption(r.assignment)
        b["done"] = b.week.astype(str).isin(marked(S.db, key))
        bar.progress(
            float(b.done.mean()), text=f"{b.done.sum()} of {weeks} weeks complete"
        )
        st.download_button(
            "Plan CSV", b.to_csv(index=False).encode("utf-8-sig"), "plan.csv"
        )
        st.download_button(
            "Plan PDF",
            pdf(
                [
                    row.title,
                    row.url,
                    b.prerequisites[0],
                    b.certificate[0],
                    f"{row.price} price units",
                ]
                + [
                    f'Week {r.week} | {"Done" if r.done else "Open"} | {r.objective} | {r.lesson_hours:g}h lessons + {r.practice_hours:g}h practice | {r.assignment} {r.milestone}'
                    for r in b.itertuples()
                ]
            ),
            "plan.pdf",
            "application/pdf",
        )
        return
    st.subheader("Your matches")
    with st.expander(
        "Compare results and match scores", icon=":material/compare_arrows:"
    ):
        st.caption(
            "Match points are weighted signals, not probabilities. An empty query uses platform popularity percentile. Check the provider before purchase."
        )
        st.dataframe(
            a[
                [
                    "title",
                    "source",
                    "rating",
                    "hours",
                    "price",
                    "difficulty",
                    "score",
                    "url",
                ]
            ],
            column_config={"url": st.column_config.LinkColumn()},
            hide_index=True,
        )
        f = go.Figure()
        for r in a.head(3).itertuples():
            f.add_trace(
                go.Scatterpolar(
                    theta=["Text", "Topic", "Level", "Rating prior", "Popularity"],
                    r=[
                        r.similarity,
                        int(r.topic),
                        int(r.level_fit),
                        r.quality,
                        r.popularity,
                    ],
                    fill="toself",
                    name=r.title[:22],
                )
            )
        plot(f, "First three · component scores from 0 to 1")
    for r in a.itertuples():
        with st.container(border=True):
            st.subheader(r.title)
            access = (
                "Free"
                if r.fee == "Free"
                else (
                    "Price unknown"
                    if pd.isna(r.price)
                    else f"Paid · {r.price:g} listed units"
                )
            )
            parts = [r.source, r.difficulty, access]
            if pd.notna(r.hours):
                parts.append(f"{r.hours:g} hours")
            elif pd.notna(r.weeks):
                parts.append(f"{r.weeks:g} weeks")
            if pd.notna(r.rating):
                parts.append(f"★ {r.rating:g}")
            st.write("　·　".join(parts))
            if r.sample == "Web archive":
                st.caption("Historical listing. Check current access on Udemy.")
            reasons = [
                label
                for flag, label in [
                    (r.topic, "Topic match"),
                    (r.level_fit, "Compatible level"),
                    (r.format_fit, "Format keyword"),
                ]
                if flag
            ]
            st.caption(" · ".join([f"{r.score:.1f} match points"] + reasons))
            with st.expander("Course and match details"):
                st.write("Skills · " + r.skills)
                st.write(
                    f"Text similarity {r.similarity:.2f}. Ranking also considers popularity and review-adjusted ratings."
                )
                if r.source == "Harvard CS50":
                    st.caption(r.description)
                    st.link_button(
                        "Free certificate requirements", r.url + "certificate/"
                    )
                elif pd.isna(r.hours):
                    st.caption("Course duration is unavailable.")
            left, right = st.columns(2)
            left.link_button(
                "Visit provider",
                r.url,
                icon=":material/open_in_new:",
                use_container_width=True,
            )
            right.button(
                "Remove favorite" if r.id in fav else "Save favorite",
                key=r.id,
                icon=(
                    ":material/bookmark:"
                    if r.id in fav
                    else ":material/bookmark_border:"
                ),
                use_container_width=True,
                on_click=update,
                args=(S.db, "favorites", r.id, r.id not in fav),
            )


def filters(d, p):
    if p.get("fee", "Any") != "Any":
        d = d[d.fee == p["fee"]]
    if p.get("stars"):
        d = d[d.rating >= p["stars"]]
    return d


def matches(d, model, p):
    d = filters(d, p)
    cap = p["weekly"] * plans[p["horizon"]]
    if not p["duration"]:
        d = d[d.hours.isna() | (d.hours <= cap)]
    return rank(
        d,
        model,
        "" if p["interest"] == "Any" else p["interest"],
        p["goal"],
        p["level"],
        p["known"],
        p["education"],
        p["platform"],
        p["budget"],
        min(cap, p["duration"]) if p["duration"] else None,
        p["cert"],
        p["language"],
        p["format"],
    )
