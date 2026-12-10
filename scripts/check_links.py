#!/usr/bin/env python3
"""Check every source link and keep an Internet Archive copy of each one.

Usage:
  python3 scripts/check_links.py                 # check links, write a report
  python3 scripts/check_links.py --archive       # also add missing `archive` URLs

What it does:
  1. Requests every source URL in data/incidents.json (sources and update sources) and
     data/outages.json, and reports 4xx/5xx errors, timeouts and redirects to another site.
  2. With --archive, looks up the newest Wayback Machine snapshot for each source that has
     no `archive` URL yet, and asks Save Page Now to capture the ones that have none.
     Captures are slow, so at most --max-save are requested per run; the rest are picked
     up next run.
  3. Writes a Markdown report (--report) and, inside GitHub Actions, sets the `broken` and
     `archived` step outputs.

Standard library only; no secrets. Sites that block automated requests (401/403/429)
are listed separately as "could not check", not as broken.
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "data" / "incidents.json", ROOT / "data" / "outages.json"]
UA = "Mozilla/5.0 (compatible; cyberXposed-link-check/1.0; +https://github.com/meemimos/cyberXposed)"
BLOCKED = {401, 403, 405, 406, 429, 451}
WAYBACK = "https://web.archive.org/web/"


def sources(rows):
    """Yield (record name, source dict) for every source in a data file."""
    for r in rows:
        name = r.get("organisation") or r.get("service") or "?"
        for s in r.get("sources") or []:
            yield name, s
        for u in r.get("updates") or []:
            if isinstance(u.get("source"), dict):
                yield name, u["source"]


def site(host):
    parts = (host or "").lower().removeprefix("www.").split(".")
    # keep three labels for country second-level domains such as abc.net.au
    n = 3 if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in {"com", "net", "org", "gov", "edu", "co", "asn", "id"} else 2
    return ".".join(parts[-n:])


def get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.headers, r.read(200_000)


def check(url):
    """Return (kind, detail): ok | broken | redirect | blocked."""
    try:
        code, final, _, _ = get(url)
    except urllib.error.HTTPError as e:
        return ("blocked" if e.code in BLOCKED else "broken"), f"HTTP {e.code}"
    except Exception as e:  # DNS, TLS, timeout
        return "broken", type(e).__name__ + (f": {e.reason}" if hasattr(e, "reason") else "")
    if site(urllib.parse.urlsplit(final).hostname) != site(urllib.parse.urlsplit(url).hostname):
        return "redirect", f"redirects to {final}"
    return "ok", f"HTTP {code}"


def snapshot(url):
    """Newest existing Wayback snapshot URL, or None."""
    try:
        _, _, _, body = get("https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe=""), timeout=20)
        snap = json.loads(body).get("archived_snapshots", {}).get("closest") or {}
        if snap.get("available") and str(snap.get("status", "200")).startswith(("2", "3")):
            return snap["url"].replace("http://", "https://", 1)
    except Exception:
        pass
    return None


def save(url):
    """Ask Save Page Now for a capture; return the snapshot URL or None."""
    try:
        _, final, headers, _ = get("https://web.archive.org/save/" + url, timeout=60)
        loc = headers.get("Content-Location") or ""
        if loc.startswith("/web/"):
            return "https://web.archive.org" + loc
        if final.startswith(WAYBACK):
            return final
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", action="store_true", help="add missing archive URLs")
    ap.add_argument("--max-save", type=int, default=8, help="Save Page Now requests per run")
    ap.add_argument("--budget", type=int, default=90, help="seconds to spend on Save Page Now")
    ap.add_argument("--report", default=os.environ.get("LINK_REPORT", "link_report.md"))
    a = ap.parse_args()
    t0 = time.time()

    data = {f: json.loads(f.read_text(encoding="utf-8")) for f in FILES if f.exists()}
    refs = [(f, name, s) for f, rows in data.items() for name, s in sources(rows) if str(s.get("url", "")).startswith("https://")]
    urls = sorted({s["url"] for _, _, s in refs})
    print(f"Checking {len(urls)} source URLs")
    with ThreadPoolExecutor(16) as ex:
        result = dict(zip(urls, ex.map(check, urls)))

    archived = 0
    if a.archive:
        missing = sorted({s["url"] for _, _, s in refs if not s.get("archive")})
        with ThreadPoolExecutor(8) as ex:
            found = dict(zip(missing, ex.map(snapshot, missing)))
        saves = [u for u in missing if not found[u] and result[u][0] != "broken"][: a.max_save]
        for u in saves:
            if time.time() - t0 > a.budget:
                break
            found[u] = save(u)
        for _, _, s in refs:
            if not s.get("archive") and found.get(s["url"]):
                s["archive"] = found[s["url"]]
                archived += 1
        for f, rows in data.items():  # keep each file's formatting so diffs stay small
            old = f.read_text(encoding="utf-8")
            new = json.dumps(rows, indent=2, ensure_ascii=False) + ("\n" if old.endswith("\n") else "")
            if new != old:
                f.write_text(new, encoding="utf-8")
        left = sum(1 for _, _, s in refs if not s.get("archive"))
        print(f"Added {archived} archive URLs; {left} sources still without one")

    bad = [(name, s, result[s["url"]]) for _, name, s in refs if result[s["url"]][0] in ("broken", "redirect")]
    blocked = [(name, s, result[s["url"]]) for _, name, s in refs if result[s["url"]][0] == "blocked"]
    lines = ["## Broken or moved sources", ""]
    if bad:
        lines += ["| Record | Source | Problem | Archived copy |", "|---|---|---|---|"]
        lines += [f"| {n} | [{s.get('label', 'source')}]({s['url']}) | {d} | {('[copy](' + s['archive'] + ')') if s.get('archive') else 'none'} |" for n, s, (_, d) in bad]
        lines += ["", "Fix each by replacing the source, or set `\"dead\": true` on it (with an `archive` URL) so the site links the archived copy."]
    else:
        lines.append("None found.")
    if blocked:
        lines += ["", "<details><summary>Could not check automatically (site blocks bots): " + str(len(blocked)) + "</summary>", ""]
        lines += [f"- {n}: {s['url']} ({d})" for n, s, (_, d) in blocked] + ["", "</details>"]
    lines += ["", f"_Checked {len(urls)} URLs on {time.strftime('%Y-%m-%d')} in {int(time.time() - t0)}s._"]
    Path(a.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(bad)} broken or moved, {len(blocked)} could not be checked. Report: {a.report}")

    if gh := os.environ.get("GITHUB_OUTPUT"):
        with open(gh, "a") as fh:
            fh.write(f"broken={len(bad)}\narchived={archived}\n")


if __name__ == "__main__":
    sys.exit(main())
