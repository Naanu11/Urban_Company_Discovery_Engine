import json, re
from pathlib import Path
import pandas as pd, yaml

EXT = Path("data/extracted")
RET = {"rebooked_same", "rebooked_other"}
NONRET = {"did_not_rebook"}


def cfg(): return yaml.safe_load(open("config.yaml"))
def norm(s): return re.sub(r"\s+", " ", (s or "").lower()).strip()


def read_jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def load_extractions(path=EXT / "extractions.jsonl") -> pd.DataFrame:
    """One row per document: document columns plus flattened extraction fields."""
    docs = pd.read_csv("data/clean/docs.csv").set_index("doc_id")
    rows = []
    for r in read_jsonl(path):
        e, d = r["extraction"], r["doc_id"]
        if d not in docs.index: continue
        reasons = [x["code"] for x in e.get("reasons", []) if x.get("code")]
        rows.append({"doc_id": d, "source": docs.loc[d, "source"], "layer": docs.loc[d, "layer"], "date": docs.loc[d, "date"], "url": docs.loc[d, "url"],
            "text": docs.loc[d, "text"], "weight": docs.loc[d, "weight"] if "weight" in docs.columns else 1.0, "rating": docs.loc[d, "rating"],
            "tone": e.get("tone") or docs.loc[d, "tone"], "service_category": e.get("service_category"), "city": e.get("city"),
            "household_type": e.get("household_type"), "discovery_channel": e.get("discovery_channel"), "need_style": e.get("need_style"),
            "booking_outcome": e.get("booking_outcome"), "rebook_status": e.get("rebook_status"), "reasons": reasons,
            "reason_quotes": {x["code"]: x.get("quote") for x in e.get("reasons", []) if x.get("code")}, "primary_reason": reasons[0] if reasons else None,
            "expectation": [x.get("value") for x in e.get("expectation_after_service", [])],
            "alternatives": [x.get("type") for x in e.get("alternatives_used", []) if x.get("type") != "none"],
            "unmet_need": (e.get("unmet_need") or {}).get("statement"), "severity": e.get("severity"), "confidence": e.get("confidence"),
            "n_ungrounded": len(r.get("ungrounded", [])), "backend": r.get("backend"), "prompt_version": r.get("prompt_version")})
    return pd.DataFrame(rows)
