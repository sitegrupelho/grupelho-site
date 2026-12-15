"""Fetch every route listed in the saved Wix home page into raw/pages/<pageId>__<slug>.html."""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
raw = Path(sys.argv[1])
out = raw / "pages"
out.mkdir(exist_ok=True)
home = (raw / "home.html").read_text(encoding="utf-8")
routes = dict(re.findall(r'"\.\\/([^"]+)":\{"type":"Static","pageId":"([^"]+)"\}', home))
titles = {u: t for t, u in re.findall(r'"title":"([^"]{1,80})","pageUriSEO":"([^"]+)"', home)}
index = []
for slug, pid in sorted(routes.items()):
    url = "https://www.grupelho.org/" + quote(slug)
    dest = out / f"{pid}.html"
    status = 0
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                dest.write_bytes(r.read())
                status = r.status
            break
        except urllib.error.HTTPError as e:
            status = e.code
            break
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"warning: retry {attempt + 1} for {slug}: {e}", file=sys.stderr)
            time.sleep(3)
    index.append({"slug": slug, "pageId": pid, "title": titles.get(slug, ""), "status": status})
    print(status, pid, slug, "|", titles.get(slug, ""))
    time.sleep(0.5)
(raw / "pages.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
