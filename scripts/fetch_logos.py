#!/usr/bin/env python3
"""Fetch every logo listed in data/logo-sources.json that is not in assets/logos/ yet.

Each entry: {"file": "<slug>", "organisations": [names as in incidents.json], "image": <https URL of the original>,
             "source": <page the image is described on>, "licence": "..."}
Images (SVG, PNG or JPEG) are fitted to a 128x128 WebP under 10 KB, written to assets/logos/<file>.webp, linked
to every confirmed incident of those organisations, and listed in assets/logos/SOURCES.md.
Then run scripts/validate.py, scripts/export_csv.py and scripts/build.py.
Needs Pillow, and cairosvg for SVG originals. Pass --force to fetch again files that already exist.
"""
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LOGOS = ROOT / "assets" / "logos"
MAX = 10 * 1024
UA = "cyberXposed-logo-fetch/1.0 (https://github.com/meemimos/cyberxposed)"


def get(url):
    for i in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 5:
                raise
            time.sleep(min(int(e.headers.get("retry-after", 10)), 120) + 1)


def to_webp(data, url):
    if url.lower().endswith(".svg") or data.lstrip()[:5] in (b"<?xml", b"<svg "):
        import cairosvg
        data = cairosvg.svg2png(bytestring=data, output_width=512)
    im = Image.open(io.BytesIO(data)).convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    im.thumbnail((120, 120), Image.LANCZOS)
    canvas = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
    canvas.paste(im, ((128 - im.width) // 2, (128 - im.height) // 2), im)
    for q in (90, 80, 70, 60, 50, 40):
        buf = io.BytesIO()
        canvas.save(buf, "WEBP", quality=q, method=6)
        if buf.tell() <= MAX:
            return buf.getvalue()
    raise SystemExit(f"{url} stays over {MAX} bytes")


def main():
    force = "--force" in sys.argv
    entries = json.loads((ROOT / "data" / "logo-sources.json").read_text(encoding="utf-8"))
    for e in entries:
        out = LOGOS / f"{e['file']}.webp"
        if out.exists() and not force:
            continue
        out.write_bytes(to_webp(get(e["image"]), e["image"]))
        print(f"fetched {out.name}")
        time.sleep(1)

    path = ROOT / "data" / "incidents.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    owner = {o: e["file"] for e in entries for o in e["organisations"]}
    for r in rows:
        f = owner.get(r["organisation"])
        if f and not r.get("unverified") and (LOGOS / f"{f}.webp").exists():
            r["logo"] = f"assets/logos/{f}.webp"
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    src = LOGOS / "SOURCES.md"
    text = src.read_text(encoding="utf-8")
    head = text[: text.index("| File |")]
    table = ["| File | Organisation | Source page | Licence |", "|---|---|---|---|"]
    for e in sorted(entries, key=lambda e: e["file"]):
        if (LOGOS / f"{e['file']}.webp").exists():
            table.append(f"| {e['file']}.webp | {e['organisations'][0]} | {e['source']} | {e['licence']} |")
    src.write_text(head + "\n".join(table) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
