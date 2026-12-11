import json
from .common import cfg, load_extractions, EXT

DEFS = {"no_need_in_window": "No home need came up in the first months.", "did_not_know_service_due": "The customer did not realise another service was due.",
        "forgot_or_did_not_think_of_uc": "The need came up but they did not think of Urban Company.", "unsure_uc_covers_need": "Unsure Urban Company offers this service or suits this need.",
        "used_local_provider": "Used a local provider, neighbour or someone they know.", "trust_in_unfamiliar_professional": "Hesitant about an unfamiliar professional.",
        "earlier_booking_unsatisfying": "The earlier booking left them unsure or unhappy.", "price_felt_high": "Price felt high (outside what a customer-side feature can change).",
        "booking_friction": "Booking or rescheduling felt hard or confusing.", "booked_again_good_experience": "The first job went well, so they trusted it again.",
        "booked_again_easy": "Booking was easy.", "booked_again_reminder_or_planned": "A planned or regular need brought them back.", "other": "Other reasons."}


def run(df=None):
    pri = cfg()["scoring"]["priors"]; df = load_extractions() if df is None else df; df = df[df["layer"] == "consumer"]
    out = []
    for code in sorted({c for r in df["reasons"] for c in r}):
        sub = df[df["reasons"].map(lambda r: code in r)]
        qs = sorted(({"text": r["reason_quotes"].get(code), "source": r["source"], "stage": r["rebook_status"], "url": r["url"]} for _, r in sub.iterrows() if r["reason_quotes"].get(code)), key=lambda q: len(q["text"]))[:3]
        out.append({"theme_id": code, "label": pri.get(code, {}).get("label", code.replace("NEW:", "").replace("_", " ").capitalize()), "direction": pri.get(code, {}).get("direction", "barrier"),
                    "definition": DEFS.get(code, "Newly discovered label proposed by the extractor; review before use."), "n_docs": len(sub), "source_dist": sub["source"].value_counts().to_dict(),
                    "category_dist": sub["service_category"].value_counts().to_dict(), "origin": "Discovered" if code.startswith("NEW:") else "Codebook", "stability": "Not assessed (no clustering run)", "top_quotes": qs})
    out.sort(key=lambda t: -t["n_docs"]); (EXT / "themes.json").write_text(json.dumps(out, indent=1)); return out
