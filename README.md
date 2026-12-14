<p align="center">
  <img src="assets/logo-720.png" alt="cyberXposed" width="460">
</p>

<p align="center"><b>Has a company you trust been Xposed?</b><br>
Search any organisation to see if it's been hit by a cyber attack, what was taken, how long it took them to tell you, and exactly what to do next.</p>

<p align="center">
<a href="#run-it-locally"><b>Run it</b></a> ·
<a href="#add-an-incident-no-code">Add an incident</a> ·
<a href="https://github.com/meemimos/cyberXposed/issues?q=is%3Aopen+label%3Aenhancement">Roadmap</a> ·
<a href="https://pqxposed.vercel.app">Sister project: PQXposed</a>
</p>

<p align="center">
<a href="https://github.com/meemimos/cyberXposed/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/meemimos/cyberXposed/actions/workflows/ci.yml/badge.svg"></a>
<img alt="Incidents tracked" src="https://img.shields.io/badge/incidents-63-ff3d5e?style=flat-square">
<img alt="Every incident has two sources" src="https://img.shields.io/badge/sources-2%20per%20incident-2ee6f2?style=flat-square">
<img alt="No tracking" src="https://img.shields.io/badge/cookies-0-3dff8f?style=flat-square">
<img alt="MIT" src="https://img.shields.io/badge/code-MIT-lightgrey?style=flat-square">
</p>

<p align="center"><img src="docs/screenshots/hitmap.gif" alt="The global hit map: a scanner sweeps the world and locks red on every detected attack" width="860"></p>

```text
$ cyberxposed --check "woolies"
> matched  Woolworths  (alias: Woolies)
> status   INVESTIGATING
> hit      3 Dec 2026  ->  told  4 Dec 2026   (1 day in the dark)
> exposed  customer database, ~14M records
> do now   watch for phishing · expect scam calls · check haveibeenpwned.com
> sources  Woolworths Group (official) · Cyber Daily
XPOSED_
```

Every week another Australian brand gets breached, and most people hear about it late or never. **cyberXposed** keeps one honest, sourced timeline of those attacks: when the hit happened, when the public was told, what was taken, and the plain-English steps that protect you. No accounts, no cookies, no tracking pixels.

## What's inside

| | |
|---|---|
| **The check** | Type a company. Fuzzy search handles nicknames and typos (`woolies`, `auspost`, `qantass`). An official, confirmed breach gets the **Xposed** stamp; leak-site claims are clearly marked *Claimed, not confirmed*. |
| **Global hit map** | Every incident is a marker on a sci-fi world map. A scanner sweeps the screen and **locks red** on each hit, pausing longer where there are more. Hover for details, click to check, zoom to Australia. Global attacks arc back to Australia. |
| **Latest Xposures** | Newest disclosures first, with status (Investigating, Contained, Resolved, Unknown) and the days-to-disclose number front and centre. |
| **Incident tracker** | Sortable, searchable table with country, year, sector and status filters, plus 10/25/50/100 rows per page. |
| **"Left in the dark" timeline** | One bar per incident, from the estimated hit date to the first public statement. |
| **Disclosure scorecard** | Slowest and fastest disclosers, median days to disclose by sector and year, and what the rules (NDB scheme, ransomware payment reporting, SOCI) actually require. Computed at build time; charts download as SVG/PNG or embed with one line. |
| **Outages** | Big non-attack outages (CrowdStrike, Optus, AWS, Cloudflare, Microsoft 365) on an hours timeline, kept separate from attack stats. |
| **Incident pages** | Every incident has its own page and share image at `/incident/<slug>/`, so a shared link previews *"Qantas took 3 days to tell the public"* instead of the home page. |
| **Stay safe** | A guide written for non-technical people: what to do, what to avoid, what to do per type of data leaked, and who to call (IDCARE, ReportCyber, Scamwatch, OAIC). |

<p align="center">
<img src="docs/screenshots/check.png" alt="Checking Woolies returns Woolworths with the Xposed stamp and what to do" width="560">
<img src="docs/screenshots/mobile.png" alt="cyberXposed on a phone" width="210">
</p>

## Feeds

- `feed.xml` (RSS 2.0), `atom.xml` (Atom 1.0) and `feed.json` (JSON Feed 1.1): the 50 newest verified incidents, tagged with the shared vocabulary in `data/tags.json`.
- One RSS feed per country (`feeds/au.xml`, `feeds/nz.xml`, ...) and per sector (`feeds/sector/healthcare.xml`, ...). All of them are listed at [`/feeds/`](https://cyberxposed.vercel.app/feeds/).
- Every feed is built by `scripts/build.py` from `data/incidents.json`, and CI fails if a committed feed is out of date. Unverified leak-site claims are left out.

### Weekly email digest

Readers can sign up in the **Subscribe** section of the home page. Every Monday at 7:00 AEDT, `.github/workflows/weekly-digest.yml` runs `scripts/digest.py`, which builds one email from the incidents added to `main` in the past seven days (with updates to earlier ones and a stay-safe tip) and sends it with [Buttondown](https://buttondown.com) ([privacy policy](https://buttondown.com/legal/privacy)). Weeks with nothing new send nothing.

- **Privacy:** the signup is a plain HTML form that posts to Buttondown. No Buttondown script, cookie or pixel is added to the site. Buttondown stores only the subscriber's email address. Open and click tracking is turned off in the newsletter settings.
- **Preview locally:** `python3 scripts/digest.py preview 2026-12-14` writes `digest-preview.html` for the week ending on that date.
- **Maintainers, one-time setup:** the digest is sent from the PQXposed Buttondown newsletter, username `pqxposed` (free up to 100 subscribers), with open and click tracking turned off under Settings. Its API key is stored as the repository secret `BUTTONDOWN_API_KEY`. Run the workflow by hand with `draft` to check an issue in Buttondown before anything is sent.
- Incident pages show **Related on PQXposed** posts, and Latest Xposures mixes in a few labelled **From PQXposed** cards. These are never counted in stats, the map or the tracker. See CONTRIBUTING.md.

## Open data API and embed

Every incident is published as static JSON at `https://cyberxposed.vercel.app/api/v1/` (no key, CORS open): `incidents.json`, `incidents/<slug>.json`, `countries/<code>.json`, `sectors/<slug>.json`, `latest.json`, `stats.json` and `schema.json`. Unverified leak-site claims are included with `"unverified": true` and no `days_to_disclose`; `stats.json` leaves them out. `v1` only gains fields; breaking changes ship as `v2`.

A latest-incidents widget for blogs and newsletters lives at `/embed/latest/` (options: `n`, `country`, `sector`, `theme`, `verified=1`). Docs, examples and the embed snippet: [cyberxposed.vercel.app/api/](https://cyberxposed.vercel.app/api/). The files are written by `scripts/api.py` during `scripts/build.py`, which fails if any record breaks the schema.

Data licence: CC BY 4.0. Credit "cyberXposed" with a link and keep the original sources linked.

## Install as an app

cyberXposed is a Progressive Web App. In Chrome, Edge or on Android an **Install app** button appears in the header when the browser allows it; on iPhone and iPad (Safari, Chrome, Edge, Firefox and others) the same button shows the three steps (Share, Add to Home Screen, Add). The installed app is the live site in its own window.

- `manifest.webmanifest`, `sw.js` and `offline.html` are generated by `scripts/build.py` (source: `scripts/pwa.py`, `assets/pwa.js`).
- Pages are network first, so you always get the latest data when online. Offline, pages you have opened still work and a grey line shows when the data was last loaded; a page you have never opened shows `offline.html`.
- Each build changes the service worker's version, so new data and styles reach installed apps on their next visit. No push notifications.

## Our rules for the data

The site is only as good as its sources, so every incident follows the same rules:

1. **Two or more sources, always.** Preferably one official (company notice, ASX announcement, government page) plus one reputable outlet (ABC, Cyber Daily, iTnews, BleepingComputer...). No leak-site links, ever.
2. **Claims are not facts.** Anything that only a hacker or leak site says is flagged `unverified` and shown in magenta.
3. **Australian time.** All dates are AEDT/AEST; US-time disclosures are converted.
4. **Honest fuzzy dates.** "Early December" is the 1st, "mid-December" the 15th, a month alone is the 1st, and the row says *Hit date approximate*.
5. **Australian numbers only.** `records_impacted` counts Australians from an official source; global totals stay out of the headline figure.

## Weekly incident search (automated)

Once a week (Monday 00:00 AEDT) a GitHub Action, `.github/workflows/incident-search.yml`, asks Claude to search news and official sources for newly disclosed incidents, then `scripts/find_incidents.py` applies the data rules before anything is written. Maintainers can also run it any time from the Actions tab.

Safeguards: rows need 2 sources from different sites with no dead links, dates inside the search window, and no duplicate of a tracked incident. The PR is merged automatically only when every new row passes, none is UNVERIFIED (leak-site claims), at least one source link per row could be confirmed live, and there are 5 or fewer. Otherwise it stays open with the `needs-review` label. Auto-added rows carry `[auto-added by weekly incident search]` in their notes.

Setup (once): connect GitHub Actions under Workload identity in the Claude Console (no API key is stored). GitHub sends an ID-qualified subject (`repo:meemimos@11740338/cyberXposed@1490709577:ref:refs/heads/main`), so match on that exact string or on claims (`repository`, `repository_owner_id`, `ref = refs/heads/main`) rather than `repo:owner/name:...`. Then add the IDs it gives you as repository variables `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID`, `ANTHROPIC_SERVICE_ACCOUNT_ID` (and `ANTHROPIC_WORKSPACE_ID` if the rule spans several workspaces), and under Settings > Actions > General enable "Allow GitHub Actions to create and approve pull requests".

### Source archive and link check

The same weekly run also runs `scripts/check_links.py --archive` (standard library only, no secrets, capped at about two minutes). It:
- requests every source link and lists 4xx/5xx errors, timeouts and redirects to another site in a single issue titled `CYBX<n> - Broken sources`, updated in place each week;
- adds an `archive` URL (Internet Archive Wayback Machine) to each source that lacks one, using an existing snapshot or asking Save Page Now for up to 8 new captures per run, and opens an "Archive source links" PR with the additions.

To fill archive links without searching for incidents, run the workflow from the Actions tab with **Only check and archive source links** ticked. When a source is gone for good, set `"dead": true` on it and the site links its archived copy instead.

## Privacy

- **No cookies, no accounts, no tracking pixels.** The company check runs in your browser; nothing you type is sent anywhere.
- **Anonymous visit counts.** The live site uses [Vercel Web Analytics](https://vercel.com/docs/analytics/privacy-policy), which counts page views and referrers without cookies or stored identifiers. Requests go only to the site's own domain (`/_vercel/insights/`).
- **Three anonymous actions** are counted: *Checker used*, *Share clicked*, *Source link clicked*. They never include what you typed or which company you checked.
- **Do Not Track and Global Privacy Control are respected.** If either is on, the analytics script is not loaded at all. It also never loads on local copies or preview deployments.

Maintainers: enable it once in the Vercel dashboard (Project > Analytics > Enable). Custom events need a Vercel Pro plan; on Hobby only page views and referrers are recorded and the event calls do nothing.

## Run it locally

```sh
git clone https://github.com/meemimos/cyberXposed
cd cyberXposed
python3 scripts/build.py      # data + template -> index.html
open index.html               # or: python3 -m http.server 8000
```

No framework, no npm, no bundler. Python 3 is only used for three small scripts.

| Path | What it is |
|---|---|
| `src/index.html` | The page template: HTML, CSS and JS in one file. Edit this. |
| `index.html` | The built, single-file site (data and images inlined). Generated, but committed so it deploys anywhere. |
| `data/incidents.json` | Every incident. The source of truth for the site. |
| `data/outages.json` | Major outages that were not attacks. |
| `data/guidance.json` | The "Stay safe" copy. |
| `data/incidents.csv` | Spreadsheet-friendly export. Generated. |
| `scripts/validate.py` | Checks every incident (two https sources, dates, status, location...). |
| `scripts/export_csv.py`, `scripts/build.py` | Regenerate the CSV and the site. |
| `incident/<slug>/` | One static page per incident with share tags, so a link shows a specific preview. Generated by `build.py`. |
| `og/<slug>.png` | 1200×630 share image per incident. Drawn by `scripts/build_og.py` (needs `pip install pillow`). |
| `assets/` | Logo, Xposed stamp art, map dot grids (from Natural Earth, public domain). |

CI runs all three scripts on every pull request and fails if the data is invalid or `index.html` / the CSV weren't rebuilt.

## Add an incident (no code)

Open an [issue with the "New incident" form](https://github.com/meemimos/cyberXposed/issues/new?template=new-incident.yml) and paste two links. That's it, we'll do the rest.

Spotted a mistake? Use **Suggest a correction** on any incident card or tracker row, or open the [Correction form](https://github.com/meemimos/cyberXposed/issues/new?template=correction.yml). Both open a prefilled GitHub issue; no account is needed to read the site, only to file the report.

Prefer to do it yourself? Add an object to `data/incidents.json`:

```jsonc
{
  "organisation": "Woolworths",
  "sector": "Retail",
  "date_hit_text": "3–4 Dec 2026",
  "est_hit_date": "2026-12-03",
  "date_disclosed": "2026-12-04",
  "status": "Investigating",            // Investigating | Contained | Resolved | Unknown
  "disclosure_time_aedt": "2:06 PM (ASX)",
  "attack_type": "Unauthorised database access",
  "impact": "Customer database of ~14M records",
  "records_impacted": null,              // Australians only, official figure, else null
  "unverified": false,                   // true if it rests on leak-site claims
  "sources": [{ "label": "Woolworths Group", "url": "https://...", "archive": "https://web.archive.org/web/..." },  // archive optional, added weekly
              { "label": "Cyber Daily", "url": "https://..." }],
  "notes": "Hit date approximate",
  "country": "AU",                       // AU | NZ | UK | US | CA | GLOBAL
  "aliases": ["Woolies"],                // what people actually type
  "location": { "city": "Sydney", "lat": -33.87, "lon": 151.21 },  // head office, approximate; null if none
  "updates": [                           // optional, oldest first: what changed after first disclosure
    { "date": "2026-12-07", "time_aedt": "6:00 PM", "status": "Investigating",   // time_aedt and status optional
      "summary": "Confirmed customer data was exposed", "source": { "label": "Woolworths Group", "url": "https://..." } }
  ]
}
```

`updates` drives the **Update history** timeline on each incident. The site shows the status of the latest update that sets one, so `validate.py` checks the top-level `status` matches it.

Then `python3 scripts/validate.py && python3 scripts/export_csv.py && python3 scripts/build.py` and open a PR. The full guide is in [CONTRIBUTING.md](CONTRIBUTING.md).

## Contribute code

Good places to start are the issues labelled [`enhancement`](https://github.com/meemimos/cyberXposed/issues?q=is%3Aopen+label%3Aenhancement) and [`bug`](https://github.com/meemimos/cyberXposed/issues?q=is%3Aopen+label%3Abug): real company logos, a daily news feed, RSS and email alerts, and NZ/UK/US data.

House style:
- **PRs only.** Nothing is pushed straight to `main`.
- **Titles** follow `CYBX<number> - Short title` (no `#`, e.g. `CYBX14 - Fix footer links`), for issues and PRs alike.
- **The look** is true black, quiet cards, and neon only where it means something (status, the logo, the map). Respect `prefers-reduced-motion`.
- **Escape everything** that comes from data (`esc()`, `safeUrl()`).

## Contributors

Thanks to everyone whose reports and pull requests have made it onto the site. Accepted reporters are credited here (add yourself in your PR, or a maintainer will when your report is merged).

- [@meemimos](https://github.com/meemimos), maintainer

## Privacy

Static page. No database, no accounts, no cookies, no analytics, no third-party scripts. Your search never leaves your browser.

## Family

cyberXposed is the sister project of [**PQXposed**](https://pqxposed.vercel.app), which checks whether your crypto keys are already exposed to quantum computers. Same idea, different threat: *find out if you're Xposed before someone else does.*

## Disclaimer

cyberXposed reports what organisations and reputable media have published. It is not legal or security advice, and an incident listed here does not mean your own data was taken. If you think you're affected, contact the organisation directly and see [IDCARE](https://www.idcare.org) (1300 432 273).

## License

Code: [MIT](LICENSE). Incident data: CC BY 4.0, please credit "cyberXposed" and keep the original sources.
