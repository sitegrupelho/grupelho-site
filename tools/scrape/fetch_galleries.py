"""Fetch every Pro Gallery in full through the site's public gallery API.

The server-rendered pages only carry the first 25 items of a gallery. This reads the gallery ids
from the saved pages and writes RAW_DIR/galleries/<component id>.json with all items.

Usage: fetch_galleries.py RAW_DIR
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SITE = "https://www.grupelho.org"
PRO_GALLERY_APP = "14271d6f-ba62-d045-549b-ab972ae1f70e"
UA = "Mozilla/5.0"
PAGE = 100


def get_json(url: str, headers: dict[str, str]) -> dict[str, Any]:
    last: Exception | None = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", **headers})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except (urllib.error.URLError, TimeoutError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code < 500:
                raise RuntimeError(f"gallery API refused request: url={url} status={e.code} body={e.read()[:200]!r}") from e
            last = e
            print(f"warning: retry {attempt + 1} for {url}: {e}", file=sys.stderr)
            time.sleep(3)
    raise RuntimeError(f"gallery API failed after 3 attempts: url={url}") from last


raw = Path(sys.argv[1])
out = raw / "galleries"
out.mkdir(exist_ok=True)
tokens = get_json(f"{SITE}/_api/v1/access-tokens", {})
instance = tokens["apps"][PRO_GALLERY_APP]["instance"]

comp_to_gallery: dict[str, str] = {}
for f in [raw / "home.html", *sorted((raw / "pages").glob("*.html"))]:
    html = f.read_text(encoding="utf-8")
    for m in re.finditer(r'"(comp-[a-z0-9]+)_appSettings":\{', html):
        gid = re.search(r'"galleryId":"([^"]+)"', html[m.end() : m.end() + 1500])
        if gid:
            comp_to_gallery[m.group(1)] = gid.group(1)

for comp, gid in sorted(comp_to_gallery.items()):
    items: list[dict[str, Any]] = []
    total = None
    while total is None or len(items) < total:
        data = get_json(f"{SITE}/pro-gallery-webapp/v1/galleries/{gid}?offset={len(items)}&limit={PAGE}&state=PUBLISHED", {"Authorization": instance})["gallery"]
        total = data.get("totalItemsCount", 0)
        batch = data.get("items", [])
        if not batch:
            break
        items += batch
        time.sleep(0.3)
    if len(items) != total:
        raise RuntimeError(f"gallery came back short: comp={comp} gallery={gid} got={len(items)} total={total}")
    (out / f"{comp}.json").write_text(json.dumps({"galleryId": gid, "total": total, "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(comp, gid, len(items), "/", total)
