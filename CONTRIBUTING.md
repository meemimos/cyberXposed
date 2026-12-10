# Contributing to cyberXposed

Thanks for helping. There are two kinds of contribution: **data** (incidents) and **code** (features, fixes, design).

## Adding or updating an incident

### What qualifies
- Australian organisations, **or** global organisations whose incident affects Australians.
- A real, publicly reported cyber incident (breach, ransomware, DDoS, extortion, etc.).

### Sourcing: two sources per incident
1. **An official statement** is preferred: the organisation's own website/notice or an ASX announcement.
2. **Plus a reputable outlet**: e.g. ABC News, Cyber Daily, iTnews, BleepingComputer.

If there's no official statement yet, use two reputable outlets and say so in `notes`.
Claims that only come from a leak site or threat actor must set `"unverified": true`.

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

### Incident pages and slugs
Every incident has its own page at `/incident/<slug>/` with a share image at `/og/<slug>.png`.
- New incidents get a `slug` automatically when you run `scripts/build.py` (organisation + disclosure month, e.g. `woolworths-2026-12`).
- **Never change a published slug**, even if the organisation is renamed: links shared on social media and in the news depend on it.
- Slugs are lowercase letters, numbers and hyphens, and must be unique (`validate.py` checks this).

### Status
One of `Investigating`, `Contained`, `Resolved`, `Unknown`. Use the latest official update.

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

Or, if you'd rather not edit JSON, open an issue with the **New incident** template.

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
