"""Sort the downloaded Wix images in source/media/ into readable folders.

Layout written:
  site/                      logo, page background, member frame, section label, other decorations
  members/<member>.<ext>     member photos (and pop-up backgrounds)
  home/<section>/NN-<title>  the linked tiles of each home page section
  pages/<page>/NNN.<ext>     gallery photos in site order, plus image-N / video-poster-N
  dropped/<page>/...         same, for pages listed in source/dropped-pages.txt
  unused/                    downloaded files that no page references

source/media-files.csv maps each Wix media id to its file, so the script can be re-run after a new scrape.

Usage: python3 tools/scrape/organise_media.py
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "source"
MEDIA = SRC / "media"
INDEX = SRC / "media-files.csv"
SITE_NAMES = {
    "6feaf9_0d4e82f6ebf044cda47a0427762f6dbb~mv2.png": "logo",
    "eb2e27_36a07b2e23e74e718dc65b0532bdcbb4~mv2.png": "background",
    "6feaf9_5f81a87e1d4d44b9acce06b293638067~mv2.png": "member-frame",
    "6feaf9_956f84ad07244a389245a405439a4f6e~mv2.png": "section-label",
}


def slugify(text: str, limit: int = 60) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:limit].strip("-")


def ext(uri: str) -> str:
    return Path(uri).suffix.lower()


def plan() -> dict[str, str]:
    pages: list[dict[str, Any]] = json.loads(
        (SRC / "content.json").read_text(encoding="utf-8")
    )
    by_id = {p["pageId"]: p for p in pages}
    dropped = {
        line.strip()
        for line in (SRC / "dropped-pages.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    target: dict[str, str] = {}

    def put(uri: str | None, path: str) -> None:
        if uri and "." in uri and uri not in target:
            if path in target.values():
                raise ValueError(
                    f"two media files planned for the same path: path={path} uri={uri}"
                )
            target[uri] = path

    for uri, name in SITE_NAMES.items():
        put(uri, f"site/{name}{ext(uri)}")

    home = by_id["c1dmp"]
    section = ""
    decoration = 0
    for block in home["blocks"]:
        kind = block["type"]
        if kind == "text" and block["md"].startswith("## "):
            section = slugify(block["md"])
        elif kind == "image":
            popup = (block.get("link") or {}).get("popup")
            if popup in by_id and block["uri"] not in SITE_NAMES:
                put(block["uri"], f"members/{by_id[popup]['slug']}{ext(block['uri'])}")
            elif block["uri"] not in SITE_NAMES and block["uri"] not in target:
                decoration += 1
                put(
                    block["uri"],
                    f"site/home-decoration-{decoration}{ext(block['uri'])}",
                )
        elif kind in ("gallery", "honeycomb"):
            for n, item in enumerate(block["items"], 1):
                if not item.get("uri"):
                    continue
                title = slugify(item.get("title") or "")
                name = (
                    f"tile-{int(title):02d}"
                    if kind == "honeycomb" and title.isdigit()
                    else f"{n:02d}-{title}".rstrip("-")
                )
                folder = (
                    "incontri" if kind == "honeycomb" else section
                )  # the Incontri heading follows its tiles
                put(item["uri"], f"home/{folder}/{name}{ext(item['uri'])}")

    for page in pages:  # full-page background drawings, shared by several pages
        bg = page.get("page_background")
        if bg and bg["uri"] not in target:
            name = slugify(Path(bg.get("title") or bg["uri"]).stem)
            put(bg["uri"], f"site/backgrounds/{name}{ext(bg['uri'])}")

    ordered = sorted(
        (p for p in pages if p["pageId"] != "c1dmp"),
        key=lambda p: (p["slug"] in dropped, p["slug"]),
    )
    for page in ordered:
        if page["is_popup"]:
            if page["background"]:
                put(
                    page["background"].get("uri"),
                    f"members/{page['slug']}-background{ext(page['background']['uri'])}",
                )
            continue
        folder = f"{'dropped' if page['slug'] in dropped else 'pages'}/{page['slug']}"
        images = posters = 0
        for block in page["blocks"]:
            kind = block["type"]
            if kind in ("image", "image_button") and block.get("uri"):
                if block["uri"] not in target:
                    images += 1
                    put(block["uri"], f"{folder}/image-{images}{ext(block['uri'])}")
            elif kind in ("video", "bg_video") and block.get("poster"):
                if block["poster"] not in target:
                    posters += 1
                    put(
                        block["poster"],
                        f"{folder}/video-poster-{posters}{ext(block['poster'])}",
                    )
            elif kind in ("gallery", "slideshow"):
                for n, item in enumerate(block["items"], 1):
                    if item.get("uri"):
                        put(item["uri"], f"{folder}/{n:03d}{ext(item['uri'])}")
    return target


def main() -> None:
    target = plan()
    current: dict[str, Path] = {}
    if INDEX.exists():
        with INDEX.open(encoding="utf-8") as f:
            current = {r["uri"]: MEDIA / r["file"] for r in csv.DictReader(f)}
    for path in (
        MEDIA.iterdir()
    ):  # freshly downloaded files sit flat in source/media/, named by Wix id
        if path.is_file() and not path.name.startswith("."):
            current[path.name] = path
    for uri, path in current.items():
        if uri not in target:
            target[uri] = f"unused/{uri}"
    moved = 0
    for uri, rel in sorted(target.items(), key=lambda kv: kv[1]):
        src = current.get(uri)
        if src is None or not src.is_file():
            raise FileNotFoundError(
                f"media file referenced by the site is not downloaded: uri={uri} wanted={rel}"
            )
        dest = MEDIA / rel
        if src != dest:
            if dest.exists():
                raise FileExistsError(
                    f"refusing to overwrite: source={src} dest={dest}"
                )
            dest.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dest)
            moved += 1
    with INDEX.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["uri", "file"])
        rows: list[tuple[str, str]] = sorted(target.items(), key=lambda kv: kv[1])
        w.writerows(rows)
    for folder in sorted(p for p in MEDIA.rglob("*") if p.is_dir()):
        if not any(folder.iterdir()):
            folder.rmdir()
    print(f"{len(target)} files indexed, {moved} moved")


if __name__ == "__main__":
    main()
