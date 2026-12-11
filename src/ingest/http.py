import hashlib, json, time
import urllib.robotparser as rp
from pathlib import Path
from urllib.parse import urlparse
import requests

UA = "CoinSIPDiscoveryResearch/0.1 (product research project; contact: add-your-email)"


class Client:
    """Polite HTTP client: rate limit, retry, on-disk cache, optional robots.txt check."""
    def __init__(self, cache_dir, sleep=1.5):
        self.s = requests.Session(); self.s.headers["User-Agent"] = UA
        self.cache = Path(cache_dir); self.cache.mkdir(parents=True, exist_ok=True)
        self.sleep, self._robots = sleep, {}

    def allowed(self, url) -> bool:
        u = urlparse(url); base = f"{u.scheme}://{u.netloc}"
        if base not in self._robots:
            r = rp.RobotFileParser()
            try:
                resp = self.s.get(base + "/robots.txt", timeout=20)
                if resp.ok: r.parse(resp.text.splitlines())
                else: r.allow_all = True
            except Exception:
                r.disallow_all = True        # cannot verify, so stay out
            self._robots[base] = r
        return self._robots[base].can_fetch(UA, url)

    def get_json(self, url, params=None, check_robots=False):
        key = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
        f = self.cache / f"{key}.json"
        if f.exists(): return json.loads(f.read_text())
        if check_robots and not self.allowed(url):
            raise PermissionError(f"robots.txt disallows {url}")
        for attempt in range(4):
            time.sleep(self.sleep)
            r = self.s.get(url, params=params, timeout=30)
            if r.status_code in (429, 500, 502, 503):
                time.sleep(5 * (attempt + 1)); continue
            r.raise_for_status()
            data = r.json(); f.write_text(json.dumps(data)); return data
        raise RuntimeError(f"gave up on {url}")
