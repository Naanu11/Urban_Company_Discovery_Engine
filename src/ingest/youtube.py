import os
from .http import Client
from .schema import make_doc

API = "https://www.googleapis.com/youtube/v3"


def fetch(cfg, limit=None, log=print):
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        log("youtube: set YOUTUBE_API_KEY to collect comments; skipping"); return []
    yc, c, out, vids = cfg["youtube"], Client("data/raw/cache/youtube", sleep=0.3), [], {}
    for q in yc["queries"]:
        try:
            d = c.get_json(f"{API}/search", params={"part": "snippet", "q": q, "type": "video", "regionCode": "IN",
                           "relevanceLanguage": "en", "maxResults": limit or yc["videos_per_query"], "key": key})
        except Exception as e:
            log(f"youtube: search '{q}' failed ({e})"); continue
        for it in d.get("items", []):
            vids[it["id"]["videoId"]] = (it["snippet"]["title"], it["snippet"]["channelTitle"])
    log(f"youtube: {len(vids)} videos")
    for vid, (title, channel) in vids.items():
        token = None
        for _ in range(yc["max_comment_pages"]):
            params = {"part": "snippet,replies", "videoId": vid, "maxResults": 100, "order": "relevance",
                      "textFormat": "plainText", "key": key}
            if token: params["pageToken"] = token
            try:
                d = c.get_json(f"{API}/commentThreads", params=params)
            except Exception as e:
                log(f"youtube: comments for {vid} unavailable ({e})"); break
            for th in d.get("items", []):
                top = th["snippet"]["topLevelComment"]
                for cm, typ in [(top, "comment")] + [(r, "comment") for r in th.get("replies", {}).get("comments", [])]:
                    s = cm["snippet"]
                    out.append(make_doc("youtube", cm["id"], s["textDisplay"], author=s.get("authorDisplayName", ""),
                        source_type=typ, channel=channel, parent_id=vid, title=title, date=s["publishedAt"],
                        upvotes=s.get("likeCount"), url=f"https://www.youtube.com/watch?v={vid}&lc={cm['id']}"))
            token = d.get("nextPageToken")
            if not token: break
    log(f"youtube: {len(out)} comments")
    return out
