from .http import Client
from .schema import make_doc


def fetch(cfg, limit=None, log=print):
    c = Client("data/raw/cache/appstore", sleep=1.0)
    since, out = cfg["since"], []
    for key, a in cfg["apps"].items():
        if not a.get("ios"): continue
        n = 0
        for p in range(1, 11):          # Apple's feed exposes at most 10 pages of 50 reviews
            url = f"https://itunes.apple.com/in/rss/customerreviews/page={p}/id={a['ios']}/sortby=mostrecent/json"
            try:
                entries = c.get_json(url).get("feed", {}).get("entry", [])
            except Exception as e:
                log(f"appstore: page {p} failed ({e})"); break
            entries = [entries] if isinstance(entries, dict) else entries
            entries = [e for e in entries if "im:rating" in e]
            if not entries: break
            for e in entries:
                date = e["updated"]["label"]
                if date[:10] < since: continue
                out.append(make_doc("appstore", e["id"]["label"], e["title"]["label"] + ". " + e["content"]["label"], author=e["author"]["name"]["label"],
                    source_type="review", app=key, channel=key, rating=int(e["im:rating"]["label"]), app_version=e["im:version"]["label"],
                    date=date, language="en", url=f"https://apps.apple.com/in/app/id{a['ios']}"))
                n += 1
        log(f"appstore: {key} {n} reviews")
    return out
