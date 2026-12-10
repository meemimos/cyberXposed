#!/usr/bin/env python3
"""Build the site: inline data/*.json and assets into src/index.html -> index.html (one file, no server needed)."""
import json, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "index.html"
inc = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))
gd = json.loads((root / "data" / "guidance.json").read_text(encoding="utf-8"))
og = json.loads((root / "data" / "outages.json").read_text(encoding="utf-8"))
js = ("window.INCIDENTS = " + json.dumps(inc, ensure_ascii=False) + ";\nwindow.GUIDANCE = " + json.dumps(gd, ensure_ascii=False) + ";\nwindow.OUTAGES = " + json.dumps(og, ensure_ascii=False) + ";").replace("</", "<\\/")
import base64
def uri(f, mime): return f"data:{mime};base64," + base64.b64encode((root / "assets" / f).read_bytes()).decode()
html = (root / "src" / "index.html").read_text(encoding="utf-8").replace("__DATA__", js)
html = html.replace("__LOGO__", uri("logo.webp", "image/webp")).replace("__FAV__", uri("favicon-32.png", "image/png"))
import scorecard  # noqa: E402  (scripts/ is on sys.path when run as a script)
html = html.replace("__SCORECARD__", scorecard.section(inc)).replace("/*__SCORECARD_CSS__*/", scorecard.CSS + "\n" + scorecard.PAGE_CSS)
(root / "embed" / "scorecard").mkdir(parents=True, exist_ok=True)
(root / "embed" / "scorecard" / "index.html").write_text(scorecard.embed_page(inc, scorecard.CSS), encoding="utf-8")
html = html.replace("__XPOSED__", uri("xposed-480.webp", "image/webp"))
html = html.replace("__WORLD__", (root / "assets" / "world-dots.txt").read_text().strip()).replace("__AUDOTS__", (root / "assets" / "au-dots.txt").read_text().strip())
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(html, encoding="utf-8"); print("Wrote", out)
