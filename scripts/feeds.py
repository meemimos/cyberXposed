"""All of cyberXposed's feeds: feed.xml (RSS), atom.xml, feed.json, plus one RSS feed per country and per sector in feeds/,
and the feeds/ index page that lists them. Called by build.py; every file is derived from data/incidents.json."""
from crosspost import own_feeds
from pages import SITE_URL, esc, shell
from seo import groups, primary_sector, sector_slug

COUNTRIES = {"AU": "Australia", "NZ": "New Zealand", "UK": "United Kingdom", "US": "United States", "CA": "Canada",
             "GLOBAL": "Global attacks"}


def write_feeds(rows, tv, headline, url, root):
    fj, fx, fa = own_feeds(rows, tv, headline, url, atom=True)
    (root / "feed.json").write_text(fj, encoding="utf-8")
    (root / "feed.xml").write_text(fx, encoding="utf-8")
    (root / "atom.xml").write_text(fa, encoding="utf-8")

    verified = [r for r in rows if not r.get("unverified")]
    countries, sectors = [], []
    for cc, name in COUNTRIES.items():
        rs = [r for r in verified if r.get("country", "AU") == cc]
        if rs:
            countries.append((name, f"feeds/{cc.lower()}", rs))
    for name in groups(rows)[1]:
        rs = [r for r in verified if primary_sector(r["sector"]) == name]
        if rs:
            sectors.append((name, f"feeds/sector/{sector_slug(name)}", rs))

    d = root / "feeds"
    (d / "sector").mkdir(parents=True, exist_ok=True)
    want = {f"{p}.xml" for _, p, _ in countries + sectors}
    for f in list(d.glob("*.xml")) + list((d / "sector").glob("*.xml")):   # drop feeds for sectors that no longer qualify
        if str(f.relative_to(root)) not in want:
            f.unlink()
    for name, p, rs in countries + sectors:
        what = name if p.count("/") == 1 else f"the {name.lower()} sector"
        _, rss = own_feeds(rs, tv, headline, url, title=f"cyberXposed: verified cyber incidents in {what}", path=p,
                           description=f"Verified cyber incidents in {what}, with how long each organisation took to disclose. "
                                       "Unverified leak-site claims are left out.")
        (root / f"{p}.xml").write_text(rss, encoding="utf-8")
    (d / "index.html").write_text(index_page(countries, sectors, len(verified)), encoding="utf-8")
    return 3 + len(countries) + len(sectors)


def index_page(countries, sectors, total):
    def li(name, href, n, kind="RSS"):
        return (f'<li><a href="../{href}">{esc(name)}</a><span>{n} incident{"s" if n != 1 else ""} · {kind}</span>'
                f'<code>{SITE_URL}/{href}</code></li>')
    allf = (li("All incidents", "feed.xml", min(total, 50)) + li("All incidents", "atom.xml", min(total, 50), "Atom")
            + li("All incidents", "feed.json", min(total, 50), "JSON Feed"))
    body = f"""<section class="inc wrap feeds-pg">
  <p class="crumb"><a href="../#subscribe">Subscribe</a> <span aria-hidden="true">/</span> Feeds</p>
  <h1>Feeds</h1>
  <p class="lead">Paste any of these addresses into a feed reader (Feedly, Inoreader, NetNewsWire) or a Slack or Teams RSS app.
  Each feed has the 50 newest verified incidents and updates when a new one is added. Prefer email?
  <a href="../#subscribe">Get the weekly digest</a>.</p>
  <h2>Everything</h2><ul class="fl">{allf}</ul>
  <h2>By country</h2><ul class="fl">{"".join(li(n, p + ".xml", min(len(rs), 50)) for n, p, rs in countries)}</ul>
  <h2>By sector</h2><ul class="fl">{"".join(li(n, p + ".xml", min(len(rs), 50)) for n, p, rs in sectors)}</ul>
</section>
<style>
.feeds-pg h2{{font-size:18px;margin:32px 0 10px}}
.fl{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px}}
.fl li{{background:#0f0f11;border-radius:14px;padding:14px 16px;display:grid;gap:4px}}
.fl a{{color:var(--ink,#ededed);font-weight:700;text-decoration:none}}.fl a:hover{{color:#2ee6f2}}
.fl span{{color:#8a8a93;font:500 12px "Overpass Mono",ui-monospace,monospace}}
.fl code{{color:#9a9aa0;font:500 12px "Overpass Mono",ui-monospace,monospace;overflow-wrap:anywhere;user-select:all}}
</style>"""
    return shell(title="RSS, Atom and JSON feeds | cyberXposed",
                 description="Follow verified Australian and global cyber incidents in any feed reader: all incidents, or by country and sector.",
                 canonical=f"{SITE_URL}/feeds/", image=f"{SITE_URL}/og/home.png", body=body, depth=1)
