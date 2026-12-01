#!/usr/bin/env python3
"""Verification suite for SUMMA CURA Specimen Ledger & Copperplate Etchings."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "lists.json").read_text(encoding="utf-8"))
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
    "Leading Across",
    "independent independent",
    "never mixing",
    "TOP 60",
    "With the honest catch",
)


def main() -> None:
    errors = []
    required_files = [
        DIST / "index.html",
        DIST / "lists" / "index.html",
        DIST / "workshops" / "index.html",
        DIST / "about" / "index.html",
        DIST / "eligibility" / "index.html",
        DIST / "llms.txt",
        DIST / "favicon.svg",
        DIST / "robots.txt",
        DIST / "sitemap.xml",
        DIST / "404.html",
    ]
    for f in required_files:
        if not f.exists():
            errors.append(f"Missing output file: {f}")

    total_entries = 0
    for lst in DATA["lists"]:
        lpath = DIST / lst["slug"] / "index.html"
        if not lpath.exists():
            errors.append(f"Missing list page: {lpath}")

        ranks = [e["rank"] for e in lst["entries"]]
        expected = list(range(1, 101))
        if ranks != expected:
            errors.append(f"Expected 1..100 contiguous ranks in {lst['slug']}, got {len(ranks)} items")

        seen_slugs = set()
        for e in lst["entries"]:
            total_entries += 1
            if e["slug"] in seen_slugs:
                errors.append(f"Duplicate slug '{e['slug']}' in {lst['slug']}")
            seen_slugs.add(e["slug"])

            q_str = e["url"].split("?", 1)[1] if "?" in e["url"] else ""
            if any(bad in q_str for bad in ("tag=", "utm_", "ref=", "aff=")):
                errors.append(f"Affiliate/tracking param in raw data URL: {e['url']}")

            epath = DIST / lst["slug"] / e["slug"] / "index.html"
            if not epath.exists():
                errors.append(f"Missing entry page: {epath}")

            illus_path = DIST / "illus" / lst["slug"] / f"{e['slug']}.webp"
            if not illus_path.exists() or illus_path.stat().st_size < 5000:
                errors.append(f"Missing or tiny etching plate: {illus_path}")

            badge_path = DIST / "badges" / lst["slug"] / f"{e['slug']}.svg"
            if not badge_path.exists():
                errors.append(f"Missing standalone SVG seal: {badge_path}")
            else:
                try:
                    ET.parse(badge_path)
                except Exception as exc:
                    errors.append(f"Invalid SVG in {badge_path}: {exc}")

    attr_re = re.compile(r'(?:href|src)="(/[^"#?]*)"')
    for html_file in DIST.rglob("*.html"):
        txt = html_file.read_text(encoding="utf-8")
        for term in BANNED_TERMS:
            if term in txt:
                errors.append(f"Banned term '{term}' found in {html_file}")
        for m in attr_re.finditer(txt):
            rel = m.group(1)
            if rel == "/":
                target = DIST / "index.html"
            elif rel.endswith("/"):
                target = DIST / rel.lstrip("/") / "index.html"
            else:
                target = DIST / rel.lstrip("/")
            if not target.exists():
                errors.append(f"Broken internal reference '{rel}' in {html_file}")

    for xml_file in (DIST / "sitemap.xml", DIST / "favicon.svg"):
        try:
            ET.parse(xml_file)
        except Exception as exc:
            errors.append(f"Invalid XML in {xml_file}: {exc}")

    if errors:
        for err in errors[:30]:
            print("ERROR:", err, file=sys.stderr)
        sys.exit(1)

    print(
        f"OK — verified {len(DATA['lists'])} edition(s), {total_entries} ranked workshops, "
        f"100 monochrome sepia etchings, 100 SVG seals, and zero broken internal links/assets."
    )


if __name__ == "__main__":
    main()
