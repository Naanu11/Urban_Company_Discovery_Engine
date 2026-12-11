"""Assisted paste: copy a whole page or thread (Ctrl+A, Ctrl+C), paste into a .txt file with a small header, and this splits it into posts.
File format (header lines, a blank line, then the pasted text):
SOURCE: reddit | trustpilot | quora | forum | facebook | instagram
URL: https://...
CHANNEL: r/bangalore            (optional)
DATE: 2026-11-02                (optional)
"""
import glob, re
from pathlib import Path
from .schema import make_doc

NOISE = re.compile(r"(?i)^(reply|share|report|save|award|give award|upvote|downvote|like|comment|comments|follow|more replies|view \d+ repl\w+|sort by.*|best|top|new|old|"
                   r"\d+\s*(points?|upvotes?|likes?|comments?|views?|replies)|\d+[smhdwy] ago|\d+ (hours?|days?|weeks?|months?|years?) ago|"
                   r"(u/|@)?[\w-]{3,30}\s*[•·]\s*\w+.*|helpful|was this review helpful\??|useful|\d+ people found this helpful)$")


def posts(text):
    blocks, cur = [], []
    for l in (x.strip() for x in text.splitlines()):
        if not l or NOISE.match(l):
            if cur: blocks.append(" ".join(cur)); cur = []
        else: cur.append(l)
    if cur: blocks.append(" ".join(cur))
    return [b for b in blocks if len(b.split()) >= 12]


def fetch(cfg, limit=None, log=print):
    out = []
    for f in sorted(glob.glob("data/paste/*.txt")):
        head, _, body = Path(f).read_text(encoding="utf-8", errors="ignore").partition("\n\n")
        h = {k.strip().upper(): v.strip() for k, _, v in (l.partition(":") for l in head.splitlines()) if v}
        if "SOURCE" not in h: log(f"paste: {Path(f).name} has no SOURCE header, skipped"); continue
        ps = posts(body)
        for i, p in enumerate(ps):
            out.append(make_doc(h["SOURCE"].lower(), f"{Path(f).name}:{i}", p, source_type="post", channel=h.get("CHANNEL"), date=h.get("DATE"), url=h.get("URL"), language="en"))
        log(f"paste: {Path(f).name} -> {len(ps)} posts")
    return out
