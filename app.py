import pandas as pd
import plotly.express as px
import streamlit as st
from src.ui import setup, card

d = setup("Overview")
m = d["meta"]
c = st.columns(4)
c[0].metric("Public posts analysed", f"{m['documents']:,}"); c[1].metric("Sources", m["sources"])
c[2].metric("Date range", f"{m['date_min']} to {m['date_max']}"); c[3].metric("Quote check passed", f"{m['grounding_rate']:.0%}")
left, right = st.columns(2)
with left:
    st.subheader("Data funnel")
    f = pd.DataFrame(d["funnel"], columns=["Stage", "Posts"])
    fig = px.bar(f, x="Posts", y="Stage", orientation="h", text="Posts", color_discrete_sequence=["#0B5563"])
    fig.update_layout(yaxis=dict(autorange="reversed"), height=300, margin=dict(l=0, r=0, t=10, b=0)); st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Source mix")
    s = pd.DataFrame(list(d["source_mix"].items()), columns=["Source", "Posts"])
    fig = px.bar(s, x="Posts", y="Source", orientation="h", color_discrete_sequence=["#2F6F8F"])
    fig.update_layout(yaxis=dict(autorange="reversed"), height=300, margin=dict(l=0, r=0, t=10, b=0)); st.plotly_chart(fig, use_container_width=True)
st.subheader("Headline findings")
for x in d["findings"]:
    card(f"{x['text']}<br><span class='muted'>n = {x['n']} &nbsp;|&nbsp; {x['ci']} &nbsp;|&nbsp; Confidence: {x['confidence']}</span>")
sv = d.get("survey")
if sv:
    st.subheader("Our survey (small sample, directional)")
    c = st.columns(4)
    c[0].metric("Customers answering", sv["n_customers"]); c[1].metric("Booked again within 3 months", f"{sv['rebooked_yes']} of {sv['n_customers']}")
    c[2].metric("Did not", sv["rebooked_no"]); c[3].metric("Said everything went well", sv["everything_went_well"])
with st.expander("How we handled the two biases", expanded=True):
    st.markdown("**1. Public posts lean one way.** We collect the same number of Play Store reviews for each star rating, tag every post's tone, and report findings by tone. Play Store results are also re-weighted to the app's real star mix.\n\n"
                "**2. Customers who never return leave no trace.** Public data cannot see them, so we use our survey and interviews, and treat the company's own letters as a separate layer.")
    tb = d.get("tone_by_source") or {}
    if tb: st.dataframe(pd.DataFrame(tb).fillna(0).astype(int).T, use_container_width=True)
