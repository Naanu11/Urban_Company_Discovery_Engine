import json
import pandas as pd
from .common import load_extractions, EXT


def run(q, themes, opps, df=None):
    df = load_extractions() if df is None else df; pub = df[df["layer"] == "consumer"]
    funnel = json.loads((EXT / "funnel.json").read_text()) if (EXT / "funnel.json").exists() else []
    funnel = [f for f in funnel if f[0] != "Extracted"] + [["Extracted", int(len(pub))]]
    d = pd.to_datetime(pub["date"], errors="coerce", utc=True)
    q_all = pub["reasons"].map(len).sum(); bad = pub["n_ungrounded"].sum()
    conf = lambda n: "High" if n >= 100 else "Medium" if n >= 30 else "Low"
    findings = [{"text": f"{r['label']}: {r['share']:.0%} of non-returners with a stated barrier.", "n": r["n"], "ci": f"95% CI {r['lo']:.0%} to {r['hi']:.0%}", "confidence": conf(r["n"])} for r in q["barriers"][:3]]
    top = next((t for t in themes if t["direction"] == "barrier"), {"top_quotes": []})
    sp = EXT / "survey_summary.json"
    dash = {"meta": {"documents": int(len(pub)), "sources": int(pub["source"].nunique()), "date_min": str(d.min())[:7], "date_max": str(d.max())[:7], "grounding_rate": round(1 - bad / max(1, q_all + bad), 3)},
            "funnel": funnel, "source_mix": pub["source"].value_counts().to_dict(), "findings": findings,
            "reasons": [{"label": r["label"], "share": r["share"], "lo": r["lo"], "hi": r["hi"]} for r in q["barriers"][:8]],
            "drivers": [{"label": r["label"], "share": r["share"], "lo": r["lo"], "hi": r["hi"]} for r in q["drivers"][:6]],
            "reasons_n": q["n_non_returners_with_barrier"], "reasons_coverage": q["status_coverage"],
            "quotes": [{"text": x["text"], "source": x["source"], "stage": x["stage"]} for x in top["top_quotes"][:3]],
            "themes": [{"label": t["label"], "definition": t["definition"], "n_docs": t["n_docs"], "stability": t["stability"], "origin": t["origin"]} for t in themes[:10]],
            "opportunities": [{"title": o["title"], "score": o["score"], "reach": o["reach"], "severity": o["severity"], "proximity": o["proximity"], "addressability": o["addressability"],
                               "evidence": o["evidence"], "robust": o["robust"], "blocked": o["blocked"]} for o in opps[:8]],
            "tone_by_source": q["tone_by_source"], "rebook_status_by_tone": q["rebook_status_by_tone"], "has_survey": sp.exists(), "survey": json.loads(sp.read_text()) if sp.exists() else None}
    (EXT / "dashboard.json").write_text(json.dumps(dash, indent=1)); return dash
