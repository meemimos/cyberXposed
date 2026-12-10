"""Disclosure scorecard: who told the public fastest and slowest, by sector and year.

All figures are computed at build time from data/incidents.json and rendered as plain HTML
and inline SVG (no JavaScript needed to read them). scripts/build.py injects the section into
src/index.html at __SCORECARD__ and writes an embeddable copy to embed/scorecard/index.html.
"""
import html
import re
from datetime import date
from statistics import median

SITE_URL = "https://cyberxposed.vercel.app"


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def days(r):
    if not (r.get("est_hit_date") and r.get("date_disclosed")):
        return None
    return (date.fromisoformat(r["date_disclosed"]) - date.fromisoformat(r["est_hit_date"])).days


def sector(s):
    return re.split(r"\s*[/(]", s, maxsplit=1)[0].strip()


def med(xs):
    m = median(xs)
    return int(m) if m == int(m) else round(m, 1)


def stats(rows):
    known = [(r, days(r)) for r in rows if days(r) is not None]
    ds = [d for _, d in known]
    by = lambda key: {k: v for k, v in sorted(
        ((k, [d for r, d in known if key(r) == k]) for k in {key(r) for r, _ in known}), key=lambda kv: kv[0]) if len(v) >= 2}
    order = sorted(known, key=lambda x: (x[1], x[0]["date_disclosed"]))
    return {
        "n": len(rows), "known": len(known), "unknown": len(rows) - len(known),
        "median": med(ds) if ds else None, "over30": sum(1 for d in ds if d > 30),
        "fastest": order[:5], "slowest": sorted(known, key=lambda x: (-x[1], x[0]["date_disclosed"]))[:5],
        "slowest_all": sorted(known, key=lambda x: (-x[1], x[0]["date_disclosed"])),
        "sector": {k: (med(v), len(v)) for k, v in by(lambda r: sector(r["sector"])).items()},
        "year": {k: (med(v), len(v)) for k, v in by(lambda r: r["date_disclosed"][:4]).items()},
    }


def bar_chart(cid, title, data, colour):
    """Horizontal bar chart as inline SVG plus a data table for screen readers. data: {label: (median, n)}."""
    if not data:
        return ""
    rows = list(data.items())
    hi = max(v for v, _ in data.values()) or 1
    lw, bw, rh = 148, 152, 26
    h = rh * len(rows) + 8
    bars = []
    for i, (k, (v, n)) in enumerate(rows):
        y = i * rh + 4
        w = max(2, v / hi * bw)
        bars.append(f'<text x="{lw - 8}" y="{y + 15}" text-anchor="end" class="sc-l">{esc(k)}</text>'
                    f'<rect x="{lw}" y="{y + 3}" width="{w:.1f}" height="16" rx="3" fill="{colour}"/>'
                    f'<text x="{lw + w + 6:.1f}" y="{y + 15}" class="sc-v">{v:g}d <tspan class="sc-n">n={n}</tspan></text>')
    alt = f"{title}. " + "; ".join(f"{k}: median {v:g} days from {n} incidents" for k, (v, n) in rows) + "."
    table = ("<table class=\"sr\"><caption>" + esc(title) + "</caption><tr><th>Group</th><th>Median days</th><th>Incidents</th></tr>"
             + "".join(f"<tr><td>{esc(k)}</td><td>{v:g}</td><td>{n}</td></tr>" for k, (v, n) in rows) + "</table>")
    svg = (f'<svg id="{cid}" class="sc-svg" viewBox="0 0 {lw + bw + 100} {h}" role="img" aria-label="{esc(alt)}" xmlns="http://www.w3.org/2000/svg">'
           f'<style>.sc-l,.sc-v{{font:12px ui-monospace,Menlo,Consolas,monospace;fill:#ededed}}.sc-l{{fill:#c7c7cc}}.sc-n{{fill:#9a9aa0}}</style>'
           + "".join(bars) + "</svg>")
    return f'<figure class="sc-fig"><figcaption>{esc(title)}</figcaption>{svg}{table}</figure>'


def ranking(title, items, slow=False):
    li = "".join(f'<li><span class="sc-org">{esc(r["organisation"])}</span><span class="sc-d{" slow" if slow and d > 30 else ""}">{d}<small> day{"s" if d != 1 else ""}</small></span>'
                 f'<span class="sc-meta">{esc(sector(r["sector"]))} · disclosed {date.fromisoformat(r["date_disclosed"]).strftime("%b %Y")}</span></li>'
                 for r, d in items)
    return f'<div class="sc-rank"><h3>{esc(title)}</h3><ol>{li}</ol></div>'


def hero(s):
    """Three headline numbers, big enough to read in a screenshot."""
    worst = s["slowest"][0] if s["slowest"] else None
    w = (f'<div class="sc-h sc-h-worst"><span class="sc-hl">Longest wait</span><b>{worst[1]}<small> days</small></b>'
         f'<span>{esc(worst[0]["organisation"])} took {worst[1]} days to tell the public.</span></div>') if worst else ""
    return f"""<div class="sc-hero">
    {w}
    <div class="sc-h"><span class="sc-hl">Typical wait</span><b>{s['median'] if s['median'] is not None else '—'}<small> days</small></b><span>median from the attack to the first public statement</span></div>
    <div class="sc-h"><span class="sc-hl">Over 30 days</span><b>{s['over30']}<small> of {s['known']}</small></b><span>organisations took more than a month to say anything</span></div>
  </div>"""


def race(items, top=10):
    """Ranked bars for the slowest disclosures. Over 30 days glows red; the dashed line marks 30 days."""
    items = items[:top]
    if not items:
        return ""
    hi = max(d for _, d in items) or 1
    mark = min(100, 30 / hi * 100)
    rows = "".join(
        f'<li class="sc-bar{" hot" if d > 30 else ""}" style="--w:{max(1.5, d / hi * 100):.1f}%;--i:{i}">'
        f'<span class="sc-rk">{i + 1}</span><span class="sc-who"><b title="{esc(r["organisation"])}">{esc(re.sub(r" [(].*?[)]", "", r["organisation"]))}</b><small>{esc(sector(r["sector"]))} · {date.fromisoformat(r["date_disclosed"]).strftime("%b %Y")}</small></span>'
        f'<span class="sc-trk"><i></i></span><span class="sc-dd">{d}<small>d</small></span></li>'
        for i, (r, d) in enumerate(items))
    return f"""<div class="sc-race" style="--mark:{mark:.1f}%">
    <div class="sc-race-h"><h3>Slowest to tell the public</h3><span class="sc-key"><i></i>30 days</span></div>
    <ol>{rows}</ol>
  </div>"""


def fastest(items):
    li = "".join(f'<li><b>{esc(r["organisation"])}</b><span>{d} day{"s" if d != 1 else ""}</span></li>' for r, d in items)
    return f'<div class="sc-fast"><h3>Fastest to tell the public</h3><ol>{li}</ol></div>'


def panel(rows, key, label, hidden=False):
    s = stats(rows)
    return f"""<div class="sc-panel" data-set="{key}"{' hidden' if hidden else ''}>
  <p class="sc-scope">{esc(label)}</p>
  {hero(s)}
  {race(s["slowest_all"])}
  <p class="sc-note">{s['unknown']} of {s['n']} never said when the attack happened, so they can't be ranked.</p>
  {fastest(s["fastest"])}
  <div class="sc-charts">
    {bar_chart(f"sc-sector-{key}", "Median days to disclose by sector", s["sector"], "#2ee6f2")}
    {bar_chart(f"sc-year-{key}", "Median days to disclose by year of disclosure", s["year"], "#ffb020")}
  </div>
</div>"""


LAW = """<div class="sc-law">
  <h3>What the rules say</h3>
  <ul>
    <li><b>Notifiable Data Breaches scheme.</b> An organisation that suspects an eligible data breach generally has 30 days to assess whether it is likely to cause serious harm, and must then notify affected people and the OAIC. <a href="https://www.oaic.gov.au/privacy/your-privacy-rights/data-breaches/what-is-a-notifiable-data-breach" rel="noopener">OAIC: What is a notifiable data breach</a></li>
    <li><b>Ransomware payments.</b> Under section 27 of the Cyber Security Act 2024, reporting business entities must report a ransomware or cyber extortion payment within 72 hours. <a href="https://www.cyber.gov.au/report-and-recover/report/ransomware-payment-and-cyber-extortion-payment-reporting" rel="noopener">cyber.gov.au: Ransomware payment reporting</a></li>
    <li><b>Critical infrastructure.</b> Responsible entities under the SOCI Act must report a critical cyber incident within 12 hours of becoming aware of it, and other cyber incidents within 72 hours. <a href="https://www.cisc.gov.au/resources-subsite/Documents/mcir-guidance.pdf" rel="noopener">CISC: Mandatory cyber incident reporting guidance (PDF)</a></li>
  </ul>
  <p class="sc-note">These are reports to regulators, not to the public. The scorecard measures public disclosure dates only. It is not a finding that any organisation breached the law.</p>
</div>"""

METHOD = """<details class="sc-method"><summary>Methodology</summary>
  <p><b>Days to disclose</b> = first public disclosure date minus the estimated hit date, both in AEDT. When a source gives a fuzzy hit date we use the rules in CONTRIBUTING.md ("early month" = 1st, "mid-month" = 15th, month only = 1st), so some figures are approximate.</p>
  <p>Incidents where the organisation never said when the attack happened are counted in "never said when", and left out of medians and rankings. Sector and year medians need at least 2 incidents. Sectors are grouped by their first word (e.g. "Healthcare / pathology" counts as Healthcare).</p>
  <p>By default the scorecard covers <b>verified Australian</b> incidents. Unverified leak-site claims and global supply-chain attacks are included only when you switch them on. Figures change as incidents are added or dates are corrected.</p>
</details>"""


def section(rows):
    au = [r for r in rows if r.get("country", "AU") == "AU" and not r.get("unverified")]
    return f"""<section class="band" id="scorecard"><div class="wrap">
  <p class="kicker">scorecard<i>//</i>days to disclose<i>//</i>computed from the data</p>
  <h2>Who kept people in the dark longest?</h2>
  <p class="lead">How long organisations took to tell the public after a cyber attack. Built from public disclosure dates; every incident has two sources.</p>
  <label class="sc-toggle"><input type="checkbox" id="scAll"> Include unverified claims and global attacks</label>
  {panel(au, "au", f"Verified Australian incidents ({len(au)})")}
  {panel(rows, "all", f"All incidents, including unverified and global ({len(rows)})", hidden=True)}
  <div class="sc-tools">
    <button type="button" class="chip sc-share" id="scShare"><svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true" focusable="false"><path d="M8 10V2M5 5l3-3 3 3M3 9v4.5h10V9" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>Share the scorecard</button>
    <a class="chip" href="og/scorecard.png" download="cyberxposed-scorecard.png">Download share image</a>
    <button type="button" class="chip" data-dl="svg">Download charts (SVG)</button>
    <button type="button" class="chip" data-dl="png">Download charts (PNG)</button>
    <button type="button" class="chip" id="scEmbed" aria-expanded="false" aria-controls="scEmbedBox">Embed</button>
  </div>
  <div id="scEmbedBox" class="sc-embed" hidden>
    <label for="scCode">Copy this code to show the scorecard on your site:</label>
    <textarea id="scCode" readonly rows="2">&lt;iframe src="{SITE_URL}/embed/scorecard/" title="cyberXposed disclosure scorecard" width="100%" height="900" style="border:0" loading="lazy"&gt;&lt;/iframe&gt;</textarea>
  </div>
  {LAW}
  {METHOD}
</div></section>"""


def embed_page(rows, css):
    au = [r for r in rows if r.get("country", "AU") == "AU" and not r.get("unverified")]
    return f"""<!doctype html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Disclosure scorecard | cyberXposed</title><meta name="robots" content="noindex">
<link rel="canonical" href="{SITE_URL}/#scorecard">
<style>:root{{color-scheme:dark;--ink:#ededed;--mute:#9a9aa0;--red:#ff3d5e;--cyan:#2ee6f2;--mono:ui-monospace,Menlo,Consolas,monospace}}
body{{margin:0;padding:16px;background:#000;color:var(--ink);font:15px/1.5 system-ui,sans-serif}}a{{color:var(--cyan)}}h2{{margin:0 0 8px;font-size:16px}}
.sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}{css}</style></head>
<body><main><h1 style="font-size:20px;margin:0 0 4px">Who kept people in the dark longest?</h1>
{panel(au, "au", f"Verified Australian incidents ({len(au)})").replace("<h3", "<h2").replace("</h3>", "</h2>")}
<p class="sc-note">Source: <a href="{SITE_URL}/#scorecard" target="_blank" rel="noopener">cyberXposed disclosure scorecard</a>. Public disclosure dates, not compliance findings. Data CC BY 4.0.</p></main>
</body></html>
"""


CSS = """.sc-toggle{display:inline-flex;gap:8px;align-items:center;font:500 14px var(--mono);color:var(--mute);margin:4px 0 14px;cursor:pointer}
.sc-toggle input{width:18px;height:18px;accent-color:var(--red)}
.sc-scope{font:500 13px var(--mono);color:var(--mute);margin:0 0 12px}
.sc-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin-bottom:18px}
.sc-kpis div{background:#0f0f11;border-radius:14px;padding:16px}
.sc-kpis b{display:block;font:600 34px/1 var(--mono);color:#f5f5f7}.sc-kpis span{display:block;margin-top:8px;font-size:14px;color:var(--mute)}
.sc-ranks{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;margin-bottom:18px}
.sc-rank{background:#0f0f11;border-radius:14px;padding:16px}
.sc-rank ol{margin:0;padding:0;list-style:none;display:grid;gap:10px}
.sc-rank li{display:grid;grid-template-columns:1fr auto;gap:0 12px}
.sc-org{font-weight:600}.sc-d{font:600 16px var(--mono);text-align:right}.sc-d.slow{color:var(--red)}.sc-d small{font-size:12px;color:var(--mute);font-weight:500}
.sc-meta{grid-column:1/-1;font-size:13px;color:var(--mute)}
.sc-charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:10px}
.sc-fig{margin:0;background:#0f0f11;border-radius:14px;padding:16px}
.sc-fig figcaption{font-weight:600;margin-bottom:10px}.sc-svg{width:100%;max-width:520px;height:auto;display:block}
.sc-note{font-size:13px;color:var(--mute)}
.sc-hero{display:grid;grid-template-columns:1.25fr 1fr 1fr;gap:10px;margin-bottom:12px}
.sc-h{background:#0f0f11;border-radius:20px;padding:22px 22px 20px;display:flex;flex-direction:column;gap:6px;min-width:0}
.sc-hl{font:600 11px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:#8a8a93}
.sc-h b{font:700 clamp(44px,6vw,72px)/1 var(--mono);letter-spacing:-.04em;color:#f5f5f7}.sc-h b small{font-size:.32em;letter-spacing:0;color:var(--mute);font-weight:500}
.sc-h span:last-child{font-size:14px;color:var(--mute);line-height:1.45}
.sc-h-worst{background:radial-gradient(120% 140% at 0% 0%,rgba(255,61,94,.22),rgba(255,61,94,0) 60%),#120a0c}
.sc-h-worst b{color:var(--red);text-shadow:0 0 28px rgba(255,61,94,.55)}
.sc-race{background:#0b0b0d;border-radius:20px;padding:20px 22px 14px;margin-bottom:10px}
.sc-race-h{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px}.sc-race-h h3{margin:0;font-size:17px}
.sc-key{display:inline-flex;align-items:center;gap:6px;font:500 12px var(--mono);color:#8a8a93}.sc-key i{width:0;height:12px;border-left:1.5px dashed #6a6a72}
.sc-race ol{list-style:none;margin:0;padding:0;display:grid;gap:4px}
.sc-bar{display:grid;grid-template-columns:24px minmax(120px,220px) minmax(0,1fr) 64px;gap:12px;align-items:center;min-height:40px}
.sc-rk{font:600 13px var(--mono);color:#8a8a93;text-align:right}
.sc-who{display:flex;flex-direction:column;min-width:0}.sc-who b{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.sc-who small{font-size:12px;color:#8a8a93}
.sc-trk{position:relative;height:12px;border-radius:99px;background:#16161a}
.sc-trk::after{content:"";position:absolute;top:-6px;bottom:-6px;left:var(--mark);border-left:1.5px dashed #4a4a52}
.sc-trk i{position:absolute;inset:0 auto 0 0;width:var(--w);border-radius:99px;background:#5a5a62;transform-origin:left;animation:scgrow .9s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--i) * 60ms)}
.sc-bar.hot .sc-trk i{background:linear-gradient(90deg,#7a1424,#ff3d5e);box-shadow:0 0 14px rgba(255,61,94,.55)}
.sc-dd{font:700 18px var(--mono);text-align:right;color:#e4e4e8}.sc-dd small{font-size:12px;color:#8a8a93;margin-left:1px}.sc-bar.hot .sc-dd{color:var(--red)}
@keyframes scgrow{from{transform:scaleX(0)}}
.sc-fast{background:#0f0f11;border-radius:20px;padding:16px 22px;margin-bottom:12px;display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px}
.sc-fast h3{margin:0;font-size:15px;color:#c9c9cf}.sc-fast ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px}
.sc-fast li{display:inline-flex;gap:8px;align-items:center;background:color-mix(in srgb,var(--green,#3dff8f) 9%,transparent);border-radius:99px;padding:5px 12px;font-size:13px}.sc-fast li span{font:600 12px var(--mono);color:var(--green,#3dff8f)}
@media(max-width:820px){.sc-hero{grid-template-columns:1fr 1fr}.sc-h-worst{grid-column:1/-1}}
@media(max-width:560px){.sc-bar{grid-template-columns:20px minmax(0,1fr) 52px;grid-template-areas:"rk who dd" ". trk trk";gap:4px 10px;padding:4px 0}.sc-rk{grid-area:rk}.sc-who{grid-area:who}.sc-dd{grid-area:dd}.sc-trk{grid-area:trk;height:8px}.sc-race{padding:16px 14px 10px}.sc-h{padding:18px}}"""

PAGE_CSS = """.sc-tools{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}.sc-tools a.chip{text-decoration:none;display:inline-flex;align-items:center}.sc-share{display:inline-flex;align-items:center;gap:6px}
.sc-embed{margin:0 0 16px}.sc-embed label{display:block;font-size:14px;color:var(--mute);margin-bottom:6px}
.sc-embed textarea{width:100%;background:#000;color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:10px;font:500 13px var(--mono)}
.sc-law{background:#0f0f11;border-radius:14px;padding:16px 18px;margin:8px 0 12px}.sc-law ul{margin:0;padding-left:18px}.sc-law li{margin-bottom:8px}
.sc-method{font-size:15px;color:#c7c7cc}.sc-method summary{cursor:pointer;font-weight:600;color:var(--ink)}.sc-method p{max-width:80ch}"""


def share_data(rows):
    """What the scorecard share image shows (verified Australian incidents); its hash decides when to redraw."""
    au = [r for r in rows if r.get("country", "AU") == "AU" and not r.get("unverified")]
    s = stats(au)
    return {"median": s["median"], "over30": s["over30"], "known": s["known"],
            "top": [[r["organisation"], d] for r, d in s["slowest_all"][:5]]}


def share_hash(rows):
    import hashlib, json
    return hashlib.sha256(json.dumps(share_data(rows), sort_keys=True).encode()).hexdigest()[:16]
