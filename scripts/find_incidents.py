#!/usr/bin/env python3
"""Search the web for new cyber incidents and add them to data/incidents.json.

Used by .github/workflows/incident-search.yml (weekly + manual). Auth: Anthropic Workload
Identity Federation env vars in CI (or ANTHROPIC_API_KEY / `ant auth login` locally).
Claude searches news and official sources; this script then applies hard safeguards
before anything is written. Writes a PR body to $PR_BODY (default pr_body.md) and sets
`added` and `auto_merge` in $GITHUB_OUTPUT.

Usage: python3 scripts/find_incidents.py [--days 8] [--dry-run]
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import anthropic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import assign_slugs  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "incidents.json"
MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
MAX_AUTO = 5  # more new rows than this in one run -> human review
COUNTRIES = {"AU", "NZ", "UK", "US", "CA", "GLOBAL"}
STATUSES = {"Investigating", "Contained", "Resolved", "Unknown"}
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")

RULES = """You maintain cyberXposed, an open-source tracker of cyber attacks on Australian organisations
(and global attacks that affect Australians). Find incidents DISCLOSED between {start} and {today} (AEDT)
that are not already in the tracker. Search widely: ABC News, Cyber Daily, iTnews, BleepingComputer,
The Record, InnovationAus, SMH/The Age, ASX announcements, company newsrooms, OAIC, ASD/ACSC alerts.

Rules:
- Only real cyber attacks or breaches (not plain IT outages) on AU organisations, or global ones that affect Australians.
- Every incident needs at least 2 sources (add up to 5 when more outlets or official notices exist) from different sites: an official one (company/ASX/regulator) preferred,
  plus a reputable outlet (ABC, Cyber Daily, iTnews, BleepingComputer...). Use real URLs you actually saw in
  search results; never guess a URL. If you cannot find 2 sources, leave the incident out.
- Claims that only come from a ransomware leak site or a threat actor: include with "unverified": true and say so in notes.
- Dates are AEDT (convert US-time disclosures). Fuzzy hit dates: "Early <month>" = 1st, "Mid-<month>" = 15th,
  month only = 1st, and add "Hit date approximate" to notes. est_hit_date may be null if unknown.
- status: Investigating, Contained, Resolved or Unknown. records_impacted = Australian records only, integer or null.
- location = head office {{city, lat, lon}} (approximate) or null. country: AU, NZ, UK, US, CA or GLOBAL.
- data_exposed = the kinds of personal data a source says were taken, using only: name, email, phone, address, dob,
  password, drivers_licence, passport, medicare, health, financial, tfn. [] if a source says no personal data was taken.
  null if the sources don't say yet. Never guess.

Already tracked (skip these unless it is a genuinely new, separate incident):
{existing}

Reply with ONLY a JSON array (no prose), [] if nothing new. Each item:
{{"organisation": str, "sector": str, "date_hit_text": str, "est_hit_date": "YYYY-MM-DD"|null,
"date_disclosed": "YYYY-MM-DD", "status": str, "disclosure_time_aedt": str|null, "attack_type": str,
"impact": str, "records_impacted": int|null, "unverified": bool, "data_exposed": [str]|null,
"sources": [{{"label": str, "url": "https://..."}}, ...], "notes": str, "country": str,
"aliases": [str], "location": {{"city": str, "lat": num, "lon": num}}|null}}"""


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def ask_claude(prompt):
    client = anthropic.Anthropic()
    tools = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 20,
              "user_location": {"type": "approximate", "country": "AU", "timezone": "Australia/Sydney"}}]
    messages = [{"role": "user", "content": prompt}]
    for _ in range(6):
        with client.beta.messages.stream(
            model=MODEL, max_tokens=32000, messages=messages, tools=tools,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        ) as stream:
            resp = stream.get_final_message()
        if resp.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": resp.content})
    if resp.stop_reason == "refusal":
        sys.exit("Claude declined the request (refusal); nothing added.")
    text = "".join(b.text for b in resp.content if b.type == "text")
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        sys.exit(f"No JSON array in reply:\n{text[:2000]}")
    return json.loads(m.group(0))


def url_ok(url):
    """True = reachable, False = dead, None = site blocks bots (can't tell)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (cyberXposed link check)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status < 400
    except urllib.error.HTTPError as e:
        return None if e.code in (401, 403, 429, 451) else False
    except Exception:
        return False


def check(r, start, today):
    """Return (problems that block the row, warnings that only block auto-merge)."""
    bad, warn = [], []
    for k in ("organisation", "sector", "date_hit_text", "date_disclosed", "status", "attack_type", "impact"):
        if not r.get(k):
            bad.append(f"missing {k}")
    for k in ("est_hit_date", "date_disclosed"):
        v = r.get(k)
        if v is not None and not ISO.match(str(v)):
            bad.append(f"{k} not YYYY-MM-DD")
    if not bad:
        d = date.fromisoformat(r["date_disclosed"])
        if not (start <= d <= today):
            bad.append(f"disclosed {d} outside search window")
        if r.get("est_hit_date") and date.fromisoformat(r["est_hit_date"]) > d:
            bad.append("hit date after disclosure")
    if r.get("status") not in STATUSES:
        bad.append("bad status")
    if r.get("country") not in COUNTRIES:
        bad.append("bad country")
    srcs = [s for s in (r.get("sources") or []) if str(s.get("url", "")).startswith("https://") and s.get("label")]
    if len({urlparse(s["url"]).netloc.removeprefix("www.") for s in srcs}) < 2:
        bad.append("needs 2 https sources from different sites")
    live = 0
    for s in srcs:
        ok = url_ok(s["url"])
        if ok is False:
            bad.append(f"dead link {s['url']}")
        live += ok is True
    if srcs and not live:
        warn.append("no source link could be confirmed live (sites block bots)")
    if r.get("unverified"):
        warn.append("UNVERIFIED claim (leak site / threat actor only)")
    return bad, warn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    today = datetime.now(ZoneInfo("Australia/Sydney")).date()
    start = today - timedelta(days=a.days)
    rows = json.loads(DATA.read_text(encoding="utf-8"))
    recent = [r for r in rows if r.get("date_disclosed", "") >= str(today - timedelta(days=90))]
    existing = "\n".join(f"- {r['organisation']} ({', '.join(r.get('aliases') or [])}) disclosed {r['date_disclosed']}"
                         for r in recent) or "- (none in the last 90 days)"

    found = ask_claude(RULES.format(start=start, today=today, existing=existing))
    known = {}
    for r in rows:
        for n in [r["organisation"], *(r.get("aliases") or [])]:
            known.setdefault(norm(n), []).append(date.fromisoformat(r["date_disclosed"]))

    added, skipped, warnings = [], [], []
    for r in found if isinstance(found, list) else []:
        name = r.get("organisation", "?")
        bad, warn = check(r, start, today)
        d = r.get("date_disclosed")
        if not bad and any(abs((date.fromisoformat(d) - k).days) <= 30
                           for n in [name, *(r.get("aliases") or [])] for k in known.get(norm(n), [])):
            bad.append("already tracked (same org within 30 days)")
        if bad:
            skipped.append(f"- **{name}**: {'; '.join(bad)}")
            continue
        r.setdefault("aliases", [])
        r.setdefault("location", None)
        r.setdefault("records_impacted", None)
        if r.get("data_exposed") is None:
            r.pop("data_exposed", None)   # unknown yet: the site falls back to the impact text
        r["notes"] = (r.get("notes") or "").strip() + (" " if r.get("notes") else "") + "[auto-added by weekly incident search]"
        added.append(r)
        warnings += [f"- **{name}**: {w}" for w in warn]

    auto = bool(added) and not warnings and len(added) <= MAX_AUTO
    if len(added) > MAX_AUTO:
        warnings.append(f"- {len(added)} new incidents (> {MAX_AUTO}): review in bulk")

    if added and not a.dry_run:
        rows = sorted(added + rows, key=lambda r: r["date_disclosed"], reverse=True)  # stable: newest first
        rows = [{"slug": r.pop("slug"), **r} for r in assign_slugs(rows)]  # stable URL: /incident/<slug>/
        DATA.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    body = [f"Weekly incident search for {start} to {today} (AEDT).", ""]
    lines = [f"- **{r['organisation']}** ({r['country']}, disclosed {r['date_disclosed']}): {r['attack_type']}. "
             + " · ".join(f"[{s['label']}]({s['url']})" for s in r["sources"]) for r in added]
    body += ["### Added", *(lines or ["- none"])]
    if warnings:
        body += ["", "### Needs a human check (auto-merge held)", *warnings]
    if skipped:
        body += ["", "### Found but not added", *skipped]
    body += ["", "Auto-merge: **" + ("yes, all safeguards passed" if auto else "no, review then merge or close") + "**"]
    Path(os.environ.get("PR_BODY", "pr_body.md")).write_text("\n".join(body) + "\n", encoding="utf-8")
    print("\n".join(body))

    if gh := os.environ.get("GITHUB_OUTPUT"):
        with open(gh, "a") as f:
            f.write(f"added={0 if a.dry_run else len(added)}\nauto_merge={'true' if auto else 'false'}\n")


if __name__ == "__main__":
    main()
