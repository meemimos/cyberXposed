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
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse(d):
    if d is None:
        return None
    if not ISO.match(d):
        raise ValueError(f"'{d}' is not YYYY-MM-DD")
    return date.fromisoformat(d)


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "incidents.json")
    rows = json.loads(path.read_text(encoding="utf-8"))
    errors, seen = [], set()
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
        for s in srcs:
            if not str(s.get("url", "")).startswith("https://"):
                errors.append(f"{tag}: source URL must be https: {s.get('url')}")
            if not s.get("label"):
                errors.append(f"{tag}: source missing label")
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
        loc = r.get("location")
        if loc is not None:
            ok = isinstance(loc, dict) and isinstance(loc.get("city"), str) and all(isinstance(loc.get(k), (int, float)) for k in ("lat", "lon"))
            if not ok or not (-90 <= loc["lat"] <= 90 and -180 <= loc["lon"] <= 180):
                errors.append(f"{tag}: location must be null or {{city, lat, lon}} (head office, approximate)")
        key = (r.get("organisation"), r.get("date_disclosed"))
        if key in seen:
            errors.append(f"{tag}: duplicate organisation + disclosure date")
        seen.add(key)

    if errors:
        print("\n".join(errors))
        print(f"\nFAILED: {len(errors)} problem(s) in {len(rows)} incidents")
        sys.exit(1)
    print(f"OK: {len(rows)} incidents valid")


if __name__ == "__main__":
    main()
