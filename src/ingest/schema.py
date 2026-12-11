import hashlib, os, re
from datetime import datetime, timezone
from html.parser import HTMLParser

FIELDS = ["doc_id", "source", "layer", "source_type", "app", "channel", "parent_id", "title", "text", "rating", "author_hash",
          "author_role", "date", "url", "language", "upvotes", "app_version", "fetched_at"]
SALT = os.environ.get("INGEST_SALT", "change-me")


class _Strip(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []
    def handle_data(self, d): self.parts.append(d)
    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p", "li"): self.parts.append(" ")


def strip_html(html: str) -> str:
    html = re.sub(r"<aside.*?</aside>", " ", html or "", flags=re.S)
    s = _Strip(); s.feed(html)
    return re.sub(r"\s+", " ", "".join(s.parts)).strip()


def make_doc(source, native_id, text, author="", **kw):
    d = {f: None for f in FIELDS}
    d.update(kw)
    d["source"], d["text"] = source, text
    d["layer"] = d.get("layer") or "consumer"        # consumer | survey | company
    d["doc_id"] = hashlib.sha1(f"{source}:{native_id}".encode()).hexdigest()[:16]
    d["author_hash"] = hashlib.sha256((SALT + author).encode()).hexdigest()[:16] if author else ""
    d["author_role"] = d.get("author_role") or "user"
    d["fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return d
