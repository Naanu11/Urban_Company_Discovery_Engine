import json, math
from datetime import date
from pathlib import Path
import pandas as pd
from ..process.common import load_extractions, read_jsonl, EXT, cfg

G = Path("data/golden")
FIELDS = ["service_category", "rebook_status", "primary_reason"]


def kappa(a, b):
    n = len(a)
    if n == 0: return None
    po = sum(x == y for x, y in zip(a, b)) / n
    labs = set(a) | set(b); pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labs)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def make_sheet(n=20, seed=42):
    """Blind labelling sheet (text only) plus a separate file holding the AI output."""
    G.mkdir(parents=True, exist_ok=True); df = load_extractions()
    hi = df[df["text"].str.contains(r"\b(?:hai|nahi|kya|karna|mera|mere|band|paisa|bahut|accha|kaam)\b|[\u0900-\u097f]", case=False, regex=True)]
    low = df[df["confidence"].fillna(1) < 0.6]
    pick = pd.concat([hi.sample(min(2, len(hi)), random_state=seed), low.sample(min(2, len(low)), random_state=seed)]).drop_duplicates("doc_id")
    rest = df[~df["doc_id"].isin(pick["doc_id"])].sample(frac=1, random_state=seed)
    rest = rest.assign(k=rest.groupby("source").cumcount()).sort_values("k").head(max(0, n - len(pick)))
    gold = pd.concat([pick, rest]).head(n)
    sheet = gold[["doc_id", "source"]].assign(text=gold["text"].str.slice(0, 900), human_service_category="", human_rebook_status="",
                                              human_primary_reason="", human_severity="", human_notes="")
    sheet.to_csv(G / "golden_sheet.csv", index=False, encoding="utf-8-sig")
    gold.assign(ai_service_category=gold["service_category"], ai_rebook_status=gold["rebook_status"], ai_primary_reason=gold["primary_reason"],
                ai_severity=gold["severity"], ai_confidence=gold["confidence"], ai_ungrounded=gold["n_ungrounded"]) \
        [["doc_id", "ai_service_category", "ai_rebook_status", "ai_primary_reason", "ai_severity", "ai_confidence", "ai_ungrounded"]] \
        .to_csv(G / "golden_ai.csv", index=False, encoding="utf-8-sig")
    return len(gold)


def macro_f1(h, a):
    f = []
    for l in set(h) | set(a):
        tp = sum(x == l and y == l for x, y in zip(h, a)); p = tp / max(1, a.count(l)); r = tp / max(1, h.count(l))
        f.append(2 * p * r / (p + r) if p + r else 0)
    return sum(f) / len(f)


def score(log=print):
    sh = pd.read_csv(G / "golden_sheet.csv").fillna(""); ai = pd.read_csv(G / "golden_ai.csv").fillna("")
    m = sh.merge(ai, on="doc_id"); lab = m[m["human_rebook_status"].astype(str).str.strip() != ""].copy()
    total = len(m); n = len(lab)
    if n == 0: log("no labelled rows yet: fill the human_* columns in data/golden/golden_sheet.csv"); return None
    norm = lambda s: str(s).strip().lower() or "none"
    res = {"golden_total": total, "labelled": n, "date": str(date.today())}
    for f in FIELDS:
        h = [norm(x) for x in lab[f"human_{f}"]]; a = [norm(x) if str(x).strip() else "none" for x in lab[f"ai_{f}"]]
        res[f"accuracy_{f}"] = round(sum(x == y for x, y in zip(h, a)) / n, 3)
        if f == "rebook_status": res["macro_f1_rebook_status"] = round(macro_f1(h, a), 3)
    sev = [(abs(int(float(h)) - int(float(a))) <= 1) for h, a in zip(lab["human_severity"], lab["ai_severity"]) if str(h).strip() != ""]
    res["severity_within_1"] = round(sum(sev) / len(sev), 3) if sev else None
    verdict = []
    for _, r in lab.iterrows():
        ok = [norm(r[f"human_{f}"]) == (norm(r[f"ai_{f}"]) if str(r[f"ai_{f}"]).strip() else "none") for f in FIELDS]
        verdict.append("Agree" if all(ok) else "Partly agree" if any(ok) else "Disagree")
    lab["verdict"] = verdict; res["full_agreement"] = round(verdict.count("Agree") / n, 3)
    all_ex = load_extractions(); tot_q = all_ex["reasons"].map(len).sum() + all_ex["alternatives"].map(len).sum(); bad = all_ex["n_ungrounded"].sum()
    res["quotes_dropped_as_ungrounded"] = int(bad); res["grounding_rate"] = round(1 - bad / max(1, tot_q + bad), 3)
    r1 = {r["doc_id"]: r["extraction"]["rebook_status"] for r in read_jsonl(EXT / "extractions.jsonl")}
    r2 = {r["doc_id"]: r["extraction"]["rebook_status"] for r in read_jsonl(EXT / "extractions_run2.jsonl")}
    ids = [i for i in r1 if i in r2]
    res["run_to_run_kappa_rebook"] = round(kappa([r1[i] for i in ids], [r2[i] for i in ids]), 3) if ids else None
    res["backend"] = all_ex["backend"].iloc[0] if len(all_ex) else None; res["prompt_version"] = cfg()["extraction"]["prompt_version"]
    res["n_documents_extracted"] = int(len(all_ex))
    (EXT / "eval_metrics.json").write_text(json.dumps(res, indent=1))
    log_df = pd.DataFrame({"item_id": lab["doc_id"], "source": lab["source"], "text_excerpt": lab["text"].str.slice(0, 160),
        "ai_output": lab.apply(lambda r: f"{r['ai_rebook_status']} | {r['ai_service_category']} | {r['ai_primary_reason']} | sev {r['ai_severity']}", axis=1),
        "human_label": lab.apply(lambda r: f"{r['human_rebook_status']} | {r['human_service_category']} | {r['human_primary_reason']} | sev {r['human_severity']}", axis=1),
        "verdict": lab["verdict"], "error_type": "", "action_taken": "", "prompt_version": res["prompt_version"], "date": res["date"], "notes": lab["human_notes"]})
    log_df.to_csv(G / "evidence_log.csv", index=False, encoding="utf-8-sig"); log(json.dumps(res, indent=1)); return res
