import streamlit as st, plotly.express as px, plotly.graph_objects as go
import pandas as pd, numpy as np
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from textwrap import wrap

colors = ["#7066ed", "#13b6ac", "#ed9954", "#608edf", "#cd74b5"]
px.defaults.color_discrete_sequence = colors


def plot(f, title):
    f.update_layout(
        title=dict(text="<b>" + title + "</b>", x=0.05, font_size=17),
        margin=dict(t=70, l=22, r=22, b=28),
        height=365,
        barcornerradius=6,
    )
    st.plotly_chart(f, use_container_width=True, config={"displaylogo": False})


def tags(d):
    return (
        d.assign(skill=d.skills.str.split(", "))
        .explode("skill")
        .query("skill!='Unclassified'")
    )


def cloud(t):
    v = t.skill.value_counts().head(30)
    if v.empty:
        return
    f = go.Figure()
    for i, (word, count) in enumerate(v.items()):
        f.add_trace(
            go.Scatter(
                x=[i % 3],
                y=[-(i // 3)],
                mode="text",
                text=[word],
                textfont=dict(
                    size=11 + 10 * np.sqrt(count / v.max()), color=colors[i % 5]
                ),
                hovertemplate=f"{word} · {count} courses<extra></extra>",
            )
        )
    f.update_xaxes(visible=False, range=[-0.65, 2.65])
    f.update_yaxes(visible=False)
    f.update_layout(showlegend=False)
    plot(f, "Skill cloud · hover for course counts")


def pdf(lines):
    from matplotlib.font_manager import findfont

    b = BytesIO()
    c = Canvas(b, pagesize=(595, 842))
    pdfmetrics.registerFont(TTFont("DV", findfont("DejaVu Sans")))
    y = 0
    for line in lines:
        for s in wrap(str(line), 82):
            if y < 54:
                if y:
                    c.showPage()
                c.setFillColorRGB(0.06, 0.11, 0.23)
                c.rect(0, 764, 595, 78, fill=1, stroke=0)
                c.setFillColorRGB(1, 1, 1)
                c.setFont("DV", 17)
                c.drawString(36, 794, "Course Intelligence  /  Learning brief")
                c.setFillColorRGB(0.1, 0.16, 0.3)
                c.setFont("DV", 10)
                y = 730
            c.drawString(36, y, s)
            y -= 16
        y -= 5
    c.save()
    return b.getvalue()
