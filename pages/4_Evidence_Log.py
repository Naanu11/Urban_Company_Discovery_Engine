import io, json
from pathlib import Path
import pandas as pd
import streamlit as st
from src.ui import setup

setup("Evidence Log")
root = Path(__file__).resolve().parent.parent
mp = root / "data" / "extracted" / "eval_metrics.json"
m = json.loads(mp.read_text()) if mp.exists() else None
if m:
    st.progress(min(1.0, m["labelled"] / max(1, m["golden_total"])), text=f"Golden set: {m['labelled']} of {m['golden_total']} items labelled by hand")
    c = st.columns(4)
    c[0].metric("Full agreement", f"{m['full_agreement']:.0%}")
    c[1].metric("Rebooked-or-not accuracy", f"{m['accuracy_rebook_status']:.0%}")
    c[2].metric("Quote grounding", f"{m['grounding_rate']:.0%}")
    c[3].metric("Run-to-run kappa", "n/a" if m.get("run_to_run_kappa_rebook") is None else f"{m['run_to_run_kappa_rebook']:.2f}")
    st.dataframe(pd.DataFrame({"Field": ["Service category", "Rebooked or not", "Primary reason", "Severity (within 1)"],
        "Agreement": [m["accuracy_service_category"], m["accuracy_rebook_status"], m["accuracy_primary_reason"], m["severity_within_1"]]}), hide_index=True, use_container_width=True)
    st.caption(f"Extraction backend: {m['backend']} | prompt {m['prompt_version']} | {m['n_documents_extracted']} documents | run on {m['date']}")
else:
    st.progress(0.0, text="Golden set: 0 of 20 items labelled")
    c = st.columns(4)
    for col, name in zip(c, ["Full agreement", "Rebooked-or-not accuracy", "Quote grounding", "Run-to-run kappa"]): col.metric(name, "n/a")
    st.caption("Metrics appear once the golden set is labelled and scored.")
lp = root / "data" / "golden" / "evidence_log.csv"
if lp.exists():
    st.dataframe(pd.read_csv(lp), use_container_width=True, hide_index=True)
    st.download_button("Download evidence log (CSV)", lp.read_bytes(), "evidence_log.csv", "text/csv")
