"""Search-engine files and landing pages: /<year>/, /sector/<name>/, sitemap.xml and robots.txt.

Called from scripts/build.py. Landing pages reuse the shell in scripts/pages.py.
"""
import re
from collections import Counter
from statistics import median

from pages import SITE_URL, STATUS_COLOUR, UV_ICON, UV_TIP, days_to_disclose, esc, fmt, ld_json, logo_html, shell

MIN_SECTOR = 2  # a sector page needs at least this many incidents (thin pages hurt search ranking)


def primary_sector(s):
    """'Healthcare / public hospitals' -> 'Healthcare'; 'Healthcare (fertility)' -> 'Healthcare'."""
    return re.split(r"\s*[/(]", s, maxsplit=1)[0].strip()


def sector_slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def summary(rows, where):
    known = [d for d in (days_to_disclose(r) for r in rows if not r.get("unverified")) if d is not None]
    au = sum(1 for r in rows if r.get("country", "AU") == "AU")
    attack = Counter(r["attack_type"] for r in rows).most_common(1)[0][0]
    parts = [f"cyberXposed tracks {len(rows)} cyber incident{'s' if len(rows) != 1 else ''} {where}"
             + (f", {au} of them affecting Australian organisations" if au != len(rows) else "") + "."]
    if known:
        parts.append(f"The median time from the attack to the first public statement was {median(known):g} day{'s' if median(known) != 1 else ''}, "
                     f"and the longest was {max(known)} days.")
    else:
        parts.append("None of these organisations disclosed when the attack happened.")
    parts.append(f"The most common attack type was “{attack}”. Every incident is backed by two public sources.")
    return " ".join(parts)


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def stat_tiles(rows):
    """Big-number tiles. Unverified claims never count towards the disclosure times."""
    known = [d for d in (days_to_disclose(r) for r in rows if not r.get("unverified")) if d is not None]
    au = sum(1 for r in rows if r.get("country", "AU") == "AU")
    attack = Counter(r["attack_type"] for r in rows).most_common(1)[0][0]
    tile = lambda k, v, u, sub, cls="": (f'<div class="lp-t{cls}"><span class="lp-k">{k}</span>'
                                         f'<b class="lp-v">{v}<small>{u}</small></b><span class="lp-s">{sub}</span></div>')
    out = [tile("Incidents", len(rows), "", f"{au} affecting Australians" if au != len(rows) else "all affecting Australians")]
    if known:
        m, mx = median(known), max(known)
        out.append(tile("Typical wait", f"{m:g}", " days" if m != 1 else " day", "median, attack to first public statement"))
        out.append(tile("Longest wait", mx, " days" if mx != 1 else " day", "the slowest organisation here", " hot" if mx > 30 else ""))
    else:
        out.append(tile("Typical wait", "?", "", "no organisation here said when the attack happened"))
    out.append(f'<div class="lp-t lp-wide"><span class="lp-k">Most common attack</span><b class="lp-a">{esc(attack)}</b></div>')
    return '<div class="lp-tiles">' + "".join(out) + "</div>"


def wait_chart(rows, up):
    """Horizontal bars, slowest first, for confirmed incidents with a known hit date."""
    items = sorted(((days_to_disclose(r), r) for r in rows if not r.get("unverified") and days_to_disclose(r) is not None),
                   key=lambda t: -t[0])[:8]
    if len(items) < 2:
        return ""
    top = max(items[0][0], 1)
    bars = []
    for i, (d, r) in enumerate(items):
        hot = " hot" if d > 30 else ""
        bars.append(f'<li class="lp-bar{hot}" style="--w:{max(d / top * 100, 1.5):.1f}%;--i:{i}">'
                    f'<a href="{up}incident/{esc(r["slug"])}/" title="{esc(r["organisation"])}">{esc(re.sub(r" [(].*?[)]", "", r["organisation"]))}</a>'
                    f'<span class="lp-trk" aria-hidden="true"><i></i></span><b>{d}<small>d</small></b></li>')
    mark = f'<span class="lp-mark" style="--m:{min(30 / top * 100, 100):.1f}%">30 days</span>' if top > 30 else ""
    return (f'<section class="lp-card" aria-labelledby="lp-wait-h"><div class="lp-ch"><h2 id="lp-wait-h">Days from attack to disclosure</h2>{mark}</div>'
            f'<ol class="lp-bars"{f' style="--m:{min(30 / top * 100, 100):.1f}%"' if top > 30 else ""}>{"".join(bars)}</ol></section>')


def timeline(rows, by_month):
    """Column strip: disclosures per month (year page) or per year (sector page)."""
    if by_month:
        keys = [f"{m:02d}" for m in range(1, 13)]
        c = Counter(r["date_disclosed"][5:7] for r in rows)
        labels = MONTHS
        title = "Disclosures by month"
    else:
        ys = sorted({r["date_disclosed"][:4] for r in rows})
        if len(ys) < 2:
            return ""
        keys = [str(y) for y in range(int(ys[0]), int(ys[-1]) + 1)]
        c = Counter(r["date_disclosed"][:4] for r in rows)
        labels = keys
        title = "Disclosures by year"
    top = max(c.values())
    cols = "".join(f'<li style="--h:{c.get(k, 0) / top * 100:.0f}%"><span class="lp-n">{c.get(k, 0) or ""}</span>'
                   f'<i aria-hidden="true"></i><span class="lp-l">{lab}</span></li>' for k, lab in zip(keys, labels))
    desc = ", ".join(f"{lab}: {c.get(k, 0)}" for k, lab in zip(keys, labels))
    return (f'<section class="lp-card" aria-labelledby="lp-tl-h"><div class="lp-ch"><h2 id="lp-tl-h">{title}</h2></div>'
            f'<ol class="lp-cols" aria-label="{esc(desc)}">{cols}</ol></section>')


def listing(rows, up):
    items = []
    for r in sorted(rows, key=lambda r: r["date_disclosed"], reverse=True):
        d = days_to_disclose(r)
        c = STATUS_COLOUR.get(r["status"], STATUS_COLOUR["Unknown"])
        uv = f'<span class="uv" title="{UV_TIP}">{UV_ICON}Unverified claim</span>' if r.get("unverified") else ""
        if r.get("unverified"):
            num = '<span class="lp-d na">claim</span>'
        elif d is None:
            num = '<span class="lp-d na">hit date<br>not disclosed</span>'
        else:
            num = f'<span class="lp-d{" hot" if d > 30 else ""}"><b>{d}</b>day{"s" if d != 1 else ""} to tell</span>'
        items.append(f'<li><a class="lp-row" href="{up}incident/{esc(r["slug"])}/">{logo_html(r, up)}'
                     f'<span class="lp-body"><b class="lp-org">{esc(r["organisation"])}</b>'
                     f'<span class="lp-meta"><span class="st" style="--sc:{c}">{esc(r["status"])}</span>{uv}'
                     f'<span>{esc(r["attack_type"])}</span></span>'
                     f'<span class="lp-sub">{esc(r["sector"])}<span class="sep" aria-hidden="true">·</span>disclosed {esc(fmt(r["date_disclosed"]))}</span></span>'
                     f'{num}</a></li>')
    return '<ul class="lp-list">' + "".join(items) + "</ul>"


def landing(title, h1, intro, rows, path, nav, by_month):
    depth = path.strip("/").count("/") + 1
    up = "../" * depth
    charts = wait_chart(rows, up) + timeline(rows, by_month)
    body = f"""<section class="inc wrap wide lp">
  <p class="crumb"><a href="{up}#tracker">Incidents</a> <span aria-hidden="true">/</span> {esc(h1)}</p>
  <div class="lp-grid">
  <div class="lp-main">
  <h1>{esc(h1)}</h1>
  {stat_tiles(rows)}
  {f'<div class="lp-charts">{charts}</div>' if charts else ''}
  <h2 class="lp-h">All incidents <span>{len(rows)}</span></h2>
  {listing(rows, up)}
  <p class="lp-about">{esc(intro)}</p>
  </div>
  <nav class="lp-nav" aria-label="Browse">{nav(up, path)}</nav>
  </div>
</section>"""
    canonical = f"{SITE_URL}/{path}"
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "description": intro, "url": canonical,
          "isPartOf": {"@type": "WebSite", "name": "cyberXposed", "url": SITE_URL + "/"}}
    return shell(title=title, description=intro[:300], canonical=canonical, image=f"{SITE_URL}/og/home.png",
                 body=body, jsonld=ld, depth=depth)


def groups(rows):
    years = {}
    for r in rows:
        years.setdefault(r["date_disclosed"][:4], []).append(r)
    sectors = {}
    for r in rows:
        sectors.setdefault(primary_sector(r["sector"]), []).append(r)
    sectors = {k: v for k, v in sectors.items() if len(v) >= MIN_SECTOR}
    return dict(sorted(years.items(), reverse=True)), dict(sorted(sectors.items()))


def build_landing_pages(rows, root):
    years, sectors = groups(rows)

    def nav(up, here):
        def chip(href, label, p):
            cur = ' aria-current="page"' if p == here else ""
            return f'<a href="{up}{href}"{cur}>{label}</a>'
        y = "".join(chip(f"{k}/", k, f"{k}/") for k in years)
        s = "".join(chip(f"sector/{sector_slug(k)}/", esc(k), f"sector/{sector_slug(k)}/") for k in sectors)
        return (f'<div class="lp-g"><h2>By year</h2><div class="lp-chips">{y}</div></div>'
                f'<div class="lp-g"><h2>By sector</h2><div class="lp-chips">{s}</div></div>')

    paths = []
    for y in [p for p in root.iterdir() if p.is_dir() and re.fullmatch(r"\d{4}", p.name) and p.name not in years]:
        (y / "index.html").unlink(missing_ok=True)
        y.rmdir()
    for y, rs in years.items():
        intro = summary(rs, f"disclosed in {y}")
        p = f"{y}/"
        (root / y).mkdir(exist_ok=True)
        (root / y / "index.html").write_text(landing(f"Australian data breaches and cyber attacks in {y} | cyberXposed",
                                                     f"Cyber attacks and data breaches in {y}", intro, rs, p, nav, True), encoding="utf-8")
        paths.append(p)
    sdir = root / "sector"
    if sdir.exists():
        want = {sector_slug(k) for k in sectors}
        for d in [p for p in sdir.iterdir() if p.is_dir() and p.name not in want]:
            (d / "index.html").unlink(missing_ok=True)
            d.rmdir()
    for name, rs in sectors.items():
        slug = sector_slug(name)
        intro = summary(rs, f"in the {name.lower()} sector")
        p = f"sector/{slug}/"
        (root / p).mkdir(parents=True, exist_ok=True)
        (root / p / "index.html").write_text(landing(f"{name} data breaches and cyber attacks in Australia | cyberXposed",
                                                     f"{name}: cyber attacks and data breaches", intro, rs, p, nav, False), encoding="utf-8")
        paths.append(p)
    return paths


def build_sitemap(rows, landing_paths, root):
    newest = max(r["date_disclosed"] for r in rows)
    urls = [(f"{SITE_URL}/", newest), (f"{SITE_URL}/api/", newest)]
    urls += [(f"{SITE_URL}/incident/{r['slug']}/", r["date_disclosed"])   # unverified pages are noindex, so not listed
             for r in sorted(rows, key=lambda r: r["slug"]) if not r.get("unverified")]
    for p in landing_paths:
        urls.append((f"{SITE_URL}/{p}", newest))
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += [f"  <url><loc>{esc(u)}</loc><lastmod>{d}</lastmod></url>" for u, d in urls]
    xml.append("</urlset>")
    (root / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    (root / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    return len(urls)


def home_head(rows):
    """Meta tags and JSON-LD for the home page, injected into src/index.html at __SEO__."""
    import json
    years = sorted(r["date_disclosed"] for r in rows)
    desc = "Open-source tracker of cyber attacks and data breaches affecting Australians, from hit date to disclosure, with plain-English steps to stay safe."
    title = "cyberXposed: Has a company you trust been Xposed?"
    ld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": "cyberXposed", "url": SITE_URL + "/", "description": desc, "inLanguage": "en-AU"},
        {"@context": "https://schema.org", "@type": "Dataset", "name": "cyberXposed: Australian cyber incident timeline",
         "description": ("Named, sourced cyber attacks and data breaches affecting Australians, with the estimated hit date, the date the "
                         "organisation first told the public, days to disclose, status, attack type and impact. Each record cites two public sources."),
         "url": SITE_URL + "/", "sameAs": "https://github.com/meemimos/cyberXposed",
         "keywords": ["data breach", "cyber attack", "ransomware", "Australia", "disclosure", "cyber security incident"],
         "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
         "creator": {"@type": "Organization", "name": "cyberXposed contributors", "url": "https://github.com/meemimos/cyberXposed"},
         "temporalCoverage": f"{years[0]}/{years[-1]}", "spatialCoverage": {"@type": "Place", "name": "Australia"},
         "variableMeasured": ["Date disclosed", "Estimated hit date", "Days to disclose", "Status", "Attack type", "Records impacted"],
         "distribution": [
             {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{SITE_URL}/data/incidents.json"},
             {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{SITE_URL}/data/incidents.csv"}]},
    ]
    return f"""<link rel="canonical" href="{SITE_URL}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="cyberXposed">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE_URL}/">
<meta property="og:image" content="{SITE_URL}/og/home.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE_URL}/og/home.png">
<script type="application/ld+json">{ld_json(ld)}</script>"""


def browse_links(rows):
    """Footer links from the home page to the year and sector pages (helps search engines find them)."""
    years, sectors = groups(rows)
    y = "".join(f'<a href="{k}/">{k}</a>' for k in years)
    s = "".join(f'<a href="sector/{sector_slug(k)}/">{esc(k)}</a>' for k in sectors)
    return f"<b>By year</b>{y}<b>By sector</b>{s}"
