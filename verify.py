#!/usr/bin/env python3
"""Verification checks for SUMMA CURA static site output."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "canon.json").read_text(encoding="utf-8"))
DIST = ROOT / "dist"

BANNED_TERMS = (
    "SummaCura",
    "Upgrade Graph",
    "Upgrade Terminal",
    "MMXXVI",
    "Back of the Drawer",
    "back of the drawer",
    "Bradley-Terry",
    "Enshittification",
    "enshittification",
    "Non-Pay-to-Play",
    "NON-PAY-TO-PLAY",
    "Yasakagama",
    "Closed Workshops",
    "dead recommendation",
    "Past Masters",
    "What to Watch Out For",
)


def main() -> None:
    errors = []
    required_files = [
        DIST / "index.html",
        DIST / "about" / "index.html",
        DIST / "eligibility" / "index.html",
        DIST / "method" / "index.html",
        DIST / "badge.svg",
        DIST / "favicon.svg",
        DIST / "robots.txt",
        DIST / "sitemap.xml",
        DIST / "404.html",
    ]
    for f in required_files:
        if not f.exists():
            errors.append(f"Missing output file: {f}")

    cat_slugs = {c["slug"] for c in DATA["categories"]}
    for c in DATA["categories"]:
        p = DIST / "categories" / c["slug"] / "index.html"
        if not p.exists():
            errors.append(f"Missing category page: {p}")

    seen_slugs = set()
    for e in DATA["entries"]:
        if e["slug"] in seen_slugs:
            errors.append(f"Duplicate entry slug: {e['slug']}")
        seen_slugs.add(e["slug"])
        if e["category"] not in cat_slugs:
            errors.append(f"Unknown category '{e['category']}' on {e['slug']}")
        if any(bad in e["url"] for bad in ("tag=", "utm_", "ref=", "aff")):
            errors.append(f"Affiliate/tracking param detected in {e['url']}")
        p = DIST / "entries" / e["slug"] / "index.html"
        if not p.exists():
            errors.append(f"Missing entry page: {p}")

    href_re = re.compile(r'href="(/[^"#?]*)"')
    for html_file in DIST.rglob("*.html"):
        txt = html_file.read_text(encoding="utf-8")
        for term in BANNED_TERMS:
            if term in txt:
                errors.append(f"Banned term '{term}' found in {html_file}")
        for m in href_re.finditer(txt):
            rel = m.group(1)
            if rel == "/":
                target = DIST / "index.html"
            elif rel.endswith("/"):
                target = DIST / rel.lstrip("/") / "index.html"
            else:
                target = DIST / rel.lstrip("/")
            if not target.exists():
                errors.append(f"Broken internal link '{rel}' in {html_file}")

    for svg_file in DIST.rglob("*.svg"):
        txt = svg_file.read_text(encoding="utf-8")
        for term in BANNED_TERMS:
            if term in txt:
                errors.append(f"Banned term '{term}' found in {svg_file}")

    for xml_file in (DIST / "sitemap.xml", DIST / "badge.svg", DIST / "favicon.svg"):
        try:
            ET.parse(xml_file)
        except Exception as exc:
            errors.append(f"Invalid XML in {xml_file}: {exc}")

    if errors:
        for err in errors:
            print("ERROR:", err, file=sys.stderr)
        sys.exit(1)

    print(
        f"OK — verified {len(DATA['entries'])} entries, "
        f"{len(DATA['categories'])} categories, zero broken internal links, XML/SVG, and zero affiliate params."
    )


if __name__ == "__main__":
    main()
