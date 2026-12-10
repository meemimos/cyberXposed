"""Search-engine files and landing pages: /<year>/, /sector/<name>/, sitemap.xml and robots.txt.

Called from scripts/build.py. Landing pages reuse the shell in scripts/pages.py.
"""
import re
from collections import Counter
from statistics import median

from pages import SITE_URL, STATUS_COLOUR, UV_ICON, UV_TIP, days_to_disclose, esc, fmt, ld_json, shell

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


def listing(rows, up):
    items = []
    for r in sorted(rows, key=lambda r: r["date_disclosed"], reverse=True):
        d = days_to_disclose(r)
        c = STATUS_COLOUR.get(r["status"], STATUS_COLOUR["Unknown"])
        uv = f' <span class="uv" title="{UV_TIP}">{UV_ICON}Unverified claim</span>' if r.get("unverified") else ""
        dtxt = ("claim not confirmed by the organisation" if r.get("unverified") else
                "hit date not disclosed" if d is None else f"{d} day{'s' if d != 1 else ''} to disclose")
        items.append(f'<li style="--sc:{c}"><a href="{up}incident/{esc(r["slug"])}/"><b>{esc(r["organisation"])}</b></a>'
                     f'<span class="li-meta"><span class="st">{esc(r["status"])}</span>{uv} {esc(r["sector"])}<span class="sep" aria-hidden="true">·</span>'
                     f'disclosed {esc(fmt(r["date_disclosed"]))}<span class="sep" aria-hidden="true">·</span>'
                     f'{dtxt}</span></li>')
    return '<ul class="list">' + "".join(items) + "</ul>"


def landing(title, h1, intro, rows, path, nav):
    depth = path.strip("/").count("/") + 1
    up = "../" * depth
    body = f"""<section class="inc wrap">
  <p class="crumb"><a href="{up}#tracker">Incidents</a> <span aria-hidden="true">/</span> {esc(h1)}</p>
  <h1>{esc(h1)}</h1>
  <p class="lead">{esc(intro)}</p>
  {listing(rows, up)}
  <nav class="more-nav" aria-label="Browse">{nav(up)}</nav>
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

    def nav(up):
        y = " ".join(f'<a href="{up}{k}/">{k}</a>' for k in years)
        s = " ".join(f'<a href="{up}sector/{sector_slug(k)}/">{esc(k)}</a>' for k in sectors)
        return f"<p><b>By year:</b> {y}</p><p><b>By sector:</b> {s}</p>"

    paths = []
    for y in [p for p in root.iterdir() if p.is_dir() and re.fullmatch(r"\d{4}", p.name) and p.name not in years]:
        (y / "index.html").unlink(missing_ok=True)
        y.rmdir()
    for y, rs in years.items():
        intro = summary(rs, f"disclosed in {y}")
        p = f"{y}/"
        (root / y).mkdir(exist_ok=True)
        (root / y / "index.html").write_text(landing(f"Australian data breaches and cyber attacks in {y} | cyberXposed",
                                                     f"Cyber attacks and data breaches in {y}", intro, rs, p, nav), encoding="utf-8")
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
                                                     f"{name}: cyber attacks and data breaches", intro, rs, p, nav), encoding="utf-8")
        paths.append(p)
    return paths


def build_sitemap(rows, landing_paths, root):
    newest = max(r["date_disclosed"] for r in rows)
    urls = [(f"{SITE_URL}/", newest)]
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
