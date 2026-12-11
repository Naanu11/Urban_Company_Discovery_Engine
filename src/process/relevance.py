import re
import pandas as pd

rx = lambda s: re.compile(s, re.I)
UC = rx(r"urban ?company|urban ?clap|\buc (pro|pros|partner|partners|app|professional|professionals)\b")
SERVICE = rx(r"home services?|deep clean\w*|bathroom clean\w*|kitchen clean\w*|sofa|carpet|\bac (service|repair|gas|servicing)|air conditioner|plumb\w*|electrician|carpent\w*|pest control|cockroach\w*|termite\w*|salon|facial|waxing|massage|manicure|pedicure|haircut|painting|appliance|geyser|washing machine|water purifier|housekeeping|cleaning|\bmaid\b")
INSTA = rx(r"insta ?help|15[- ]?min(ute)?s? (maid|help|housekeeping|service)|quick housekeeping")
REBOOK = rx(r"book(ed|ing)? (again|another|multiple|repeatedly)|(second|third|fourth|many|several) times?|repeat (customer|booking)|regular(ly)?|every (month|year|week|quarter)|never again|won'?t (book|use)|stopped (using|booking)|switch(ed)? to|uninstall|still use|keep using|going forward|next time")
ALT = rx(r"local (guy|plumber|electrician|technician|provider|parlou?r|salon|maid)|neighbou?r|society (group|whatsapp)|whatsapp group|my (maid|guy|plumber|electrician|technician)|cheaper (outside|locally)|justdial|yes ?madam|sulekha|nearby")
PERSONAL = rx(r"\b(i|we|my) (booked|used|tried|called|hired|had|ordered)\b|my experience|our experience")
NEG = rx(r"\b(bad|worst|poor|terrible|late|rude|scam|fraud|cheat\w*|waste|disappoint\w*|unprofessional|damage\w*|overpriced|expensive|never again|pathetic|horrible|cancel(l?ed)?|refund|no[- ]?show)\b")
POS = rx(r"\b(good|great|excellent|best|amazing|love\w*|happy|satisf\w*|professional|punctual|recommend\w*|easy|convenient|thank\w*|perfect|smooth)\b")
COMP = rx(r"repeat|retention|cohort|transacting|frequency|categor(y|ies)|net transaction|ntv|share of|new customers?|existing customers?|insta ?help|membership|customer")


def tone(rating, t):
    try:
        r = float(rating)
        if r == r: return "negative" if r <= 2 else "neutral" if r == 3 else "positive"
    except (TypeError, ValueError): pass
    n, p = len(NEG.findall(t)), len(POS.findall(t))
    return "negative" if n > p else "positive" if p > n else "neutral"


def tag(row) -> pd.Series:
    t = f"{row.get('title') or ''} {row['text']}"
    layer, src = row.get("layer"), row["source"]
    insta = bool(INSTA.search(t)); other = bool(SERVICE.search(INSTA.sub(" ", t)))
    if layer == "company": tier = "company" if COMP.search(t) and len(t.split()) >= 30 else "off"
    elif layer == "survey": tier = "core"
    else:
        name, app = bool(UC.search(t)), src in ("playstore", "appstore")
        sv, rb, alt = bool(SERVICE.search(t)), bool(REBOOK.search(t)), bool(ALT.search(t))
        if insta and not other and not name and not app: tier = "instahelp_excluded"
        elif app: tier = "core" if (rb or alt or sv) else "related"
        elif name and (rb or alt or sv): tier = "core"
        elif name: tier = "related"
        elif sv and (rb or alt or PERSONAL.search(t)): tier = "related"
        else: tier = "off"
    return pd.Series({"relevance_tier": tier, "tone": tone(row.get("rating"), t), "instahelp_flag": insta})


def apply(df: pd.DataFrame) -> pd.DataFrame:
    live = df["drop_reason"] == ""
    out = df.join(df[live].apply(tag, axis=1))
    out["relevance_tier"] = out["relevance_tier"].fillna("dropped")
    return out
