import streamlit as st
import pandas as pd
from src.database import marked,update
s=st.session_state
st.title("Compare Courses")
st.caption("Choose up to four courses. Saved courses appear first. Compare price only within the same provider and snapshot.")
fav=marked(s.db,"favorites")
d=s.catalog.set_index("id")
options=list(d.index[d.index.isin(fav)])+list(d.index[~d.index.isin(fav)])
labels={i:f"{t} · {src} ({sample})" for i,t,src,sample in zip(d.index,d.title,d.source,d["sample"])}
if "picks" not in s:s.picks=options[:min(4,len(fav))]
if "comparison" not in s:s.comparison=s.picks.copy()
ids=st.multiselect("Search by course title",options,format_func=labels.get,max_selections=4,key="comparison")
s.picks=ids
if len(ids)<2:st.info("Choose at least two courses for a side-by-side comparison.")
if ids:
    fields={"title":"Course","source":"Platform","sample":"Snapshot","difficulty":"Level","rating":"Rating / 5","reviews_count":"Reviews","students_count":"Enrollments","hours":"Hours","price":"Listed price","fee":"Access","certificate":"Certificate listed","skills":"Skills"}
    a=d.loc[ids]
    if a.source.nunique()>1 or a["sample"].nunique()>1:st.warning("These listings may use different currencies or dates.")
    table=a[list(fields)].rename(columns=fields).T
    table.columns=[f"Course {i+1}" for i in range(len(a))]
    st.table(table.fillna("—").astype(str))
    for i,k in enumerate(ids):
        l,r=st.columns([3,1])
        l.link_button(f"{i+1}. {d.at[k,'title']}",d.at[k,"url"])
        if r.button("Remove favorite" if k in fav else "Save favorite",key=k):
            update(s.db,"favorites",k,k not in fav)
            st.rerun()
    st.download_button("Download comparison",a[list(fields)+["url"]].to_csv(index=False).encode("utf-8-sig"),"comparison.csv","text/csv")
