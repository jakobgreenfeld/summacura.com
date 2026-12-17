#!/usr/bin/env python3
"""Verification suite for SUMMA CURA: laureates, etchings, SVG seals, links, and copy rules."""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "laureates.json"
DIST = ROOT / "dist"

BANNED_TERMS = (
    "\u2014",
    "\u2013",
    "SummaCura",
    "N° ",
    "Ranked ",
    "World Standing",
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
    "Wilson lower",
    "Amazon seller",
)

AFFILIATE_PARAMS = ("tag", "aff", "ref", "affid", "affiliate", "irclickid", "clickid", "ranMID", "ranSiteID")
REQUIRED_FIELDS = (
    "slug",
    "name",
    "short_arc",
    "wing",
    "craft",
    "shelf",
    "city",
    "country",
    "region",
    "place",
    "founded",
    "url",
    "catalog_scope",
    "desc",
    "king_name",
    "king_spec",
    "king_price",
    "mark",
)


def main() -> None:
    errors: list[str] = []
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    laureates = data["laureates"]

    for f in (
        "index.html",
        "larder/index.html",
        "workshop/index.html",
        "criteria/index.html",
        "workshops/index.html",
        "about/index.html",
        "llms.txt",
        "favicon.svg",
        "robots.txt",
        "sitemap.xml",
        "404.html",
    ):
        if not (DIST / f).exists():
            errors.append(f"Missing output file: {DIST / f}")

    seen: set[str] = set()
    for e in laureates:
        slug = e["slug"]
        if slug in seen:
            errors.append(f"Duplicate laureate slug: {slug}")
        seen.add(slug)

        for field in REQUIRED_FIELDS:
            if not str(e.get(field, "")).strip():
                errors.append(f"{slug}: missing required field '{field}'")

        if e.get("mark") and e["mark"] not in e["name"]:
            errors.append(f"{slug}: display mark '{e['mark']}' is not part of the name")
        if e.get("desc", "").count("*") % 2:
            errors.append(f"{slug}: unbalanced *italic* markers in desc")

        if e.get("wing") not in ("larder", "workshop"):
            errors.append(f"{slug}: invalid wing '{e.get('wing')}'")
        if len(e.get("short_arc", "")) > 24:
            errors.append(f"{slug}: short_arc exceeds 24 chars ({len(e['short_arc'])})")

        urls_to_check = [e["url"]] + [s["url"] for s in e.get("stockists", [])]
        for u in urls_to_check:
            if not u.startswith("http"):
                errors.append(f"{slug}: invalid outbound URL '{u}'")
            q = urlsplit(u).query
            if any(re.search(rf"(?:^|&){p}=", q) for p in AFFILIATE_PARAMS + ("utm_source",)):
                errors.append(f"{slug}: tracking or affiliate param in raw data URL: {u}")

        if not (DIST / "laureates" / slug / "index.html").exists():
            errors.append(f"Missing monograph page: laureates/{slug}/index.html")

        illus = DIST / "illus" / "laureates" / f"{slug}.webp"
        if not illus.exists() or illus.stat().st_size < 5000:
            errors.append(f"Missing or tiny etching plate: {illus}")

        badge = DIST / "badges" / f"{slug}.svg"
        if not badge.exists():
            errors.append(f"Missing standalone SVG seal: {badge}")
        else:
            try:
                ET.parse(badge)
            except Exception as exc:
                errors.append(f"Invalid SVG in {badge}: {exc}")

    attr_re = re.compile(r'(?:href|src)="(/[^"#?]*)')
    ext_re = re.compile(r'href="(https?://[^"]+)"')
    for html_file in DIST.rglob("*.html"):
        txt = html_file.read_text(encoding="utf-8")
        for term in BANNED_TERMS:
            if term in txt:
                errors.append(f"Banned term {term!r} found in {html_file}")
        for m in attr_re.finditer(txt):
            rel = m.group(1)
            if rel.startswith("//"):
                continue
            target = (
                DIST / "index.html"
                if rel == "/"
                else (DIST / rel.lstrip("/") / "index.html" if rel.endswith("/") else DIST / rel.lstrip("/"))
            )
            if not target.exists():
                errors.append(f"Broken internal reference '{rel}' in {html_file}")
        for m in ext_re.finditer(txt):
            q = urlsplit(m.group(1).replace("&amp;", "&")).query
            if any(re.search(rf"(?:^|&){p}=", q) for p in AFFILIATE_PARAMS):
                errors.append(f"Affiliate parameter in outbound link {m.group(1)} in {html_file}")

    for txt_file in list(DIST.rglob("*.svg")) + [DIST / "llms.txt"]:
        if not txt_file.exists():
            continue
        txt = txt_file.read_text(encoding="utf-8")
        for term in BANNED_TERMS:
            if term in txt:
                errors.append(f"Banned term {term!r} found in {txt_file}")

    for xml_file in (DIST / "sitemap.xml", DIST / "favicon.svg"):
        try:
            ET.parse(xml_file)
        except Exception as exc:
            errors.append(f"Invalid XML in {xml_file}: {exc}")

    if errors:
        for err in errors[:40]:
            print("ERROR:", err, file=sys.stderr)
        print(f"{len(errors)} error(s)", file=sys.stderr)
        sys.exit(1)

    n_larder = sum(1 for x in laureates if x["wing"] == "larder")
    n_work = sum(1 for x in laureates if x["wing"] == "workshop")
    print(
        f"OK: {len(laureates)} unranked laureates ({n_larder} larder, {n_work} workshop) "
        f"with copperplate etchings and SVG seals, zero broken links, zero affiliate params, zero banned terms."
    )


if __name__ == "__main__":
    main()
