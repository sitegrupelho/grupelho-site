"""Fetch the Wix page-data JSON (thunderbolt-features) for every page id, including lightbox pages."""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

raw = Path(sys.argv[1])
tools = Path(sys.argv[2])
only = sys.argv[3:]  # optional page ids
home = (raw / "home.html").read_text(encoding="utf-8")
tmpl = next(u for u in (tools / "sa_urls.txt").read_text().splitlines() if "module=thunderbolt-features" in u and "_3.json" in u)
pm = re.findall(r'"pageId":"([a-z0-9]+)","title":"([^"]*)","pageUriSEO":"([^"]*)","pageJsonFileName":"([^"]+)"', home)
out = raw / "pagejson"
out.mkdir(exist_ok=True)
for pid, title, slug, fname in pm:
    if only and pid not in only:
        continue
    url = re.sub(r"pageId=[^&]+", f"pageId={fname}.json", tmpl)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.grupelho.org/"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
        (out / f"{pid}.json").write_bytes(body)
        print(200, pid, title, len(body))
    except urllib.error.HTTPError as e:
        print(e.code, pid, title, e.read()[:200])
    time.sleep(0.3)
(raw / "pagesmap.json").write_text(json.dumps([dict(pageId=a, title=b, slug=c, file=d) for a, b, c, d in pm], ensure_ascii=False, indent=1), encoding="utf-8")
