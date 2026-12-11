import json, time
from datetime import datetime
from pathlib import Path
from google_play_scraper import Sort, app as app_info, reviews
from .schema import make_doc


def fetch(cfg, limit=None, log=print):
    """Collects the SAME number of reviews for each star rating, so complaints and praise are both seen.
    The app's true star mix is saved so results can be re-weighted afterwards."""
    since, out, meta = datetime.fromisoformat(cfg["since"]), [], {}
    for key, a in cfg["apps"].items():
        assert "provider" not in a["play"], "partner app is not allowed"
        info = app_info(a["play"], lang="en", country="in")
        meta[key] = {"title": info["title"], "histogram": info.get("histogram"), "score": info.get("score")}
        log(f"playstore: {key} = {info['title']}  star counts {info.get('histogram')}")
        for lang in cfg["playstore"]["languages"]:
            for star in (1, 2, 3, 4, 5):
                cap, got, token = limit or cfg["playstore"]["per_star"], 0, None
                while got < cap:
                    try:
                        batch, token = reviews(a["play"], lang=lang, country="in", sort=Sort.NEWEST, count=min(200, cap - got),
                                               filter_score_with=star, continuation_token=token)
                    except Exception as e:
                        log(f"playstore: {lang} {star} stars stopped ({e})"); break
                    if not batch: break
                    stop = False
                    for r in batch:
                        if r["at"] < since: stop = True; break
                        out.append(make_doc("playstore", r["reviewId"], r["content"] or "", author=r["userName"] or "", source_type="review",
                            app=key, channel=key, rating=r["score"], upvotes=r["thumbsUpCount"], app_version=r["reviewCreatedVersion"],
                            date=r["at"].isoformat(), language=lang,
                            url=f"https://play.google.com/store/apps/details?id={a['play']}&reviewId={r['reviewId']}"))
                        got += 1
                    if stop or token is None: break
                    time.sleep(1)
                log(f"playstore: {lang} {star} stars -> {got}")
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/raw/playstore_meta.json").write_text(json.dumps(meta))
    return out
