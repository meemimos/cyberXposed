#!/usr/bin/env python3
"""Download an organisation's official logo, shrink it, and link it to every matching incident.

Usage: python3 scripts/add_logo.py "<Organisation>" <official-image-url> <source-page-url>
  e.g. python3 scripts/add_logo.py "Woolworths" https://.../logo.svg https://www.woolworthsgroup.com.au/media

SVGs are kept as SVG (comments and metadata stripped). PNG/JPEG/WebP are fitted to 128x128 WebP (needs Pillow).
The file is written to assets/logos/, the URL is recorded in assets/logos/SOURCES.md, and `logo` is set on every
confirmed incident with that organisation name. Then run scripts/validate.py and scripts/build.py.
"""
import io
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX = 10 * 1024


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"\(.*?\)", "", s).lower()).strip("-")


def main():
    if len(sys.argv) != 4 or not all(u.startswith("https://") for u in sys.argv[2:]):
        sys.exit(__doc__)
    org, img_url, page_url = sys.argv[1:]
    req = urllib.request.Request(img_url, headers={"User-Agent": "cyberXposed-logo-fetch"})
    data = urllib.request.urlopen(req, timeout=20).read()
    name = slug(org)
    if data.lstrip()[:5] in (b"<?xml", b"<svg ") or img_url.lower().endswith(".svg"):
        svg = data.decode("utf-8")
        svg = re.sub(r"<\?xml.*?\?>|<!--.*?-->|<metadata.*?</metadata>|<title>.*?</title>", "", svg, flags=re.S)
        svg = re.sub(r">\s+<", "><", svg).strip()
        out, blob = ROOT / "assets" / "logos" / f"{name}.svg", svg.encode()
    else:
        from PIL import Image
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        im.thumbnail((128, 128), Image.LANCZOS)
        canvas = Image.new("RGBA", (128, 128), (255, 255, 255, 0))
        canvas.paste(im, ((128 - im.width) // 2, (128 - im.height) // 2), im)
        buf = io.BytesIO()
        for q in (90, 80, 70, 60, 50):
            buf = io.BytesIO()
            canvas.save(buf, "WEBP", quality=q, method=6)
            if buf.tell() <= MAX:
                break
        out, blob = ROOT / "assets" / "logos" / f"{name}.webp", buf.getvalue()
    if len(blob) > MAX:
        sys.exit(f"{out.name} is {len(blob)} bytes; the limit is {MAX}. Find a simpler official version.")
    out.write_bytes(blob)

    rel = f"assets/logos/{out.name}"
    path = ROOT / "data" / "incidents.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    hits = 0
    for r in rows:
        if r["organisation"] == org and not r.get("unverified"):
            r["logo"] = rel
            hits += 1
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    src = ROOT / "assets" / "logos" / "SOURCES.md"
    lines = [l for l in src.read_text(encoding="utf-8").splitlines() if not l.startswith(f"| {out.name} |")]
    lines.append(f"| {out.name} | {org} | {page_url} | {date.today()} |")
    src.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {rel} ({len(blob)} bytes); linked to {hits} incident(s). Now run validate.py and build.py.")


if __name__ == "__main__":
    main()
