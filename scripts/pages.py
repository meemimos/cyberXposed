"""Static pages that sit beside the single-page app: one page per incident.

Pages are plain HTML that load without JavaScript (a tiny optional script adds the
share button). They link the shared stylesheet assets/site.css and are written by
scripts/build.py, so CI can check they are in sync with data/incidents.json.

Slugs: every incident has a stable `slug` (see CONTRIBUTING.md). The URL is
/incident/<slug>/ and never changes, even if the organisation is renamed.
"""
import hashlib
import shutil
import html
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

import chrome
from crosspost import incident_tags, load_posts, related, vocab

SITE_URL = "https://cyberxposed.vercel.app"
ROOT = Path(__file__).resolve().parent.parent
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STATUS_COLOUR = {"Investigating": "#ff3d5e", "Unknown": "#ffb020", "Contained": "#6f9bff", "Resolved": "#3dff8f"}

# Same rules as TYPE_RULES in src/index.html: map impact text to guidance.json data types.
# Clauses that start with "no" ("no card details or passwords") are dropped first, so they don't match.
NEGATED = re.compile(r"\bno\b[^;.]*", re.I)
TYPE_RULES = [
    (r"card|bank|payment", "Card or bank details"), (r"email", "Email address"), (r"phone", "Phone number"),
    (r"password", "Password"), (r"passport|licen[cs]e|\bID\b|ID doc", "Driver licence / passport"),
    (r"medicare|health|patient|clinical|treatment", "Medicare / health info"),
    (r"DOB|date of birth|address", "Date of birth / address"),
]


COUNTRY_NAMES = {"AU": "Australia", "CA": "Canada", "NZ": "New Zealand", "UK": "United Kingdom", "US": "United States", "GLOBAL": "Global / worldwide"}


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def slugify(org, disclosed):
    """Suggested slug for a new incident: organisation (no brackets) + disclosure month."""
    name = re.sub(r"\(.*?\)", "", org)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    name = re.sub(r"['’]", "", name)
    words = re.findall(r"[a-z0-9]+", name)[:5]
    return "-".join(words + [disclosed[:7]])


def assign_slugs(rows):
    """Give every record without a slug a new, unique one. Existing slugs are never changed."""
    taken = {r["slug"] for r in rows if r.get("slug")}
    for r in rows:
        if r.get("slug"):
            continue
        base = slugify(r["organisation"], r["date_disclosed"])
        s, n = base, 2
        while s in taken:
            s, n = f"{base}-{n}", n + 1
        r["slug"] = s
        taken.add(s)
    return rows


def fmt(iso):
    if not iso:
        return "Not disclosed"
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def days_to_disclose(r):
    if not (r.get("est_hit_date") and r.get("date_disclosed")):
        return None
    return (date.fromisoformat(r["date_disclosed"]) - date.fromisoformat(r["est_hit_date"])).days


def url(slug):
    return f"{SITE_URL}/incident/{slug}/"


def headline(r):
    if r.get("unverified"):   # the organisation has not confirmed anything, so no "took N days" framing
        return f"{r['organisation']}: unverified leak-site claim"
    d = days_to_disclose(r)
    if d is None:
        return f"{r['organisation']} cyber incident: hit date not disclosed"
    if d == 0:
        return f"{r['organisation']} told the public the same day"
    return f"{r['organisation']} took {d} day{'s' if d != 1 else ''} to tell the public"


def og_fields(r):
    """The fields drawn on the share image. If these change, the image must be redrawn."""
    return {k: r.get(k) for k in ("slug", "organisation", "sector", "attack_type", "status", "unverified",
                                  "est_hit_date", "date_hit_text", "date_disclosed")}


def og_hash(r):
    return hashlib.sha256(json.dumps(og_fields(r), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def initials(org):
    words = [w for w in re.split(r"[\s/&-]+", re.sub(r"\(.*?\)", "", org)) if w]
    return "".join(w[0] for w in words[:2]).upper()


def hue(s):
    h = 0
    for c in s:
        h = (h * 31 + ord(c)) % 360
    return h


def related_section(r, v, posts):
    """'Related on PQXposed': up to 3 sister-site posts that share tags (see scripts/crosspost.py). Omitted when nothing matches well."""
    hits = related(r, posts, v)
    if not hits:
        return ""
    li = "".join(f'<li><a href="{esc(p["url"])}" rel="noopener">{esc(p["title"])} {EXT_ICON}</a>'
                 f'<span class="rel-meta">{esc(fmt(p["date"]))} · {esc(", ".join(v["tags"][t]["label"] for t in p["tags"] if t in incident_tags(r, v)))}</span></li>'
                 for p in hits)
    return f"""
  <section class="related" id="pqx-related" data-tags="{esc(' '.join(incident_tags(r, v)))}" aria-labelledby="pqx-related-h">
    <h2 id="pqx-related-h">Related on <img class="pqx-logo" src="../../assets/pqxposed-logo.png" alt="PQXposed" width="78" height="22"></h2>
    <ul class="src">{li}</ul>
  </section>"""


def todo(r, guidance):
    types = guidance.get("by_data_type", [])
    impact = NEGATED.sub("", r.get("impact", ""))
    hits = [t for rule, name in TYPE_RULES if re.search(rule, impact, re.I)
            for t in types if t["data"] == name]
    return hits or types[:2]


def step_html(st):
    link = (f' <a href="{esc(st["url"])}" rel="noopener noreferrer">{esc(st.get("link", "More"))} {EXT_ICON}</a>'
            if str(st.get("url", "")).startswith("https://") else "")
    return f"<li>{esc(st['text'])}{link}</li>"


def what_to_do(r, guidance):
    """Steps from data_exposed when it is known; otherwise the impact-text fallback."""
    types, dt = r.get("data_exposed"), guidance.get("data_types", {})
    if types is None:
        items = "".join(f"<li><b>{esc(t['data'])}:</b> {esc(t['action'])}</li>" for t in todo(r, guidance))
        return f'\n  <h2>What you should do</h2>\n  <p>Not yet known exactly what was taken. Until the organisation says, these steps are a safe start.</p>\n  <ul class="todo">{items}</ul>'
    if not types:
        first = "".join(step_html(st) for st in dt.get("email", {}).get("steps", [])[:1])
        return ('\n  <h2>What was exposed</h2>\n  <p>The organisation has not said that any personal details were taken. '
                f'Still, watch for scam messages that mention this incident.</p>\n  <ul class="todo">{first}</ul>')
    types = sorted((t for t in types if t in dt), key=lambda t: dt[t]["priority"])
    claimed = " (claimed)" if r.get("unverified") else ""
    chips = "".join(f'<li>{esc(dt[t]["label"])}</li>' for t in types)
    groups = "".join(f'<div class="step"><h3>{esc(dt[t]["label"])}</h3><ol class="todo">{"".join(step_html(st) for st in dt[t]["steps"])}</ol></div>' for t in types)
    return (f'\n  <h2>What was exposed{claimed}</h2>\n  <ul class="chips">{chips}</ul>'
            f'\n  <h2>What you should do</h2>\n  <p class="hint">Most important first.</p>\n  <div class="steps">{groups}</div>')


# Same loader as the home page: live host only, never under Do Not Track / Global Privacy Control.
ANALYTICS_JS = """<script>
(function () {
  var off = navigator.doNotTrack === "1" || window.doNotTrack === "1" || navigator.globalPrivacyControl === true;
  window.va = window.va || function () { (window.vaq = window.vaq || []).push(arguments); };
  window.cxTrack = function (name) { if (!off) window.va("event", { name: name }); };
  if (off || location.hostname !== "cyberxposed.vercel.app") return;
  var s = document.createElement("script"); s.defer = true; s.src = "/_vercel/insights/script.js"; document.head.appendChild(s);
})();
</script>"""

SHARE_JS = """<script>
document.querySelectorAll("[data-share]").forEach(function (b) {
  b.hidden = false;
  b.addEventListener("click", function () {
    if (window.cxTrack) window.cxTrack("Share clicked");
    var d = { title: document.title, url: b.dataset.share };
    if (navigator.share) { navigator.share(d).catch(function () {}); return; }
    navigator.clipboard.writeText(d.url).then(function () { var t = b.querySelector("span"); var o = t.textContent; t.textContent = "Link copied"; setTimeout(function () { t.textContent = o; }, 1800); });
  });
});
</script>"""

SHARE_ICON = ('<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false"><path d="M8 10V2M5 5l3-3 3 3M3 9v4.5h10V9" '
              'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
EXT_ICON = ('<svg class="ic" viewBox="0 0 12 12" width="1em" height="1em" aria-hidden="true" focusable="false"><path d="M4 2.5h5.5V8M9.5 2.5L2.5 9.5" '
            'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def ld_json(data):
    """JSON for a <script> block: escape <, > and & so data like "</script>" can't end the block."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def shell(*, title, description, canonical, image, body, jsonld=None, depth=2, noindex=False):
    """Common page frame. `depth` = how many folders below the site root the page lives."""
    up = "../" * depth
    ld = f'\n<script type="application/ld+json">{ld_json(jsonld)}</script>' if jsonld else ""
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">{'<meta name="robots" content="noindex">' if noindex else ''}
<link rel="canonical" href="{esc(canonical)}">
<meta name="theme-color" content="#000000">
<meta property="og:type" content="article">
<meta property="og:site_name" content="cyberXposed">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(image)}">
<link rel="icon" href="{up}assets/favicon-32.png" type="image/png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Overpass:wght@400;600;800&family=Overpass+Mono:wght@500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/chrome.css">
<link rel="stylesheet" href="{up}assets/site.css">{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{chrome.nav(up)}
<main id="main">
{body}
</main>
{chrome.footer(up)}
{ANALYTICS_JS}
{SHARE_JS}
</body>
</html>
"""


def source_item(s):
    """A dead source links to its Internet Archive copy; a live one offers the copy as a quiet extra link."""
    archive = s.get("archive") if str(s.get("archive", "")).startswith("https://") else None
    href = archive if s.get("dead") and archive else s["url"]
    label = esc(s["label"]) + (" (archived copy)" if s.get("dead") and archive else "")
    extra = f' <a class="arc" href="{esc(archive)}" rel="noopener noreferrer">archived</a>' if archive and not s.get("dead") else ""
    return f'<li><a href="{esc(href)}" rel="noopener noreferrer">{label} {EXT_ICON}</a>{extra}</li>'


def updates_section(r):
    """Timeline of the record's `updates`, starting with the first public disclosure."""
    ups = r.get("updates") or []
    if not ups:
        return ""
    events = [] if ups[0].get("date") == r["date_disclosed"] else [
        {"date": r["date_disclosed"], "time_aedt": r.get("disclosure_time_aedt"), "summary": "First disclosed publicly."}]
    items = []
    for u in events + ups:
        when = esc(fmt(u.get("date"))) + (f" · {esc(u['time_aedt'])}" if u.get("time_aedt") else "")
        st = f' <span class="st" style="--sc:{STATUS_COLOUR.get(u["status"], STATUS_COLOUR["Unknown"])}">{esc(u["status"])}</span>' if u.get("status") else ""
        src = u.get("source") or {}
        link = (f' <a href="{esc(src["url"])}" rel="noopener noreferrer">{esc(src.get("label", "Source"))} {EXT_ICON}</a>'
                if str(src.get("url", "")).startswith("https://") else "")
        items.append(f'<li><time datetime="{esc(u.get("date"))}">{when}</time>{st}<p>{esc(u.get("summary", ""))}{link}</p></li>')
    return f'\n  <h2>Update history</h2>\n  <ol class="hist">{"".join(items)}</ol>'


UV_TIP = "Claimed by a leak site or threat actor. Not confirmed by the organisation."
UV_ICON = '<svg class="uv-i" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true" focusable="false"><circle cx="6" cy="6" r="5" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M6 5.2v3.3M6 3.4v.1" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>'


def logo_html(r, up="../../"):
    """Official logo (assets/logos/, see SOURCES.md) for confirmed incidents; initials otherwise."""
    if r.get("logo") and not r.get("unverified"):
        return f'<span class="logo" aria-hidden="true"><img src="{up}{esc(r["logo"])}" alt="" width="56" height="56"></span>'
    return (f'<span class="logo" style="--lc:hsl({hue(r["organisation"])} 70% 62%)" aria-hidden="true">'
            f'{esc(initials(r["organisation"]))}</span>')


def incident_page(r, guidance, v=None, posts=()):
    v = v or vocab()
    slug, d = r["slug"], days_to_disclose(r)
    colour = STATUS_COLOUR.get(r["status"], STATUS_COLOUR["Unknown"])
    title = headline(r) + " | cyberXposed"
    if r.get("unverified"):
        desc = (f"Unverified claim, first reported {fmt(r['date_disclosed'])}: {r['attack_type']} involving {r['organisation']} "
                f"({r['sector']}). Not confirmed by the organisation. {r['impact']}")[:300]
    else:
        desc = (f"{r['organisation']} ({r['sector']}) disclosed a cyber incident on {fmt(r['date_disclosed'])}: "
                f"{r['attack_type']}. {r['impact']}")[:300]
    uv = f'<span class="uv" title="{UV_TIP}">{UV_ICON}Unverified claim</span>' if r.get("unverified") else ""
    if r.get("unverified"):
        big, big_cls, big_txt = "Claim", "claim", "Claimed by a leak site or threat actor. Not confirmed by the organisation."
    elif d is None:
        big, big_cls, big_txt = "?", "", "Hit date not disclosed, so the delay can't be measured."
    else:
        big, big_cls, big_txt = str(d), "slow" if d > 30 else "", f"day{'s' if d != 1 else ''} from the attack to public disclosure"
    hit_text = r.get("date_hit_text") or ""
    if hit_text.strip().lower() in {fmt(r.get("est_hit_date")).lower(), (r.get("est_hit_date") or "").lower()}:
        hit_text = ""   # don't repeat the main value, e.g. "Not disclosed / Not disclosed"
    facts = [("Attack", esc(fmt(r.get("est_hit_date"))), esc(hit_text)),
             ("Disclosed", esc(fmt(r["date_disclosed"])), esc(r.get("disclosure_time_aedt") or ""))]
    cc = r.get("country", "AU")
    facts.append(("Country", f'<a href="../../?country={esc(cc)}#tracker">{esc(COUNTRY_NAMES.get(cc, cc))}</a>', ""))
    if r.get("records_impacted"):
        facts.append(("Records (AU)", f"{r['records_impacted']:,}", ""))
    ups = r.get("updates") or []
    if ups:
        facts.append(("Last update", esc(fmt(ups[-1].get("date"))), ""))
    dl = "".join(f"<div><dt>{k}</dt><dd>{v}{f'<span>{sub}</span>' if sub else ''}</dd></div>" for k, v, sub in facts)
    steps = what_to_do(r, guidance)
    sources = "".join(source_item(s) for s in r.get("sources", []) if str(s.get("url", "")).startswith("https://"))
    history = updates_section(r)
    notes = f'<details class="notes"><summary>Notes on this record</summary><p>{esc(r["notes"])}</p></details>' if r.get("notes") else ""
    fix = esc("https://github.com/meemimos/cyberXposed/issues/new?" + urlencode(
        {"template": "correction.yml", "title": f"Correction: {r['organisation']}", "organisation": r["organisation"], "disclosed": r["date_disclosed"]}))
    body = f"""<article class="inc wrap wide" style="--sc:{colour}">
  <nav class="crumb" aria-label="Breadcrumb"><a href="../../#tracker">Incidents</a><span aria-hidden="true">/</span><span>{esc(r['sector'])}</span></nav>
  <header class="inc-head">
    {logo_html(r)}
    <div class="inc-title"><p class="eyebrow">{esc(r['sector'])}<span class="sep" aria-hidden="true">·</span>{esc(r['attack_type'])}</p><h1>{esc(r['organisation'])}</h1></div>
    <div class="inc-tools"><span class="st">{esc(r['status'])}</span>{uv}<button type="button" class="share" data-share="{esc(url(slug))}" hidden>{SHARE_ICON}<span>Share</span></button></div>
  </header>
  <section class="glance" aria-label="At a glance">
    <div class="g-big"><b class="{big_cls}">{big}</b><span>{esc(big_txt)}</span></div>
    <dl class="facts">{dl}</dl>
  </section>
  <div class="inc-grid">
    <div class="inc-main">
      <h2>What happened</h2>
      <p class="impact">{esc(r['impact'])}</p>{notes}
{steps}
      <p class="more">New to this? Read the <a href="../../#safe">plain-English stay-safe guide</a>.</p>
    </div>
    <aside class="inc-side">{history}
      <h2>Sources</h2>
      <ul class="src">{sources}</ul>{related_section(r, v, posts)}
      <p class="side-links"><a href="../../#tracker">All incidents</a><a href="{fix}" target="_blank" rel="noopener">Suggest a correction</a></p>
    </aside>
  </div>
</article>"""
    jsonld = {
        "@context": "https://schema.org", "@type": "NewsArticle",
        "headline": headline(r), "description": desc, "url": url(slug),
        "image": [f"{SITE_URL}/og/{slug}.png"], "datePublished": r["date_disclosed"],
        "about": {"@type": "Organization", "name": r["organisation"]},
        "publisher": {"@type": "Organization", "name": "cyberXposed", "url": SITE_URL + "/"},
        "isBasedOn": [s["url"] for s in r.get("sources", [])],
    }
    return shell(noindex=bool(r.get("unverified")), title=title, description=desc, canonical=url(slug), image=f"{SITE_URL}/og/{slug}.png",
                 body=body, jsonld=jsonld)


def build_incident_pages(rows, guidance, root=ROOT):
    v = vocab(root)
    posts = load_posts(v, root)
    """Write incident/<slug>/index.html for every record and remove pages for slugs that no longer exist."""
    out = root / "incident"
    want = {r["slug"] for r in rows}
    if out.exists():
        for p in out.iterdir():
            if p.is_dir() and p.name not in want:
                shutil.rmtree(p)
    for r in rows:
        p = out / r["slug"] / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(incident_page(r, guidance, v, posts), encoding="utf-8")
    return len(rows)


def check_og(rows, root=ROOT):
    """Return problems if any share image is missing or out of date (see scripts/build_og.py)."""
    man_path = root / "og" / "manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    bad = [r["slug"] for r in rows if man.get(r["slug"]) != og_hash(r) or not (root / "og" / f"{r['slug']}.png").exists()]
    import scorecard
    if man.get("_scorecard") != scorecard.share_hash(rows) or not (root / "og" / "scorecard.png").exists():
        bad.append("scorecard")
    return bad
