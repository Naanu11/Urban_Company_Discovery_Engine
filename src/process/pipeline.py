import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from .clean import clean
from .relevance import apply

KEEP = ["core", "related", "company"]


def play_weights(df):
    """Weight Play Store reviews so the sample matches the app's real star mix (we collected equal numbers per star)."""
    df["weight"] = 1.0
    mp = Path("data/raw/playstore_meta.json")
    if not mp.exists(): return df
    hist = next(iter(json.loads(mp.read_text()).values())).get("histogram")
    if not hist: return df
    true = [h / sum(hist) for h in hist]
    ps = df[(df["source"] == "playstore") & (df["drop_reason"] == "")]
    if not len(ps): return df
    sample = ps["rating"].value_counts(normalize=True)
    for star in range(1, 6):
        if star in sample.index and sample[star] > 0:
            df.loc[(df["source"] == "playstore") & (df["rating"] == star), "weight"] = true[star - 1] / sample[star]
    return df


def run(docs: list, errors: dict, out_dir="data"):
    out = Path(out_dir); (out / "clean").mkdir(parents=True, exist_ok=True); (out / "extracted").mkdir(exist_ok=True)
    df, f = clean(pd.DataFrame(docs)); df = apply(df); df = play_weights(df)
    keep = df[df["relevance_tier"].isin(KEEP)]
    funnel = [["Fetched", f["fetched"]], ["De-duplicated", f["after_dedupe"]], ["Language OK", f["quality_ok"]], ["Relevant", len(keep)]]
    rep = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "errors": errors, "sources": {}, "instahelp_excluded": int((df["relevance_tier"] == "instahelp_excluded").sum())}
    for s, g in df.groupby("source"):
        d = pd.to_datetime(g["date"], errors="coerce", utc=True); k = g[g["relevance_tier"].isin(KEEP)]
        rep["sources"][s] = {"layer": g["layer"].iloc[0], "fetched": len(g), "relevant": len(k), "core": int((g["relevance_tier"] == "core").sum()),
                             "date_min": str(d.min())[:10], "date_max": str(d.max())[:10], "tone": k["tone"].value_counts().to_dict()}
    df.to_csv(out / "clean" / "docs_all.csv", index=False, encoding="utf-8-sig")
    keep.to_csv(out / "clean" / "docs.csv", index=False, encoding="utf-8-sig")
    qa = keep.sample(frac=1, random_state=1).groupby("source").head(40)
    qa[["doc_id", "source", "layer", "relevance_tier", "tone", "text", "url"]].to_csv(out / "clean" / "relevance_qa_sample.csv", index=False, encoding="utf-8-sig")
    (out / "extracted" / "funnel.json").write_text(json.dumps(funnel)); (out / "extracted" / "ingest_report.json").write_text(json.dumps(rep, indent=1))
    return df, funnel, rep
