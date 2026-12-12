#!/usr/bin/env python3
"""Build the site.

1. Inline data/*.json and assets into src/index.html -> index.html (one file, no server needed).
2. Write a static page per incident: incident/<slug>/index.html (see scripts/pages.py).
3. Write year and sector landing pages, sitemap.xml and robots.txt (see scripts/seo.py).
4. Write the public JSON API (api/v1/), its docs page and the latest-incidents widget (see scripts/api.py).

New incidents without a `slug` get one here, written back to data/incidents.json.
Share images (og/<slug>.png) are drawn by scripts/build_og.py; this script fails if any is missing or stale.
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crosspost import load_posts, own_feeds, vocab  # noqa: E402
from pages import assign_slugs, build_incident_pages, check_og, headline, url  # noqa: E402
from seo import browse_links, build_landing_pages, build_sitemap, home_head  # noqa: E402

root = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "index.html"
data = root / "data" / "incidents.json"
raw = data.read_text(encoding="utf-8")
inc = json.loads(raw)
if any(not r.get("slug") for r in inc):
    inc = [{"slug": r.pop("slug"), **r} for r in assign_slugs(inc)]
    data.write_text(json.dumps(inc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Added missing slugs to", data)
gd = json.loads((root / "data" / "guidance.json").read_text(encoding="utf-8"))
og = json.loads((root / "data" / "outages.json").read_text(encoding="utf-8"))
tv = vocab(root)
pqx = [{k: p[k] for k in ("title", "url", "date", "summary", "tags")} for p in load_posts(tv, root)[:6]]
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
js = ("window.INCIDENTS = " + json.dumps([page_record(r) for r in inc], ensure_ascii=False) + ";\nwindow.GUIDANCE = " + json.dumps(gd, ensure_ascii=False) + ";\nwindow.OUTAGES = " + json.dumps(og, ensure_ascii=False) + ";\nwindow.PQX = " + json.dumps(pqx, ensure_ascii=False) + ";").replace("</", "<\\/")
def uri(f, mime): return f"data:{mime};base64," + base64.b64encode((root / "assets" / f).read_bytes()).decode()
import icons  # noqa: E402
html = (root / "src" / "index.html").read_text(encoding="utf-8").replace("__DATA__", js)
html = html.replace("/*__ICON_CSS__*/", icons.CSS).replace("__ICONS__", icons.js())
for name in ("copy", "fx", "multi", "close", "search"):
    html = html.replace(f"__IC_{name.upper()}__", icons.svg(name))
html = html.replace("__LOGO__", uri("logo.webp", "image/webp")).replace("__FAV__", uri("favicon-32.png", "image/png")).replace("__FAVSVG__", uri("favicon.svg", "image/svg+xml"))
import scorecard  # noqa: E402  (scripts/ is on sys.path when run as a script)
html = html.replace("__SCORECARD__", scorecard.section(inc)).replace("/*__SCORECARD_CSS__*/", scorecard.CSS + "\n" + scorecard.PAGE_CSS)
(root / "embed" / "scorecard").mkdir(parents=True, exist_ok=True)
(root / "embed" / "scorecard" / "index.html").write_text(scorecard.embed_page(inc, scorecard.CSS), encoding="utf-8")
html = html.replace("__SEO__", home_head(inc)).replace("__BROWSE__", browse_links(inc))
import pwa  # noqa: E402
html = html.replace("__PWA__", pwa.head(""))
html = html.replace("__XPOSED__", uri("xposed-480.webp", "image/webp"))
html = html.replace("__WORLD__", (root / "assets" / "world-dots.txt").read_text().strip()).replace("__AUDOTS__", (root / "assets" / "au-dots.txt").read_text().strip())
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(html, encoding="utf-8"); print("Wrote", out)

if len(sys.argv) == 1:
    import chrome  # noqa: E402
    chrome.BROWSE = browse_links(inc)
    from pages import fmt  # noqa: E402
    chrome.UPD = f"Latest disclosure: {fmt(max(r['date_disclosed'] for r in inc))} · {len(inc)} incidents"
    chrome.write_css(root)
    print(f"Wrote {build_incident_pages(inc, gd, root)} incident pages to incident/")
    fj, fx = own_feeds(inc, tv, headline, url)
    (root / "feed.json").write_text(fj, encoding="utf-8"); (root / "feed.xml").write_text(fx, encoding="utf-8")
    print("Wrote feed.json and feed.xml")
    import api  # noqa: E402
    print(f"Wrote {api.build(inc, root)} API files to api/v1/, the API page and embed/latest/")
    landing = build_landing_pages(inc, root)
    print(f"Wrote {len(landing)} year and sector pages; sitemap.xml lists {build_sitemap(inc, landing, root)} URLs")
    pwa.write(root)
    print("Wrote manifest.webmanifest, offline.html and sw.js")
    stale = check_og(inc, root)
    if stale:
        print(f"::error::Share images missing or out of date for: {', '.join(stale[:5])}{' and more' if len(stale) > 5 else ''} ({len(stale)}). Run: pip install pillow && python3 scripts/build_og.py")
        sys.exit(1)
