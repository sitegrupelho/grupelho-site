"""One-off import: turn the Wix scrape in source/ into the site's editable content.

Writes:
  src/content/members/<slug>.md   one per person (name, photo, bio)
  src/content/about/<lang>.md     the "grupelho" text in PT, ES and IN
  src/content/pages/<slug>.md     one per inner page (text, videos, gallery)
  src/content/home.yml            the tiles of each home page section
  src/assets/media/...            copies of the images, capped at MAX_PX on the long side
  public/_redirects               old Wix URLs -> new paths

After this has run once, the files under src/content/ are the source of truth and are edited
through the CMS. Re-running overwrites them, so only do that before editors start working.

Usage: python3 tools/import_content.py
Needs: Python 3.9+, macOS `sips`. Run tools/scrape/organise_media.py first.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
MEDIA = SRC / "media"
CONTENT = ROOT / "src" / "content"
ASSETS = ROOT / "src" / "assets" / "media"
MAX_PX = 1600  # largest size the site shows; originals stay outside the repository
HOME_ID = "c1dmp"
ABOUT = {"qivbl": "pt", "f2vzi": "es", "o5p8x": "in"}
LOGO = "6feaf9_0d4e82f6ebf044cda47a0427762f6dbb~mv2.png"
SITE_IMAGES = {
    "site/logo.png",
    "site/member-frame.png",
    "site/section-label.png",
    "site/home-decoration-1.gif",
}

Page = dict[str, Any]
Block = dict[str, Any]

pages: list[Page] = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
by_id: dict[str, Page] = {p["pageId"]: p for p in pages}
by_wix_slug: dict[str, Page] = {p["wix_slug"]: p for p in pages}
with (SRC / "media-files.csv").open(encoding="utf-8") as _f:
    media_file: dict[str, str] = {r["uri"]: r["file"] for r in csv.DictReader(_f)}
dropped: set[str] = {
    line.strip()
    for line in (SRC / "dropped-pages.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
}
video_file: dict[str, str] = {}  # Wix video id -> downloaded file name
if (SRC / "videos" / "index.csv").exists():
    with (SRC / "videos" / "index.csv").open(encoding="utf-8") as _f:
        video_file = {
            r["wix_url"].split("/video/")[1].split("/")[0]: r["file"]
            for r in csv.DictReader(_f)
        }
copied: set[str] = set()


# ---------------------------------------------------------------- helpers


def new_path(page: Page) -> str:
    if page["pageId"] == HOME_ID or page["slug"] in dropped:
        return "/"
    if page["is_popup"]:
        return f"/#{page['slug']}"
    return f"/{page['slug']}/"


def image(uri: Optional[str]) -> Optional[str]:
    """Copy one image into src/assets/media (capped in size) and return the path stored in content files."""
    if not uri or uri not in media_file:
        return None
    rel = media_file[uri]
    src = MEDIA / rel
    if not src.is_file():
        raise FileNotFoundError(
            f"image listed in media-files.csv is missing: uri={uri} path={src}"
        )
    dest = ASSETS / rel
    stored = f"/src/assets/media/{rel}"
    if rel in copied or dest.exists():
        copied.add(rel)
        return stored
    dest.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(
        ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(src)],
        capture_output=True,
        text=True,
        check=True,
    )
    dims = [int(n) for n in re.findall(r"pixel(?:Width|Height): (\d+)", res.stdout)]
    if len(dims) != 2:
        raise RuntimeError(
            f"sips could not read image size: path={src} output={res.stdout!r}"
        )
    if src.suffix.lower() in (".gif", ".webp") or max(dims) <= MAX_PX:  # sips cannot write WebP
        shutil.copyfile(src, dest)
    else:
        subprocess.run(
            ["sips", "-Z", str(MAX_PX), str(src), "--out", str(dest)],
            capture_output=True,
            text=True,
            check=True,
        )
        if not dest.is_file():
            raise RuntimeError(
                f"resized copy was not written: source={src} dest={dest}"
            )
    copied.add(rel)
    return stored


def fix_links(md: str) -> str:
    """Point links at the old Wix site to the new paths."""

    def swap(match: re.Match[str]) -> str:
        parts = urlsplit(match.group(2))
        slug = unquote(parts.path).strip("/")
        target = (
            "/"
            if not slug
            else new_path(by_wix_slug[slug])
            if slug in by_wix_slug
            else match.group(2)
        )
        return f"[{match.group(1)}]({target})"

    return re.sub(r"\[([^\]]*)\]\((https?://www\.grupelho\.org[^)\s]*)\)", swap, md)


def fix_bold(md: str) -> str:
    """Wix bold runs can span several paragraphs; Markdown needs each paragraph closed on its own."""
    out: list[str] = []
    is_open = False
    for para in re.split(r"\n{2,}", md.strip()):
        if is_open:
            para = "**" + para
        is_open = para.count("**") % 2 == 1
        if is_open:
            para += "**"
        para = re.sub(r"\*\*(\s*)\*\*", r"\1", para)
        para = re.sub(
            r"\*\*(\s+)(.*?)(\s*)\*\*", r"\1**\2**\3", para
        )  # no spaces just inside the markers
        if para.strip():
            out.append(para.strip())
    return "\n\n".join(out)


def clean(md: str) -> str:
    return fix_bold(fix_links(md))


def plain(md: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[#*]", "", md)).strip()


def yaml_value(value: Any, indent: int = 0) -> str:
    """Tiny YAML writer for the shapes used here (strings, numbers, None, lists, dicts)."""
    pad = "  " * indent
    if isinstance(value, dict):
        lines = []
        for key, val in value.items():
            if isinstance(val, (dict, list)) and val:
                lines.append(f"{pad}{key}:\n{yaml_value(val, indent + 1)}")
            else:
                lines.append(f"{pad}{key}: {yaml_value(val)}")
        return "\n".join(lines)
    if isinstance(value, list):
        if not value:
            return "[]"
        lines = []
        for item in value:
            if isinstance(item, dict):
                body = yaml_value(item, indent + 1)
                lines.append(f"{pad}- {body.lstrip()}")
            else:
                lines.append(f"{pad}- {yaml_value(item)}")
        return "\n".join(lines)
    if value is None:
        return '""'
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(
        str(value), ensure_ascii=False
    )  # a JSON string is a valid YAML string


def write_md(path: Path, front: dict[str, Any], body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\n{yaml_value(front)}\n---\n\n{body.strip()}\n", encoding="utf-8"
    )


def video_entry(url: str, poster_uri: Optional[str], title: str = "") -> dict[str, Any]:
    """A video slot. `youtube` stays empty for Wix-hosted files until they are uploaded."""
    wix = re.search(r"video\.wixstatic\.com/video/([^/]+)/", url)
    return {
        "title": title,
        "youtube": "" if wix else url,
        "file": video_file.get(wix.group(1), "") if wix else "",
        "poster": image(poster_uri) or "",
    }


def item_link(item: Block) -> str:
    link = item.get("link") or {}
    page_id = str((link.get("data") or {}).get("pageId", "")).lstrip("#")
    if page_id in by_id:
        return new_path(by_id[page_id])
    if link.get("href"):
        slug = unquote(urlsplit(link["href"]).path).strip("/")
        if slug in by_wix_slug:
            return new_path(by_wix_slug[slug])
    return ""


# ---------------------------------------------------------------- content


def import_home(home: Page) -> None:
    blocks = home["blocks"]
    sections: list[dict[str, Any]] = []
    incontri: list[dict[str, Any]] = []
    order = 0
    for i, block in enumerate(blocks):
        kind = block["type"]
        popup = (block.get("link") or {}).get("popup") if kind == "image" else None
        if popup in by_id and block.get("uri") != LOGO:
            order += 1
            member = by_id[popup]
            texts = [b["md"] for b in member["blocks"] if b["type"] == "text"]
            nxt = blocks[i + 1]
            write_md(
                CONTENT / "members" / f"{member['slug']}.md",
                {
                    "name": plain(nxt["md"]) if nxt["type"] == "text" else "",
                    "heading": plain(texts[0]) if texts else "",
                    "order": order,
                    "photo": image(block["uri"]) or "",
                },
                clean("\n\n".join(texts[1:])),
            )
        elif kind == "gallery":
            heading = next(
                plain(b["md"])
                for b in reversed(blocks[:i])
                if b["type"] == "text" and b["md"].startswith("## ")
            )
            tiles = []
            for item in block["items"]:
                video = (
                    video_entry(item["videoUrl"], None)
                    if item.get("videoUrl")
                    else None
                )
                tiles.append(
                    {
                        "title": (item.get("title") or "").strip(),
                        "image": image(item.get("uri")) or "",
                        "link": item_link(item),
                        "youtube": video["youtube"] if video else "",
                        "video_file": video["file"] if video else "",
                    }
                )
            sections.append({"title": heading, "tiles": tiles})
        elif kind == "honeycomb":
            incontri = [
                {"image": image(it.get("uri")) or "", "link": item_link(it)}
                for it in block["items"]
            ]
    headings = [
        plain(b["md"])
        for b in blocks
        if b["type"] == "text" and b["md"].startswith("## ")
    ]
    data = {
        "members_title": headings[0],
        "sections": sections,
        "incontri_title": next(h for h in headings if h.lower().startswith("incontri")),
        "incontri": incontri,
        "contact_title": headings[-1],
    }
    (CONTENT / "home.yml").write_text(yaml_value(data) + "\n", encoding="utf-8")


def import_about() -> None:
    for page_id, lang in ABOUT.items():
        texts = [b["md"] for b in by_id[page_id]["blocks"] if b["type"] == "text"]
        write_md(
            CONTENT / "about" / f"{lang}.md",
            {"heading": plain(texts[0])},
            clean("\n\n".join(texts[1:])),
        )


def import_page(page: Page) -> None:
    body: list[str] = []
    videos: list[dict[str, Any]] = []
    gallery: list[str] = []
    banner = ""
    inline_videos = (
        sum(
            1
            for b in page["blocks"]
            if b["type"] == "video" and "youtu" in (b.get("src") or "")
        )
        > 1
    )
    for block in page["blocks"]:
        kind = block["type"]
        if kind == "text":
            if plain(block["md"]).lower().startswith("[voltar]"):
                continue  # the back link is part of the layout
            if (
                not body or body[-1] != block["md"]
            ):  # Wix repeats some headings for its mobile layout
                body.append(block["md"])
        elif kind == "image" and block.get("uri"):
            banner = image(block["uri"]) or ""
        elif kind == "video":
            if (
                inline_videos
            ):  # several videos between paragraphs: keep each where it was, as a link
                body.append(f"[▶ {block['src']}]({block['src']})")
            else:
                videos.append(video_entry(block["src"], block.get("poster")))
        elif kind == "bg_video":
            quality = (block.get("qualities") or ["480p"])[-1]
            videos.append(
                video_entry(
                    f"https://video.wixstatic.com/video/{block['videoId']}/{quality}/mp4/file.mp4",
                    block.get("poster"),
                )
            )
        elif kind in ("gallery", "slideshow"):
            for item in block["items"]:
                if item.get("videoUrl"):
                    videos.append(
                        video_entry(
                            item["videoUrl"],
                            item.get("uri"),
                            (item.get("title") or "").strip(),
                        )
                    )
                else:
                    path = image(item.get("uri"))
                    if path:
                        gallery.append(path)
    bg = page.get("page_background") or {}
    front = {
        "title": page["title"],
        "background": image(bg.get("uri")) or "",
        "background_fit": "contain" if bg.get("mode") == "fit" else "cover",
        "background_position": (bg.get("align") or "center").replace("_", " "),
        "banner": banner,
        "videos": videos,
        "gallery": gallery,
    }
    write_md(CONTENT / "pages" / f"{page['slug']}.md", front, clean("\n\n".join(body)))


def write_redirects() -> None:
    lines = [
        "# Old Wix URLs -> new paths. Generated by tools/import_content.py; safe to edit by hand afterwards."
    ]
    for page in sorted(pages, key=lambda p: p["wix_slug"]):
        if page["is_popup"] or page["pageId"] == HOME_ID:
            continue  # lightboxes had no working URL on Wix
        target = new_path(page)
        old = f"/{page['wix_slug']}"
        encoded = quote(old)
        if old.rstrip("/") + "/" == target:
            continue
        lines.append(f"{encoded} {target} 301")
        if encoded != old:
            lines.append(f"{old} {target} 301")
    lines.append("/home / 301")
    (ROOT / "public").mkdir(exist_ok=True)
    (ROOT / "public" / "_redirects").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main() -> None:
    for folder in ("members", "about", "pages"):
        if (CONTENT / folder).exists():
            shutil.rmtree(CONTENT / folder)
    import_home(by_id[HOME_ID])
    import_about()
    count = 0
    for page in pages:
        if page["is_popup"] or page["pageId"] == HOME_ID or page["slug"] in dropped:
            continue
        import_page(page)
        count += 1
    for rel in sorted(SITE_IMAGES):
        uri = next(u for u, f in media_file.items() if f == rel)
        image(uri)
    home_bg = by_id[HOME_ID].get("page_background") or {}
    image(home_bg.get("uri"))
    write_redirects()
    members = len(list((CONTENT / "members").glob("*.md")))
    print(
        f"{members} members, {count} pages, {len(copied)} images copied to src/assets/media"
    )


if __name__ == "__main__":
    main()
