from src.visualization import *

d = st.session_state.view
st.title("Course analytics")
st.caption(
    "Hover for details. Enrollment totals reflect both catalog size and course popularity."
)
if not d.students_count.count():
    st.info("Enrollment counts are unavailable for this selection.")
    plot(px.bar(d.category.value_counts().reset_index(),x="category",y="count"),"Courses by category")
    st.dataframe(d[["title","weeks","fee","url"]],column_config={"url":st.column_config.LinkColumn()})
    st.stop()
a = d.dropna(subset=["students_count"]).nlargest(10, "students_count").iloc[::-1].copy()
a["course_name"] = [
    str(10 - i if len(a) == 10 else len(a) - i) + " · " + x[:36]
    for i, x in enumerate(a.title)
]
plot(
    px.bar(
        a,
        x="students_count",
        y="course_name",
        orientation="h",
        hover_name="title",
        labels={"students_count": "Enrollments", "course_name": ""},
    ),
    "Top 10 by enrollment",
)
for left, right in [("category", "difficulty"), ("source", "fee")]:
    for col, c in zip(st.columns(2), [left, right]):
        g = (
            d.groupby(c)
            .agg(
                courses=("title", "size"),
                enrollments=("students_count", "sum"),
                median=("students_count", "median"),
                mean_rating=("rating", "mean"),
            )
            .reset_index()
        )
        with col:
            plot(
                px.bar(
                    g,
                    x=c,
                    y=(
                        "mean_rating"
                        if c == "source" and d.rating.count()
                        else "enrollments"
                    ),
                    color=c,
                    hover_data=["courses", "median", "enrollments"],
                ).update_layout(showlegend=False),
                f"Compare by {c}",
            )
st.subheader("Relationships within a platform")
a = d[d.source == st.selectbox("Platform", sorted(d.source.unique(),key=lambda src:src=="Harvard CS50"))]
if a.rating.count():
    plot(px.histogram(a, x="rating", nbins=25), "Rated courses · distribution")
else:
    st.info("This archive has no ratings.")
for x, y in [
    ("price", "students_count"),
    ("hours", "rating"),
    ("hours", "students_count"),
    ("price", "rating"),
]:
    b = a.dropna(subset=[x, y])
    if len(b):
        plot(
            px.scatter(
                b,
                x=x,
                y=y,
                color="difficulty",
                hover_name="title",
                opacity=0.58,
                labels={
                    "students_count": "Enrollments",
                    "hours": "Hours",
                    "price": "Listed price",
                },
            ),
            f"{x} × {y} · {len(b)} observations",
        )
m = (
    a[["rating", "price", "hours", "students_count", "reviews_count"]]
    .dropna(axis=1, how="all")
    .corr("spearman")
)
if len(m) > 1:
    plot(
        px.imshow(
            m, text_auto=".2f", range_color=[-1, 1], color_continuous_scale="Tealrose"
        ),
        "Spearman rank correlations · pairwise complete",
    )
plot(
    px.box(a, x="difficulty", y="students_count", points=False),
    "Enrollment spread by level",
)
b = a.query("price>0 and reviews_count>=100 and rating>0").copy()
if len(b):
    st.subheader("Value shortlist")
    st.caption("Stars per 1,000 price units · at least 100 reviews. Favors low prices.")
    b["value"] = 1000 * b.rating / b.price
    st.dataframe(
        b.nlargest(10, "value")[
            ["title", "price", "rating", "reviews_count", "value", "url"]
        ],
        column_config={"url": st.column_config.LinkColumn()},
        hide_index=True,
    )
