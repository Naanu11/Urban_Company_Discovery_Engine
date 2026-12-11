import json
from pathlib import Path
import pandas as pd
import streamlit as st
from src.ui import setup

setup("Data Sources")
rp = Path(__file__).resolve().parent.parent / "data" / "extracted" / "ingest_report.json"
if rp.exists():
    rep = json.loads(rp.read_text())
    st.caption(f"Last collection run: {rep['generated_at']}")
    rows = [{"Source": s, "Fetched": v["fetched"], "Relevant": v["relevant"], "Core (SIP mentioned)": v["core"],
             "From": v["date_min"], "To": v["date_max"]} for s, v in rep["sources"].items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    for s, e in rep.get("errors", {}).items(): st.warning(f"{s}: {e}")
else:
    st.dataframe(pd.DataFrame({"Source": ["Play Store", "App Store", "Reddit", "YouTube", "TradingQ&A", "Social uploads", "Survey"],
                               "Status": ["Not collected yet"] * 7}), use_container_width=True, hide_index=True)
up = st.file_uploader("Preview a survey, social or Reddit CSV", type=["csv"])
if up is not None:
    st.dataframe(pd.read_csv(up).head(20), use_container_width=True)
st.caption("Author handles are hashed and personal data is redacted before analysis.")
