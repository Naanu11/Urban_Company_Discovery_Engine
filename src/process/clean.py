import html, re, unicodedata
import pandas as pd

PII = [(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]"), (r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{9}(?!\d)", "[PHONE]"),
       (r"\b[A-Z]{5}\d{4}[A-Z]\b", "[PAN]"), (r"(?<!\d)\d{4}\s?\d{4}\s?\d{4}(?!\d)", "[AADHAAR]"),
       (r"(?i)(a/?c|account)\s*(no\.?|number)?\s*:?\s*\d{9,18}", "[ACCOUNT]")]
SPAM = re.compile(r"(?i)(?:t\.me/|telegram\s*(?:group|channel)|whatsapp\s*group|dm for|refer(?:ral)? code|use my code|"
                  r"join (?:my|our) (?:group|channel)|guaranteed returns?|sure.?shot|paid (?:tips|calls)|free tips)")


def normalise(t: str) -> str:
    t = html.unescape(unicodedata.normalize("NFKC", t or ""))
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def redact(t: str) -> str:
    for pat, tag in PII: t = re.sub(pat, tag, t)
    return t


def language(t: str) -> str:
    letters = [c for c in t if c.isalpha()]
    if not letters: return "other"
    dev = sum("\u0900" <= c <= "\u097f" for c in letters) / len(letters)
    lat = sum(c.isascii() for c in letters) / len(letters)
    return "hi" if dev > 0.3 else "en" if lat > 0.7 else "other"      # "en" includes romanised Hinglish


def _key(t): return re.sub(r"[^a-z0-9\u0900-\u097f ]", "", t.lower())


def near_duplicates(texts, threshold=0.85, perms=16, band=4):
    """MinHash banding on 3-word shingles. Returns indices to drop (later copies of earlier docs)."""
    sigs, shingles = {}, {}
    for i, t in enumerate(texts):
        w = _key(t).split()
        if len(w) < 8: continue
        s = {" ".join(w[j:j + 3]) for j in range(len(w) - 2)}
        shingles[i] = s
        sigs[i] = [min(hash((p, x)) for x in s) for p in range(perms)]
    buckets, drop = {}, set()
    for i, sg in sigs.items():
        for b in range(0, perms, band):
            buckets.setdefault((b, tuple(sg[b:b + band])), []).append(i)
    for idx in buckets.values():
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]
                if j in drop: continue
                inter = len(shingles[i] & shingles[j]); union = len(shingles[i] | shingles[j])
                if union and inter / union >= threshold: drop.add(j)
    return drop


def clean(df: pd.DataFrame):
    """Returns (df with drop_reason column, funnel counts). Rows are never deleted, only labelled."""
    df = df.copy()
    df["text"] = df["text"].fillna("").map(normalise).map(redact)
    df["drop_reason"] = ""
    fetched = len(df)
    # 1) duplicates (exact, then near)
    k = df["text"].map(_key)
    df.loc[k.duplicated() & (k != ""), "drop_reason"] = "duplicate"
    live = df[df["drop_reason"] == ""]
    for pos in near_duplicates(live["text"].tolist()):
        df.loc[live.index[pos], "drop_reason"] = "near_duplicate"
    after_dedupe = int((df["drop_reason"] == "").sum())
    # 2) quality: language, length, spam, staff replies
    live = df["drop_reason"] == ""
    df["language"] = df["text"].map(language)
    n = df["text"].str.split().str.len()
    df.loc[live & (df["language"] == "other"), "drop_reason"] = "language"
    live = df["drop_reason"] == ""
    df.loc[live & (n < 4), "drop_reason"] = "too_short"
    live = df["drop_reason"] == ""
    df.loc[live & df["text"].str.contains(SPAM), "drop_reason"] = "spam_or_promo"
    live = df["drop_reason"] == ""
    df.loc[live & (df["author_role"] == "staff"), "drop_reason"] = "staff_reply"   # company voice, not customer voice
    quality_ok = int((df["drop_reason"] == "").sum())
    return df, {"fetched": fetched, "after_dedupe": after_dedupe, "quality_ok": quality_ok}
