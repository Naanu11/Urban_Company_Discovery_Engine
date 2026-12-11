"""Structured extraction. Backends: rules (keyword baseline), gemini, anthropic, manual (copy-paste into a chatbot)."""
import json, os, re, time
from pathlib import Path
import pandas as pd, requests
from .common import cfg, norm, read_jsonl, EXT

SYSTEM = Path("prompts/extraction.md").read_text() if Path("prompts/extraction.md").exists() else ""
DEFAULTS = {"service_category": "unknown", "city": "unknown", "household_type": "unknown", "discovery_channel": "unknown", "need_style": "unknown",
            "booking_outcome": "unknown", "rebook_status": "unknown", "reasons": [], "expectation_after_service": [], "alternatives_used": [],
            "tone": "neutral", "mentions_instahelp": False, "severity": 1, "confidence": 0.5}


def parse(txt):
    t = re.sub(r"^```(?:json)?|```$", "", txt.strip(), flags=re.M).strip()
    m = re.search(r"[\[{].*[\]}]", t, flags=re.S)
    return json.loads(m.group(0) if m else t)


def grounded(q, text): return bool(q) and norm(q) in norm(text)


def validate(e, text):
    """Fill defaults; drop any finding whose quote is not found word for word in the source text."""
    bad, codes = [], set(cfg()["scoring"]["priors"])
    for k, v in DEFAULTS.items(): e.setdefault(k, v)
    for k in ("reasons", "expectation_after_service", "alternatives_used"):
        keep = []
        for x in e.get(k) or []:
            if grounded(x.get("quote"), text): keep.append(x)
            else: bad.append(f"{k}:{x.get('code') or x.get('value') or x.get('type')}")
        e[k] = keep
    for x in e["reasons"]:
        if x.get("code") not in codes and not str(x.get("code")).startswith("NEW:"): x["code"] = "NEW:" + str(x.get("code"))
    if e["rebook_status"] != "unknown" and not grounded(e.get("rebook_evidence"), text):
        bad.append("rebook_status"); e["rebook_status"] = "unknown"
    u = e.get("unmet_need")
    if isinstance(u, dict) and u.get("statement") and not grounded(u.get("quote"), text): bad.append("unmet_need"); e["unmet_need"] = None
    try: e["severity"] = max(1, min(5, int(e["severity"])))
    except Exception: e["severity"] = 1
    return e, bad


def sentences(t): return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", t) if s.strip()]
def find_quote(text, pat):
    for s in sentences(text):
        if re.search(pat, s, re.I): return s[:300]
    return None

R = {"no_need_in_window": r"(didn'?t|did not|don'?t|no) (really )?need|no requirement|nothing (to|needed)",
     "did_not_know_service_due": r"(didn'?t|did not) (know|realise|realize) .{0,30}(due|needed|time)|when (to|should i) (service|clean|get)",
     "forgot_or_did_not_think_of_uc": r"forgot|(didn'?t|did not) (think|remember)|slipped my mind",
     "unsure_uc_covers_need": r"(not sure|didn'?t know) (if|whether|that) .{0,40}(urban|uc|offer|provide)|do(es)? (urban company|uc) (do|provide|offer)",
     "used_local_provider": r"local (guy|plumber|electrician|technician|provider|parlou?r|salon|maid)|neighbou?r|society (group|whatsapp)|my (guy|plumber|electrician|technician)|cheaper (locally|outside)|called (a )?local",
     "trust_in_unfamiliar_professional": r"(don'?t|do not) trust|unverified|different (person|professional)|every time (a )?different|stranger",
     "earlier_booking_unsatisfying": r"\b(bad|poor|worst|terrible|unprofessional|late|rude|damage\w*|half[- ]?done|not (clean|done)|no[- ]?show|cancel(l?ed)?)\b",
     "price_felt_high": r"expensive|costly|overpriced|price(s)? (hike|increase|high)|surge|too much",
     "booking_friction": r"(app|booking).{0,30}(crash|bug|glitch|slow|confus|difficult|hard)|can'?t (find|book|reschedule)|slots? (not|unavailable)|\botp\b|payment (failed|issue)",
     "booked_again_good_experience": r"(booked|using|use) (again|regularly)|second time|third time|always (book|use)|repeat|regular customer|loyal",
     "booked_again_easy": r"(easy|convenient|hassle[- ]?free|quick) to book|so easy|one tap",
     "booked_again_reminder_or_planned": r"(every|each) (month|year|summer|quarter)|monthly|yearly|annual|before (summer|diwali)|reminder"}
CAT = {"cleaning": r"clean|sofa|carpet|bathroom|kitchen|housekeeping|\bmaid\b", "ac_appliance": r"\bac\b|air conditioner|fridge|washing machine|water purifier|\bro\b|geyser|appliance",
       "salon": r"salon|facial|waxing|haircut|massage|beauty|manicure|pedicure", "handyman": r"plumb|electric|carpent|drill|\btap\b|leak", "pest_paint": r"pest|cockroach|termite|paint|wall panel"}
CITY = r"(bengaluru|bangalore|delhi|gurgaon|gurugram|noida|mumbai|thane|navi mumbai|hyderabad|chennai|pune|kolkata|ahmedabad|jaipur)"


def rules_extract(text, row):
    has = lambda p: re.search(p, text, re.I)
    quote = lambda p: find_quote(text, p)
    pick = lambda d: next((k for k, p in d.items() if has(p)), "unknown")
    status = ("did_not_rebook" if has(r"never again|won'?t (book|use)|stopped (using|booking)|uninstall|switch(ed)? to|did not book again|didn'?t book again") else
              "rebooked_same" if has(r"(booked|use[d]?|using) (it |them |uc |urban company )?(again|regularly)|second time|third time|multiple times|repeat customer|always (book|use)") else
              "considering" if has(r"thinking (of|about)|should i") else "unknown")
    ev = quote(r"never again|won'?t (book|use)|stopped (using|booking)|uninstall|switch(ed)? to|book(ed)? again|didn'?t book again|second time|third time|multiple times|repeat customer|always (book|use)|regularly|thinking (of|about)|should i") if status != "unknown" else None
    reasons = [{"code": c, "quote": quote(p)} for c, p in R.items() if quote(p)]
    exp = [{"value": v, "quote": quote(p)} for v, p in {"follow_up_check": r"follow[- ]?up|check(ed)? on", "reminder_when_due": r"reminder", "suggestions": r"suggest|recommend",
                                                       "easy_help": r"warranty|redo|come back|callback"}.items() if quote(p)]
    alt = [{"type": t, "quote": quote(p)} for t, p in {"local_provider": r"local (guy|plumber|electrician|technician|provider|parlou?r|salon)", "neighbour_society": r"neighbou?r|society (group|whatsapp)|whatsapp group",
                                                       "family_friend": r"(my )?(friend|brother|father|cousin|relative) (arranged|called|got|suggested)", "search_other_app": r"justdial|yes ?madam|sulekha|google(d)?|other app", "diy": r"myself|diy|on my own"}.items() if quote(p)]
    rating = row.get("rating"); neg = has(r"\b(bad|worst|terrible|rude|scam|fraud|waste)\b")
    return {"service_category": pick(CAT), "city": (has(CITY).group(1).title() if has(CITY) else "unknown"),
            "household_type": "family_kids" if has(r"kids?|child|baby|toddler") else "joint" if has(r"parents|in-laws") else "flatmates" if has(r"flatmate|roommate") else "alone" if has(r"live alone|bachelor") else "unknown",
            "discovery_channel": "friend_family" if has(r"recommended by|suggested by .{0,15}(friend|colleague|family)") else "neighbour_society" if has(r"neighbou?r|society") else "search" if has(r"google|searched") else "ad_social" if has(r"\bad\b|instagram|youtube") else "unknown",
            "need_style": "planned" if has(r"every (month|year)|regular|monthly|yearly|schedule") else "reactive" if has(r"urgent|suddenly|emergency|broke|leak") else "unknown",
            "booking_outcome": "problem_unresolved" if has(r"not resolved|no resolution|still not") else "small_issues" if has(r"small issue|minor") else "went_well" if has(r"went well|great job|very good|excellent") else "unknown",
            "rebook_status": status, "rebook_evidence": ev, "reasons": reasons[:4], "expectation_after_service": exp[:2], "alternatives_used": alt[:2], "unmet_need": None,
            "tone": "negative" if (neg or (rating == rating and rating is not None and float(rating) <= 2)) else "positive" if has(r"\b(great|excellent|good|love|happy)\b") else "neutral",
            "mentions_instahelp": bool(has(r"insta ?help")), "severity": min(5, 2 + (1 if neg else 0) + (1 if status == "did_not_rebook" else 0)), "confidence": 0.4}


def build_input(row):
    return f"Source: {row['source']}. Rating: {row.get('rating')}. Title: {row.get('title') or ''}\nText: {str(row['text'])[:1500]}"


def call_gemini(c, user, temp):
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{c['gemini_model']}:generateContent", params={"key": os.environ["GEMINI_API_KEY"]}, timeout=90,
        json={"systemInstruction": {"parts": [{"text": SYSTEM}]}, "contents": [{"parts": [{"text": user}]}], "generationConfig": {"temperature": temp, "responseMimeType": "application/json"}})
    r.raise_for_status(); return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def call_anthropic(c, user, temp):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
        json={"model": c["anthropic_model"], "max_tokens": 1500, "temperature": temp, "system": SYSTEM, "messages": [{"role": "user", "content": user}]})
    r.raise_for_status(); return r.json()["content"][0]["text"]


def sample_docs(c, only_ids=None):
    docs = pd.read_csv("data/clean/docs.csv"); docs = docs[docs["layer"] == "consumer"]
    if only_ids is not None: return docs[docs["doc_id"].isin(only_ids)]
    # balance across tone so complaints do not crowd out praise
    per = max(1, c["per_source_cap"] // 3)
    docs = docs.sort_values("relevance_tier").groupby(["source", "tone"], group_keys=True).head(per)
    return docs.head(c["max_docs"])


def run(only_ids=None, out_name="extractions.jsonl", temperature=None, log=print):
    c = cfg()["extraction"]; EXT.mkdir(parents=True, exist_ok=True)
    out = EXT / out_name; done = {(r["doc_id"], r["prompt_version"]) for r in read_jsonl(out)}
    backend, temp = c["backend"], c["temperature"] if temperature is None else temperature
    if backend == "manual": return manual_export(c, only_ids, done, log)
    n = 0
    for _, row in sample_docs(c, only_ids).iterrows():
        if (row["doc_id"], c["prompt_version"]) in done: continue
        text = str(row["text"])
        try:
            e = rules_extract(text, row) if backend == "rules" else parse((call_gemini if backend == "gemini" else call_anthropic)(c, build_input(row), temp))
            e = e[0] if isinstance(e, list) else e
        except Exception as ex:
            log(f"skip {row['doc_id']}: {ex}"); time.sleep(c["sleep_seconds"]); continue
        e, bad = validate(e, text)
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps({"doc_id": row["doc_id"], "prompt_version": c["prompt_version"], "backend": backend, "model": c.get(f"{backend}_model", "rules"),
                                "temperature": temp, "extraction": e, "ungrounded": bad}, ensure_ascii=False) + "\n")
        n += 1
        if backend != "rules": time.sleep(c["sleep_seconds"])
    log(f"extracted {n} new documents -> {out}")


def manual_export(c, only_ids, done, log):
    d = EXT / "manual"; d.mkdir(parents=True, exist_ok=True)
    docs = [r for _, r in sample_docs(c, only_ids).iterrows() if (r["doc_id"], c["prompt_version"]) not in done]; size = c["manual_batch_size"]
    for i in range(0, len(docs), size):
        items = [{"doc_id": r["doc_id"], "text": build_input(r)} for r in docs[i:i + size]]
        (d / f"batch_{i // size + 1:03d}.md").write_text(SYSTEM + "\n\nYou will receive a JSON list of documents. Return ONLY a JSON list with one object per document, each being the extraction JSON above plus the field \"doc_id\" copied from the input.\n\nDOCUMENTS:\n" + json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"wrote {(len(docs) + size - 1) // size} prompt files to {d}. Paste each into Claude/Gemini, save the reply as batch_NNN.json next to it, then run: python run_pipeline.py import-manual")


def manual_import(log=print):
    c = cfg()["extraction"]; docs = pd.read_csv("data/clean/docs.csv").set_index("doc_id")
    out = EXT / "extractions.jsonl"; done = {(r["doc_id"], r["prompt_version"]) for r in read_jsonl(out)}; n = 0
    for f in sorted((EXT / "manual").glob("batch_*.json")):
        try: items = parse(f.read_text(encoding="utf-8"))
        except Exception as ex: log(f"{f.name}: cannot parse ({ex})"); continue
        for e in items if isinstance(items, list) else [items]:
            d = e.pop("doc_id", None)
            if d not in docs.index or (d, c["prompt_version"]) in done: continue
            e, bad = validate(e, str(docs.loc[d, "text"]))
            with open(out, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"doc_id": d, "prompt_version": c["prompt_version"], "backend": "manual", "model": "chatbot", "temperature": None, "extraction": e, "ungrounded": bad}, ensure_ascii=False) + "\n")
            n += 1
    log(f"imported {n} extractions")
