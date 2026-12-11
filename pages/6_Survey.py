import pandas as pd
import streamlit as st
from src.ui import setup

d = setup("Survey"); sv = d.get("survey")
if not sv:
    st.info("Add data/survey/responses.csv and run the pipeline to see the survey here.")
else:
    c = st.columns(4)
    c[0].metric("Responses", sv["n_responses"]); c[1].metric("Never used Urban Company", sv["n_never_used"]); c[2].metric("Customers", sv["n_customers"])
    c[3].metric("Booked again within 3 months", f"{sv['rebooked_yes']} of {sv['n_customers']}")
    st.caption("Small sample: read counts, not percentages. Treat every pattern as directional.")
    labels = {"need_decision": "Why the first booking happened", "total_bookings": "Total bookings so far", "found": "How they found Urban Company", "category": "Service category",
              "thinks": "How they think about home services", "turned_to": "Who they turned to last time", "household": "Household", "city": "City", "home": "Home"}
    for k, title in labels.items():
        seg = sv["segments"].get(k)
        if seg:
            st.markdown(f"**{title}**")
            df = pd.DataFrame(seg).T.rename_axis("Group").reset_index()
            st.dataframe(df.rename(columns={"customers": "Customers", "rebooked_yes": "Booked again", "rebooked_no": "Did not", "not_sure": "Not sure", "rebooked_share": "Share who booked again"}), hide_index=True, use_container_width=True)
