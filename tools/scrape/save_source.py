"""Write the reference dump into the repo: source/content.json, source/pages/*.md, source/media.csv, source/videos.csv.

Usage: save_source.py RAW_DIR REPO_DIR
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

raw, repo = Path(sys.argv[1]), Path(sys.argv[2])
src = repo / "source"
(src / "pages").mkdir(parents=True, exist_ok=True)
content: list[dict[str, Any]] = json.loads((raw / "content.json").read_text(encoding="utf-8"))
home_html = (raw / "home.html").read_text(encoding="utf-8")
crops = dict(re.findall(r"media/([A-Za-z0-9_~\-]+\.\w+)/v1/crop/([a-z0-9_,]+)/", home_html))


def slugify(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


media: dict[tuple[str, str], dict[str, Any]] = {}
videos: list[dict[str, Any]] = []


def add(page: dict[str, Any], uri: str | None, role: str, i: dict[str, Any]) -> None:
    if not uri:
        return
    if "." not in uri:  # Wix-hosted video used as a gallery item; the scrape has its id but no file URL
        videos.append({"page": page["slug"], "kind": "wix-hosted (gallery item, file URL not in scrape)", "url": uri, "duration_s": "", "poster": ""})
        return
    media.setdefault((page["slug"], uri), {
        "page": page["slug"], "role": role, "uri": uri, "url": f"https://static.wixstatic.com/media/{uri}",
        "width": i.get("width", ""), "height": i.get("height", ""),
        "original_name": i.get("fileName") or i.get("title") or i.get("alt") or "", "wix_crop": crops.get(uri, "")})


for p in content:
    p["slug"] = "home" if p["pageId"] == "c1dmp" else slugify(p["title"])
slugs = [p["slug"] for p in content]
assert len(slugs) == len(set(slugs)), "slug collision"
for p in content:
    lines = [f"# {p['title']}", "", f"- Wix page id: `{p['pageId']}`", f"- Wix URL slug: `/{p['wix_slug']}`",
             f"- Kind: {'lightbox (pop-up), not reachable by URL' if p['is_popup'] else 'page'}", ""]
    if p["background"]:
        add(p, p["background"].get("uri"), "background", p["background"])
        lines += [f"[background image: {p['background'].get('uri')}]", ""]
    if p.get("page_background"):
        add(p, p["page_background"].get("uri"), "page_background", p["page_background"])
        lines += [f"[page background: {p['page_background'].get('uri')} | {p['page_background'].get('mode')} | {p['page_background'].get('align')}]", ""]
    for b in p["blocks"]:
        t = b["type"]
        if t == "text":
            lines += [b["md"], ""]
        elif t in ("image", "image_button"):
            add(p, b.get("uri"), t, b)
            lines += [f"[{t}: {b.get('uri')} | {b.get('title') or b.get('alt') or ''} | link: {json.dumps(b.get('link'), ensure_ascii=False)}]", ""]
        elif t == "video":
            videos.append({"page": p["slug"], "kind": "youtube" if "youtu" in (b["src"] or "") else "wix-hosted", "url": b["src"], "duration_s": b.get("duration_s") or "", "poster": b.get("poster") or ""})
            add(p, b.get("poster"), "video_poster", {})
            lines += [f"[video: {b['src']}]", ""]
        elif t == "bg_video":
            videos.append({"page": p["slug"], "kind": "wix-hosted background video", "url": f"https://video.wixstatic.com/video/{b['videoId']}/{(b['qualities'] or ['480p'])[-1]}/mp4/file.mp4", "duration_s": b.get("duration_s") or "", "poster": b.get("poster") or ""})
            add(p, b.get("poster"), "video_poster", {})
            lines += [f"[background video: {b['videoId']}]", ""]
        elif t in ("gallery", "slideshow", "honeycomb"):
            tot = b.get("total") or len(b["items"])
            lines += [f"[{t}: {len(b['items'])} of {tot} items captured]"]
            for i in b["items"]:
                add(p, i.get("uri"), f"{t}_item", i)
                if i.get("videoUrl"):
                    videos.append({"page": p["slug"], "kind": ("youtube" if "youtu" in i["videoUrl"] else "wix-hosted") + " (gallery item)", "url": i["videoUrl"], "duration_s": i.get("duration_s") or "", "poster": i.get("uri") or ""})
                lines += [f"  - {i.get('uri')} | {(i.get('title') or '').strip()} | {i.get('videoUrl') or ''} | link: {json.dumps(i.get('link'), ensure_ascii=False)}"]
            lines += [""]
        elif t == "button":
            lines += [f"[button: {b.get('label')} -> {json.dumps(b.get('link'), ensure_ascii=False)}]", ""]
        elif t == "menu":
            lines += ["[menu: " + ", ".join(i["label"] for i in b["items"]) + "]", ""]
        else:
            lines += [f"[{t}: {json.dumps({k: v for k, v in b.items() if k != 'type'}, ensure_ascii=False)}]", ""]
    (src / "pages" / f"{p['slug']}.md").write_text("\n".join(lines), encoding="utf-8")

(src / "content.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
with (src / "media.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["page", "role", "uri", "url", "width", "height", "original_name", "wix_crop"])
    w.writeheader()
    w.writerows(media.values())
with (src / "videos.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["page", "kind", "url", "duration_s", "poster"])
    w.writeheader()
    w.writerows(videos)
uniq = sorted({m["uri"] for m in media.values()})
(raw / "uris.txt").write_text("\n".join(uniq), encoding="utf-8")
print(len(content), "pages;", len(media), "media rows;", len(uniq), "unique files;", len(videos), "videos")
