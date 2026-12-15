"""Turn the saved Wix page-data JSON + SSR HTML into a neutral content dump (content.json).

Usage: extract.py RAW_DIR OUT_JSON
"""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

raw = Path(sys.argv[1])
pagesmap = json.loads((raw / "pagesmap.json").read_text(encoding="utf-8"))
by_id = {p["pageId"]: p for p in pagesmap}


class MD(HTMLParser):
    """Very small rich-text -> Markdown converter (paragraphs, headings, links, bold, italics, lists)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        style = (a.get("style") or "").replace(" ", "")
        mark = ""
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.out.append("\n\n" + ("#" * int(tag[1]) + " " if tag[0] == "h" and len(tag) == 2 else "- " if tag == "li" else ""))
        elif tag == "br":
            self.out.append("  \n")
        elif tag == "a":
            self.out.append("[")
            mark = f"]({a.get('href') or ''})"
        elif tag in ("strong", "b") or "font-weight:bold" in style:
            self.out.append("**")
            mark = "**"
        elif tag in ("em", "i") or "font-style:italic" in style:
            self.out.append("*")
            mark = "*"
        if tag not in ("br", "img"):
            self.stack.append(mark)

    def handle_endtag(self, tag: str) -> None:
        if self.stack:
            self.out.append(self.stack.pop())

    def handle_data(self, data: str) -> None:
        self.out.append(data.replace("​", ""))


def to_md(html: str) -> str:
    m = MD()
    m.feed(html)
    t = "".join(m.out)
    t = re.sub(r"\*\*(\s*)\*\*", r"\1", t)  # empty or adjacent bold runs
    t = re.sub(r"\*\*\*\*", "", t)
    t = re.sub(r"[ \t\xa0]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def link_of(l: dict[str, Any] | None) -> dict[str, str] | None:
    if not l:
        return None
    if l.get("linkPopupId"):
        return {"popup": l["linkPopupId"]}
    pid = l.get("pageId")
    if isinstance(pid, dict):
        return {"page": pid.get("id", "")}
    if l.get("anchorDataId") or l.get("anchorName"):
        return {"anchor": str(l.get("anchorName") or l.get("anchorDataId"))}
    if l.get("href"):
        return {"href": l["href"]}
    return None


def img(i: dict[str, Any]) -> dict[str, Any]:
    return {k: i.get(k) for k in ("uri", "title", "alt", "width", "height") if i.get(k) not in (None, "")}


def api_item(i: dict[str, Any]) -> dict[str, Any]:
    """Normalise one gallery API item to the shape used in content.json."""
    page = ((i.get("link") or {}).get("wixLinkData") or {}).get("page") or {}
    link = {"data": {"pageId": page["pageId"]}} if page.get("pageId") else None
    if i.get("dataType") == "Video":
        vm = i.get("videoMetadata") or {}
        posters = vm.get("posters") or []
        posters = sorted(posters, key=lambda p: not p.get("default"))  # the poster shown on the site first
        hosted = "video.wixstatic.com" in i["mediaUrl"]
        return {"uri": posters[0]["url"].rsplit("/", 1)[-1] if posters and "wixstatic.com/media/" in posters[0]["url"] else None,
                "poster_url": posters[0]["url"] if posters else None,
                "fileName": i.get("name"), "title": i.get("title"), "alt": "", "width": vm.get("width"), "height": vm.get("height"),
                "kind": "video", "videoUrl": i["mediaUrl"] if hosted else (vm.get("videoUrl") or i["mediaUrl"]),
                "duration_s": int(vm["duration"]) / 1000 if str(vm.get("duration", "")).isdigit() else None, "link": link}
    pm = i.get("photoMetadata") or {}
    return {"uri": i["mediaUrl"].rsplit("/", 1)[-1], "fileName": i.get("name"), "title": i.get("title"), "alt": i.get("alt"),
            "width": pm.get("width"), "height": pm.get("height"), "focal": pm.get("focalPoint"), "kind": "image", "videoUrl": None, "link": link}


def gallery_arrays(html: str) -> dict[str, dict[str, Any]]:
    """Pro Gallery item arrays embedded in the server-rendered HTML, keyed by component id."""
    out: dict[str, dict[str, Any]] = {}
    dec = json.JSONDecoder()
    for m in re.finditer(r'"(comp-[a-z0-9]+)_galleryData":(\{"items":)', html):
        data, _ = dec.raw_decode(html, m.start(2))
        out[m.group(1)] = {"items": data["items"], "total": data.get("totalItemsCount")}
    return out

pages = []
for p in pagesmap:
    pid = p["pageId"]
    d = json.loads((raw / "pagejson" / f"{pid}.json").read_text(encoding="utf-8"))
    comps = d["structure"]["components"]
    props = d["props"]["render"]["compProps"]
    tpa_items = d["props"]["tpa"].get("tpaGalleriesImageItems") or {}
    html_path = raw / "pages" / f"{pid}.html"
    html = (raw / "home.html" if pid == "c1dmp" else html_path).read_text(encoding="utf-8") if (html_path.exists() or pid == "c1dmp") else ""
    galleries = gallery_arrays(html)
    blocks: list[dict[str, Any]] = []
    root = comps.get(pid, {})
    is_popup = root.get("componentType") == "PopupPage"
    bg = (props.get(pid, {}).get("fillLayers") or {}).get("image")
    seen: set[str] = set()

    def walk(cid: str) -> None:
        if cid in seen or cid not in comps:
            return
        seen.add(cid)
        c = comps[cid]
        t = c.get("componentType")
        pr = props.get(cid, {})
        if t == "WRichText":
            md = to_md(pr.get("html", ""))
            if md:
                blocks.append({"type": "text", "md": md})
        elif t == "WPhoto":
            blocks.append({"type": "image", **img(pr), "link": link_of(pr.get("link"))})
        elif t == "ImageButton":
            blocks.append({"type": "image_button", **img(pr.get("defaultImage", {})), "link": link_of(pr.get("link"))})
        elif t == "VideoPlayer":
            pc = pr.get("playableConfig", {})
            blocks.append({"type": "video", "src": pr.get("src"), "poster": (pc.get("poster") or {}).get("uri"), "duration_s": pr.get("duration")})
        elif t == "MediaPlayer":
            v = (pr.get("fillLayers") or {}).get("video") or {}
            vi = v.get("videoInfo") or {}
            blocks.append({"type": "bg_video", "videoId": vi.get("videoId"), "qualities": [q.get("quality") for q in vi.get("qualities", [])], "poster": (v.get("posterImageInfo") or {}).get("uri"), "duration_s": vi.get("duration")})
        elif t == "SlideShowGallery":
            blocks.append({"type": "slideshow", "items": [{**img(i.get("image", {})), "title": i.get("title", "")} for i in pr.get("items", [])]})
        elif t == "Honeycomb":
            items = tpa_items.get(cid) or pr.get("images", [])
            blocks.append({"type": "honeycomb", "items": [{**img(i), "link": link_of(i.get("link"))} for i in items]})
        elif t == "tpaWidgetNative":
            api_file = raw / "galleries" / f"{cid}.json"
            if api_file.exists():  # full item list from the gallery API (fetch_galleries.py)
                g = json.loads(api_file.read_text(encoding="utf-8"))
                blocks.append({"type": "gallery", "comp": cid, "galleryId": g["galleryId"], "total": g["total"], "items": [api_item(i) for i in g["items"]]})
            elif cid in galleries:
                g = galleries[cid]
                blocks.append({"type": "gallery", "comp": cid, "total": g["total"], "items": [
                    {"uri": i.get("mediaUrl"), "fileName": i["metaData"].get("fileName"), "title": i["metaData"].get("title"), "alt": i["metaData"].get("alt"),
                     "width": i["metaData"].get("width"), "height": i["metaData"].get("height"), "kind": i["metaData"].get("type"), "videoUrl": i["metaData"].get("videoUrl"), "link": i["metaData"].get("link")} for i in g["items"]]})
            else:
                blocks.append({"type": "widget", "note": "Wix app widget with no server-rendered gallery items (form or empty gallery)"})
        elif t == "StylableButton":
            blocks.append({"type": "button", "label": pr.get("label"), "link": link_of(pr.get("link"))})
        elif t == "ExpandableMenu":
            blocks.append({"type": "menu", "items": [{"label": i.get("label"), "link": link_of(i.get("link"))} for i in pr.get("items", [])]})
        elif t == "Anchor":
            blocks.append({"type": "anchor", "name": pr.get("name"), "fragment": pr.get("urlFragment")})
        elif t == "VectorImage":
            blocks.append({"type": "vector", "link": link_of(pr.get("link"))})
        elif t == "TPAMultiSection":
            blocks.append({"type": "widget", "note": "Wix app section"})
        for ch in c.get("components", []):
            walk(ch)

    walk(pid)
    for cid in comps:  # pinned layers etc. not reachable from the root
        walk(cid)
    seo = d["props"].get("seo", {})
    pbg = (props.get(f"pageBackground_{pid}", {}).get("fillLayers") or {}).get("image") or {}
    page_background = {**img(pbg), "align": pbg.get("alignType"), "mode": pbg.get("displayMode")} if pbg.get("uri") else None
    pages.append({"pageId": pid, "title": p["title"], "wix_slug": p["slug"], "is_popup": is_popup,
                  "seo_title": seo.get("title"), "seo_description": seo.get("description"),
                  "background": img(bg) if bg else None, "page_background": page_background, "blocks": blocks})

Path(sys.argv[2]).write_text(json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")
for pg in pages:
    from collections import Counter
    c = Counter(b["type"] for b in pg["blocks"])
    extra = "".join(f" gallery {len(b['items'])}/{b['total']}" for b in pg["blocks"] if b["type"] == "gallery")
    print(f"{pg['pageId']} {'POPUP' if pg['is_popup'] else 'page '} {pg['title'][:32]:32} {dict(c)}{extra}")
