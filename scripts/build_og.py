#!/usr/bin/env python3
"""Draw the 1200x630 share image (Open Graph / Twitter card) for each incident: og/<slug>.png.

Usage: pip install pillow && python3 scripts/build_og.py [--all]
Only images whose data changed are redrawn (tracked in og/manifest.json); --all redraws everything.
scripts/build.py fails if an image is missing or out of date, so run this after editing an incident.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pages import ROOT, STATUS_COLOUR, assign_slugs, days_to_disclose, fmt, og_hash  # noqa: E402

W, H = 1200, 630
BG, INK, MUTE, LINE, MAG = "#000000", "#ededed", "#9a9aa0", "#1d1d21", "#ff5ad9"
FONT = ROOT / "assets" / "fonts"


def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ("JetBrainsMono-Bold.ttf" if bold else "JetBrainsMono-Regular.ttf")), size)


def fit(draw, text, max_w, sizes):
    """Largest font size where the text fits on at most two lines; returns (font, lines)."""
    for s in sizes:
        f, words, lines, cur = font(s, True), text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=f) <= max_w:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        if len(lines) <= 2 and all(draw.textlength(l, font=f) <= max_w for l in lines):
            return f, lines
    f = font(sizes[-1], True)
    line = text
    while draw.textlength(line + "…", font=f) > max_w:
        line = line[:-1]
    return f, [line + "…"]


def draw(r, logo):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill="#08080a")
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill="#08080a")
    sc = STATUS_COLOUR.get(r["status"], STATUS_COLOUR["Unknown"])
    d.rectangle([0, 0, 10, H], fill=sc)

    im.paste(logo, (64, 52), logo.convert("L").point(lambda v: 255 if v > 20 else 0))
    status = r["status"].upper()
    f = font(24, True)
    tw = d.textlength(status, font=f)
    d.rounded_rectangle([W - 64 - tw - 52, 56, W - 64, 100], radius=22, outline=sc, width=2)
    d.ellipse([W - 64 - tw - 34, 72, W - 64 - tw - 22, 84], fill=sc)
    d.text((W - 64 - tw - 14, 63), status, font=f, fill=sc)
    if r.get("unverified"):
        t = "UNVERIFIED CLAIM"
        tw2 = d.textlength(t, font=font(20, True))
        d.text((W - 64 - tw2, 112), t, font=font(20, True), fill=MAG)

    nf, lines = fit(d, r["organisation"], W - 128, [76, 68, 60, 52, 46])
    y = 190
    for l in lines:
        d.text((64, y), l, font=nf, fill="#f5f5f7")
        y += int(nf.size * 1.15)
    sub = f"{r['sector']}  ·  {r['attack_type']}"
    sf = font(26)
    while d.textlength(sub, font=sf) > W - 128:
        sub = sub[:-2].rstrip() + "…" if sub.endswith("…") else sub[:-1] + "…"
    d.text((64, y + 8), sub, font=sf, fill=MUTE)

    d.line([(64, 452), (W - 64, 452)], fill=LINE, width=2)
    days = None if r.get("unverified") else days_to_disclose(r)
    big = "CLAIM" if r.get("unverified") else "?" if days is None else str(days)
    bf = font(92, True)
    d.text((64, 462), big, font=bf, fill=(MAG if r.get("unverified") else "#ff3d5e" if days is not None and days > 30 else "#f5f5f7"))
    bw = d.textlength(big, font=bf)
    lab = ("unconfirmed" if r.get("unverified") else "hit date not disclosed" if days is None
           else ("day to disclose" if days == 1 else "days to disclose"))
    d.text((64 + bw + 20, 514), lab, font=font(28), fill=MUTE)

    rf, rb = font(22), font(30, True)
    hit = fmt(r.get("est_hit_date")) if r.get("est_hit_date") else "Not disclosed"
    for i, (k, v) in enumerate((("CLAIMED HIT" if r.get("unverified") else "HIT", hit),
                                ("REPORTED" if r.get("unverified") else "DISCLOSED", fmt(r["date_disclosed"])))):
        x = W - 64 - 250 * (1 - i) - 230
        d.text((x, 478), k, font=rf, fill=MUTE)
        d.text((x, 510), v, font=rb, fill=INK)
    d.text((64, H - 34), "cyberxposed.vercel.app", font=font(18), fill="#5f5f66")
    return im


def draw_home(logo):
    """Share image for the home page and landing pages."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill="#08080a")
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill="#08080a")
    d.rectangle([0, 0, 10, H], fill="#ff3d5e")
    big = logo.resize((640, round(640 * logo.height / logo.width)), Image.LANCZOS)
    im.paste(big, (64, 120), big.convert("L").point(lambda v: 255 if v > 20 else 0))
    d.text((64, 300), "Has a company you trust", font=font(54, True), fill="#f5f5f7")
    d.text((64, 368), "been Xposed?", font=font(54, True), fill="#ff3d5e")
    d.text((64, 470), "Australian cyber attacks: hit date, disclosure date,", font=font(26), fill=MUTE)
    d.text((64, 506), "two sources each, plain-English steps to stay safe.", font=font(26), fill=MUTE)
    d.text((64, H - 34), "cyberxposed.vercel.app", font=font(18), fill="#5f5f66")
    return im


def draw_scorecard(data):
    """Share image for the disclosure scorecard: headline numbers and the five slowest disclosures."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 10, H], fill="#ff3d5e")
    d.text((64, 52), "WHO KEPT AUSTRALIANS IN THE DARK LONGEST?", font=font(26, True), fill="#f5f5f7")
    d.text((64, 96), f"Typical wait {data['median']} days  ·  {data['over30']} of {data['known']} took 30+ days", font=font(22), fill=MUTE)
    top = data["top"]
    hi = max(n for _, n in top) or 1
    y, bx, bw = 168, 470, 560
    for org, n in top:
        org = org.split(" (")[0]
        f = next((font(z, True) for z in (24, 21, 18) if d.textlength(org, font=font(z, True)) <= 380), font(18, True))
        name = org
        while d.textlength(name, font=f) > 380:
            name = name[:-2] + "…"
        d.text((64, y + 6 + (24 - f.size) // 2), name, font=f, fill="#ededed")
        d.rounded_rectangle([bx, y + 10, bx + bw, y + 30], radius=10, fill="#16161a")
        w = max(12, n / hi * bw)
        hot = n > 30
        d.rounded_rectangle([bx, y + 10, bx + w, y + 30], radius=10, fill="#ff3d5e" if hot else "#5a5a62")
        d.text((bx + bw + 18, y + 2), f"{n}d", font=font(28, True), fill="#ff3d5e" if hot else "#ededed")
        y += 78
    x30 = bx + min(1, 30 / hi) * bw
    for yy in range(160, y - 30, 12):
        d.line([(x30, yy), (x30, yy + 6)], fill="#6a6a72", width=2)
    d.text((x30 - 24, y - 26), "30 days", font=font(16), fill="#8a8a93")
    d.text((64, H - 44), "cyberxposed.vercel.app/#scorecard", font=font(20), fill="#8a8a93")
    d.text((W - 380, H - 44), "Public disclosure dates", font=font(18), fill="#5f5f66")
    return im


def main():
    rows = assign_slugs(json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8")))
    out = ROOT / "og"
    out.mkdir(exist_ok=True)
    man_path = out / "manifest.json"
    man = {} if "--all" in sys.argv or not man_path.exists() else json.loads(man_path.read_text(encoding="utf-8"))
    logo = Image.open(ROOT / "assets" / "logo-720.png").convert("RGB")
    full = logo
    logo = logo.resize((300, round(300 * logo.height / logo.width)), Image.LANCZOS)
    drawn = 0
    for r in rows:
        h, png = og_hash(r), out / f"{r['slug']}.png"
        if man.get(r["slug"]) == h and png.exists():
            continue
        draw(r, logo).quantize(colors=64, method=Image.Quantize.MEDIANCUT).save(png, optimize=True)
        man[r["slug"]] = h
        drawn += 1
    home = out / "home.png"
    if "--all" in sys.argv or not home.exists():
        draw_home(full).quantize(colors=64, method=Image.Quantize.MEDIANCUT).save(home, optimize=True)
    import scorecard  # noqa: E402
    sh = scorecard.share_hash(rows)
    if "--all" in sys.argv or man.get("_scorecard") != sh or not (out / "scorecard.png").exists():
        draw_scorecard(scorecard.share_data(rows)).quantize(colors=64, method=Image.Quantize.MEDIANCUT).save(out / "scorecard.png", optimize=True)
        man["_scorecard"] = sh
    keep = {r["slug"] for r in rows} | {"home", "scorecard", "_scorecard"}
    for p in out.glob("*.png"):
        if p.stem not in keep:
            p.unlink()
    man = {k: man[k] for k in sorted(man) if k in keep and k not in ("home", "scorecard")}
    man_path.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    print(f"Drew {drawn} share image(s); {len(rows)} total in og/")


if __name__ == "__main__":
    main()
