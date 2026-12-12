#!/usr/bin/env python3
"""Cross-posts with PQXposed, our sister site, using the shared tag vocabulary in data/tags.json.

  python3 scripts/crosspost.py fetch [--from FILE_OR_URL]   refresh data/pqxposed.json from the PQXposed RSS
  python3 scripts/crosspost.py show <slug>                  print the tags and related posts for one incident

The build never touches the network: scripts/build.py reads the committed snapshot data/pqxposed.json,
so builds stay fast and reproducible, and the site still works if PQXposed is down.
Tags are worked out at build time, so a vocabulary change applies without a re-fetch.
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
FEED_URL = "https://pqxposed.vercel.app/intel/feed.xml"
SNAPSHOT = ROOT / "data" / "pqxposed.json"
SITE_URL = "https://cyberxposed.vercel.app"
PQX_HOST = "pqxposed.vercel.app"  # only links to this host are ever rendered
MAX_POSTS = 100                     # snapshot cap
SYD = ZoneInfo("Australia/Sydney")


def pqx_url(u):
    """Return u if it is an https link on the PQXposed host, else None."""
    try:
        p = urlsplit((u or "").strip())
    except ValueError:
        return None
    return p.geturl() if p.scheme == "https" and p.hostname == PQX_HOST and not p.username and p.port is None else None


def plain(s):
    """RSS descriptions may hold escaped HTML: unescape, drop tags, collapse spaces."""
    s = html.unescape(s or "")
    s = re.sub(r"<[^>]*>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def vocab(root=ROOT):
    v = json.loads((root / "data" / "tags.json").read_text(encoding="utf-8"))
    v["_re"] = {t: re.compile("|".join(d["keywords"]), re.I) for t, d in v["tags"].items()}
    return v


def tag_text(text, v):
    return {t for t, rx in v["_re"].items() if rx.search(text or "")}


def incident_tags(r, v):
    text = " ".join(str(r.get(k) or "") for k in ("organisation", "sector", "attack_type", "impact", "notes"))
    return sorted(tag_text(text, v))


def post_tags(p, v):
    tags = tag_text(f"{p['title']} {p.get('summary', '')}", v)
    for c in p.get("categories", []):
        tags.update(v["pqintel_categories"].get(c, []))
    return sorted(tags)


def score(a, b, v):
    return sum(v["tags"][t]["weight"] for t in set(a) & set(b))


def related(r, posts, v):
    """Up to max_related posts with the most tag weight in common, favouring posts close in time. [] if nothing clears min_score."""
    mine = incident_tags(r, v)
    ref = date.fromisoformat(r["date_disclosed"])
    ranked = []
    for p in posts:
        s = score(mine, p["tags"], v)
        if s < v["min_score"]:
            continue
        gap = abs((date.fromisoformat(p["date"]) - ref).days) / 365
        ranked.append((round(s / (1 + gap), 6), p["date"], p["id"], p))
    ranked.sort(key=lambda x: x[:3], reverse=True)
    return [x[3] for x in ranked[: v["max_related"]]]


def load_posts(v, root=ROOT):
    """Snapshot posts, newest first, each with `tags` added."""
    f = root / "data" / "pqxposed.json"
    if not f.exists():
        return []
    snap = json.loads(f.read_text(encoding="utf-8"))
    posts = [dict(p, tags=post_tags(p, v)) for p in snap.get("items", []) if pqx_url(p.get("url"))]
    return sorted(posts, key=lambda p: p["date"], reverse=True)


# ---------- fetch ----------

def parse_rss(xml_bytes):
    ch = ET.fromstring(xml_bytes).find("channel")
    items = []
    for it in ch.findall("item"):
        guid = it.find("guid")
        link = (it.findtext("link") or "").strip()
        page = pqx_url(guid.text if guid is not None and guid.get("isPermaLink", "true") == "true" else None) or pqx_url(link)
        if not page:
            continue
        pub = it.findtext("pubDate")
        items.append({
            "id": page.rstrip("/").rsplit("/", 1)[-1],
            "title": plain(it.findtext("title")),
            "url": page,
            "source_url": link,
            "date": parsedate_to_datetime(pub).date().isoformat() if pub else date.today().isoformat(),
            "summary": plain(it.findtext("description")),
            "categories": [c.text.strip() for c in it.findall("category") if c.text],
        })
    return {"source": FEED_URL, "title": ch.findtext("title"), "items": items}


def fetch(src=FEED_URL):
    if re.match(r"https?://", src):
        req = urllib.request.Request(src, headers={"User-Agent": "cyberXposed-build (+https://github.com/meemimos/cyberxposed)"})
        with urllib.request.urlopen(req, timeout=20) as res:
            raw = res.read()
    else:
        raw = Path(src).read_bytes()
    new = parse_rss(raw)
    # Keep older posts that have dropped out of the RSS window, so related links stay stable.
    old = json.loads(SNAPSHOT.read_text(encoding="utf-8")).get("items", []) if SNAPSHOT.exists() else []
    seen = {p["id"] for p in new["items"]}
    new["items"] += [p for p in old if p["id"] not in seen]
    new["items"].sort(key=lambda p: (p["date"], p["id"]), reverse=True)
    del new["items"][MAX_POSTS:]
    SNAPSHOT.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(new['items'])} PQXposed posts to {SNAPSHOT.relative_to(ROOT)}")


# ---------- cyberXposed's own tagged feeds ----------

DESC = ("Verified Australian and global cyber incidents, with how long each organisation took to disclose. Unverified leak-site claims are left out. "
        "Tags use the shared vocabulary in data/tags.json.")


def own_feeds(rows, v, headline, page_url, limit=50, title="cyberXposed: latest verified cyber incidents", path="feed",
              description=DESC, atom=False):
    """JSON Feed 1.1, RSS 2.0 and (optionally) Atom 1.0, newest disclosure first, verified incidents only, tagged with the shared
    vocabulary. `path` is the URL path without extension: "feed" writes feed.json/feed.xml, "feeds/au" the Australia feed.
    Dates come from the data, never the clock, so CI can check the files are in sync."""
    rows = sorted((r for r in rows if not r.get("unverified")), key=lambda r: (r["date_disclosed"], r["slug"]), reverse=True)[:limit]
    items = []
    for r in rows:
        tags = incident_tags(r, v)
        items.append({
            "id": page_url(r["slug"]), "url": page_url(r["slug"]), "title": headline(r),
            "summary": f"{r['organisation']} ({r['sector']}): {r['attack_type']}. {r['impact']}",
            "date_published": datetime.fromisoformat(r["date_disclosed"]).replace(tzinfo=SYD).isoformat(), "tags": tags,
            "_cyberxposed": {"organisation": r["organisation"], "sector": r["sector"], "country": r.get("country", "AU"),
                             "status": r["status"]},
        })
    jf = {
        "version": "https://jsonfeed.org/version/1.1", "title": title,
        "home_page_url": SITE_URL + "/", "feed_url": f"{SITE_URL}/{path}.json", "language": "en-AU",
        "description": description,
        "items": items,
    }
    esc = lambda s: (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    def rfc(d):
        return format_datetime(datetime.fromisoformat(d).astimezone(timezone.utc))
    last = rfc(items[0]["date_published"]) if items else ""
    xi = "".join(
        f"<item>\n<title>{esc(i['title'])}</title>\n<link>{i['url']}</link>\n<guid isPermaLink=\"true\">{i['id']}</guid>\n"
        f"<pubDate>{rfc(i['date_published'])}</pubDate>\n<description>{esc(i['summary'])}</description>\n"
        + "".join(f"<category>{t}</category>\n" for t in i["tags"]) + "</item>\n" for i in items)
    rss = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n<channel>\n'
           f"<title>{esc(jf['title'])}</title>\n<link>{SITE_URL}/</link>\n<description>{esc(jf['description'])}</description>\n"
           f"<language>en-AU</language>\n<lastBuildDate>{last}</lastBuildDate>\n"
           f'<atom:link href="{SITE_URL}/{path}.xml" rel="self" type="application/rss+xml"/>\n{xi}</channel>\n</rss>\n')
    out = [json.dumps(jf, indent=2, ensure_ascii=False) + "\n", rss]
    if atom:
        iso = lambda d: datetime.fromisoformat(d).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ai = "".join(
            f"<entry>\n<title>{esc(i['title'])}</title>\n<link href=\"{i['url']}\"/>\n<id>{i['id']}</id>\n"
            f"<updated>{iso(i['date_published'])}</updated>\n<summary>{esc(i['summary'])}</summary>\n"
            + "".join(f'<category term="{t}"/>\n' for t in i["tags"]) + "</entry>\n" for i in items)
        out.append(f'<?xml version="1.0" encoding="UTF-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en-AU">\n'
                   f"<title>{esc(title)}</title>\n<subtitle>{esc(description)}</subtitle>\n<id>{SITE_URL}/atom.xml</id>\n"
                   f'<link href="{SITE_URL}/"/>\n<link rel="self" href="{SITE_URL}/atom.xml" type="application/atom+xml"/>\n'
                   f"<updated>{iso(items[0]['date_published']) if items else ''}</updated>\n<author><name>cyberXposed</name><uri>{SITE_URL}/</uri></author>\n"
                   f"{ai}</feed>\n")
    return tuple(out)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["fetch"]:
        fetch(args[args.index("--from") + 1] if "--from" in args else FEED_URL)
    elif args[:1] == ["show"] and len(args) == 2:
        v = vocab()
        r = next(x for x in json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8")) if x["slug"] == args[1])
        print("tags:", ", ".join(incident_tags(r, v)) or "(none)")
        for p in related(r, load_posts(v), v):
            print(f"  {p['date']}  {p['title']}  [{', '.join(p['tags'])}]")
    else:
        print(__doc__)
        sys.exit(2)
