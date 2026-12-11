"""Imports the Google Forms responses saved as data/survey/responses.csv (export the Sheet as CSV, or save the .xlsx as CSV).
Columns are matched by question NUMBER in the header ("1. Have you booked...", "11A. ..."), so column order does not matter."""
import json, re
from pathlib import Path
import pandas as pd
from .schema import make_doc

KEYS = {"1": "used_6m", "2": "city", "3": "household", "4": "home", "5": "found", "6": "category", "7": "need_decision", "8": "outcome", "9": "total_bookings",
        "10": "rebooked", "11A": "why_again", "11B": "why_not", "12": "expectation", "13": "other_needs", "14": "turned_to", "15": "thinks", "16": "would_help", "17": "open_text"}
WHY_NOT = {"did not need any home service": "no_need_in_window", "local provider": "used_local_provider", "did not think of urban company": "forgot_or_did_not_think_of_uc",
           "not sure urban company covered": "unsure_uc_covers_need", "left me unsure or unhappy": "earlier_booking_unsatisfying"}
WOULD_HELP = {"which service my home needs and when": "did_not_know_service_due", "which service or professional suits": "unsure_uc_covers_need", "reminder when a service is due": "did_not_know_service_due"}


def load():
    for p in (Path("data/survey/responses.csv"), Path("data/survey/responses.xlsx")):
        if p.exists():
            df = pd.read_csv(p) if p.suffix == ".csv" else pd.read_excel(p)
            break
    else: return None
    ren = {}
    for c in df.columns:
        m = re.match(r"^\s*(\d+[AB]?)\.", str(c)); ren[c] = KEYS.get(m.group(1)) if m else ("ts" if "timestamp" in str(c).lower() else None)
    df = df.rename(columns=ren); missing = [k for k in KEYS.values() if k not in df.columns]
    if missing: raise ValueError(f"survey columns not found for: {missing}; check the question numbers in the header")
    return df[["ts"] + list(KEYS.values())].fillna("")


def split(v): return [y.strip() for y in re.split(r",\s*(?=[A-Z])", str(v)) if y.strip()]


def counts(col, sub):
    c = {}
    for v in sub[col]:
        for x in split(v): c[x] = c.get(x, 0) + 1
    return dict(sorted(c.items(), key=lambda kv: -kv[1]))


def summarise(df, mincell=5):
    """Small-sample summary: counts are always shown, shares only for groups of at least `mincell`."""
    never = df["used_6m"].astype(str).str.contains("never", case=False)
    d = df[df["used_6m"].astype(str).str.startswith("Yes")].copy()
    d["r"] = d["rebooked"].astype(str).str.startswith("Yes").map({True: "yes", False: ""})
    d.loc[d["rebooked"].astype(str).str.startswith("No"), "r"] = "no"; d.loc[d["rebooked"].astype(str).str.startswith("Not"), "r"] = "not_sure"
    ret, non = d[d["r"] == "yes"], d[d["r"] == "no"]
    why_not = counts("why_not", d[d["r"].isin(["no", "not_sure"])]); why_again = counts("why_again", ret)
    mapped = {}
    for k, v in why_not.items():
        for pat, code in WHY_NOT.items():
            if pat in k.lower(): mapped[code] = mapped.get(code, 0) + v
    mapped_help = {}
    for k, v in counts("would_help", d).items():
        for pat, code in WOULD_HELP.items():
            if pat in k.lower(): mapped_help[code] = mapped_help.get(code, 0) + v
    out = {"n_responses": int(len(df)), "n_never_used": int(never.sum()), "n_customers": int(len(d)), "n_customers_last_6m": int(d["used_6m"].str.contains("last 6").sum()),
           "rebooked_yes": int(len(ret)), "rebooked_no": int(len(non)), "rebooked_not_sure": int((d["r"] == "not_sure").sum()),
           "why_again": why_again, "why_not": why_not, "why_not_as_codes": mapped, "would_help_as_codes": mapped_help,
           "everything_went_well": int(d["outcome"].astype(str).str.startswith("Everything went well").sum()),
           "expectation": counts("expectation", d), "turned_to": counts("turned_to", d), "thinks": counts("thinks", d), "would_help": counts("would_help", d), "segments": {}}
    for col in ["need_decision", "category", "found", "total_bookings", "thinks", "household", "city", "home", "turned_to"]:
        out["segments"][col] = {}
        for v, g in d.groupby(col):
            if v == "": continue
            yes, no = int((g["r"] == "yes").sum()), int((g["r"] == "no").sum()); n = yes + no
            out["segments"][col][v] = {"customers": int(len(g)), "rebooked_yes": yes, "rebooked_no": no, "not_sure": int((g["r"] == "not_sure").sum()),
                                       "rebooked_share": round(yes / n, 3) if n >= mincell else None}
    return out


def fetch(cfg, limit=None, log=print):
    df = load()
    if df is None: log("survey: save the responses as data/survey/responses.csv (or .xlsx) first"); return []
    Path("data/extracted").mkdir(parents=True, exist_ok=True); df.to_csv("data/survey/survey_clean.csv", index=False)
    Path("data/extracted/survey_summary.json").write_text(json.dumps(summarise(df), indent=1))
    out = []
    for i, r in df.iterrows():
        t = str(r["open_text"]).strip()
        if len(t.split()) >= 4:
            out.append(make_doc("survey", f"row{i}", t, source_type="survey_answer", layer="survey", channel="google-form", date=str(r["ts"]), language="en",
                                title=f"{r['category']} | rebooked: {r['rebooked']}"))
    log(f"survey: {len(df)} responses ({int(df['used_6m'].astype(str).str.startswith('Yes').sum())} customers); wrote data/extracted/survey_summary.json")
    return out
