"""Optional: public review datasets (for example Kaggle or Hugging Face) saved as CSV in data/datasets/.
Only use a dataset whose licence allows it, and put the licence note in <dataset>.license.txt next to it."""
import glob
from pathlib import Path
import pandas as pd
from .schema import make_doc

PICK = {"text": ["content", "review", "text", "reviewText", "body"], "rating": ["score", "rating", "stars"], "date": ["at", "date", "reviewDate", "created"]}


def fetch(cfg, limit=None, log=print):
    out = []
    for f in sorted(glob.glob("data/datasets/*.csv")):
        if not Path(f).with_suffix(".license.txt").exists():
            log(f"datasets: {Path(f).name} skipped, add {Path(f).stem}.license.txt recording the licence"); continue
        df = pd.read_csv(f); col = {k: next((c for c in v if c in df.columns), None) for k, v in PICK.items()}
        if not col["text"]: log(f"datasets: {Path(f).name} has no review text column"); continue
        for i, r in df.iterrows():
            t = str(r[col["text"]] or "").strip()
            if not t: continue
            d = pd.to_datetime(r[col["date"]], errors="coerce") if col["date"] else None
            out.append(make_doc(f"dataset_{Path(f).stem}", f"{Path(f).name}:{i}", t, source_type="review", rating=(r[col["rating"]] if col["rating"] else None),
                                date=d.isoformat() if d is not None and pd.notna(d) else None, url=Path(f).name, language="en"))
        log(f"datasets: {Path(f).name} -> {len(df)} rows")
    return out
