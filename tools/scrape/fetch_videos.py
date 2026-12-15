"""Download every Wix-hosted video listed in source/videos.csv into source/videos/.

Each video is saved once, at the best quality Wix serves, and named after the page that uses it.
source/videos/index.csv lists file, pages, duration and source URL (for the YouTube upload).

Usage: python3 tools/scrape/fetch_videos.py
Needs: curl.
"""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "source" / "videos"
QUALITIES = ["1080p", "720p", "480p", "360p"]
UA = "Mozilla/5.0"


def curl(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["curl", "-sS", "--retry", "3", "--retry-delay", "3", "-A", UA, *args],
        capture_output=True,
        text=True,
    )


def best_url(video_id: str) -> tuple[str, str, int]:
    for quality in QUALITIES:
        url = f"https://video.wixstatic.com/video/{video_id}/{quality}/mp4/file.mp4"
        head = curl(["-I", url]).stdout
        size = re.search(r"(?im)^content-length:\s*(\d+)", head)
        if re.match(r"HTTP/\S+ 200", head) and size:
            return url, quality, int(size.group(1))
    raise RuntimeError(
        f"no downloadable quality found for Wix video: id={video_id} tried={QUALITIES}"
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "source" / "videos.csv").open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if "video.wixstatic.com" in r["url"]]
    by_id: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        match = re.search(r"/video/([^/]+)/", row["url"])
        if not match:
            raise ValueError(f"unexpected Wix video URL: url={row['url']}")
        by_id.setdefault(match.group(1), []).append(row)

    names: dict[str, int] = {}
    index: list[dict[str, str]] = []
    for video_id, uses in by_id.items():
        pages = sorted({u["page"] for u in uses})
        base = next((p for p in pages if p != "home"), pages[0])
        names[base] = names.get(base, 0) + 1
        index.append(
            {
                "id": video_id,
                "base": base,
                "n": str(names[base]),
                "pages": " + ".join(pages),
                "duration_s": max(u["duration_s"] for u in uses),
            }
        )
    for entry in index:
        many = names[entry["base"]] > 1
        name = f"{entry['base']}-{entry['n']}.mp4" if many else f"{entry['base']}.mp4"
        url, quality, size = best_url(entry["id"])
        dest = OUT / name
        if not dest.exists() or dest.stat().st_size != size:
            res = curl(["-C", "-", "-o", str(dest), url])
            if res.returncode != 0:
                raise RuntimeError(
                    f"video download failed: url={url} dest={dest} curl_exit={res.returncode} stderr={res.stderr.strip()!r}"
                )
        got = dest.stat().st_size
        if got != size:
            raise RuntimeError(
                f"video size mismatch: dest={dest} expected={size} got={got}"
            )
        entry.update(
            {"file": name, "quality": quality, "bytes": str(size), "wix_url": url}
        )
        print(
            name,
            quality,
            f"{size / 1e6:.0f} MB",
            "| used on:",
            entry["pages"],
            flush=True,
        )
    with (OUT / "index.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "file",
                "pages",
                "duration_s",
                "quality",
                "bytes",
                "wix_url",
                "youtube_url",
            ],
            extrasaction="ignore",
        )
        w.writeheader()
        w.writerows(sorted(index, key=lambda e: e["file"]))


if __name__ == "__main__":
    main()
