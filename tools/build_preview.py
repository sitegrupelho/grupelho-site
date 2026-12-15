"""Throwaway first render of the scraped Wix content.

Reads source/content.json and source/media/, writes a plain static preview to preview/.
This is NOT the site scaffold: the generator is still an open decision (docs/TECH-PLAN.md).
It only exists so the content, structure and gaps can be seen in a browser.

Usage: python3 tools/build_preview.py
Needs: Python 3.9+, macOS `sips` and `cwebp` (brew install webp) for images. No third-party packages.
"""

from __future__ import annotations

import csv
import html
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Any, Optional
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
OUT = ROOT / "preview"
MEDIA = SRC / "media"
FULL_PX = 1600
THUMB_PX = 640
MEMBER_PX = 360  # shown at 150 px
BACKGROUND_PX = 2400

# Decorative images used by the Wix layout (not editor content).
LOGO = "6feaf9_0d4e82f6ebf044cda47a0427762f6dbb~mv2.png"
SCRIBBLE = "6feaf9_5f81a87e1d4d44b9acce06b293638067~mv2.png"
LABEL = "6feaf9_956f84ad07244a389245a405439a4f6e~mv2.png"

Block = dict[str, Any]
Page = dict[str, Any]

pages: list[Page] = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
by_id: dict[str, Page] = {p["pageId"]: p for p in pages}
by_wix_slug: dict[str, Page] = {p["wix_slug"]: p for p in pages}
with (SRC / "media-files.csv").open(
    encoding="utf-8"
) as _f:  # written by tools/scrape/organise_media.py
    media_file: dict[str, str] = {r["uri"]: r["file"] for r in csv.DictReader(_f)}
dropped: set[str] = {
    line.strip()
    for line in (SRC / "dropped-pages.txt").read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
}
local_video: dict[
    str, str
] = {}  # Wix video id -> downloaded file (tools/scrape/fetch_videos.py)
if (SRC / "videos" / "index.csv").exists():
    with (SRC / "videos" / "index.csv").open(encoding="utf-8") as _f:
        local_video = {
            r["wix_url"].split("/video/")[1].split("/")[0]: r["file"]
            for r in csv.DictReader(_f)
        }
missing_media: set[str] = set()
used_media: set[str] = set()


def esc(text: Optional[str]) -> str:
    return html.escape(text or "", quote=True)


# ---------------------------------------------------------------- images


def image_size(path: Path) -> tuple[int, int]:
    res = subprocess.run(
        ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    w = re.search(r"pixelWidth: (\d+)", res.stdout)
    h = re.search(r"pixelHeight: (\d+)", res.stdout)
    if not w or not h:
        raise RuntimeError(
            f"sips could not read image size: path={path} output={res.stdout!r}"
        )
    return int(w.group(1)), int(h.group(1))


def exif_rotation(path: Path) -> int:
    """Degrees clockwise needed to show the photo upright (EXIF orientation), read without extra libraries."""
    head = path.read_bytes()[:131072]
    at = head.find(b"Exif")
    tiff = max(head.find(b"II*\x00", at), head.find(b"MM\x00*", at)) if at >= 0 else -1
    if tiff < 0:
        return 0
    order = "<" if head[tiff : tiff + 2] == b"II" else ">"
    ifd = tiff + struct.unpack(order + "I", head[tiff + 4 : tiff + 8])[0]
    (count,) = struct.unpack(order + "H", head[ifd : ifd + 2])
    for n in range(count):
        entry = head[ifd + 2 + 12 * n : ifd + 14 + 12 * n]
        if len(entry) == 12 and struct.unpack(order + "H", entry[:2])[0] == 0x0112:
            return {3: 180, 6: 90, 8: 270}.get(
                struct.unpack(order + "H", entry[8:10])[0], 0
            )
    return 0


def resized(uri: str, max_px: int, folder: str, quality: int = 78) -> Optional[str]:
    """Return the preview-relative path of a resized WebP copy of a source image, creating it if needed."""
    src = MEDIA / media_file.get(uri, uri)
    if not src.is_file():
        missing_media.add(uri)
        return None
    used_media.add(uri)
    ext = src.suffix.lower()
    name = Path(media_file.get(uri, uri)).with_suffix("").as_posix().replace("/", "--")
    dest = (
        OUT / folder / (name + (".gif" if ext == ".gif" else ".webp"))
    )  # GIFs stay as they are (animation)
    rel = f"{folder}/{dest.name}"
    if dest.exists():
        return rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if ext == ".gif":
        shutil.copyfile(src, dest)
        return rel
    turn = exif_rotation(src)
    tmp = dest.with_suffix(".rotated.png")
    if turn:  # cwebp ignores EXIF rotation, so turn the pixels first
        subprocess.run(
            [
                "sips",
                "-r",
                str(turn),
                "-s",
                "format",
                "png",
                str(src),
                "--out",
                str(tmp),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        src = tmp
    w, h = image_size(src)
    cmd = ["cwebp", "-quiet", "-q", str(quality)]
    if max(w, h) > max_px:
        cmd += (
            ["-resize", str(max_px), "0"] if w >= h else ["-resize", "0", str(max_px)]
        )
    res = subprocess.run(
        cmd + [str(src), "-o", str(dest)], capture_output=True, text=True
    )
    tmp.unlink(missing_ok=True)
    if res.returncode != 0 or not dest.is_file():
        raise RuntimeError(
            f"cwebp failed: source={src} dest={dest} exit={res.returncode} stderr={res.stderr.strip()!r}"
        )
    return rel


# ---------------------------------------------------------------- links and text


def page_href(page: Page) -> str:
    if page["pageId"] == "c1dmp":
        return "index.html"
    if page["is_popup"]:
        return f"index.html#{page['slug']}"
    return f"{page['slug']}.html"


def resolve_url(url: str) -> str:
    """Map a link that points at the Wix site to the matching preview page."""
    parts = urlsplit(url)
    if parts.netloc.endswith("grupelho.org"):
        slug = unquote(parts.path).strip("/")
        if not slug:
            return "index.html"
        if slug in by_wix_slug:
            return page_href(by_wix_slug[slug])
    return url


def resolve_link(link: Optional[dict[str, Any]]) -> Optional[str]:
    if not link:
        return None
    for key in ("popup", "page"):
        if link.get(key) in by_id:
            return page_href(by_id[link[key]])
    if link.get("href"):
        return resolve_url(link["href"])
    data = link.get("data")  # Pro Gallery item link
    if isinstance(data, dict) and str(data.get("pageId", "")).lstrip("#") in by_id:
        return page_href(by_id[str(data["pageId"]).lstrip("#")])
    return None


def inline(text: str) -> str:
    out = esc(text)
    out = re.sub(
        r"\[([^\]]*)\]\(([^)\s]*)\)",
        lambda m: f'<a href="{esc(resolve_url(html.unescape(m.group(2))))}">{m.group(1)}</a>',
        out,
    )
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = out.replace(
        "**", ""
    )  # bold runs that crossed a paragraph break in the Wix rich text
    out = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", out)
    return out.replace("  \n", "<br>").replace("\n", "<br>")


def markdown(md: str) -> str:
    parts: list[str] = []
    for para in re.split(r"\n{2,}", md.strip()):
        heading = re.match(r"(#{1,6}) (.*)", para, re.S)
        if heading:
            level = min(len(heading.group(1)) + 1, 6)  # the page title is the only h1
            parts.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif para.startswith("- "):
            parts.append(f"<ul><li>{inline(para[2:])}</li></ul>")
        elif para.strip():
            parts.append(f"<p>{inline(para)}</p>")
    return "\n".join(parts).replace("</ul>\n<ul>", "\n")


def plain(md: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[#*]", "", md)).strip()


# ---------------------------------------------------------------- blocks


def figure(
    uri: Optional[str],
    caption: str = "",
    href: Optional[str] = None,
    video: Optional[str] = None,
    size: Optional[tuple[Any, Any]] = None,
) -> str:
    if not uri or "." not in uri:
        return '<figure class="gap">vídeo hospedado no Wix (sem URL no scrape)</figure>'
    thumb = resized(uri, THUMB_PX, "thumb")
    full = resized(uri, FULL_PX, "img")
    if not thumb or not full:
        return f'<figure class="gap">imagem em falta: {esc(uri)}</figure>'
    target = video or href or full
    cap = f"<figcaption>{esc(caption.strip())}</figcaption>" if caption.strip() else ""
    play = '<span class="play">▶</span>' if video else ""
    # Real proportions let the browser reserve space before the lazy image loads.
    dims = (
        f' width="{int(size[0])}" height="{int(size[1])}"'
        if size and size[0] and size[1]
        else ""
    )
    return f'<figure><a href="{esc(target)}"><img src="{esc(thumb)}" alt="{esc(caption.strip())}"{dims} loading="lazy">{play}</a>{cap}</figure>'


def video_src(url: str) -> tuple[str, bool]:
    """Return (URL to play, is it a local copy). Wix-hosted videos play from source/videos/ once downloaded."""
    match = re.search(r"video\.wixstatic\.com/video/([^/]+)/", url)
    if match and match.group(1) in local_video:
        return f"../source/videos/{local_video[match.group(1)]}", True
    return url, False


def render_gallery(block: Block, layout: str = "masonry") -> str:
    """layout: masonry (inner pages, as on Wix), carousel (home sections), slides (one at a time), numbers."""
    items = block["items"]
    total = block.get("total") or len(items)
    note = ""
    if total > len(items):
        note = f'<p class="gap">Galeria incompleta no scrape: {len(items)} de {total} itens.</p>'
    figs = "\n".join(
        figure(
            i.get("uri"),
            i.get("title") or "",
            resolve_link(i.get("link")),
            video_src(i["videoUrl"])[0] if i.get("videoUrl") else None,
            (i.get("width"), i.get("height")),
        )
        for i in items
    )
    if layout in ("carousel", "slides"):
        return (
            f'{note}<div class="carousel {layout}"><button class="prev" aria-label="Anterior">‹</button>'
            f'<div class="track">\n{figs}\n</div><button class="next" aria-label="Seguinte">›</button></div>'
        )
    return f'{note}<div class="{layout}">\n{figs}\n</div>'


def render_video(src: str, poster_uri: Optional[str]) -> str:
    if "youtu" in src:
        return f'<p class="video-link"><a href="{esc(src)}">▶ vídeo no YouTube: {esc(src)}</a></p>'
    poster = resized(poster_uri, FULL_PX, "img") if poster_uri else None
    poster_attr = f' poster="{esc(poster)}"' if poster else ""
    play, is_local = video_src(src)
    note = (
        f"Cópia local ({esc(play)}); vai para o YouTube."
        if is_local
        else "Vídeo ainda servido pelo Wix (video.wixstatic.com); vai para o YouTube."
    )
    return f'<video controls preload="none"{poster_attr} src="{esc(play)}"></video><p class="gap">{note}</p>'


def render_block(block: Block) -> str:
    kind = block["type"]
    if kind == "text":
        return markdown(block["md"])
    if kind in ("image", "image_button"):
        return figure(block.get("uri"), "", resolve_link(block.get("link")))
    if kind == "video":
        return render_video(block["src"], block.get("poster"))
    if kind == "bg_video":
        quality = (block.get("qualities") or ["480p"])[-1]
        return render_video(
            f"https://video.wixstatic.com/video/{block['videoId']}/{quality}/mp4/file.mp4",
            block.get("poster"),
        )
    if kind == "slideshow":
        return render_gallery(block, "slides")
    if kind in ("gallery", "honeycomb"):
        return render_gallery(block)
    if kind == "button":
        href = resolve_link(block.get("link"))
        return (
            f'<p><a class="button" href="{esc(href)}">{esc(block.get("label"))}</a></p>'
            if href
            else ""
        )
    return ""  # menu, anchor, vector, widget: layout chrome, handled per page


# ---------------------------------------------------------------- page shells


def asset(uri: str, px: int = FULL_PX) -> str:
    rel = resized(uri, px, "img")
    if rel is None:
        raise FileNotFoundError(f"layout image missing from source/media: {uri}")
    return rel


CAROUSEL_JS = """<script>
// Carousel arrows: scroll the track by one tile.
function carouselStep(track, dir) {
  var step = track.querySelector('figure').getBoundingClientRect().width + 16;
  var max = track.scrollWidth - track.clientWidth;
  var left = track.scrollLeft + dir * step;
  if (left > max + 4 && track.scrollLeft >= max - 4) left = 0;      // past the end: back to the start
  if (left < -4 && track.scrollLeft <= 4) left = max;               // before the start: jump to the end
  track.scrollTo({ left: left, behavior: 'smooth' });
}
document.addEventListener('click', function (e) {
  var b = e.target.closest('.carousel > button');
  if (b) carouselStep(b.parentNode.querySelector('.track'), b.classList.contains('next') ? 1 : -1);
});
// Home carousels move on their own, each one in the opposite direction to the one above it.
// They stop while the pointer or keyboard focus is on them, and never run for people who ask for reduced motion.
if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  document.querySelectorAll('.carousel:not(.slides)').forEach(function (c, i) {
    var track = c.querySelector('.track'), dir = i % 2 ? -1 : 1, paused = false;
    if (dir < 0) track.scrollLeft = track.scrollWidth;
    ['mouseenter', 'focusin', 'touchstart'].forEach(function (ev) { c.addEventListener(ev, function () { paused = true; }, { passive: true }); });
    ['mouseleave', 'focusout'].forEach(function (ev) { c.addEventListener(ev, function () { paused = false; }); });
    setInterval(function () { if (!paused && !document.hidden) carouselStep(track, dir); }, 1800 + i * 250);
  });
}
</script>"""


def background_css(bg: Optional[dict[str, Any]]) -> str:
    """Each Wix page has its own full-page drawing, fixed behind the content."""
    if not bg or not bg.get("uri"):
        return ""
    url = asset(bg["uri"], BACKGROUND_PX)
    preload = f'<link rel="preload" as="image" href="{url}">'
    position = (bg.get("align") or "center").replace("_", " ")
    if bg.get("mode") == "fit":
        return f'{preload}<style>body::before {{ background: #fff url("{url}") {position} / contain no-repeat; }}</style>'
    return f'{preload}<style>body::before {{ background: url("{url}") {position} / cover no-repeat; }}</style>'


def shell(
    title: str,
    body: str,
    header: Optional[str] = None,
    background: Optional[dict[str, Any]] = None,
) -> str:
    if header is None:
        header = '<header class="top"><a class="home-link" href="index.html">Grupelho</a></header>'
    return f"""<!doctype html>
<html lang="pt">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="style.css">
{background_css(background)}
</head>
<body>
{header}
<main>
{body}
</main>
<p class="draft">pré-visualização · scrape de 15/12/2026</p>
{CAROUSEL_JS}
</body>
</html>
"""


def section_title(text: str, anchor: str) -> str:
    return f'<h2 class="label" id="{esc(anchor)}"><span>{esc(text)}</span></h2>'


def member_dialog(page: Page) -> str:
    body = "\n".join(render_block(b) for b in page["blocks"])
    return f'<dialog id="{esc(page["slug"])}"><form method="dialog"><button aria-label="Fechar">×</button></form>{body}</dialog>'


def build_home(home: Page) -> str:
    blocks = home["blocks"]
    menu_block = next(b for b in blocks if b["type"] == "menu")
    members: list[str] = []
    sections: list[str] = []
    incontri_tiles: list[str] = []
    heading = ""
    i = 0
    while i < len(blocks):
        b = blocks[i]
        if b["type"] == "text" and b["md"].startswith("## "):
            heading = plain(b["md"])
            if heading != "Quienes":
                sections.append(section_title(heading, heading.lower().split()[0]))
            if (
                heading == "Incontri"
            ):  # on Wix the tiles sit under this heading but come first in the data
                sections += incontri_tiles
                incontri_tiles = []
        elif (
            b["type"] == "image"
            and (b.get("link") or {}).get("popup")
            and b.get("uri") != LOGO
        ):
            name = plain(blocks[i + 1]["md"]) if blocks[i + 1]["type"] == "text" else ""
            target = by_id[b["link"]["popup"]]
            photo = resized(b["uri"], MEMBER_PX, "member")
            members.append(
                f'<a class="member" href="#{esc(target["slug"])}" data-dialog="{esc(target["slug"])}">'
                f'<span class="photo"><img src="{esc(photo)}" alt="" loading="lazy"></span>'
                f"<span>{esc(name)}</span></a>"
            )
            i += 1
        elif b["type"] == "honeycomb":
            incontri_tiles.append(render_gallery(b, "numbers"))
        elif b["type"] == "gallery":
            sections.append(render_gallery(b, "carousel"))
        elif b["type"] == "widget" and heading.startswith("Fala"):
            sections.append(CONTACT_FORM)
        elif b["type"] == "image" and b.get("uri", "").endswith(".gif"):
            sections.append(
                f'<p class="center"><img class="gif" src="{esc(asset(b["uri"]))}" alt=""></p>'
            )
        i += 1

    anchors = {
        "Quienes": "#quienes",
        "Produtchones": "#produtchones",
        "Partiçypêichons": "#partiçypêichons",
        "Extervenções": "#extervenções",
        "Incontri": "#incontri",
        "Contato": "#fala",
    }
    links = []
    for item in menu_block["items"]:
        popup = (item.get("link") or {}).get("popup")
        href = (
            f"#{by_id[popup]['slug']}"
            if popup in by_id
            else anchors.get(item["label"], "index.html")
        )
        data = f' data-dialog="{esc(by_id[popup]["slug"])}"' if popup in by_id else ""
        links.append(f'<a href="{esc(href)}"{data}>{esc(item["label"])}</a>')
    header = (
        '<details class="menu"><summary aria-label="Menu"><span></span></summary>'
        f"<nav>{' '.join(links)}</nav></details>"
    )

    about = by_id["qivbl"]
    dialogs = "\n".join(member_dialog(p) for p in pages if p["is_popup"])
    body = f"""
<section class="hero"><a class="logo" href="#{esc(about["slug"])}" data-dialog="{esc(about["slug"])}"><img src="{esc(asset(LOGO, 480))}" alt="grupelho"></a></section>
{section_title("Quienes", "quienes")}
<div class="members">
{chr(10).join(members)}
</div>
{chr(10).join(sections)}
{dialogs}
<script>
// Open member and "grupelho" texts as dialogs, as the Wix lightboxes did.
function openDialog(id) {{
  var d = document.getElementById(id);
  if (d && d.showModal) {{ document.querySelectorAll('dialog[open]').forEach(function (o) {{ o.close(); }}); d.showModal(); }}
}}
document.addEventListener('click', function (e) {{
  var a = e.target.closest('a[href*="#"]');
  if (!a) return;
  var id = decodeURIComponent(a.getAttribute('href').split('#')[1] || '');
  var d = document.getElementById(id);
  if (d && d.tagName === 'DIALOG') {{ e.preventDefault(); openDialog(id); }}
}});
if (location.hash) openDialog(decodeURIComponent(location.hash.slice(1)));
</script>
"""
    return shell(
        home["seo_title"] or "Grupelho", body, header, home.get("page_background")
    )


CONTACT_FORM = """<form class="contact" onsubmit="return false">
<label>Nome *<input type="text" required></label>
<label>Sobrenome<input type="text"></label>
<label>Email<input type="email"></label>
<label>Telefone<input type="tel"></label>
<label class="wide">Mensagem<textarea rows="4"></textarea></label>
<button type="submit">Enviar</button>
<p class="gap wide">Formulário sem destino: a opção de envio ainda está em aberto (docs/TECH-PLAN.md).</p>
</form>"""


def build_page(page: Page) -> str:
    body = "\n".join(render_block(b) for b in page["blocks"])
    if not page["blocks"]:
        body = '<p class="gap">Página vazia no Wix (sem conteúdo no scrape).</p>'
    return shell(
        f"{page['title']} | Grupelho",
        f"<h1>{esc(page['title'])}</h1>\n{body}",
        background=page.get("page_background"),
    )


def reachable() -> set[str]:
    """Page ids linked, directly or indirectly, from the home page."""
    seen: set[str] = set()
    todo = ["c1dmp"]

    def targets(obj: Any) -> list[str]:
        found: list[str] = []
        if isinstance(obj, dict):
            for key, val in obj.items():
                if (
                    key in ("popup", "page", "pageId")
                    and isinstance(val, str)
                    and val.lstrip("#") in by_id
                ):
                    found.append(val.lstrip("#"))
                elif key in ("href", "md") and isinstance(val, str):
                    for url in re.findall(
                        r"https?://www\.grupelho\.org/[^\s)\"]+", val
                    ):
                        slug = unquote(urlsplit(url).path).strip("/")
                        if slug in by_wix_slug:
                            found.append(by_wix_slug[slug]["pageId"])
                else:
                    found += targets(val)
        elif isinstance(obj, list):
            for val in obj:
                found += targets(val)
        return found

    while todo:
        pid = todo.pop()
        if pid in seen:
            continue
        seen.add(pid)
        todo += targets(by_id[pid]["blocks"])
    return seen


def build_index_of_pages() -> str:
    linked = reachable()
    rows = []
    for p in sorted(pages, key=lambda p: (p["is_popup"], p["slug"])):
        counts: dict[str, int] = {}
        for b in p["blocks"]:
            counts[b["type"]] = counts.get(b["type"], 0) + 1
        chars = sum(len(b["md"]) for b in p["blocks"] if b["type"] == "text")
        gal = [
            f"{len(b['items'])}/{b.get('total') or len(b['items'])}"
            for b in p["blocks"]
            if b["type"] == "gallery"
        ]
        kept = p["slug"] not in dropped
        status = ("linked" if p["pageId"] in linked else "not linked") + (
            "" if kept else " · DROPPED"
        )
        name = (
            f'<a href="{esc(page_href(p))}">{esc(p["title"])}</a>'
            if kept
            else esc(p["title"])
        )
        rows.append(
            f"<tr><td>{name}</td><td>{'pop-up' if p['is_popup'] else 'page'}</td>"
            f"<td>/{esc(p['wix_slug'])}</td><td>{status}</td><td>{chars}</td><td>{', '.join(gal)}</td>"
            f"<td>{counts.get('video', 0) + counts.get('bg_video', 0)}</td></tr>"
        )
    table = (
        "<h1>All scraped Wix pages</h1><table><tr><th>Title</th><th>Kind</th><th>Wix URL</th><th>Linked from home?</th>"
        "<th>Text chars</th><th>Gallery items (have/total)</th><th>Videos</th></tr>"
        + "\n".join(rows)
        + "</table>"
    )
    return shell("All pages | Grupelho preview", table)


STYLE = """
:root { --ink: #443E2B; --sand: #BBAD84; --olive: #625A41; }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body { margin: 0; color: var(--ink); font: 16px/1.5 "Avenir Next", Avenir, "Helvetica Neue", Helvetica, Arial, sans-serif; background: #d8d0bc; }
/* The page's drawing stays fixed behind the content, unaltered. Each page sets its own image. */
body::before { content: ""; position: fixed; inset: 0; z-index: -1; }
h1, h2, h3, h4, nav, .home-link, .member, .button, .contact button { font-family: Jura, "Avenir Next", Avenir, "Helvetica Neue", sans-serif; }
a { color: inherit; }
.top { padding: 1rem 1.5rem; }
.home-link { font-size: 1.3rem; text-decoration: none; letter-spacing: .1em; }
.draft { position: fixed; left: .6rem; bottom: .3rem; margin: 0; font-size: .7rem; opacity: .6; pointer-events: none; }
main { max-width: 1000px; margin: 0 auto; padding: 0 1.5rem 5rem; }
h1 { font-weight: 400; letter-spacing: .12em; text-align: center; margin: 2rem 0; }

/* Hamburger menu, top right, as on Wix. */
.menu { position: fixed; top: 1.2rem; right: 1.5rem; z-index: 5; text-align: right; }
.menu summary { list-style: none; cursor: pointer; display: inline-block; padding: .6rem .3rem; }
.menu summary::-webkit-details-marker { display: none; }
.menu summary span, .menu summary span::before, .menu summary span::after { display: block; width: 40px; height: 3px; background: var(--ink); content: ""; }
.menu summary span::before { transform: translateY(-11px); }
.menu summary span::after { transform: translateY(8px); }
.menu nav { display: grid; gap: .6rem; margin-top: .8rem; padding: 1.2rem 1.6rem; background: rgba(241, 236, 223, .95); }
.menu nav a { text-decoration: none; letter-spacing: .12em; }
.menu nav a:hover { text-decoration: underline; }

/* Opening screen: only the drawing and the logo, low on the right. The rest starts below the fold. */
.hero { position: relative; height: 100vh; margin: 0 calc(50% - 50vw); }
.hero .logo { position: absolute; right: 17%; bottom: 16%; width: clamp(150px, 15vw, 240px); }
.hero .logo img { display: block; width: 100%; height: auto; }

.label { text-align: center; margin: 5rem 0 2rem; font-weight: 600; font-size: 1.6rem; letter-spacing: .3em; }
.label span { display: inline-block; padding: 1.6rem 3rem; background: url("__LABEL__") center / 100% 100% no-repeat; }

/* Quienes: scattered, not a grid. Offsets cycle on different periods so no two neighbours match. */
.members { display: flex; flex-wrap: wrap; justify-content: center; gap: 2.6rem 3.4rem; padding: 2rem 0 4rem; margin: 0 calc(50% - 46vw); }
.member { --dx: 0px; --dy: 0px; --rot: 0deg; --size: 150px; width: var(--size); text-align: center; text-decoration: none; font-weight: 600; letter-spacing: .05em;
  transform: translate(var(--dx), var(--dy)) rotate(var(--rot)); transition: transform .25s; }
.member:hover, .member:focus-visible { transform: translate(var(--dx), var(--dy)) rotate(0deg) scale(1.12); z-index: 1; }
.member:nth-child(2n) { --dy: 46px; }
.member:nth-child(3n) { --dy: -34px; }
.member:nth-child(4n+1) { --dx: 22px; --rot: -7deg; }
.member:nth-child(5n+2) { --dx: -26px; --rot: 9deg; }
.member:nth-child(7n+3) { --dy: 78px; --rot: -12deg; }
.member:nth-child(7n+6) { --dy: -58px; --rot: 5deg; }
.member:nth-child(11n+5) { --dx: 40px; --rot: 14deg; }
.photo { display: grid; place-items: center; width: var(--size); height: var(--size); margin: 0 auto .3rem; background: url("__SCRIBBLE__") center / contain no-repeat; }
.photo img { width: 58%; height: 58%; object-fit: cover; border-radius: 50%; }

figure { margin: 0; position: relative; }
figure img { display: block; width: 100%; height: auto; }

/* Carousels (home sections): tiles alternate square and wide, as on Wix; captions show on hover. */
.carousel { position: relative; margin: 1.5rem 0; }
.carousel .track { display: flex; gap: 16px; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; }
.carousel .track::-webkit-scrollbar { display: none; }
.carousel figure { flex: 0 0 auto; height: 235px; width: 229px; scroll-snap-align: start; overflow: hidden; }
.carousel figure:nth-child(even) { width: 480px; }
.carousel figure img { height: 100%; object-fit: cover; transition: transform .4s; }
.carousel figure:hover img { transform: scale(1.05); }
.carousel figcaption { position: absolute; inset: auto 0 0 0; padding: .6rem .8rem; background: rgba(68, 62, 43, .78); color: #fff; font-size: .85rem; white-space: pre-line; opacity: 0; transition: opacity .2s; pointer-events: none; }
.carousel figure:hover figcaption, .carousel figure:focus-within figcaption { opacity: 1; }
@media (hover: none) { .carousel figcaption { opacity: 1; } }
.carousel > button { position: absolute; top: 50%; z-index: 1; width: 2.4rem; height: 2.4rem; margin-top: -1.2rem; border: 0; border-radius: 50%; background: rgba(241, 236, 223, .9); color: var(--ink); font-size: 1.5rem; line-height: 1; cursor: pointer; }
.carousel .prev { left: .8rem; }
.carousel .next { right: .8rem; }
.carousel.slides figure, .carousel.slides figure:nth-child(even) { width: 100%; height: min(70vh, 600px); }
.carousel.slides figure img { object-fit: contain; }

/* Inner page galleries: columns with each photo at its own proportions, as on Wix. */
.masonry { columns: 4 180px; column-gap: 6px; margin: 1.5rem 0; }
.masonry figure { break-inside: avoid; margin-bottom: 6px; }
/* Incontri: large year drawings straight on the page background, no frame. */
.numbers { display: flex; flex-wrap: wrap; justify-content: center; gap: 1rem 1.5rem; margin: 1.5rem calc(50% - 46vw) 4rem; }
.numbers figure { width: clamp(180px, 19vw, 270px); transition: transform .2s; }
.numbers figure:hover { transform: scale(1.08); }
.numbers figcaption { display: none; }  /* the Wix titles are just position numbers */

.play { position: absolute; top: .5rem; left: .5rem; padding: .1rem .5rem; background: rgba(68, 62, 43, .8); color: #fff; border-radius: 1rem; }
video { display: block; width: 100%; max-height: 80vh; margin: 1.5rem 0 .3rem; background: #000; }
.gap { padding: .4rem .7rem; border: 1px dashed var(--olive); font-size: .85rem; background: rgba(255, 255, 255, .35); }
figure.gap { display: grid; place-items: center; aspect-ratio: 1; text-align: center; }
.button, .contact button { display: inline-block; padding: .5rem 2.5rem; border: 0; border-radius: 2rem; background: var(--olive); color: #fff; text-decoration: none; letter-spacing: .1em; cursor: pointer; }
.center { text-align: center; }
.gif { width: 200px; }
.contact { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; max-width: 620px; margin: 0 auto; }
.contact label { display: grid; gap: .2rem; font-size: .8rem; }
.contact .wide { grid-column: 1 / -1; }
.contact input, .contact textarea { padding: .5rem .8rem; border: 1px solid var(--olive); border-radius: .8rem; background: rgba(187, 173, 132, .5); font: inherit; }
.contact button { grid-column: 1 / -1; justify-self: center; }
dialog { max-width: min(640px, 92vw); max-height: 88vh; padding: 2rem; border: 0; background: #f1ecdf; color: var(--ink); }
dialog::backdrop { background: rgba(68, 62, 43, .6); }
dialog form { text-align: right; margin: -1rem -1rem 0 0; }
dialog form button { border: 0; background: none; font-size: 1.8rem; cursor: pointer; color: inherit; }
table { border-collapse: collapse; width: 100%; font-size: .8rem; background: rgba(255, 255, 255, .5); }
td, th { padding: .25rem .5rem; border-bottom: 1px solid var(--sand); text-align: left; }
@media (max-width: 640px) {
  .carousel figure, .carousel figure:nth-child(even) { width: 78vw; }
  .members { gap: 1.6rem 1.2rem; margin: 0; }
  .member { --size: 120px !important; }
  .numbers figure { width: 42vw; }
}
"""


def main() -> None:
    if OUT.exists():
        for path in OUT.glob("*.html"):
            path.unlink()
    OUT.mkdir(exist_ok=True)
    style = STYLE.replace("__LABEL__", asset(LABEL, 800)).replace(
        "__SCRIBBLE__", asset(SCRIBBLE, 420)
    )
    (OUT / "style.css").write_text(style, encoding="utf-8")
    for page in pages:
        if page["pageId"] == "c1dmp":
            (OUT / "index.html").write_text(build_home(page), encoding="utf-8")
        elif not page["is_popup"] and page["slug"] not in dropped:
            (OUT / f"{page['slug']}.html").write_text(
                build_page(page), encoding="utf-8"
            )
    (OUT / "all-pages.html").write_text(build_index_of_pages(), encoding="utf-8")
    print(f"pages written: {len(list(OUT.glob('*.html')))}")
    print(
        f"images used: {len(used_media)}; missing from source/media: {len(missing_media)}"
    )
    for uri in sorted(missing_media):
        print("  missing:", uri)


if __name__ == "__main__":
    main()
