import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src.ui import setup, card

d = setup("Question Explorer"); sv = d.get("survey") or {}
names = ["Why people book again", "Why not again", "What they expect after", "Who they turn to", "Planned or urgent", "Returners vs not", "Unmet needs"]
tabs = st.tabs(names)


def bars(rows, title, color):
    r = pd.DataFrame(rows)
    fig = go.Figure(go.Bar(x=r["share"], y=r["label"], orientation="h", marker_color=color,
        error_x=dict(type="data", symmetric=False, array=r["hi"] - r["share"], arrayminus=r["share"] - r["lo"])))
    fig.update_layout(yaxis=dict(autorange="reversed"), xaxis=dict(tickformat=".0%"), height=340, margin=dict(l=0, r=0, t=10, b=0)); st.plotly_chart(fig, use_container_width=True)


def counts(c, title):
    if c: st.markdown(f"**{title}**"); st.dataframe(pd.DataFrame(list(c.items()), columns=["Answer", "Count"]), hide_index=True, use_container_width=True)


with tabs[0]:
    st.markdown("**What brings customers back (public posts)**"); bars(d.get("drivers") or [], "", "#0B5563"); counts(sv.get("why_again"), "Survey: what made them book again (returners)")
with tabs[1]:
    st.markdown("**What stops customers from booking again (public posts)**"); st.caption(f"n = {d['reasons_n']} non-returners with a stated barrier | status known for {d['reasons_coverage']:.0%} of posts")
    bars(d["reasons"], "", "#2F6F8F"); counts(sv.get("why_not"), "Survey: why they did not book again (silent non-returners show up here)")
    for q in d["quotes"]: card(f"<span class='quote'>{q['text']}</span><br><span class='muted'>{q['source']}</span>")
with tabs[2]: counts(sv.get("expectation"), "Survey: what they expected after the job")
with tabs[3]: counts(sv.get("turned_to"), "Survey: who they turned to the last time")
with tabs[4]:
    counts(sv.get("thinks"), "Survey: how they think about home services")
    seg = (sv.get("segments") or {}).get("need_decision", {})
    if seg: st.markdown("**Booked again, by why they booked the first time**"); st.dataframe(pd.DataFrame(seg).T.rename_axis("First booking was").reset_index(), hide_index=True, use_container_width=True)
with tabs[5]:
    st.info("Public posts: see Segments and Opportunities. Survey: see the Survey page for who booked again and who did not.")
with tabs[6]: counts(sv.get("would_help"), "Survey: what would make them use Urban Company again")
