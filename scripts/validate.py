#!/usr/bin/env python3
"""Validate data/incidents.json against the contribution rules.

Usage: python3 scripts/validate.py [path/to/incidents.json]
Exits non-zero on any error. No third-party dependencies.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

COUNTRIES = {"AU", "NZ", "UK", "US", "CA", "GLOBAL"}
STATUSES = {"Investigating", "Contained", "Resolved", "Unknown"}
REQUIRED = ["organisation", "sector", "date_hit_text", "date_disclosed",  # est_hit_date may be null if undisclosed
            "status", "attack_type", "impact", "sources"]
DATA_TYPES = {"name", "email", "phone", "address", "dob", "password", "drivers_licence", "passport",
              "medicare", "health", "financial", "tfn"}  # documented in CONTRIBUTING.md; advice in data/guidance.json
OFFICIAL = re.compile(r"^https://([a-z0-9-]+\.)*(gov\.au|idcare\.org)/")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def parse(d):
    if d is None:
        return None
    if not ISO.match(d):
        raise ValueError(f"'{d}' is not YYYY-MM-DD")
    return date.fromisoformat(d)


def check_updates(tag, r):
    """Optional `updates`: dated history entries, oldest first, each with an https source.
    The top-level `status` must match the most recent update that sets a status."""
    ups = r.get("updates")
    if ups is None:
        return []
    if not isinstance(ups, list):
        return [f"{tag}: updates must be a list"]
    errs, prev, last_status = [], None, None
    disc = r.get("date_disclosed")
    for j, u in enumerate(ups):
        t = f"{tag} update {j + 1}"
        if not isinstance(u, dict):
            errs.append(f"{t}: must be an object"); continue
        try:
            d = parse(u.get("date"))
        except ValueError as e:
            errs.append(f"{t}: {e}"); continue
        if d is None:
            errs.append(f"{t}: missing 'date'"); continue
        if disc and ISO.match(disc) and d < date.fromisoformat(disc):
            errs.append(f"{t}: dated before date_disclosed")
        if prev and d < prev:
            errs.append(f"{t}: updates must be in date order, oldest first")
        prev = d
        if not str(u.get("summary") or "").strip():
            errs.append(f"{t}: missing 'summary'")
        if "status" in u:
            if u["status"] not in STATUSES:
                errs.append(f"{t}: status must be one of {sorted(STATUSES)}")
            last_status = u["status"]
        if "time_aedt" in u and not isinstance(u["time_aedt"], str):
            errs.append(f"{t}: time_aedt must be text, e.g. '9:45 AM (ASX)'")
        src = u.get("source")
        if not isinstance(src, dict) or not str(src.get("url", "")).startswith("https://") or not src.get("label"):
            errs.append(f"{t}: source must be {{label, url}} with an https URL")
    if last_status and last_status != r.get("status"):
        errs.append(f"{tag}: status '{r.get('status')}' differs from latest update status '{last_status}'")
    return errs


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "incidents.json")
    rows = json.loads(path.read_text(encoding="utf-8"))
    errors, seen, slugs = [], set(), set()
    root = path.resolve().parent.parent
    logo_src = (root / "assets" / "logos" / "SOURCES.md")
    listed = logo_src.read_text(encoding="utf-8") if logo_src.exists() else ""

    for i, r in enumerate(rows):
        tag = f"#{i} ({r.get('organisation', '?')})"
        for k in REQUIRED:
            if r.get(k) in (None, "", []):
                errors.append(f"{tag}: missing '{k}'")
        try:
            hit, disc = parse(r.get("est_hit_date")), parse(r.get("date_disclosed"))
            if hit and disc and disc < hit:
                errors.append(f"{tag}: disclosed before hit date")
        except ValueError as e:
            errors.append(f"{tag}: {e}")
        if r.get("status") not in STATUSES:
            errors.append(f"{tag}: status must be one of {sorted(STATUSES)}")
        if r.get("country", "AU") not in COUNTRIES:
            errors.append(f"{tag}: country must be one of {sorted(COUNTRIES)}")
        srcs = r.get("sources") or []
        if len(srcs) < 2:
            errors.append(f"{tag}: needs at least 2 sources")
        if len(srcs) > 8:
            errors.append(f"{tag}: at most 8 sources; keep the strongest ones")
        urls = [str(s.get("url", "")).rstrip("/") for s in srcs]
        if len(set(urls)) != len(urls):
            errors.append(f"{tag}: the same source URL is listed twice")
        for s in srcs:
            if not str(s.get("url", "")).startswith("https://"):
                errors.append(f"{tag}: source URL must be https: {s.get('url')}")
            if not s.get("label"):
                errors.append(f"{tag}: source missing label")
            if "archive" in s and not str(s["archive"]).startswith("https://web.archive.org/web/"):
                errors.append(f"{tag}: archive must be a https://web.archive.org/web/ URL: {s['archive']}")
            if "dead" in s and (not isinstance(s["dead"], bool) or (s["dead"] and not s.get("archive"))):
                errors.append(f"{tag}: dead must be true/false, and a dead source needs an archive URL")
        al = r.get("aliases", [])
        if not isinstance(al, list) or not all(isinstance(a, str) and a.strip() for a in al):
            errors.append(f"{tag}: aliases must be a list of non-empty strings")
        rec = r.get("records_impacted")
        if rec is not None and (not isinstance(rec, int) or rec < 0):
            errors.append(f"{tag}: records_impacted must be a non-negative integer or null")
        logo = r.get("logo")
        if logo is not None:
            f = root / str(logo)
            if not re.fullmatch(r"assets/logos/[a-z0-9-]+\.(svg|png|webp)", str(logo)):
                errors.append(f"{tag}: logo must be assets/logos/<name>.svg|png|webp")
            elif not f.exists():
                errors.append(f"{tag}: logo file {logo} not found")
            elif f.stat().st_size > 10 * 1024:
                errors.append(f"{tag}: logo {logo} is larger than 10 KB")
            elif f.suffix == ".svg" and re.search(rb"<script|\son\w+\s*=|javascript:|<foreignObject", f.read_bytes(), re.I):
                errors.append(f"{tag}: logo {logo} contains scripts or event handlers")
            elif f"| {f.name} |" not in listed:
                errors.append(f"{tag}: logo {f.name} has no source in assets/logos/SOURCES.md")
            if r.get("unverified"):
                errors.append(f"{tag}: unverified incidents must not have a logo")
        de = r.get("data_exposed", [])
        if not isinstance(de, list) or len(set(de)) != len(de) or not set(de) <= DATA_TYPES:
            errors.append(f"{tag}: data_exposed must be a list of unique values from {sorted(DATA_TYPES)}")
        loc = r.get("location")
        if loc is not None:
            ok = isinstance(loc, dict) and isinstance(loc.get("city"), str) and all(isinstance(loc.get(k), (int, float)) for k in ("lat", "lon"))
            if not ok or not (-90 <= loc["lat"] <= 90 and -180 <= loc["lon"] <= 180):
                errors.append(f"{tag}: location must be null or {{city, lat, lon}} (head office, approximate)")
        slug = r.get("slug")
        if not isinstance(slug, str) or not SLUG.match(slug):
            errors.append(f"{tag}: slug must be lowercase words joined by hyphens (run python3 scripts/build.py to add one)")
        elif slug in slugs:
            errors.append(f"{tag}: duplicate slug '{slug}'")
        slugs.add(slug)
        errors += check_updates(tag, r)
        key = (r.get("organisation"), r.get("date_disclosed"))
        if key in seen:
            errors.append(f"{tag}: duplicate organisation + disclosure date")
        seen.add(key)

    gpath = path.parent / "guidance.json"
    if gpath.exists():
        types = json.loads(gpath.read_text(encoding="utf-8")).get("data_types", {})
        for t in sorted(DATA_TYPES):
            steps = types.get(t, {}).get("steps", [])
            if not steps:
                errors.append(f"guidance.json: data_types.{t} needs at least one step")
            elif not any(OFFICIAL.match(st.get("url", "")) for st in steps):
                errors.append(f"guidance.json: data_types.{t} needs at least one official Australian link (gov.au or IDCARE)")

    if errors:
        print("\n".join(errors))
        print(f"\nFAILED: {len(errors)} problem(s) in {len(rows)} incidents")
        sys.exit(1)
    print(f"OK: {len(rows)} incidents valid")


if __name__ == "__main__":
    main()
