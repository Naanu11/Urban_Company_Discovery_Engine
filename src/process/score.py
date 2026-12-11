import json
from .common import cfg, EXT


def survey_support():
    p = EXT / "survey_summary.json"
    if not p.exists(): return {}, {}
    s = json.loads(p.read_text()); return s.get("why_not_as_codes", {}), s.get("would_help_as_codes", {})


def components(r, pri, mx, sup=0):
    p = pri.get(r["code"], pri["other"])
    return {"reach": 100 * r["share"] / mx, "severity": (r["mean_severity"] - 1) / 4 * 100, "proximity": p["proximity"], "addressability": p["addressability"],
            "evidence": 100 * min(1, r["n"] / 30) * (0.5 + 0.5 * min(1, (r["n_sources"] + (1 if sup else 0)) / 3))}


def run(q):
    sc = cfg()["scoring"]; pri, W, k = sc["priors"], sc["weights"], sc["top_k"]; rs = q["barriers"]
    if not rs: return []
    mx = max(r["share"] for r in rs) or 1; wn, wh = survey_support(); sup = {c: wn.get(c, 0) + wh.get(c, 0) for c in set(wn) | set(wh)}
    comp = {r["code"]: components(r, pri, mx, sup.get(r["code"], 0)) for r in rs}
    total = lambda c, w: sum(c[x] * w[x] for x in w)
    ranks = [{c: i + 1 for i, c in enumerate(sorted(comp, key=lambda c: -total(comp[c], w)))} for w in sc["sensitivity"]]
    out = []
    for r in rs:
        c, p = comp[r["code"]], pri.get(r["code"], pri["other"])
        out.append({"code": r["code"], "title": p.get("label", r["label"]), "stage": p["stage"], "score": round(total(c, W), 1), **{x: round(c[x], 1) for x in c}, "n": r["n"], "share": r["share"],
                    "ci": [r["lo"], r["hi"]], "rank_by_weighting": [rk[r["code"]] for rk in ranks], "robust": sum(1 for rk in ranks if rk[r["code"]] <= k) >= 4, "blocked": p["addressability"] < 40, "survey_mentions": sup.get(r["code"], 0)})
    out.sort(key=lambda x: -x["score"])
    for i, o in enumerate(out, 1): o["rank"] = i
    (EXT / "opportunities.json").write_text(json.dumps(out, indent=1)); return out
