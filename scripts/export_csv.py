#!/usr/bin/env python3
"""Write data/incidents.csv from data/incidents.json (columns mirror the tracker sheet).

Sources 3+ go in the last column, "More Sources", separated by " | ", so the sheet columns never shift."""
import csv
import json
from datetime import date
from pathlib import Path

root = Path(__file__).resolve().parent.parent
rows = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))

cols = ["Organisation", "Sector", "Date Hit / Detected", "Est. Hit Date", "Date Disclosed", "Days to Disclose",
        "Status", "Disclosure Time (AEDT)", "Attack Type", "Impact", "Records Impacted", "Unverified",
        "Source", "Source 2", "Notes", "Country", "More Sources"]


def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days if a and b else ""


with open(root / "data" / "incidents.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for r in rows:
        s = r.get("sources", []) + [{}, {}]
        w.writerow([r["organisation"], r["sector"], r["date_hit_text"], r.get("est_hit_date") or "", r["date_disclosed"],
                    days(r.get("est_hit_date"), r["date_disclosed"]), r["status"], r.get("disclosure_time_aedt") or "",
                    r["attack_type"], r["impact"], r.get("records_impacted") or "", "yes" if r.get("unverified") else "",
                    s[0].get("url", ""), s[1].get("url", ""), r.get("notes") or "", r.get("country", "AU"),
                    " | ".join(x.get("url", "") for x in s[2:] if x)])
print(f"Wrote data/incidents.csv ({len(rows)} rows)")
