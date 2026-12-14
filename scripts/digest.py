"""Weekly email digest: the past week's verified incidents, status updates and one stay-safe tip.

    python3 scripts/digest.py preview [YYYY-MM-DD]   write digest-preview.html for the week ending on that date (default: yesterday, AEDT)
    python3 scripts/digest.py send [YYYY-MM-DD]      create the email in Buttondown (needs BUTTONDOWN_API_KEY)

"This week" means incidents added to main in the seven days (found via git history), so nothing is missed or sent twice.
The email is plain HTML with inline styles (no scripts, no images except the logo, no tracking pixels).
Buttondown adds the unsubscribe link. Nothing is sent when the week has no new incidents or updates.
"""
import html
import json
import os
import subprocess
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import SITE_URL, days_to_disclose, fmt, url  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SYD = ZoneInfo("Australia/Sydney")
API = "https://api.buttondown.com/v1/emails"
ESC = html.escape

# Status colours match the site; used only for the small status pill.
SC = {"Investigating": "#ff3d5e", "Unknown": "#ffb020", "Contained": "#6f9bff", "Resolved": "#3dff8f"}
FLAG = {"AU": "Australia", "NZ": "New Zealand", "UK": "United Kingdom", "US": "United States", "CA": "Canada", "GLOBAL": "Global"}

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,Menlo,Consolas,monospace"


def week(end):
    """Seven days ending on `end` (inclusive)."""
    return end - timedelta(days=6), end


def known_before(start):
    """Incident slugs and update counts on main just before `start` (from git history), or None outside a git checkout.
    Using what was *added* this week, not what was *disclosed* this week, means an incident disclosed on Sunday but merged
    on Monday still makes the next digest, and never appears twice."""
    try:
        when = datetime.combine(start, datetime.min.time(), SYD).isoformat()
        sha = subprocess.run(["git", "rev-list", "-1", f"--before={when}", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        if not sha:   # history starts inside this week
            return {}
        old = subprocess.run(["git", "show", f"{sha}:data/incidents.json"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return {r["slug"]: len(r.get("updates", [])) for r in json.loads(old)}
    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError):
        return None


def collect(rows, start, end):
    inside = lambda iso: iso and start.isoformat() <= iso[:10] <= end.isoformat()
    recent = lambda iso: iso and iso[:10] >= (start - timedelta(days=30)).isoformat()   # backfilled history is not news
    old = known_before(start)
    if old is None:   # no git history: fall back to disclosure dates
        added = lambda r: inside(r["date_disclosed"])
        upd = lambda r, u: inside(u.get("date"))
    else:
        added = lambda r: r["slug"] not in old and recent(r["date_disclosed"])
        upd = lambda r, u: r["slug"] in old and r.get("updates", []).index(u) >= old[r["slug"]] and recent(u.get("date"))
    new = sorted((r for r in rows if added(r) and not r.get("unverified")),
                 key=lambda r: (r["date_disclosed"], r["organisation"]), reverse=True)
    claims = [r for r in rows if added(r) and r.get("unverified")]
    ups = [(r, u) for r in rows if r not in new for u in r.get("updates", []) if upd(r, u)]
    ups.sort(key=lambda x: x[1]["date"], reverse=True)
    return new, claims, ups


def tip(end):
    steps = json.loads((ROOT / "data" / "guidance.json").read_text(encoding="utf-8"))["steps"]
    return steps[end.isocalendar()[1] % len(steps)]  # rotates weekly


def pill(status):
    c = SC.get(status, SC["Unknown"])
    return (f'<span style="display:inline-block;font:600 11px {MONO};color:{c};background:#16161a;'
            f'border-radius:99px;padding:3px 9px 3px 8px;white-space:nowrap">'
            f'<span style="color:{c}">&#9679;</span>&nbsp;{ESC(status)}</span>')


def days_line(r):
    d = days_to_disclose(r)
    if d is None:
        return "Hit date not disclosed"
    return f"Took <b style=\"color:#ededed\">{d} day{'s' if d != 1 else ''}</b> to tell the public"


def card(r):
    where = FLAG.get(r.get("country", "AU"), r.get("country", ""))
    return f"""
<tr><td style="padding:0 0 12px">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0f0f11;border-radius:14px">
  <tr><td style="padding:18px 20px">
   <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
    <td style="font:700 17px {FONT};color:#ededed">{ESC(r['organisation'])}</td>
    <td align="right" style="padding-left:8px">{pill(r['status'])}</td>
   </tr></table>
   <div style="font:500 12px {MONO};color:#8a8a93;margin:4px 0 10px">{ESC(r['sector'])} &middot; {ESC(where)} &middot; disclosed {ESC(fmt(r['date_disclosed']))}</div>
   <div style="font:400 14px/1.5 {FONT};color:#b4b4ba;margin:0 0 10px"><b style="color:#ededed">{ESC(r['attack_type'])}.</b> {ESC(r['impact'])}</div>
   <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
    <td style="font:400 13px {FONT};color:#9a9aa0">{days_line(r)}</td>
    <td align="right"><a href="{url(r['slug'])}" style="font:600 13px {FONT};color:#2ee6f2;text-decoration:none">Details &rarr;</a></td>
   </tr></table>
  </td></tr>
 </table>
</td></tr>"""


def build(rows, end):
    start, end = week(end)
    new, claims, ups = collect(rows, start, end)
    if not (new or ups):
        return None
    span = f"{start.day} {start.strftime('%b')} to {end.day} {end.strftime('%b %Y')}"
    slow = sorted((r for r in new if days_to_disclose(r) is not None), key=days_to_disclose, reverse=True)
    n = len(new)
    subject = f"cyberXposed weekly: {n} new incident{'s' if n != 1 else ''}" + (f", {new[0]['organisation']} and more" if n > 1 else (f": {new[0]['organisation']}" if n else "")) + f" ({span})"
    lines = [f"{n} new verified incident{'s' if n != 1 else ''}"]
    if ups:
        lines.append(f"{len(ups)} update{'s' if len(ups) != 1 else ''} to earlier ones")
    if slow:
        lines.append(f"slowest to disclose: {slow[0]['organisation']} ({days_to_disclose(slow[0])} days)")
    summary = "; ".join(lines) + "."
    t = tip(end)

    upd = ""
    if ups:
        items = "".join(
            f'<tr><td style="padding:10px 0;border-top:1px solid #1d1d21;font:400 14px/1.5 {FONT};color:#b4b4ba">'
            f'<span style="font:500 12px {MONO};color:#8a8a93">{ESC(fmt(u["date"]))}</span>&nbsp; '
            f'<a href="{url(r["slug"])}" style="color:#ededed;font-weight:700;text-decoration:none">{ESC(r["organisation"])}</a> '
            + (pill(u["status"]) + " " if u.get("status") else "") + f'{ESC(u["summary"])}</td></tr>' for r, u in ups)
        upd = (f'<tr><td style="padding:20px 0 6px;font:700 13px {MONO};color:#9a9aa0;letter-spacing:.04em">UPDATES TO EARLIER INCIDENTS</td></tr>'
               f'<tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{items}</table></td></tr>')
    clm = ""
    if claims:
        names = ", ".join(ESC(r["organisation"]) for r in claims)
        clm = (f'<tr><td style="padding:14px 0 0;font:400 13px/1.5 {FONT};color:#9a9aa0">'
               f'<span style="font:600 11px {MONO};color:#ff5ad9;background:#16161a;border-radius:99px;padding:3px 9px">&#9432; Unverified claim</span>&nbsp; '
               f'Leak sites also named {names}. The organisations have not confirmed these, so they are not counted above. '
               f'<a href="{SITE_URL}/#tracker" style="color:#2ee6f2;text-decoration:none">See them on the site</a>.</td></tr>')

    body = f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><meta name="supported-color-schemes" content="dark"><title>{ESC(subject)}</title></head>
<body style="margin:0;padding:0;background:#000">
<div style="display:none;max-height:0;overflow:hidden">{ESC(summary)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#000"><tr><td align="center" style="padding:28px 14px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px">
 <tr><td style="padding:0 0 22px"><a href="{SITE_URL}/"><img src="{SITE_URL}/assets/logo-email.png" width="180" alt="cyberXposed" style="display:block;border:0;height:auto"></a></td></tr>
 <tr><td style="font:700 13px {MONO};color:#3dff8f;letter-spacing:.04em;padding:0 0 8px">WEEKLY DIGEST<span style="color:#9a9aa0">&nbsp;//&nbsp;</span>{ESC(span.upper())}</td></tr>
 <tr><td style="font:800 26px/1.25 {FONT};color:#ededed;padding:0 0 10px">This week's Xposures</td></tr>
 <tr><td style="font:400 16px/1.5 {FONT};color:#9a9aa0;padding:0 0 22px">{ESC(summary[0].upper() + summary[1:])}</td></tr>
 {"".join(card(r) for r in new)}
 {clm}
 {upd}
 <tr><td style="padding:24px 0 0">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0b0b0c;border-radius:14px"><tr><td style="padding:18px 20px">
   <div style="font:700 12px {MONO};color:#9a9aa0;letter-spacing:.04em;margin:0 0 6px">STAY-SAFE TIP</div>
   <div style="font:700 16px {FONT};color:#ededed;margin:0 0 6px">{ESC(t['title'])}</div>
   <div style="font:400 14px/1.5 {FONT};color:#b4b4ba">{ESC(t['text'])}</div>
  </td></tr></table>
 </td></tr>
 <tr><td style="padding:26px 0 0;font:400 12px/1.6 {FONT};color:#6e6e76">
  Every incident has two public sources: an official statement and a reputable outlet. Dates are AEDT.
  <a href="{SITE_URL}/" style="color:#9a9aa0">cyberxposed.vercel.app</a> &middot;
  <a href="{SITE_URL}/feed.xml" style="color:#9a9aa0">RSS</a> &middot;
  <a href="https://github.com/meemimos/cyberXposed" style="color:#9a9aa0">Open source</a><br>
  No tracking pixels or link tracking. You get this because you subscribed on cyberXposed.
 </td></tr>
</table></td></tr></table></body></html>
"""
    return subject, body


def today_aedt():
    return datetime.now(timezone.utc).astimezone(SYD).date()


def main(argv):
    if not argv or argv[0] not in ("preview", "send"):
        print(__doc__)
        return 2
    end = date.fromisoformat(argv[1]) if len(argv) > 1 else today_aedt() - timedelta(days=1)
    rows = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))
    out = build(rows, end)
    if out is None:
        print(f"No new incidents or updates in the week ending {end}; nothing to send.")
        return 0
    subject, body = out
    if argv[0] == "preview":
        (ROOT / "digest-preview.html").write_text(body, encoding="utf-8")
        print(f"Wrote digest-preview.html: {subject}")
        return 0
    key = os.environ.get("BUTTONDOWN_API_KEY")
    if not key:
        print("BUTTONDOWN_API_KEY is not set.")
        return 1
    status = os.environ.get("DIGEST_STATUS", "about_to_send")  # set to "draft" to review in Buttondown first
    req = urllib.request.Request(API, method="POST", data=json.dumps({"subject": subject, "body": body, "status": status}).encode(),
                                 headers={"Authorization": f"Token {key}", "Content-Type": "application/json",
                                          "X-Buttondown-Live-Dangerously": "true"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"Buttondown: {r.status} ({status}) {subject}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
