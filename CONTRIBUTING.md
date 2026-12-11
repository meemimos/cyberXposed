# Contributing to cyberXposed

Thanks for helping. There are two kinds of contribution: **data** (incidents) and **code** (features, fixes, design).

## Adding or updating an incident

### What qualifies
- Australian organisations, **or** global organisations whose incident affects Australians.
- A real, publicly reported cyber incident (breach, ransomware, DDoS, extortion, etc.).

### Sourcing: two or more sources per incident
1. **An official statement** is preferred: the organisation's own website/notice or an ASX announcement.
2. **Plus a reputable outlet**: e.g. ABC News, Cyber Daily, iTnews, BleepingComputer.

Add more `sources` entries (up to 8) when other official notices or outlets add detail; cards show a compact pill and list them all in a popup.

If there's no official statement yet, use two reputable outlets and say so in `notes`.
Claims that only come from a leak site or threat actor must set `"unverified": true`.

### Archived copies
You don't need to add `archive` URLs yourself; the weekly link check adds Internet Archive copies. If a source has gone for good, keep it and set `"dead": true` (it must have an `archive` URL) so the site links the archived copy, or replace it with a live source.

### Dates and times
- All dates and times are **AEDT** (Australia/Sydney). Convert US/UTC disclosure times; e.g. "3 Dec US time" may be 4 Dec AEDT. Note the conversion in `notes`.
- `date_disclosed` is the **first** public disclosure.
- Fuzzy hit dates go in `date_hit_text` as written, and `est_hit_date` follows these rules:
  - "Early &lt;month&gt;" → the **1st**
  - "Mid-&lt;month&gt;" → the **15th**
  - Month only → the **1st**
  - A range → its first day
  - Add **"Hit date approximate"** to `notes`.
- If a source contradicts an existing date, correct it and explain in your PR.

### Logos
Confirmed incidents can show the organisation's official logo instead of initials. Run
`python3 scripts/add_logo.py "<Organisation>" <official-image-url> <source-page-url>`, which saves a small copy in `assets/logos/`, records the source in `assets/logos/SOURCES.md` and sets `logo` on the matching incidents. Use the organisation's own site or media kit only, keep files under 10 KB, and never add a logo to an unverified incident.

### What was exposed
`data_exposed` lists the kinds of personal data the organisation (or, for unverified records, the claim) says were taken. It drives the "Am I affected?" checklist. Use only these values:

`name`, `email`, `phone`, `address`, `dob`, `password`, `drivers_licence`, `passport`, `medicare`, `health`, `financial` (card or bank details), `tfn` (tax file number)

Use `[]` when a source says no personal data was taken (e.g. an outage or DDoS). Leave the field out while it is not yet known: the site then says so and falls back to the impact text, instead of claiming nothing was taken. Only list what a source states; don't guess. The advice for each value lives in `data_types` in `data/guidance.json`, and every value needs at least one official Australian link (gov.au or IDCARE). Write steps in short, plain sentences (about a Year 8 reading level).

### Incident pages and slugs
Every incident has its own page at `/incident/<slug>/` with a share image at `/og/<slug>.png`.
- New incidents get a `slug` automatically when you run `scripts/build.py` (organisation + disclosure month, e.g. `woolworths-2026-12`).
- **Never change a published slug**, even if the organisation is renamed: links shared on social media and in the news depend on it.
- Slugs are lowercase letters, numbers and hyphens, and must be unique (`validate.py` checks this).

### Status
One of `Investigating`, `Contained`, `Resolved`, `Unknown`. Use the latest official update.

### Update history
When an incident changes after it was first disclosed (new figures, containment, a regulator or court action, a class action), add an entry to the optional `updates` list instead of rewriting the record:

```json
"updates": [
  { "date": "2022-10-03", "summary": "Confirmed about 2.1 million ID numbers were exposed.",
    "source": { "label": "Outlet (3 Oct 2022)", "url": "https://..." } }
]
```

- Oldest first, each dated on or after `date_disclosed` (AEDT), with one `https://` source.
- `time_aedt` (e.g. `"9:45 AM (ASX)"`) and `status` are optional. If you set `status` on an update, also update the top-level `status` to match the latest one; `validate.py` checks this.
- Keep `summary` to one plain sentence. Also refresh `impact` or `records_impacted` if the new figure replaces the old one.

### Records impacted
Only count **Australian** records stated by an official source or a reputable outlet. Leave `null` if unknown, or if only a global figure exists (mention the global figure in `impact`).

### Steps
1. Add your object to `data/incidents.json` (order doesn't matter; the page sorts newest disclosure first).
2. Run the checks:
   ```bash
   python3 scripts/validate.py
   python3 scripts/export_csv.py
   pip install pillow && python3 scripts/build_og.py   # share image for each incident page
   python3 scripts/build.py                            # index.html + incident/<slug>/ pages
   ```
3. Commit `data/`, `index.html`, `incident/` and `og/`.
4. Open a pull request titled `data: add <Organisation>` (or `data: update <Organisation>`), and paste your sources in the description.

Or, if you'd rather not edit JSON, open an issue with the **New incident** form, or use **Report** in the site's menu.

## Reports and corrections from readers

Every incident on the site has a **Suggest a correction** link, and the menu and footer have **Report an incident**. Both open a prefilled GitHub issue form (`.github/ISSUE_TEMPLATE/`), so the site needs no backend, cookies or third-party scripts.

How a maintainer verifies a report:
1. Open the source link given in the report. It must be `https://` and must be about this incident.
2. Confirm the change against a second source (official statement or ASX announcement preferred, plus a reputable outlet), following the sourcing rules above.
3. If it checks out, update `data/incidents.json`, run the three scripts and open a PR that closes the issue. Credit the reporter in the README's Contributors section unless they ask not to be named.
4. If it can't be confirmed, reply on the issue explaining what's missing. Leak-site claims can be added only with `"unverified": true`.

## Improving the "Stay safe" guidance

`data/guidance.json` holds the plain-English advice. Keep it:
- **Simple**: written for someone who isn't technical. Short sentences, no jargon.
- **Australian**: link official services (cyber.gov.au, Scamwatch, IDCARE, Services Australia, OAIC).
- **Safe**: never link to leaked data or leak sites, and never ask readers to share personal details.
- **Checked**: phone numbers and URLs must come from the service's own website. Mention your source in the PR.

## Code contributions

- No framework or build step, on purpose: plain HTML, CSS and JS so anyone can jump in. Please keep it that way unless there's a strong reason (open an issue first).
- Edit `src/index.html` (the template), then run `python3 scripts/build.py` to regenerate the root `index.html`. CI fails if you forget.
- Keep the look: true black, quiet grey cards, neon accents only for status and the logo. Colours live in CSS variables at the top of `src/index.html`.
- Respect `prefers-reduced-motion` for any new animation.
- Escape any data before inserting it into the page (see `esc()` and `safeUrl()` in `src/index.html`).
- Respect `prefers-reduced-motion` for new animations.
- Test on a narrow (mobile) screen too.
- Accessibility (WCAG 2.2 AA): keep a visible focus ring, label every control, keep text contrast at 4.5:1 or more, and make sure any new effect stops when "Reduce effects" is on (`html.calm`). Check with:
  ```bash
  npm install --no-save axe-core playwright-core
  CHROME_PATH=/path/to/chrome node scripts/a11y.mjs
  ```
  CI runs the same check when the page changes.

Feature ideas: charts by sector/attack type, RSS feed, per-incident permalinks, export button, dark/light themes, OAIC notifiable breach links, i18n.

## Cross-posts with PQXposed and the shared tags

cyberXposed and its sister site [PQXposed](https://pqxposed.vercel.app/) link to each other's relevant posts using one shared tag vocabulary, `data/tags.json`.

- Each tag has a `weight` and regex `keywords`. Incidents are tagged from their organisation, sector, attack type, impact and notes; PQXposed posts from their title, summary and RSS categories (`pqintel_categories`).
- An incident page shows up to `max_related` PQXposed posts whose shared tag weight is at least `min_score`, favouring posts close in time. Nothing is shown when nothing clears the bar.
- `python3 scripts/crosspost.py fetch` refreshes the snapshot `data/pqxposed.json` (the weekly workflow does this too). The build never calls the network.
- `python3 scripts/crosspost.py show <slug>` prints an incident's tags and its matches, which helps when tuning keywords.
- Tag ids are public (they appear in `feed.json` and `feed.xml`), so rename or remove one only with a matching change on PQXposed.

## Code of conduct

Be respectful. No doxxing, no leaked data, no links to stolen datasets or leak sites. Link to reporting **about** an incident, never the stolen data itself.
