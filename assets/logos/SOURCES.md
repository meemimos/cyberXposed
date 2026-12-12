# Organisation logo sources

Every file in this folder must be listed here with the official page it came from.
Rules (checked by `scripts/validate.py`):

- Source: the organisation's own website, brand or media kit, or the logo shown on its Wikipedia article
  (Wikimedia Commons or English Wikipedia). Never a third-party logo site.
- Self-hosted here; never hotlinked.
- SVG preferred; otherwise PNG or WebP at 128×128. Maximum 10 KB.
- Only for confirmed incidents. Records with `"unverified": true` keep the generated initials.
- Logos are trademarks of their owners, used only to identify the organisation (see the footer disclaimer).

Add a logo with `python3 scripts/add_logo.py "<Organisation>" <official-image-url> <source-page-url>`,
or add an entry to `data/logo-sources.json` and push: the **Fetch logos** workflow downloads it, links it and rebuilds.
Locally: `pip install pillow cairosvg && python3 scripts/fetch_logos.py`.

| File | Organisation | Source page | Added |
|---|---|---|---|
