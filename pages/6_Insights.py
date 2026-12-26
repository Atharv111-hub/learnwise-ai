from src.visualization import *

st.title("Insights & recommendations")
st.caption("Full snapshots · independent of sidebar selection")
st.markdown(open("reports/Report.md").read())
st.dataframe(pd.read_csv("reports/benchmark.csv"), hide_index=True)
st.markdown(open("reports/Sources.md").read())
