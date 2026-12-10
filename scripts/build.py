#!/usr/bin/env python3
"""Build the site: inline data/*.json and assets into src/index.html -> index.html (one file, no server needed)."""
import base64
import json, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "index.html"
inc = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))

gd = json.loads((root / "data" / "guidance.json").read_text(encoding="utf-8"))
og = json.loads((root / "data" / "outages.json").read_text(encoding="utf-8"))
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp"}
def page_record(r):
    """Copy of a record for the page payload: logo inlined as a data URI (never written back to incidents.json)."""
    r = dict(r)
    if r.get("logo") and not r.get("unverified"):
        f = root / r["logo"]
        r["logo"] = f"data:{MIME[f.suffix]};base64," + base64.b64encode(f.read_bytes()).decode()
    else:
        r.pop("logo", None)
    return r
js = ("window.INCIDENTS = " + json.dumps([page_record(r) for r in inc], ensure_ascii=False) + ";\nwindow.GUIDANCE = " + json.dumps(gd, ensure_ascii=False) + ";\nwindow.OUTAGES = " + json.dumps(og, ensure_ascii=False) + ";").replace("</", "<\\/")
import base64
def uri(f, mime): return f"data:{mime};base64," + base64.b64encode((root / "assets" / f).read_bytes()).decode()
html = (root / "src" / "index.html").read_text(encoding="utf-8").replace("__DATA__", js)
html = html.replace("__LOGO__", uri("logo.webp", "image/webp")).replace("__FAV__", uri("favicon-32.png", "image/png"))
html = html.replace("__XPOSED__", uri("xposed-480.webp", "image/webp"))
html = html.replace("__WORLD__", (root / "assets" / "world-dots.txt").read_text().strip()).replace("__AUDOTS__", (root / "assets" / "au-dots.txt").read_text().strip())
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(html, encoding="utf-8"); print("Wrote", out)
