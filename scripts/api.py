"""Public JSON API (v1) and the embeddable latest-incidents widget.

Everything here is a static file written at build time, so the API costs nothing to serve:

  api/v1/index.json                  what's available, licence, counts
  api/v1/incidents.json              every incident, newest disclosure first
  api/v1/incidents/<slug>.json       one incident
  api/v1/countries/<code>.json       incidents for one country code (au, nz, uk, us, ca, global)
  api/v1/sectors/<sector>.json       incidents for one primary sector (same slugs as /sector/<slug>/)
  api/v1/latest.json                 compact list (newest first) that the widget reads
  api/v1/stats.json                  headline figures, same rules as the scorecard
  api/v1/schema.json                 JSON Schema for one incident record

Rules:
- v1 never breaks. Adding a field is fine; renaming or removing one, or changing its meaning, needs api/v2/.
- Output depends only on the data files (no clock), so CI can check it is in sync.
- Unverified leak-site claims are included but flagged `unverified: true`, and their `days_to_disclose`
  is null: the organisation hasn't confirmed anything, so there is no disclosure delay to report (same as the site).
- Stats leave unverified records out, like the scorecard.

The widget (embed/latest/) is one small HTML file that reads api/v1/latest.json from the same origin.
"""
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

from pages import SITE_URL, days_to_disclose, esc, shell, url
from seo import primary_sector, sector_slug

VERSION = "v1"
LICENCE = {"name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/",
           "attribution": "Data: cyberXposed (cyberxposed.vercel.app), CC BY 4.0. Keep the original sources linked."}
FIELDS = ("slug", "organisation", "aliases", "sector", "country", "status", "attack_type", "impact", "records_impacted",
          "data_exposed", "date_hit_text", "est_hit_date", "date_disclosed", "disclosure_time_aedt", "unverified",
          "location", "sources", "updates", "notes")


def api_url(path):
    return f"{SITE_URL}/api/{VERSION}/{path}"


def record(r):
    """Public shape of one incident. Missing optional fields become null so every record has the same keys."""
    out = {k: r.get(k) for k in FIELDS}
    out["unverified"] = bool(r.get("unverified"))
    out["aliases"] = r.get("aliases") or []
    out["updates"] = r.get("updates") or []
    out["sector_slug"] = sector_slug(primary_sector(r["sector"]))
    out["days_to_disclose"] = None if out["unverified"] else days_to_disclose(r)
    out["url"] = url(r["slug"])
    out["api_url"] = api_url(f"incidents/{r['slug']}.json")
    out["image"] = f"{SITE_URL}/og/{r['slug']}.png"
    out["logo"] = f"{SITE_URL}/{r['logo']}" if r.get("logo") and not out["unverified"] else None
    return out


def newest_first(rows):
    return sorted(rows, key=lambda r: (r["date_disclosed"], r["slug"]), reverse=True)


def meta(rows, **extra):
    return {"version": VERSION, "updated": max(r["date_disclosed"] for r in rows) if rows else None,
            "count": len(rows), "licence": LICENCE, "docs": f"{SITE_URL}/api/", **extra}


def stats(rows):
    ok = [r for r in rows if not r["unverified"]]
    known = [r["days_to_disclose"] for r in ok if r["days_to_disclose"] is not None]
    by = lambda key: dict(sorted(((k, len(v)) for k, v in _group(ok, key).items()), key=lambda kv: (-kv[1], kv[0])))
    return {"incidents": len(rows), "verified": len(ok), "unverified": len(rows) - len(ok),
            "median_days_to_disclose": median(known) if known else None, "with_known_hit_date": len(known),
            "records_impacted_au": sum(r["records_impacted"] or 0 for r in ok if r["country"] == "AU"),
            "by_country": by("country"), "by_sector": by("sector_slug"), "by_status": by("status"),
            "by_year": by(lambda r: r["date_disclosed"][:4]),
            "note": "Unverified leak-site claims are excluded. records_impacted_au counts Australian incidents only."}


def _group(rows, key):
    g = defaultdict(list)
    for r in rows:
        g[key(r) if callable(key) else r[key]].append(r)
    return g


def latest_row(r):
    return {k: r[k] for k in ("slug", "organisation", "sector", "sector_slug", "country", "status", "attack_type",
                               "date_disclosed", "days_to_disclose", "unverified", "url")}


SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": api_url("schema.json"),
    "title": "cyberXposed incident (API v1)",
    "type": "object",
    "required": ["slug", "organisation", "sector", "sector_slug", "country", "status", "attack_type", "date_disclosed",
                 "unverified", "sources", "url", "api_url"],
    "properties": {
        "slug": {"type": "string", "pattern": "^[a-z0-9]+(-[a-z0-9]+)*$", "description": "Stable id; never changes once published."},
        "organisation": {"type": "string"},
        "aliases": {"type": "array", "items": {"type": "string"}},
        "sector": {"type": "string"},
        "sector_slug": {"type": "string", "description": "Primary sector, as used in /sector/<slug>/ and api/v1/sectors/<slug>.json"},
        "country": {"type": "string", "description": "AU, NZ, UK, US, CA or GLOBAL"},
        "status": {"enum": ["Investigating", "Contained", "Resolved", "Unknown"]},
        "attack_type": {"type": "string"},
        "impact": {"type": ["string", "null"]},
        "records_impacted": {"type": ["integer", "null"], "description": "Australian records where known."},
        "data_exposed": {"type": ["array", "null"], "items": {"type": "string"},
                         "description": "null = not yet known; [] = a source says no personal data was taken."},
        "date_hit_text": {"type": ["string", "null"], "description": "Hit date as the sources word it."},
        "est_hit_date": {"type": ["string", "null"], "format": "date"},
        "date_disclosed": {"type": "string", "format": "date", "description": "First public statement, AEDT."},
        "disclosure_time_aedt": {"type": ["string", "null"]},
        "days_to_disclose": {"type": ["integer", "null"], "description": "date_disclosed - est_hit_date; null if unknown or unverified."},
        "unverified": {"type": "boolean", "description": "true = a leak-site or third-party claim the organisation has not confirmed."},
        "location": {"type": ["object", "null"]},
        "sources": {"type": "array", "minItems": 1, "items": {"type": "object", "required": ["label", "url"],
                    "properties": {"label": {"type": "string"}, "url": {"type": "string"}}}},
        "updates": {"type": "array"},
        "notes": {"type": ["string", "null"]},
        "url": {"type": "string"}, "api_url": {"type": "string"}, "image": {"type": "string"}, "logo": {"type": ["string", "null"]},
    },
}


def check(recs):
    """Minimal schema check (no dependencies): required keys, types of the key fields, slug and status values."""
    import re
    errs = []
    status = set(SCHEMA["properties"]["status"]["enum"])
    for r in recs:
        missing = [k for k in SCHEMA["required"] if r.get(k) in (None, "")]
        if missing: errs.append(f"{r.get('slug')}: missing {', '.join(missing)}")
        if not re.fullmatch(SCHEMA["properties"]["slug"]["pattern"], r.get("slug") or ""): errs.append(f"{r.get('slug')}: bad slug")
        if r.get("status") not in status: errs.append(f"{r['slug']}: bad status {r.get('status')!r}")
        if set(r) != set(SCHEMA["properties"]): errs.append(f"{r['slug']}: keys differ from schema")
        if r["days_to_disclose"] is not None and not isinstance(r["days_to_disclose"], int): errs.append(f"{r['slug']}: days_to_disclose")
    return errs


def _write(path, obj, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":")) if compact else json.dumps(obj, indent=1, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")


def build(rows, root):
    """Write api/v1/, the docs page api/index.html and embed/latest/index.html. Returns the number of JSON files."""
    import shutil
    base = root / "api" / VERSION
    shutil.rmtree(base, ignore_errors=True)  # removed incidents disappear rather than linger
    recs = newest_first([record(r) for r in rows])
    errs = check(recs)
    if errs:
        raise SystemExit("API records fail the schema:\n  " + "\n  ".join(errs[:10]))
    n = 0
    def w(p, o):
        nonlocal n; _write(base / p, o, compact=p == "latest.json"); n += 1
    w("incidents.json", {"meta": meta(recs), "data": recs})
    for r in recs:
        w(f"incidents/{r['slug']}.json", {"meta": meta([r]), "data": r})
    countries, sectors = _group(recs, "country"), _group(recs, "sector_slug")
    for c, rs in countries.items():
        w(f"countries/{c.lower()}.json", {"meta": meta(rs, country=c), "data": rs})
    for s, rs in sectors.items():
        w(f"sectors/{s}.json", {"meta": meta(rs, sector=s), "data": rs})
    w("latest.json", {"meta": meta(recs), "data": [latest_row(r) for r in recs]})
    w("stats.json", {"meta": meta(recs), "data": stats(recs)})
    w("schema.json", SCHEMA)
    w("index.json", {"meta": meta(recs), "endpoints": {
        "incidents": api_url("incidents.json"), "incident": api_url("incidents/{slug}.json"),
        "country": api_url("countries/{code}.json"), "sector": api_url("sectors/{slug}.json"),
        "latest": api_url("latest.json"), "stats": api_url("stats.json"), "schema": api_url("schema.json")},
        "countries": sorted(c.lower() for c in countries), "sectors": sorted(sectors)})
    (root / "api" / "index.html").write_text(docs_page(recs, sorted(c.lower() for c in countries), sorted(sectors)), encoding="utf-8")
    (root / "embed" / "latest").mkdir(parents=True, exist_ok=True)
    (root / "embed" / "latest" / "index.html").write_text(WIDGET, encoding="utf-8")
    return n


# ---------------------------------------------------------------- widget
# Query string: n (1-10, default 5), country (au, nz, uk, us, ca, global, all; default au),
# sector (a sector slug), theme (dark|light|auto, default auto), verified=1 (hide unverified claims).
WIDGET = """<!doctype html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Latest cyber incidents | cyberXposed</title><meta name="robots" content="noindex">
<style>
:root{color-scheme:light dark}body{--bg:#000;--card:#0f0f11;--ink:#f5f5f7;--mute:#9a9aa0;--line:#1c1c20;--cyan:#2ee6f2;--pill:#1c1c20}
.light{--bg:#fff;--card:#f5f5f7;--ink:#1d1d1f;--mute:#5f5f66;--line:#e5e5ea;--cyan:#0071a4;--pill:#e8e8ed}
@media (prefers-color-scheme:light){.auto{--bg:#fff;--card:#f5f5f7;--ink:#1d1d1f;--mute:#5f5f66;--line:#e5e5ea;--cyan:#0071a4;--pill:#e8e8ed}}
*{box-sizing:border-box}html{background:transparent}body{margin:0;background:transparent;color:var(--ink);font:15px/1.45 -apple-system,system-ui,"Segoe UI",sans-serif}
.w{background:var(--card);border-radius:18px;padding:16px 18px 12px}
h1{margin:0 0 4px;font-size:15px;font-weight:650;letter-spacing:-.01em}h1 small{font-weight:500;color:var(--mute);font-size:13px;margin-left:6px}
ol{list-style:none;margin:0;padding:0}li+li{border-top:1px solid var(--line)}
a.r{display:grid;grid-template-columns:10px 1fr auto;gap:2px 10px;align-items:baseline;padding:11px 0;color:inherit;text-decoration:none}
a.r:focus-visible{outline:2px solid var(--cyan);outline-offset:2px;border-radius:8px}
.d{width:8px;height:8px;border-radius:50%;align-self:center}
.o{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}a.r:hover .o{color:var(--cyan)}
.t{font:500 12px ui-monospace,Menlo,Consolas,monospace;color:var(--mute);white-space:nowrap}
.m{grid-column:2/-1;font-size:13px;color:var(--mute)}
.p{display:inline-block;margin-left:6px;padding:1px 8px;border-radius:99px;background:var(--pill);font-size:11px;font-weight:600;color:var(--mute);vertical-align:1px}
.f{display:flex;justify-content:space-between;gap:10px;margin-top:6px;padding-top:10px;border-top:1px solid var(--line);font-size:12px;color:var(--mute)}
.f a{color:var(--mute);text-decoration:none;font-weight:500;display:inline-flex;gap:6px;align-items:center}.f a img{display:block;height:20px;width:auto}.f a:hover img{opacity:.85}
.light .f a img{filter:brightness(.72) saturate(1.6)}@media (prefers-color-scheme:light){.auto .f a img{filter:brightness(.72) saturate(1.6)}}
.e{color:var(--mute);font-size:13px;padding:12px 0}
</style></head><body class="auto"><div class="w"><h1>Latest cyber incidents<small id="s"></small></h1><ol id="l" aria-live="polite"><li class="e">Loading…</li></ol>
<div class="f"><span>Data CC BY 4.0</span><a id="v" href="https://cyberxposed.vercel.app/" target="_blank" rel="noopener" aria-label="via cyberXposed">via <img src="../../assets/logo-embed.webp" alt="cyberXposed" width="111" height="20"></a></div></div>
<script>
(function(){
var q=new URLSearchParams(location.search),n=Math.min(10,Math.max(1,parseInt(q.get("n"),10)||5)),
c=(q.get("country")||"au").toUpperCase(),s=q.get("sector")||"",th=q.get("theme"),ver=q.get("verified")==="1",
C={Investigating:"#ff3d5e",Unknown:"#ffb020",Contained:"#6f9bff",Resolved:"#3dff8f"},
N={AU:"Australia",NZ:"New Zealand",UK:"United Kingdom",US:"United States",CA:"Canada",GLOBAL:"Global"},
M=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],l=document.getElementById("l");
if(th==="dark"||th==="light")document.body.className=th==="light"?"light":"";
document.getElementById("s").textContent=(c==="ALL"?"":N[c]||c)+(s?" · "+s.replace(/-/g," "):"");
function e(t){var d=document.createElement("div");d.textContent=t;return d.innerHTML}
function f(d){var p=d.split("-");return +p[2]+" "+M[p[1]-1]}
function size(){parent.postMessage({cxEmbed:"latest",height:document.documentElement.scrollHeight},"*")}
fetch("../../api/v1/latest.json").then(function(r){return r.json()}).then(function(j){
var rows=j.data.filter(function(r){return(c==="ALL"||r.country===c)&&(!s||r.sector_slug===s)&&!(ver&&r.unverified)}).slice(0,n);
l.innerHTML=rows.length?rows.map(function(r){
var k=r.unverified?"Unverified claim":r.days_to_disclose==null?"Hit date not disclosed":r.days_to_disclose===0?"Disclosed same day":"Took "+r.days_to_disclose+" day"+(r.days_to_disclose===1?"":"s")+" to disclose";
return'<li><a class="r" href="'+e(r.url)+'?ref=embed" target="_blank" rel="noopener"><span class="d" style="background:'+(C[r.status]||"#9a9aa0")+'" title="'+e(r.status)+'"></span><span class="o">'+e(r.organisation)+(r.unverified?'<span class="p">ⓘ Unverified claim</span>':"")+'</span><span class="t">'+f(r.date_disclosed)+'</span><span class="m">'+e(r.attack_type)+" · "+k+"</span></a></li>"}).join(""):'<li class="e">No incidents match.</li>';
size()}).catch(function(){l.innerHTML='<li class="e">Couldn\\u2019t load incidents. <a href="https://cyberxposed.vercel.app/" target="_blank" rel="noopener">Open cyberXposed</a></li>';size()});
addEventListener("resize",size)})();
</script></body></html>
"""


# ---------------------------------------------------------------- docs page
def docs_page(recs, countries, sectors):
    ex = json.dumps(next(r for r in recs if not r["unverified"] and r["days_to_disclose"] is not None), indent=2, ensure_ascii=False)
    snippet = ('<iframe src="https://cyberxposed.vercel.app/embed/latest/?n=5&country=au" title="Latest cyber incidents from cyberXposed"\n'
               '  width="100%" height="420" style="border:0;max-width:520px" loading="lazy"></iframe>\n'
               '<script>addEventListener("message",function(e){if(e.origin==="https://cyberxposed.vercel.app"&&e.data.cxEmbed==="latest")\n'
               '  document.querySelectorAll(\'iframe[src*="/embed/latest/"]\').forEach(function(f){f.style.height=e.data.height+"px"})})</script>')
    row = lambda p, d: f"<tr><td><code>{esc(p)}</code></td><td>{d}</td></tr>"
    body = f"""<section class="inc wrap api">
  <p class="crumb"><a href="../">Home</a> <span aria-hidden="true">/</span> API</p>
  <h1>Open data API</h1>
  <p class="lede">Every incident on cyberXposed as static JSON. Free, no key, no rate limit, CORS open. Data is <a href="{LICENCE['url']}">CC BY 4.0</a>.</p>

  <h2>Endpoints</h2>
  <p>Base URL <code>{SITE_URL}/api/v1/</code></p>
  <div class="tbl"><table>
  <thead><tr><th>Path</th><th>Returns</th></tr></thead><tbody>
  {row("incidents.json", f"All {len(recs)} incidents, newest disclosure first")}
  {row("incidents/{slug}.json", "One incident. The slug is in every incident page URL and never changes.")}
  {row("countries/{code}.json", "One country: " + ", ".join(f"<code>{c}</code>" for c in countries))}
  {row("sectors/{slug}.json", f"One primary sector ({len(sectors)}), e.g. <code>{sectors[0]}</code>")}
  {row("latest.json", "Compact list for widgets and tickers")}
  {row("stats.json", "Counts and the median days to disclose (verified incidents only)")}
  {row("schema.json", "JSON Schema for one incident")}
  {row("index.json", "This list, machine-readable")}
  </tbody></table></div>
  <p>Every response is <code>{{"meta": {{...}}, "data": ...}}</code>. <code>meta.updated</code> is the latest disclosure date in the response.</p>

  <h2>Unverified claims</h2>
  <p>Leak-site or third-party claims the organisation hasn't confirmed are included with <code>"unverified": true</code> and <code>"days_to_disclose": null</code>. Filter them out if you only want confirmed incidents. <code>stats.json</code> already leaves them out.</p>

  <h2>Examples</h2>
  <pre><code>curl -s {SITE_URL}/api/v1/countries/au.json | jq '.data[0].organisation'</code></pre>
  <pre><code>const r = await fetch("{SITE_URL}/api/v1/latest.json");
const {{ data }} = await r.json();
console.log(data.filter(i =&gt; !i.unverified).slice(0, 5));</code></pre>
  <pre><code>import requests
rows = requests.get("{SITE_URL}/api/v1/incidents.json").json()["data"]
slow = sorted((r for r in rows if r["days_to_disclose"] is not None), key=lambda r: -r["days_to_disclose"])</code></pre>

  <h2>One record</h2>
  <pre class="tall"><code>{esc(ex)}</code></pre>

  <h2 id="embed">Embed the latest incidents</h2>
  <p>A small list (under 15&nbsp;KB, no cookies, no tracking, no third-party requests) that links each incident back to its page.</p>
  <div class="emb">
    <iframe src="../embed/latest/?n=5&amp;country=au&amp;theme=dark" title="Latest cyber incidents from cyberXposed"></iframe>
    <div>
      <p>Options go in the URL: <code>n</code> (1 to 10), <code>country</code> ({", ".join(countries)} or all), <code>sector</code> (a sector slug), <code>theme</code> (dark, light or auto) and <code>verified=1</code> to hide unverified claims.</p>
      <pre><code>{esc(snippet)}</code></pre>
      <p class="mute">The script is optional. It resizes the frame to fit the list.</p>
    </div>
  </div>

  <h2>Versioning</h2>
  <p><code>v1</code> only ever gains fields. Renaming or removing a field, or changing what it means, ships as <code>v2</code> beside it.</p>

  <h2>Licence and credit</h2>
  <p>Code is MIT. Data is <a href="{LICENCE['url']}">CC BY 4.0</a>: credit "cyberXposed" with a link, and keep the original sources linked. Suggested citation:</p>
  <pre><code>cyberXposed. Australian cyber incident disclosure tracker (API v1). {SITE_URL}/api/ . CC BY 4.0. Accessed &lt;date&gt;.</code></pre>
  <p>Spotted a mistake? Every incident page has a "Correct the record" link.</p>
</section>
<style>
.api{{max-width:880px}}.api h2{{margin:36px 0 10px;font-size:20px}}.api .lede{{font-size:18px;color:#c7c7cc}}
.api code{{font:500 .9em "Overpass Mono",ui-monospace,monospace;background:#16161a;border-radius:6px;padding:1px 6px}}
.api pre{{background:#0f0f11;border-radius:14px;padding:14px 16px;overflow:auto}}.api pre code{{background:none;padding:0;font-size:13px;line-height:1.55}}
.api pre.tall{{max-height:360px}}.api .tbl{{overflow-x:auto}}.api table{{border-collapse:collapse;width:100%}}
.api td,.api th{{text-align:left;padding:10px 12px 10px 0;border-bottom:1px solid #1c1c20;vertical-align:top}}.api th{{color:#9a9aa0;font-weight:600}}
.api .emb iframe{{display:block;width:100%;max-width:460px;height:430px;border:0;border-radius:18px;margin:8px 0 16px}}.api pre code{{white-space:pre-wrap;overflow-wrap:anywhere}}
.api .mute{{color:#9a9aa0;font-size:14px}}@media(max-width:760px){{.api thead{{display:none}}.api tr{{display:block;padding:10px 0;border-bottom:1px solid #1c1c20}}.api td{{display:block;border:0;padding:3px 0}}}}
</style>"""
    return shell(title="Open data API and embed | cyberXposed", description="Free JSON API for every cyber incident cyberXposed tracks, plus an embeddable latest-incidents widget. CC BY 4.0.",
                 canonical=f"{SITE_URL}/api/", image=f"{SITE_URL}/og/home.png", body=body, depth=1,
                 jsonld={"@context": "https://schema.org", "@type": "Dataset", "name": "cyberXposed cyber incident disclosures",
                         "description": "Cyber incidents affecting Australians: hit date, public disclosure date, status, attack type and sources.",
                         "url": f"{SITE_URL}/api/", "license": LICENCE["url"], "creator": {"@type": "Organization", "name": "cyberXposed"},
                         "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": api_url("incidents.json")},
                                          {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{SITE_URL}/data/incidents.csv"}]})
