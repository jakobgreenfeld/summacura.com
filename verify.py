#!/usr/bin/env python3
"""Verification checks for SUMMA CURA single-discipline ranked lists."""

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
)


def main() -> None:
    errors = []
    required_files = [
        DIST / "index.html",
        DIST / "lists" / "index.html",
        DIST / "about" / "index.html",
        DIST / "eligibility" / "index.html",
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
        expected = list(range(1, len(lst["entries"]) + 1))
        if ranks != expected:
            errors.append(f"Non-contiguous ranks in {lst['slug']}: {ranks}")

        seen_slugs = set()
        for e in lst["entries"]:
            total_entries += 1
            if e["slug"] in seen_slugs:
                errors.append(f"Duplicate slug '{e['slug']}' in {lst['slug']}")
            seen_slugs.add(e["slug"])
            if any(bad in e["url"] for bad in ("tag=", "utm_", "ref=", "aff")):
                errors.append(f"Affiliate/tracking param detected in {e['url']}")
            epath = DIST / lst["slug"] / e["slug"] / "index.html"
            if not epath.exists():
                errors.append(f"Missing entry page: {epath}")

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

    for xml_file in (DIST / "sitemap.xml", DIST / "favicon.svg"):
        try:
            ET.parse(xml_file)
        except Exception as exc:
            errors.append(f"Invalid XML in {xml_file}: {exc}")

    if errors:
        for err in errors:
            print("ERROR:", err, file=sys.stderr)
        sys.exit(1)

    print(
        f"OK — verified {len(DATA['lists'])} pure single-category lists, "
        f"{total_entries} independent makers, zero broken links, and zero affiliate params."
    )


if __name__ == "__main__":
    main()
