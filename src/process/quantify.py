import json, math
import pandas as pd
from .common import cfg, load_extractions, RET, NONRET, EXT


def wilson(k, n, z=1.96):
    if n <= 0: return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    c, a = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0, (c - a) / d), min(1, (c + a) / d)


def rel_risk(a, b, c, d):
    if min(a, c) == 0 or (a + b) == 0 or (c + d) == 0: return None
    rr = (a / (a + b)) / (c / (c + d)); se = math.sqrt(1 / a - 1 / (a + b) + 1 / c - 1 / (c + d)); z = math.log(rr) / se
    return rr, math.exp(math.log(rr) - 1.96 * se), math.exp(math.log(rr) + 1.96 * se), math.erfc(abs(z) / math.sqrt(2))


def bh(ps):
    m, order = len(ps), sorted(range(len(ps)), key=lambda i: ps[i]); adj, prev = [0] * m, 1.0
    for rank, i in reversed(list(enumerate(order, 1))):
        prev = min(prev, ps[i] * m / rank); adj[i] = prev
    return adj


def weighted_share(sub, code):
    """Share of Play Store reviews citing the reason, re-weighted to the app's real star mix."""
    ps = sub[sub["source"] == "playstore"]
    if len(ps) < 10: return None
    w = ps["weight"].astype(float); x = ps["reasons"].map(lambda r: code in r).astype(float)
    p = float((w * x).sum() / w.sum()); neff = float(w.sum() ** 2 / (w ** 2).sum()); lo, hi = wilson(p * neff, neff)
    return {"share": p, "lo": lo, "hi": hi, "n_eff": neff}


def reason_table(sub, pri, direction):
    codes = sorted({c for r in sub["reasons"] for c in r if pri.get(c, {}).get("direction", "barrier") == direction})
    n = int((sub["reasons"].map(lambda r: any(pri.get(c, {}).get("direction", "barrier") == direction for c in r))).sum()); out = []
    for c in codes:
        s = sub[sub["reasons"].map(lambda r: c in r)]; lo, hi = wilson(len(s), n)
        out.append({"code": c, "label": pri.get(c, {}).get("label", c.replace("NEW:", "").replace("_", " ").capitalize()), "n": len(s), "share": len(s) / max(1, n), "lo": lo, "hi": hi,
                    "n_sources": int(s["source"].nunique()), "mean_severity": float(s["severity"].mean()), "play_reweighted": weighted_share(sub, c)})
    return sorted(out, key=lambda x: -x["n"]), n


def run(df=None):
    cf = cfg(); pri, mc = cf["scoring"]["priors"], cf["scoring"]["min_cell"]
    df = load_extractions() if df is None else df
    pub = df[df["layer"] == "consumer"]
    ret, non = pub[pub["rebook_status"].isin(RET)], pub[pub["rebook_status"].isin(NONRET)]
    barriers, n_b = reason_table(non, pri, "barrier"); drivers, n_d = reason_table(ret, pri, "driver")
    tone = {s: g["tone"].value_counts().to_dict() for s, g in pub.groupby("source")}
    status_by_tone = {t: g["rebook_status"].value_counts().to_dict() for t, g in pub.groupby("tone")}
    both = pd.concat([ret.assign(_n=0), non.assign(_n=1)])
    feats = {"reactive_need": both["need_style"] == "reactive", "planned_need": both["need_style"] == "planned", "used_an_alternative": both["alternatives"].map(len) > 0,
             "expected_a_reminder": both["expectation"].map(lambda e: "reminder_when_due" in e), "had_a_problem_with_booking": both["booking_outcome"].isin(["problem_fixed", "problem_unresolved", "small_issues"]),
             "found_via_people_they_know": both["discovery_channel"].isin(["friend_family", "neighbour_society"])}
    cvd = []
    for k, m in feats.items():
        a, b, c, d = int(((both["_n"] == 1) & m).sum()), int(((both["_n"] == 0) & m).sum()), int(((both["_n"] == 1) & ~m).sum()), int(((both["_n"] == 0) & ~m).sum())
        r = rel_risk(a, b, c, d)
        cvd.append({"feature": k, "exposed_not_rebooked": a, "exposed_rebooked": b, "unexposed_not_rebooked": c, "unexposed_rebooked": d,
                    "rr": r[0] if r else None, "ci_lo": r[1] if r else None, "ci_hi": r[2] if r else None, "p": r[3] if r else None})
    ps = [x["p"] for x in cvd if x["p"] is not None]; adj = iter(bh(ps)) if ps else iter([])
    for x in cvd: x["p_bh"] = next(adj) if x["p"] is not None else None
    seg = {}
    for f in ["service_category", "city", "household_type", "discovery_channel"]:
        seg[f] = {}; known = pub[pub[f].notna() & (pub[f] != "unknown") & pub["rebook_status"].isin(RET | NONRET)]
        for v, g in known.groupby(f):
            n = len(g); seg[f][v] = {"n": int(n), "masked": n < mc, "not_rebooked_share": None if n < mc else round(float(g["rebook_status"].isin(NONRET).mean()), 3)}
        seg[f]["_coverage"] = round(len(known) / max(1, len(pub)), 3)
    q = {"n_docs": int(len(pub)), "n_returners": int(len(ret)), "n_non_returners": int(len(non)), "n_non_returners_with_barrier": n_b, "n_returners_with_driver": n_d,
         "status_coverage": round((len(ret) + len(non)) / max(1, len(pub)), 3), "barriers": barriers, "drivers": drivers, "tone_by_source": tone, "rebook_status_by_tone": status_by_tone,
         "returners_vs_non_returners": cvd, "segments": seg,
         "note": "Associations in public conversations, not cause. Silent non-returners leave no trace and are covered by the survey and interviews."}
    EXT.mkdir(parents=True, exist_ok=True); (EXT / "quant.json").write_text(json.dumps(q, indent=1, default=float)); return q
