#!/usr/bin/env python3
"""Summa Cura — Non-Slop Product Review Parsing Pilot (3 Sample Categories).

Adapts Worth a Journey's two-pass LLM review classification + 95% Wilson lower
bound to Amazon + multi-retailer product reviews across 30 benchmark products
(Coffee Grinders, Everyday Skillets, 8-Inch Chef's Knives).

Stages (idempotent, cached under data/bench_nonslop/raw_cache/):
  1. discover     — Serper discovery & title verification of ASINs, Target TCINs, BestBuy SKUs
  2. harvest      — Amazon US star/count + multi-marketplace DP & Target/BestBuy reviews
  3. label_pass1  — Sentiment ladder + physical failure modes + promo filter
  4. label_pass2  — Object & comparison-scope disambiguation on all best_ever reviews
  5. score        — Wilson lower bound, ROC AUC, Top-4 intrusion, split-half reliability

Outputs:
  - data/bench_nonslop/scores.csv
  - data/bench_nonslop/results.json
"""

from __future__ import annotations

import csv
import hashlib
import html as html_lib
import json
import math
import os
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import requests

try:
    from curl_cffi import requests as creq
except ImportError:  # pragma: no cover
    creq = None

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "bench_nonslop"
CACHE_DIR = OUT_DIR / "raw_cache"

MODEL = "anthropic/claude-haiku-4.5"
LADDER = ["best_ever", "great", "good", "mixed", "disappointed", "never_again"]
PROBLEMS = [
    "broke_early",
    "wear_or_degradation",
    "poor_performance",
    "cheap_build",
    "overpriced",
]
OBJS = ["product", "price_qualified", "unboxing_or_shipping", "none"]
SCOPES = ["named_upgrade", "ever_owned", "long_term", "day_one"]

PROMO_RE = re.compile(
    r"\b(?:vine customer|free product|in exchange for|promotional consideration|"
    r"incentivized|received this (?:item|product) for free|produkttest|"
    r"kostenlos(?:e|es|en)? erhalten|producto gratuito|recibido gratis)\b",
    re.I,
)

AMZ_DOMAINS = [
    "www.amazon.ca",
    "www.amazon.de",
    "www.amazon.com.au",
    "www.amazon.com.mx",
    "www.amazon.it",
    "www.amazon.es",
    "www.amazon.co.uk",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TARGET_PUBLIC_KEY = "9f36aeafbe60771e321a7cc95a78140772ab3e96"

# 3 Sample Categories x 10 Products = 30 Total (4 craft, 3 mid, 3 slop per category)
CATALOG_SPEC: list[dict[str, Any]] = [
    # ------------------------------------------------------------------
    # 1. COFFEE GRINDERS
    # ------------------------------------------------------------------
    {
        "category": "coffee-grinders",
        "category_title": "Coffee Grinders",
        "subtitle": "Precision steel-burr mills vs false-burr & blade traps",
        "products": [
            {
                "slug": "1zpresso-jx-pro",
                "brand": "1Zpresso",
                "name": "1Zpresso JX-Pro / Q2 Manual Coffee Grinder",
                "tier": "craft",
                "amz_query": "1Zpresso JX-Pro OR 1Zpresso Q2 Manual Coffee Grinder",
                "must_any": ["1zpresso"],
                "ban_any": ["case", "bag", "brush", "bellows", "replacement", "stand"],
                "retailer_query": "1Zpresso manual coffee grinder",
            },
            {
                "slug": "baratza-encore",
                "brand": "Baratza",
                "name": "Baratza Encore Conical Burr Coffee Grinder",
                "tier": "craft",
                "amz_query": "Baratza Encore Conical Burr Coffee Grinder",
                "must_any": ["baratza", "encore"],
                "ban_any": ["hopper", "ring burr", "gasket", "paddle", "replacement", "brush", "single dose"],
                "retailer_query": "Baratza Encore Conical Burr Coffee Grinder",
            },
            {
                "slug": "fellow-ode-gen2",
                "brand": "Fellow",
                "name": "Fellow Ode Brew Grinder Gen 2",
                "tier": "craft",
                "amz_query": "Fellow Ode Brew Grinder Gen 2",
                "must_any": ["fellow", "ode"],
                "ban_any": ["burr set", "ssp", "replacement", "catch cup", "knock", "kettle"],
                "retailer_query": "Fellow Ode Brew Grinder",
            },
            {
                "slug": "kingrinder-k6",
                "brand": "KINGrinder",
                "name": "KINGrinder K6 Manual Coffee Grinder",
                "tier": "craft",
                "amz_query": "KINGrinder K6 Manual Coffee Grinder",
                "must_any": ["kingrinder"],
                "ban_any": ["case", "bag", "brush", "o-ring", "replacement"],
                "retailer_query": "KINGrinder K6 coffee grinder",
            },
            {
                "slug": "oxo-brew-conical",
                "brand": "OXO",
                "name": "OXO Brew Conical Burr Coffee Grinder",
                "tier": "mid",
                "amz_query": "OXO Brew Conical Burr Coffee Grinder",
                "must_any": ["oxo"],
                "ban_any": ["container", "scale", "kettle", "french press", "replacement"],
                "retailer_query": "OXO Brew Conical Burr Coffee Grinder",
            },
            {
                "slug": "capresso-infinity",
                "brand": "Capresso",
                "name": "Capresso Infinity Conical Burr Grinder",
                "tier": "mid",
                "amz_query": "Capresso Infinity Conical Burr Grinder",
                "must_any": ["capresso", "infinity"],
                "ban_any": ["replacement", "hopper", "container", "cleaning"],
                "retailer_query": "Capresso Infinity Conical Burr Grinder",
            },
            {
                "slug": "cuisinart-dbm-8",
                "brand": "Cuisinart",
                "name": "Cuisinart DBM-8 Supreme Grind Automatic Burr Mill",
                "tier": "mid",
                "amz_query": "Cuisinart DBM-8 Supreme Grind Automatic Burr Mill",
                "must_any": ["cuisinart", "dbm-8"],
                "ban_any": ["replacement", "chamber", "lid only", "hopper"],
                "retailer_query": "Cuisinart DBM-8 Supreme Grind Burr Mill",
            },
            {
                "slug": "javapresse-manual",
                "brand": "JavaPresse",
                "name": "JavaPresse Manual Coffee Grinder",
                "tier": "slop",
                "amz_query": "JavaPresse Manual Coffee Grinder",
                "must_any": ["javapresse"],
                "ban_any": ["replacement", "burr", "handle", "french press", "kettle"],
                "retailer_query": "JavaPresse Manual Coffee Grinder",
            },
            {
                "slug": "krups-fast-touch",
                "brand": "Krups",
                "name": "Krups Fast Touch Electric Spice and Coffee Grinder",
                "tier": "slop",
                "amz_query": "Krups Fast Touch Electric Coffee Grinder F203",
                "must_any": ["krups"],
                "ban_any": ["replacement", "lid only", "cup"],
                "retailer_query": "Krups Fast Touch Coffee Grinder",
            },
            {
                "slug": "shardor-electric",
                "brand": "SHARDOR",
                "name": "SHARDOR Electric Coffee Grinder",
                "tier": "slop",
                "amz_query": "SHARDOR Coffee Grinder Electric",
                "must_any": ["shardor"],
                "ban_any": ["replacement", "brush", "cup", "filter"],
                "retailer_query": "SHARDOR Coffee Grinder",
            },
        ],
    },
    # ------------------------------------------------------------------
    # 2. EVERYDAY SKILLETS & FRYING PANS
    # ------------------------------------------------------------------
    {
        "category": "skillets",
        "category_title": "Everyday Skillets & Frying Pans",
        "subtitle": "Heirloom clad stainless, cast iron & carbon steel vs disposable nonstick",
        "products": [
            {
                "slug": "all-clad-d3-skillet",
                "brand": "All-Clad",
                "name": "All-Clad D3 3-Ply Stainless Steel Fry Pan",
                "tier": "craft",
                "amz_query": "All-Clad D3 Stainless Steel Fry Pan 10 Inch OR 12 Inch",
                "must_any": ["all-clad", "d3"],
                "ban_any": ["cookware set", "10-piece", "7-piece", "5-piece", "lid only", "stockpot", "saucepan"],
                "retailer_query": "All-Clad D3 Stainless Steel Fry Pan",
            },
            {
                "slug": "lodge-cast-iron",
                "brand": "Lodge",
                "name": "Lodge Cast Iron Skillet (10.25\" / 12\")",
                "tier": "craft",
                "amz_query": "Lodge Pre-Seasoned Cast Iron Skillet 10.25 Inch OR 12 Inch",
                "must_any": ["lodge", "skillet"],
                "ban_any": ["handle holder", "scraper", "lid only", "chainmail", "set of", "5-piece", "dutch oven", "griddle"],
                "retailer_query": "Lodge Cast Iron Skillet 10.25",
            },
            {
                "slug": "debuyer-mineral-b",
                "brand": "De Buyer",
                "name": "De Buyer Mineral B Carbon Steel Fry Pan",
                "tier": "craft",
                "amz_query": "De Buyer Mineral B Carbon Steel Fry Pan",
                "must_any": ["buyer", "mineral"],
                "ban_any": ["handle cover", "sleeve", "wax", "crepe", "paella", "wok", "roaster"],
                "retailer_query": "De Buyer Mineral B Carbon Steel Fry Pan",
            },
            {
                "slug": "tramontina-tri-ply",
                "brand": "Tramontina",
                "name": "Tramontina Tri-Ply Clad Stainless Steel Fry Pan",
                "tier": "craft",
                "amz_query": "Tramontina Tri-Ply Clad Stainless Steel Fry Pan",
                "must_any": ["tramontina", "tri-ply"],
                "ban_any": ["cookware set", "10-piece", "12-piece", "8-piece", "sauce pan", "stock pot"],
                "retailer_query": "Tramontina Tri-Ply Clad Stainless Steel Fry Pan",
            },
            {
                "slug": "hexclad-hybrid",
                "brand": "HexClad",
                "name": "HexClad Hybrid Nonstick Frying Pan",
                "tier": "mid",
                "amz_query": "HexClad Hybrid Nonstick Frying Pan 10 Inch OR 12 Inch",
                "must_any": ["hexclad"],
                "ban_any": ["piece", "knife", "apron", "cutting board", "wok", "griddle"],
                "retailer_query": "HexClad Hybrid Nonstick Frying Pan",
            },
            {
                "slug": "our-place-always-pan",
                "brand": "Our Place",
                "name": "Our Place Always Pan 2.0",
                "tier": "mid",
                "amz_query": "Our Place Always Pan 2.0",
                "must_any": ["our place", "always pan"],
                "ban_any": ["spatula", "steamer", "bakeware", "mini", "perfect pot", "set"],
                "retailer_query": "Our Place Always Pan",
            },
            {
                "slug": "tfal-ultimate-nonstick",
                "brand": "T-fal",
                "name": "T-fal Ultimate Hard Anodized Nonstick Fry Pan",
                "tier": "mid",
                "amz_query": "T-fal Ultimate Hard Anodized Nonstick Fry Pan 10 Inch OR 12 Inch",
                "must_any": ["t-fal"],
                "ban_any": ["cookware set", "12 piece", "14 piece", "17 piece", "dutch oven", "saucepan"],
                "retailer_query": "T-fal Ultimate Hard Anodized Nonstick Fry Pan",
            },
            {
                "slug": "carote-granite",
                "brand": "CAROTE",
                "name": "CAROTE Nonstick Granite Frying Pan",
                "tier": "slop",
                "amz_query": "CAROTE Nonstick Frying Pan Skillet Granite",
                "must_any": ["carote"],
                "ban_any": ["cookware set", "11 piece", "10 piece", "14 piece", "detachable", "saucepan"],
                "retailer_query": "CAROTE Nonstick Frying Pan Skillet",
            },
            {
                "slug": "sensarte-nonstick",
                "brand": "SENSARTE",
                "name": "SENSARTE Nonstick Frying Pan Skillet",
                "tier": "slop",
                "amz_query": "SENSARTE Nonstick Frying Pan Skillet",
                "must_any": ["sensarte"],
                "ban_any": ["cookware set", "13 piece", "saucepan", "crepe", "grill pan"],
                "retailer_query": "SENSARTE Nonstick Frying Pan Skillet",
            },
            {
                "slug": "greenlife-ceramic",
                "brand": "GreenLife",
                "name": "GreenLife Soft Grip Ceramic Nonstick Frypan",
                "tier": "slop",
                "amz_query": "GreenLife Soft Grip Healthy Ceramic Nonstick Frypan",
                "must_any": ["greenlife"],
                "ban_any": ["cookware set", "16 piece", "14 piece", "12 piece", "saucepan", "griddle"],
                "retailer_query": "GreenLife Soft Grip Ceramic Nonstick Frypan",
            },
        ],
    },
    # ------------------------------------------------------------------
    # 3. 8-INCH CHEF'S KNIVES
    # ------------------------------------------------------------------
    {
        "category": "chefs-knives",
        "category_title": "8-Inch Chef’s Knives",
        "subtitle": "Forged & stamped culinary workhorses vs laser-etched Amazon blades",
        "products": [
            {
                "slug": "mac-mth-80",
                "brand": "MAC Knife",
                "name": "MAC Knife Professional 8\" Chef’s Knife (MTH-80)",
                "tier": "craft",
                "amz_query": "MAC Knife Professional Hollow Edge Chef Knife MTH-80",
                "must_any": ["mac"],
                "ban_any": ["paring", "bread", "utility", "santoku", "set", "sharpener", "sheath"],
                "retailer_query": "MAC Knife MTH-80 Chef Knife",
            },
            {
                "slug": "tojiro-dp-f808",
                "brand": "Tojiro",
                "name": "Tojiro DP Cobalt Alloy VG-10 Gyuto 210mm (F-808)",
                "tier": "craft",
                "amz_query": "Tojiro DP Gyuto 210mm F-808 Chef Knife",
                "must_any": ["tojiro"],
                "ban_any": ["paring", "petty", "nakiri", "santoku", "bread", "set", "sheath"],
                "retailer_query": "Tojiro DP Gyuto F-808",
            },
            {
                "slug": "wusthof-classic-8",
                "brand": "Wusthof",
                "name": "Wüsthof Classic 8\" Chef’s Knife",
                "tier": "craft",
                "amz_query": "Wusthof Classic 8 Inch Chef Knife",
                "must_any": ["wusthof", "wüsthof", "classic"],
                "ban_any": ["block", "piece", "steak", "paring", "bread", "santoku", "ikon", "gourmet", "sheath"],
                "retailer_query": "Wusthof Classic 8 Inch Chef Knife",
            },
            {
                "slug": "victorinox-fibrox-8",
                "brand": "Victorinox",
                "name": "Victorinox Fibrox Pro 8\" Chef’s Knife",
                "tier": "craft",
                "amz_query": "Victorinox Fibrox Pro 8 Inch Chef Knife",
                "must_any": ["victorinox", "fibrox"],
                "ban_any": ["block", "piece", "steak", "paring", "boning", "bread", "sheath", "guard"],
                "retailer_query": "Victorinox Fibrox Pro 8 Inch Chef Knife",
            },
            {
                "slug": "mercer-8-chef",
                "brand": "Mercer Culinary",
                "name": "Mercer Culinary Renaissance / Millennia 8\" Chef’s Knife",
                "tier": "mid",
                "amz_query": "Mercer Culinary 8-Inch Chef Knife Renaissance OR Millennia",
                "must_any": ["mercer"],
                "ban_any": ["block", "piece", "set", "paring", "boning", "bread", "sheath", "roll"],
                "retailer_query": "Mercer Culinary 8-Inch Chef Knife",
            },
            {
                "slug": "henckels-statement-8",
                "brand": "Henckels",
                "name": "Henckels Statement / Forged Premio 8\" Chef’s Knife",
                "tier": "mid",
                "amz_query": "Henckels 8-Inch Chef Knife Statement OR Forged Premio",
                "must_any": ["henckels"],
                "ban_any": ["block", "15-piece", "12-piece", "steak", "paring", "bread", "set"],
                "retailer_query": "Henckels 8-Inch Chef Knife",
            },
            {
                "slug": "babish-8-chef",
                "brand": "Babish",
                "name": "Babish High-Carbon 8\" Chef’s Knife",
                "tier": "mid",
                "amz_query": "Babish 8 Inch Chef Knife",
                "must_any": ["babish"],
                "ban_any": ["cleaver", "santoku", "paring", "bread", "set", "sheath"],
                "retailer_query": "Babish 8 Inch Chef Knife",
            },
            {
                "slug": "paudin-8-chef",
                "brand": "PAUDIN",
                "name": "PAUDIN 8\" Chef Knife",
                "tier": "slop",
                "amz_query": "PAUDIN 8 Inch Chef Knife",
                "must_any": ["paudin"],
                "ban_any": ["block", "set", "piece", "steak", "paring", "santoku", "cleaver"],
                "retailer_query": "PAUDIN 8 Inch Chef Knife",
            },
            {
                "slug": "mosfiata-8-chef",
                "brand": "MOSFiATA",
                "name": "MOSFiATA 8\" Super Sharp Chef’s Knife",
                "tier": "slop",
                "amz_query": "MOSFiATA 8 Inch Chef Knife",
                "must_any": ["mosfiata"],
                "ban_any": ["set", "piece", "steak", "paring", "santoku"],
                "retailer_query": "MOSFiATA 8 Inch Chef Knife",
            },
            {
                "slug": "astercook-8-chef",
                "brand": "Astercook",
                "name": "Astercook 8\" Chef Knife",
                "tier": "slop",
                "amz_query": "Astercook 8 Inch Chef Knife",
                "must_any": ["astercook"],
                "ban_any": ["block", "15", "14", "13", "set", "piece", "steak", "sheath"],
                "retailer_query": "Astercook 8 Inch Chef Knife",
            },
        ],
    },
]


def load_secrets() -> dict[str, str]:
    env: dict[str, str] = {}
    env_file = Path.home() / "Documents/Python Projects/foundationalseo.com/.env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    sec_file = Path.home() / "Documents/Python Projects/ai_sending_tool_v2/env_secrets.py"
    if sec_file.exists():
        txt = sec_file.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'"([A-Z0-9_]+)"\s*:\s*"([^"]*)"', txt):
            env.setdefault(m.group(1), m.group(2))
    return env


def title_matches(title: str, prod: dict[str, Any]) -> bool:
    tl = title.lower()
    if not any(tok in tl for tok in prod["must_any"]):
        return False
    if any(bad in tl for bad in prod.get("ban_any", [])):
        return False
    return True


def serper_search(query: str, serper_key: str, num: int = 10) -> list[dict[str, Any]]:
    for attempt in range(3):
        try:
            r = requests.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
                json={"q": query, "num": num},
                timeout=12,
            )
            if r.status_code == 200:
                return r.json().get("organic", [])
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return []


def discover_catalog(secrets: dict[str, str]) -> dict[str, Any]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / "catalog.json"
    catalog = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    skey = secrets["SERPER_API_KEY"]

    def discover_one(prod: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        slug = prod["slug"]
        if slug in catalog and catalog[slug].get("asins"):
            return slug, catalog[slug]

        asins: list[str] = []
        asin_titles: dict[str, str] = {}
        # 1. Amazon US ASINs (use site:amazon.com without /dp restriction so slugged /<name>/dp/<ASIN> URLs match)
        hits = serper_search(f"site:amazon.com {prod['amz_query']}", skey, num=10)
        if len(hits) < 4:
            hits.extend(serper_search(f"site:amazon.ca {prod['amz_query']}", skey, num=6))
        for h in hits:
            link = h.get("link", "")
            title = h.get("title", "")
            m = re.search(r"/(?:dp|gp/product|clp)/([A-Z0-9]{10})(?:[/?#]|$)", link)
            if not m:
                continue
            asin = m.group(1)
            if asin in asins:
                continue
            if title_matches(title, prod):
                asins.append(asin)
                asin_titles[asin] = title
        # fallback without strict ban_any if zero found
        if not asins:
            for h in hits:
                m = re.search(r"/(?:dp|gp/product|clp)/([A-Z0-9]{10})(?:[/?#]|$)", h.get("link", ""))
                if m and any(t in h.get("title", "").lower() for t in prod["must_any"]):
                    asins.append(m.group(1))
                    asin_titles[m.group(1)] = h.get("title", "")

        # 2. Target TCIN
        tcin = None
        thits = serper_search(f"site:target.com/p {prod['retailer_query']}", skey, num=6)
        for h in thits:
            m = re.search(r"/A-(\d{8})\b", h.get("link", ""))
            if m and title_matches(h.get("title", ""), prod):
                tcin = m.group(1)
                break

        # 3. BestBuy SKU
        bb_sku = None
        bhits = serper_search(f"site:bestbuy.com/site {prod['retailer_query']}", skey, num=6)
        for h in bhits:
            link = h.get("link", "")
            m = re.search(r"skuId=(\d{7})|/(\d{7})(?:\.p|\?|$)", link)
            if m and title_matches(h.get("title", ""), prod):
                bb_sku = m.group(1) or m.group(2)
                break

        return slug, {
            "asins": asins[:3],
            "asin_titles": asin_titles,
            "tcin": tcin,
            "bb_sku": bb_sku,
        }

    all_prods = [p for cat in CATALOG_SPEC for p in cat["products"]]
    with ThreadPoolExecutor(6) as ex:
        for slug, info in ex.map(discover_one, all_prods):
            catalog[slug] = info
            print(
                f"  [discover] {slug:24s} -> asins={info['asins']} tcin={info['tcin']} bb={info['bb_sku']}"
            )

    cache_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False))
    return catalog


def norm_key(txt: str) -> str:
    return re.sub(r"\W+", "", txt.lower())[:90]


def clean_html_text(raw: str) -> str:
    txt = re.sub(r"<br\s*/?>", " ", raw, flags=re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html_lib.unescape(txt)
    txt = re.sub(r"Brief content visible, double tap to read full content\.", "", txt, flags=re.I)
    txt = re.sub(r"Full content visible, double tap to read brief content\.", "", txt, flags=re.I)
    txt = re.sub(r"Read more$", "", txt.strip(), flags=re.I)
    return re.sub(r"\s+", " ", txt).strip()


def parse_amazon_dp_reviews(page_html: str, domain: str, asin: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    # Split by review container starts
    starts = [m.start() for m in re.finditer(r'<div[^>]+data-hook="review"', page_html)]
    for idx, pos in enumerate(starts):
        end = starts[idx + 1] if idx + 1 < len(starts) else min(len(page_html), pos + 8000)
        chunk = page_html[pos:end]
        id_m = re.search(r'id="(?:customer_review[-_])?([A-Z0-9]{8,20})"', chunk[:250])
        rid = id_m.group(1) if id_m else hashlib.md5(chunk[:200].encode()).hexdigest()[:12]

        star_m = re.search(
            r'data-hook="(?:review-star-rating|cmps-review-star-rating)"[^>]*>.*?<span[^>]*>([\d.,]+)',
            chunk,
            re.S,
        )
        stars = None
        if star_m:
            try:
                stars = float(star_m.group(1).replace(",", "."))
            except ValueError:
                stars = None

        title_m = re.search(
            r'data-hook="review-title"[^>]*>(.*?)</(?:a|span)>', chunk, re.S
        )
        title = clean_html_text(title_m.group(1)) if title_m else ""
        # Strip leading "5.0 out of 5 stars " inside review-title if present
        title = re.sub(r"^[\d.,]+\s+(?:out of 5 stars|von 5 Sternen|de 5 estrellas|su 5 stelle)\s*", "", title).strip()

        body_m = re.search(
            r'data-hook="(?:review-collapsed|reviewRichContentContainer|review-body)"[^>]*>(.*?)</div>',
            chunk,
            re.S,
        )
        if not body_m:
            body_m = re.search(
                r'data-hook="review-body"[^>]*>(.*?)</span>', chunk, re.S
            )
        body = clean_html_text(body_m.group(1)) if body_m else ""
        if len(body) < 25:
            continue

        date_m = re.search(r'data-hook="review-date"[^>]*>(.*?)</span>', chunk, re.S)
        date_str = clean_html_text(date_m.group(1)) if date_m else ""
        verified = bool(re.search(r'data-hook="avp-badge[^"]*"', chunk))
        vine_badge = bool(re.search(r"Vine (?:Customer|Voice|Free)", chunk, re.I))

        full_text = f"{title}. {body}".strip(". ") if title and title.lower() not in body.lower() else body
        out.append(
            {
                "id": f"amz_{asin}_{rid}",
                "source": domain,
                "asin": asin,
                "rating": stars,
                "title": title,
                "text": full_text[:1200],
                "date": date_str,
                "verified": verified,
                "incentivized": vine_badge or bool(PROMO_RE.search(full_text)),
            }
        )
    return out


def fetch_amazon_us_meta(asin: str, secrets: dict[str, str], proxies: dict[str, str] | None) -> dict[str, Any]:
    sa_key = secrets.get("SCRAPERAPI_API_KEY", "")
    if sa_key:
        for _ in range(2):
            try:
                r = requests.get(
                    "https://api.scraperapi.com/structured/amazon/product",
                    params={"api_key": sa_key, "asin": asin, "country_code": "us"},
                    timeout=18,
                )
                if r.status_code == 200:
                    d = r.json()
                    if d.get("average_rating") is not None:
                        return {
                            "amz_stars": float(d["average_rating"]),
                            "amz_ratings": int(d.get("total_ratings") or d.get("total_reviews") or 0),
                            "star_5_pct": d.get("5_star_percentage"),
                            "star_1_pct": d.get("1_star_percentage"),
                            "product_title": d.get("name", ""),
                            "pricing": d.get("pricing", ""),
                        }
            except Exception:
                pass

    # Fallback: Webshare amazon.com/dp/<asin>
    for _ in range(3):
        try:
            r = requests.get(
                f"https://www.amazon.com/dp/{asin}",
                headers=HEADERS,
                proxies=proxies,
                timeout=10,
            )
            if r.status_code == 200 and len(r.text) > 50000:
                rm = re.search(r'data-hook="average-star-rating"[^>]*>.*?([\d.]+)\s+out of 5', r.text, re.S)
                cm = re.search(r'data-hook="total-review-count"[^>]*>.*?([\d,]+)\s+global', r.text, re.S)
                if rm:
                    return {
                        "amz_stars": float(rm.group(1)),
                        "amz_ratings": int(cm.group(1).replace(",", "")) if cm else 0,
                        "star_5_pct": None,
                        "star_1_pct": None,
                        "product_title": "",
                        "pricing": "",
                    }
        except Exception:
            pass
    return {"amz_stars": None, "amz_ratings": 0}


def fetch_target_reviews(tcin: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for pg in range(3):
        try:
            r = requests.get(
                f"https://r2d2.target.com/ggc/v2/summary?key={TARGET_PUBLIC_KEY}"
                f"&hasOnlyPhotos=false&includes=reviews&page={pg}&reviewedId={tcin}"
                f"&reviewType=PRODUCT&size=30&sortBy=most_recent&verifiedOnly=false",
                headers=HEADERS,
                timeout=8,
            )
            if r.status_code != 200:
                break
            rs = r.json().get("reviews", {}).get("results", [])
            if not rs:
                break
            for item in rs:
                body = re.sub(r"\s+", " ", (item.get("text") or "")).strip()
                if len(body) < 25:
                    continue
                title = re.sub(r"\s+", " ", (item.get("title") or "")).strip()
                full = f"{title}. {body}".strip(". ") if title and title.lower() not in body.lower() else body
                badges = json.dumps(item.get("badges", [])).lower()
                is_promo = ("incentiv" in badges) or ("promotion" in badges) or bool(PROMO_RE.search(full))
                out.append(
                    {
                        "id": f"tgt_{tcin}_{item.get('id')}",
                        "source": "target.com",
                        "asin": tcin,
                        "rating": item.get("Rating"),
                        "title": title,
                        "text": full[:1200],
                        "date": str(item.get("submitted_at", ""))[:10],
                        "verified": bool(item.get("isVerified") or item.get("Channel") == "TARGET"),
                        "incentivized": is_promo,
                    }
                )
        except Exception:
            break
    return out


def fetch_bestbuy_reviews(sku: str) -> list[dict[str, Any]]:
    if not creq:
        return []
    out: list[dict[str, Any]] = []
    for pg in range(1, 4):
        try:
            r = creq.get(
                f"https://www.bestbuy.com/ugc/v2/reviews?page={pg}&pageSize=20&sku={sku}&sort=MOST_RECENT",
                impersonate="chrome",
                timeout=8,
            )
            if r.status_code != 200:
                break
            topics = r.json().get("topics", [])
            if not topics:
                break
            for t in topics:
                body = re.sub(r"\s+", " ", (t.get("text") or "")).strip()
                if len(body) < 25:
                    continue
                title = re.sub(r"\s+", " ", (t.get("title") or "")).strip()
                full = f"{title}. {body}".strip(". ") if title and title.lower() not in body.lower() else body
                out.append(
                    {
                        "id": f"bby_{sku}_{t.get('id')}",
                        "source": "bestbuy.com",
                        "asin": sku,
                        "rating": t.get("rating"),
                        "title": title,
                        "text": full[:1200],
                        "date": str(t.get("submissionTime", ""))[:10],
                        "verified": bool(t.get("verifiedPurchase")),
                        "incentivized": bool(PROMO_RE.search(full)),
                    }
                )
        except Exception:
            break
    return out


def harvest_reviews(catalog: dict[str, Any], secrets: dict[str, str]) -> dict[str, Any]:
    cache_path = CACHE_DIR / "reviews.json"
    data = json.loads(cache_path.read_text()) if cache_path.exists() else {}

    px = secrets.get("WEBSHARE_PROXY", "")
    proxies = {"http": px, "https": px} if px else None
    sa_key = secrets.get("SCRAPERAPI_API_KEY", "")

    def harvest_one(prod: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        slug = prod["slug"]
        if slug in data and len(data[slug].get("reviews", [])) >= 35 and data[slug].get("meta", {}).get("amz_stars"):
            return slug, data[slug]

        info = catalog.get(slug, {})
        asins = info.get("asins", [])
        meta = data.get(slug, {}).get("meta", {})
        if not meta.get("amz_stars") and asins:
            meta = fetch_amazon_us_meta(asins[0], secrets, proxies)
            if not meta.get("amz_stars") and len(asins) > 1:
                meta = fetch_amazon_us_meta(asins[1], secrets, proxies)

        seen_keys: set[str] = set()
        amz_revs: list[dict[str, Any]] = []
        retailer_revs: list[dict[str, Any]] = []

        def add_revs(items: list[dict[str, Any]], bucket: list[dict[str, Any]]) -> None:
            for item in items:
                k = norm_key(item["text"])
                if k and k not in seen_keys:
                    seen_keys.add(k)
                    bucket.append(item)

        # 1. Multi-marketplace Amazon DP harvest via Webshare
        for asin in asins[:3]:
            if len(amz_revs) >= 120:
                break
            def grab_dom(dom: str) -> list[dict[str, Any]]:
                for _ in range(2):
                    try:
                        r = requests.get(
                            f"https://{dom}/dp/{asin}",
                            headers=HEADERS,
                            proxies=proxies,
                            timeout=8,
                        )
                        if r.status_code == 200 and len(r.text) > 40000:
                            parsed = parse_amazon_dp_reviews(r.text, dom, asin)
                            if parsed:
                                return parsed
                    except Exception:
                        pass
                return []

            with ThreadPoolExecutor(5) as ex:
                for res in ex.map(grab_dom, AMZ_DOMAINS):
                    add_revs(res, amz_revs)

        # 2. ScraperAPI fallback on ca/uk/de/au if Amazon yield < 25
        if len(amz_revs) < 25 and sa_key and asins:
            for cc in ("ca", "uk", "de", "au"):
                if len(amz_revs) >= 40:
                    break
                try:
                    r = requests.get(
                        "https://api.scraperapi.com/structured/amazon/product",
                        params={"api_key": sa_key, "asin": asins[0], "country_code": cc},
                        timeout=16,
                    )
                    if r.status_code == 200:
                        d = r.json()
                        parsed = []
                        for idx, rv in enumerate(d.get("reviews", [])):
                            body = (rv.get("review") or "").strip()
                            if len(body) < 25:
                                continue
                            title = (rv.get("title") or "").strip()
                            full = f"{title}. {body}".strip(". ") if title and title.lower() not in body.lower() else body
                            parsed.append(
                                {
                                    "id": f"sa_{asins[0]}_{cc}_{idx}",
                                    "source": f"amazon.{cc}",
                                    "asin": asins[0],
                                    "rating": rv.get("stars"),
                                    "title": title,
                                    "text": full[:1200],
                                    "date": rv.get("date", ""),
                                    "verified": bool(rv.get("verified_purchase")),
                                    "incentivized": bool(PROMO_RE.search(full)),
                                }
                            )
                        add_revs(parsed, amz_revs)
                except Exception:
                    pass

        # 3. Target + BestBuy open verified retailer feeds
        if info.get("tcin"):
            add_revs(fetch_target_reviews(info["tcin"]), retailer_revs)
        if info.get("bb_sku"):
            add_revs(fetch_bestbuy_reviews(info["bb_sku"]), retailer_revs)

        combined = (amz_revs + retailer_revs)[:150]
        return slug, {
            "meta": meta,
            "amz_count": len(amz_revs),
            "retailer_count": len(retailer_revs),
            "reviews": combined,
        }

    all_prods = [p for cat in CATALOG_SPEC for p in cat["products"]]
    lock = threading.Lock()
    with ThreadPoolExecutor(4) as ex:
        for slug, res in ex.map(harvest_one, all_prods):
            with lock:
                data[slug] = res
                print(
                    f"  [harvest] {slug:24s} -> stars={res['meta'].get('amz_stars')} "
                    f"ratings={res['meta'].get('amz_ratings')} revs={len(res['reviews'])} "
                    f"(amz={res['amz_count']}, retail={res['retailer_count']})"
                )

    cache_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return data


CN_HUB_RE = re.compile(
    r"(?:youxiangongsi|(?:shenzhen|guangzhou|yiwu|dongguan)shi|"
    r"\b(?:shenzhen|changsha|wenzhou|jinhua|yangjiang|yiwu|zhejiang|guangdong)\b|"
    r"\b(?:network technology|biotechnology|information technology|e-commerce|shuaishuai technologies)\b)",
    re.I,
)
INDIVIDUAL_TM_RE = re.compile(r"^[A-Z]{2,15},\s*[A-Z][A-Za-z\s-]{1,20}$")
WY_MAILDROP_RE = re.compile(r"(?:109 E 17th St.*Cheyenne|30 N Gould St.*Sheridan)", re.I)
SHELL_TM_RE = re.compile(r"\b(?:media llc|marketing llc|global sourcing limited)\b", re.I)


def parse_sp_profile(sp_html: str) -> dict[str, Any]:
    bname = ""
    bn_m = re.search(
        r"Business Name:\s*</span>\s*(?:<span[^>]*>)?\s*([^<]+)",
        sp_html,
        re.S | re.I,
    )
    if bn_m:
        bname = clean_html_text(bn_m.group(1))
    else:
        idx = sp_html.find("Business Name")
        if idx != -1:
            blk = clean_html_text(re.sub(r"<[^>]+>", "\n", sp_html[idx : idx + 400]))
            parts = [ln.strip() for ln in blk.splitlines() if ln.strip() and "Business Name" not in ln]
            if parts:
                bname = parts[0]

    addr_lines: list[str] = []
    idx = sp_html.find("Business Address:")
    if idx != -1:
        chunk = sp_html[idx : idx + 1500]
        end_m = re.search(r'class="a-declarative"|Detailed Seller Information|Customer Service', chunk)
        if end_m:
            chunk = chunk[: end_m.start()]
        raw_lines = re.sub(r"<[^>]+>", "\n", chunk)
        for ln in raw_lines.splitlines():
            ln = clean_html_text(ln)
            if ln and "Business Address" not in ln:
                addr_lines.append(ln)

    country = ""
    for ln in reversed(addr_lines):
        if re.fullmatch(r"[A-Z]{2}", ln):
            country = ln
            break
        if "TAIWAN" in ln.upper():
            country = "TW"
            break
    return {
        "business_name": bname,
        "address_lines": addr_lines,
        "seller_country": country,
    }


def lookup_justia_trademark(brand: str, serper_key: str) -> dict[str, Any]:
    hits = serper_search(f'site:trademarks.justia.com "{brand}"', serper_key, num=3)
    brand_low = brand.lower().split()[0]
    for h in hits:
        title = h.get("title", "")
        snippet = h.get("snippet", "")
        combo = f"{title} :: {snippet}"
        if brand_low not in combo.lower():
            continue
        owner = ""
        # Prefer full untruncated owner from snippet: "... is a trademark of <OWNER>. Filed in ..."
        sn_m = re.search(
            r"is a trademark(?: application)? of\s+(.+?)(?:\.\s*Filed in|\.\s*Registered|\s*-\s*Registration|$)",
            snippet,
            re.I,
        )
        if sn_m:
            owner = sn_m.group(1).strip().rstrip(".")
        else:
            ti_m = re.search(
                r"Trademark(?: Application)? of\s+([^-–:|]+?)(?:\s*-\s*Registration|\s*\.\.\.|$)",
                title,
                re.I,
            )
            if ti_m:
                owner = ti_m.group(1).strip().rstrip(".")
        yr_m = re.search(r"Filed in [A-Za-z]+\s+\d+\s+\((\d{4})\)", snippet)
        year = int(yr_m.group(1)) if yr_m else None
        if owner:
            return {"tm_owner": owner, "tm_year": year}
    return {"tm_owner": "", "tm_year": None}


def evaluate_seller_gate(
    seller_info: dict[str, Any], tm_info: dict[str, Any], cat_info: dict[str, Any]
) -> tuple[bool, list[str]]:
    flags: list[str] = []
    country = seller_info.get("seller_country", "")
    bname = seller_info.get("business_name", "")
    addr_joined = " ".join(seller_info.get("address_lines", []))
    tm_owner = tm_info.get("tm_owner", "")
    tm_year = tm_info.get("tm_year") or 0
    has_retail = bool(cat_info.get("tcin") or cat_info.get("bb_sku"))

    if country in ("CN", "HK"):
        flags.append("cn_hk_fba_seller")

    if CN_HUB_RE.search(bname) or CN_HUB_RE.search(tm_owner):
        flags.append("cn_tech_or_pinyin_shell")

    if (
        INDIVIDUAL_TM_RE.match(tm_owner)
        and tm_year >= 2016
        and country not in ("TW", "JP", "DE", "US", "FR", "CH", "GB")
        and not has_retail
    ):
        flags.append("individual_fba_trademark")

    if WY_MAILDROP_RE.search(addr_joined) or (
        SHELL_TM_RE.search(tm_owner) and (country in ("CN", "HK") or not cat_info.get("tcin"))
    ):
        flags.append("dropship_or_sourcing_shell")

    return bool(flags), flags


def audit_sellers(catalog: dict[str, Any], secrets: dict[str, str]) -> dict[str, Any]:
    cache_path = CACHE_DIR / "sellers.json"
    sellers = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    px = secrets.get("WEBSHARE_PROXY", "")
    proxies = {"http": px, "https": px} if px else None
    skey = secrets["SERPER_API_KEY"]

    def audit_one(prod: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        slug = prod["slug"]
        if slug in sellers and "seller_flagged" in sellers[slug]:
            return slug, sellers[slug]

        cat_info = catalog.get(slug, {})
        asins = cat_info.get("asins", [])
        seller_id = ""
        seller_asin = ""
        sp_data: dict[str, Any] = {"business_name": "", "address_lines": [], "seller_country": ""}

        for asin in asins[:3]:
            if seller_id:
                break
            for _ in range(2):
                try:
                    r = requests.get(
                        f"https://www.amazon.com/dp/{asin}",
                        headers=HEADERS,
                        proxies=proxies,
                        timeout=10,
                    )
                    if r.status_code == 200 and len(r.text) > 40000:
                        sids = list(dict.fromkeys(re.findall(r"seller=([A-Z0-9]{10,16})", r.text)))
                        if sids:
                            seller_id = sids[0]
                            seller_asin = asin
                        break
                except Exception:
                    pass

        if seller_id:
            for _ in range(2):
                try:
                    sp = requests.get(
                        f"https://www.amazon.com/sp?ie=UTF8&seller={seller_id}",
                        headers=HEADERS,
                        proxies=proxies,
                        timeout=10,
                    )
                    if sp.status_code == 200 and len(sp.text) > 10000:
                        sp_data = parse_sp_profile(sp.text)
                        break
                except Exception:
                    pass

        tm_data = lookup_justia_trademark(prod["brand"], skey)
        flagged, flags = evaluate_seller_gate(sp_data, tm_data, cat_info)

        channel = "3P FBA Seller" if seller_id else "Amazon 1P / Retail"
        parts = []
        if sp_data.get("business_name"):
            cc_lbl = f" ({sp_data['seller_country']})" if sp_data.get("seller_country") else ""
            parts.append(f"{sp_data['business_name']}{cc_lbl}")
        else:
            parts.append(channel)
        if tm_data.get("tm_owner"):
            yr_lbl = f" ({tm_data['tm_year']})" if tm_data.get("tm_year") else ""
            parts.append(f"TM: {tm_data['tm_owner']}{yr_lbl}")

        return slug, {
            "brand": prod["brand"],
            "channel": channel,
            "seller_id": seller_id,
            "seller_asin": seller_asin,
            "business_name": sp_data.get("business_name", ""),
            "address_lines": sp_data.get("address_lines", []),
            "seller_country": sp_data.get("seller_country", ""),
            "tm_owner": tm_data.get("tm_owner", ""),
            "tm_year": tm_data.get("tm_year"),
            "seller_flagged": flagged,
            "seller_flags": flags,
            "seller_summary": sanitize_quote(" · ".join(parts)),
        }

    all_prods = [p for cat in CATALOG_SPEC for p in cat["products"]]
    lock = threading.Lock()
    with ThreadPoolExecutor(5) as ex:
        for slug, res in ex.map(audit_one, all_prods):
            with lock:
                sellers[slug] = res
                status_tag = "FLAGGED" if res["seller_flagged"] else "OK     "
                print(
                    f"  [seller] {slug:24s} -> {status_tag} {res['seller_flags']} | "
                    f"{res['seller_summary'][:90]}"
                )

    cache_path.write_text(json.dumps(sellers, indent=2, ensure_ascii=False))
    return sellers


PASS1_PROMPT = """Each numbered line is one buyer review of a consumer kitchen/coffee tool (in any language). For each review return:
- "s": one of:
  - "best_ever": says or clearly implies this is the best or among the best of this product category they have owned/used, beats other brands/models they tried, or is a buy-it-for-life / endgame upgrade
  - "great": very positive, would buy again or strongly recommend, without a category-best claim
  - "good": positive, works fine, solid, nothing extraordinary
  - "mixed": clear positives alongside clear negatives or compromises
  - "disappointed": mostly negative or regretful
  - "never_again": strongly negative, returned/trashed/failed, warns others not to buy
- "p": list of concrete physical defects or performance flaws the reviewer personally experienced (empty list [] if none), chosen strictly from:
  - "broke_early": stopped working, motor died, cracked, stripped gears, warped, snapped, lid/latch broke
  - "wear_or_degradation": nonstick coating peeled/scratched/lost nonstick after weeks or months, blade dulled fast/chipped/rusted, burrs wobbled or drifted
  - "poor_performance": uneven grind/boulders/fines, uneven heating/hot spots, wedges in dense food, jams, leaks, fails core task
  - "cheap_build": flimsy plastic, fake/printed Damascus pattern, loose handle, excessive static/noise mess, chemical odor
  - "overpriced": not worth the high price, paying for hype/marketing
- "promo": true if the reviewer mentions receiving a free product, Amazon Vine sample, gift card/rebate incentive, or promotional test unit; otherwise false.

Judge strictly from the review text. Return ONLY a JSON array with one object per review, in order:
[{"i":1,"s":"...","p":[...],"promo":false}, ...]

Reviews:
"""

PASS2_PROMPT = """Each numbered line is a buyer review that made a superlative claim about a kitchen/coffee product (in any language). Disambiguate what the superlative is actually about and its comparison basis:
- "obj":
  - "product": praises the tool's actual craft, build quality, thermal/cutting/grinding performance, or durability as a whole
  - "price_qualified": praised ONLY relative to a cheap price ("best $20 pan", "great knife for the money", "for the price it's unbeatable")
  - "unboxing_or_shipping": praises gift packaging, pretty color/aesthetics out of the box, fast shipping, or seller service
  - "none": generic hyperbole ("best ever 5 stars!") with no real substance
- "scope":
  - "named_upgrade": explicitly compares against or replaces prior owned products/brands/types ("night and day vs blade grinder", "replaced my nonstick", "better than my old Wusthof")
  - "ever_owned": states it is the best [grinder/pan/knife] they have ever owned or used, or the last one they will ever need to buy
  - "long_term": reports 6+ months or years of regular use (or buying another after years) with enduring performance
  - "day_one": superlative based solely on first use, unboxing sharpness, or initial impression with no multi-month use or comparison set

Return ONLY a JSON array with one object per review, in order:
[{"i":1,"obj":"...","scope":"..."}, ...]

Reviews:
"""


def call_openrouter(prompt: str, batch: list[dict[str, Any]], secrets: dict[str, str]) -> list[dict[str, Any] | None]:
    keys = [
        k for k in (secrets.get("WAJ_OPENROUTER_API_KEY"), secrets.get("OPENROUTER_API_KEY")) if k
    ]
    lines = "\n".join(f"{i}. {r['text'][:850]}" for i, r in enumerate(batch, 1))
    payload = {
        "model": MODEL,
        "max_tokens": 3000,
        "temperature": 0,
        "messages": [{"role": "user", "content": prompt + lines}],
    }
    for key in keys:
        for attempt in range(3):
            try:
                r = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}"},
                    json=payload,
                    timeout=90,
                )
                if r.status_code in (401, 402, 403):
                    break  # try next key
                if r.status_code == 429:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                content = r.json()["choices"][0]["message"]["content"]
                m = re.search(r"\[.*\]", content, re.S)
                if m:
                    arr = json.loads(m.group(0))
                    if len(arr) == len(batch):
                        return arr
            except Exception:
                time.sleep(0.5)
    return [None] * len(batch)


def run_llm_passes(reviews_by_prod: dict[str, Any], secrets: dict[str, str]) -> tuple[dict[str, Any], dict[str, Any]]:
    labels_path = CACHE_DIR / "labels.json"
    scope_path = CACHE_DIR / "scope.json"
    labels = json.loads(labels_path.read_text()) if labels_path.exists() else {}
    scopes = json.loads(scope_path.read_text()) if scope_path.exists() else {}

    all_revs = [r for prod_d in reviews_by_prod.values() for r in prod_d.get("reviews", [])]
    todo_p1 = [r for r in all_revs if r["id"] not in labels]
    if todo_p1:
        print(f"  [pass1] classifying {len(todo_p1)} uncached reviews in batches of 20...")
        batches = [todo_p1[i : i + 20] for i in range(0, len(todo_p1), 20)]
        with ThreadPoolExecutor(10) as ex:
            for b, arr in zip(batches, ex.map(lambda b: call_openrouter(PASS1_PROMPT, b, secrets), batches)):
                for r, a in zip(b, arr):
                    if a and a.get("s") in LADDER:
                        labels[r["id"]] = {
                            "s": a["s"],
                            "p": [p for p in a.get("p", []) if p in PROBLEMS],
                            "promo": bool(a.get("promo")),
                        }
        labels_path.write_text(json.dumps(labels, ensure_ascii=False))
    else:
        print(f"  [pass1] all {len(all_revs)} reviews already cached.")

    todo_p2 = [
        r
        for r in all_revs
        if labels.get(r["id"], {}).get("s") == "best_ever" and r["id"] not in scopes
    ]
    if todo_p2:
        print(f"  [pass2] disambiguating {len(todo_p2)} best_ever reviews...")
        batches = [todo_p2[i : i + 20] for i in range(0, len(todo_p2), 20)]
        with ThreadPoolExecutor(10) as ex:
            for b, arr in zip(batches, ex.map(lambda b: call_openrouter(PASS2_PROMPT, b, secrets), batches)):
                for r, a in zip(b, arr):
                    if a and a.get("obj") in OBJS and a.get("scope") in SCOPES:
                        scopes[r["id"]] = {"obj": a["obj"], "scope": a["scope"]}
        scope_path.write_text(json.dumps(scopes, ensure_ascii=False))
    else:
        print(f"  [pass2] all best_ever reviews already cached ({len(scopes)} total).")

    return labels, scopes


def wilson_low(k: int, n: int, z: float = 1.96) -> float:
    if n <= 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def roc_auc(pos_scores: list[float], neg_scores: list[float]) -> float:
    if not pos_scores or not neg_scores:
        return 0.0
    wins = 0.0
    total = len(pos_scores) * len(neg_scores)
    for p in pos_scores:
        for n in neg_scores:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / total


def spearman_corr(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0

    def rank_vec(vals: list[float]) -> list[float]:
        indexed = sorted(enumerate(vals), key=lambda t: t[1])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
                j += 1
            avg_rank = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[indexed[k][0]] = avg_rank
            i = j + 1
        return ranks

    rx, ry = rank_vec(xs), rank_vec(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 0 else 0.0


def sanitize_quote(text: str) -> str:
    txt = re.sub(r"\s+", " ", text).strip()
    # Guard against Summa Cura verify.py banned substrings in arbitrary buyer text
    for bad, rep in [
        ("SummaCura", "Summa Cura"),
        ("enshittification", "quality decline"),
        ("Enshittification", "Quality decline"),
    ]:
        txt = txt.replace(bad, rep)
    if len(txt) > 190:
        cut = txt[:187].rsplit(" ", 1)[0]
        txt = cut + "…"
    return txt


def is_strict(rid: str, labels: dict[str, Any], scopes: dict[str, Any]) -> bool:
    lb = labels.get(rid, {})
    sc = scopes.get(rid, {})
    return (
        lb.get("s") == "best_ever"
        and sc.get("obj") == "product"
        and sc.get("scope") in ("named_upgrade", "ever_owned", "long_term")
    )


def score_and_export(
    catalog: dict[str, Any],
    reviews_by_prod: dict[str, Any],
    sellers_by_prod: dict[str, Any],
    labels: dict[str, Any],
    scopes: dict[str, Any],
) -> dict[str, Any]:
    all_rows: list[dict[str, Any]] = []
    categories_out: list[dict[str, Any]] = []

    for cat in CATALOG_SPEC:
        cat_rows: list[dict[str, Any]] = []
        even_shares: list[float] = []
        odd_shares: list[float] = []

        for prod in cat["products"]:
            slug = prod["slug"]
            rev_bundle = reviews_by_prod.get(slug, {})
            sel = sellers_by_prod.get(slug, {})
            meta = rev_bundle.get("meta", {})
            raw_revs = rev_bundle.get("reviews", [])
            labelled = [r for r in raw_revs if r["id"] in labels]

            clean_revs = []
            promo_dropped = 0
            for r in labelled:
                if r.get("incentivized") or labels[r["id"]].get("promo"):
                    promo_dropped += 1
                else:
                    clean_revs.append(r)

            n = len(clean_revs)
            promo_dropped_pct = (promo_dropped / len(labelled)) if labelled else 0.0

            strict_revs = [r for r in clean_revs if is_strict(r["id"], labels, scopes)]
            k_strict = len(strict_revs)
            strict_share = (k_strict / n) if n else 0.0
            w_low = wilson_low(k_strict, n)

            loose_revs = [r for r in clean_revs if labels[r["id"]]["s"] == "best_ever"]
            loose_share = (len(loose_revs) / n) if n else 0.0

            upgrade_longevity = sum(
                1
                for r in clean_revs
                if labels[r["id"]]["s"] == "best_ever"
                and scopes.get(r["id"], {}).get("obj") == "product"
                and scopes.get(r["id"], {}).get("scope") in ("named_upgrade", "long_term")
            )
            upgrade_longevity_share = (upgrade_longevity / n) if n else 0.0

            shallow_hype_count = sum(
                1
                for r in loose_revs
                if scopes.get(r["id"], {}).get("obj") in ("price_qualified", "unboxing_or_shipping", "none")
                or scopes.get(r["id"], {}).get("scope") == "day_one"
            )
            shallow_hype_share = (shallow_hype_count / len(loose_revs)) if loose_revs else 0.0

            defect_tags = ("broke_early", "wear_or_degradation", "poor_performance", "cheap_build")
            defect_revs = [
                r for r in clean_revs if any(p in defect_tags for p in labels[r["id"]].get("p", []))
            ]
            failure_share = (len(defect_revs) / n) if n else 0.0
            tag_counts = Counter(
                p for r in clean_revs for p in labels[r["id"]].get("p", []) if p in defect_tags
            )
            top_defects = [f"{tag} ({cnt})" for tag, cnt in tag_counts.most_common(2)]

            disapp_count = sum(
                1 for r in clean_revs if labels[r["id"]]["s"] in ("disappointed", "never_again")
            )
            disappointed_share = (disapp_count / n) if n else 0.0

            # Split-half shares
            even = clean_revs[0::2]
            odd = clean_revs[1::2]
            even_shares.append(sum(1 for r in even if is_strict(r["id"], labels, scopes)) / max(1, len(even)))
            odd_shares.append(sum(1 for r in odd if is_strict(r["id"], labels, scopes)) / max(1, len(odd)))

            # Verbatim quotes
            best_quote = ""
            prioritized_best = sorted(
                strict_revs,
                key=lambda r: (
                    0 if scopes.get(r["id"], {}).get("scope") in ("named_upgrade", "long_term") else 1,
                    -len(r["text"]),
                ),
            )
            if prioritized_best:
                best_quote = sanitize_quote(prioritized_best[0]["text"])

            flaw_quote = ""
            if defect_revs:
                prioritized_flaw = sorted(
                    defect_revs,
                    key=lambda r: (
                        0 if labels[r["id"]]["s"] in ("never_again", "disappointed", "mixed") else 1,
                        -len(labels[r["id"]].get("p", [])),
                    ),
                )
                flaw_quote = sanitize_quote(prioritized_flaw[0]["text"])

            amz_stars = meta.get("amz_stars")
            if amz_stars is None:
                # Fallback from scraped review ratings
                rated = [r["rating"] for r in raw_revs if r.get("rating")]
                amz_stars = round(sum(rated) / len(rated), 2) if rated else 0.0

            seller_flagged = bool(sel.get("seller_flagged"))
            cat_rows.append(
                {
                    "category": cat["category"],
                    "category_title": cat["category_title"],
                    "slug": slug,
                    "brand": prod["brand"],
                    "name": prod["name"],
                    "tier": prod["tier"],
                    "asins": catalog.get(slug, {}).get("asins", []),
                    "amz_stars": float(amz_stars or 0.0),
                    "amz_ratings": int(meta.get("amz_ratings") or 0),
                    "reviews_total": len(raw_revs),
                    "clean_reviews": n,
                    "promo_dropped": promo_dropped,
                    "promo_dropped_pct": round(promo_dropped_pct, 4),
                    "strict_count": k_strict,
                    "strict_share": round(strict_share, 4),
                    "wilson_low": round(w_low, 4),
                    "loose_share": round(loose_share, 4),
                    "upgrade_longevity_share": round(upgrade_longevity_share, 4),
                    "shallow_hype_share": round(shallow_hype_share, 4),
                    "failure_share": round(failure_share, 4),
                    "top_defects": top_defects,
                    "disappointed_share": round(disappointed_share, 4),
                    "seller_flagged": seller_flagged,
                    "seller_status": "flagged_slop_seller" if seller_flagged else "verified_or_1p",
                    "seller_flags": sel.get("seller_flags", []),
                    "seller_country": sel.get("seller_country", ""),
                    "business_name": sel.get("business_name", ""),
                    "tm_owner": sel.get("tm_owner", ""),
                    "tm_year": sel.get("tm_year"),
                    "seller_summary": sel.get("seller_summary", ""),
                    "best_quote": best_quote,
                    "flaw_quote": flaw_quote,
                }
            )

        # Assign Amazon Rank, Review-Only Rank, and Seller-Gated Summa Cura Rank
        amz_sorted = sorted(cat_rows, key=lambda r: (-r["amz_stars"], -r["amz_ratings"], -r["strict_share"]))
        for idx, r in enumerate(amz_sorted, 1):
            r["amz_rank"] = idx

        rev_sorted = sorted(cat_rows, key=lambda r: (-r["wilson_low"], -r["strict_share"], r["failure_share"]))
        for idx, r in enumerate(rev_sorted, 1):
            r["review_only_rank"] = idx

        sc_sorted = sorted(
            cat_rows,
            key=lambda r: (1 if r["seller_flagged"] else 0, -r["wilson_low"], -r["strict_share"], r["failure_share"]),
        )
        for idx, r in enumerate(sc_sorted, 1):
            r["nonslop_rank"] = idx
            r["rank_shift"] = r["amz_rank"] - r["nonslop_rank"]

        craft_rows = [r for r in sc_sorted if r["tier"] == "craft"]
        noncraft_rows = [r for r in sc_sorted if r["tier"] != "craft"]

        auc_amz = roc_auc(
            [r["amz_stars"] + r["amz_ratings"] * 1e-8 for r in craft_rows],
            [r["amz_stars"] + r["amz_ratings"] * 1e-8 for r in noncraft_rows],
        )
        auc_strict = roc_auc([r["strict_share"] for r in craft_rows], [r["strict_share"] for r in noncraft_rows])
        auc_rev_wilson = roc_auc([r["wilson_low"] for r in craft_rows], [r["wilson_low"] for r in noncraft_rows])
        auc_gated_wilson = roc_auc(
            [(0.0 if r["seller_flagged"] else 1.0) + r["wilson_low"] for r in craft_rows],
            [(0.0 if r["seller_flagged"] else 1.0) + r["wilson_low"] for r in noncraft_rows],
        )

        amz_top4_noncraft = sum(1 for r in amz_sorted[:4] if r["tier"] != "craft")
        rev_top4_noncraft = sum(1 for r in rev_sorted[:4] if r["tier"] != "craft")
        sc_top4_noncraft = sum(1 for r in sc_sorted[:4] if r["tier"] != "craft")

        amz_top4_slop = sum(1 for r in amz_sorted[:4] if r["tier"] == "slop")
        rev_top4_slop = sum(1 for r in rev_sorted[:4] if r["tier"] == "slop")
        sc_top4_slop = sum(1 for r in sc_sorted[:4] if r["tier"] == "slop")

        split_half = spearman_corr(even_shares, odd_shares)

        categories_out.append(
            {
                "category": cat["category"],
                "category_title": cat["category_title"],
                "subtitle": cat["subtitle"],
                "metrics": {
                    "auc_amz_stars": round(auc_amz, 3),
                    "auc_strict_share": round(auc_strict, 3),
                    "auc_wilson_low": round(auc_rev_wilson, 3),
                    "auc_review_only_wilson": round(auc_rev_wilson, 3),
                    "auc_seller_gated_wilson": round(auc_gated_wilson, 3),
                    "amz_top4_intrusion": amz_top4_noncraft,
                    "review_only_top4_intrusion": rev_top4_noncraft,
                    "nonslop_top4_intrusion": sc_top4_noncraft,
                    "amz_top4_slop": amz_top4_slop,
                    "review_only_top4_slop": rev_top4_slop,
                    "nonslop_top4_slop": sc_top4_slop,
                    "sellers_flagged": sum(1 for r in sc_sorted if r["seller_flagged"]),
                    "split_half_spearman": round(split_half, 3),
                    "clean_reviews_sum": sum(r["clean_reviews"] for r in sc_sorted),
                },
                "rows": sc_sorted,
            }
        )
        all_rows.extend(sc_sorted)

    # Pooled metrics across all 30 products
    craft_all = [r for r in all_rows if r["tier"] == "craft"]
    noncraft_all = [r for r in all_rows if r["tier"] != "craft"]
    pooled = {
        "total_products": len(all_rows),
        "total_clean_reviews": sum(r["clean_reviews"] for r in all_rows),
        "total_promo_dropped": sum(r["promo_dropped"] for r in all_rows),
        "total_sellers_flagged": sum(1 for r in all_rows if r["seller_flagged"]),
        "auc_amz_stars": round(
            roc_auc(
                [r["amz_stars"] + r["amz_ratings"] * 1e-8 for r in craft_all],
                [r["amz_stars"] + r["amz_ratings"] * 1e-8 for r in noncraft_all],
            ),
            3,
        ),
        "auc_strict_share": round(
            roc_auc([r["strict_share"] for r in craft_all], [r["strict_share"] for r in noncraft_all]),
            3,
        ),
        "auc_wilson_low": round(
            roc_auc([r["wilson_low"] for r in craft_all], [r["wilson_low"] for r in noncraft_all]),
            3,
        ),
        "auc_review_only_wilson": round(
            roc_auc([r["wilson_low"] for r in craft_all], [r["wilson_low"] for r in noncraft_all]),
            3,
        ),
        "auc_seller_gated_wilson": round(
            roc_auc(
                [(0.0 if r["seller_flagged"] else 1.0) + r["wilson_low"] for r in craft_all],
                [(0.0 if r["seller_flagged"] else 1.0) + r["wilson_low"] for r in noncraft_all],
            ),
            3,
        ),
        "amz_top4_intrusions_total": sum(c["metrics"]["amz_top4_intrusion"] for c in categories_out),
        "review_only_top4_intrusions_total": sum(c["metrics"]["review_only_top4_intrusion"] for c in categories_out),
        "nonslop_top4_intrusions_total": sum(c["metrics"]["nonslop_top4_intrusion"] for c in categories_out),
        "amz_top4_slop_total": sum(c["metrics"]["amz_top4_slop"] for c in categories_out),
        "review_only_top4_slop_total": sum(c["metrics"]["review_only_top4_slop"] for c in categories_out),
        "nonslop_top4_slop_total": sum(c["metrics"]["nonslop_top4_slop"] for c in categories_out),
    }

    # Export CSV
    csv_cols = [
        "category", "nonslop_rank", "review_only_rank", "amz_rank", "rank_shift", "slug", "brand", "name", "tier",
        "seller_status", "seller_country", "seller_flags", "business_name", "tm_owner", "tm_year",
        "amz_stars", "amz_ratings", "reviews_total", "clean_reviews", "promo_dropped_pct",
        "strict_count", "strict_share", "wilson_low", "loose_share",
        "upgrade_longevity_share", "shallow_hype_share", "failure_share",
        "disappointed_share", "top_defects", "asins",
    ]
    with (OUT_DIR / "scores.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols)
        w.writeheader()
        for r in all_rows:
            row_copy = {k: r.get(k) for k in csv_cols}
            row_copy["seller_flags"] = "; ".join(r.get("seller_flags", []))
            row_copy["top_defects"] = "; ".join(r.get("top_defects", []))
            row_copy["asins"] = ";".join(r.get("asins", []))
            w.writerow(row_copy)

    out_payload = {
        "model": MODEL,
        "pooled": pooled,
        "categories": categories_out,
    }
    (OUT_DIR / "results.json").write_text(json.dumps(out_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_payload


def main() -> None:
    secrets = load_secrets()
    print("== 1. Discovering exact-model ASINs, Target TCINs & BestBuy SKUs ==")
    catalog = discover_catalog(secrets)

    print("\n== 2. Harvesting Amazon US star counts + multi-marketplace & retailer reviews ==")
    reviews_by_prod = harvest_reviews(catalog, secrets)

    print("\n== 2.5 Auditing Amazon Seller Profiles & USPTO Trademarks ==")
    sellers_by_prod = audit_sellers(catalog, secrets)

    low_yield = [s for s, d in reviews_by_prod.items() if len(d.get("reviews", [])) < 20]
    print(f"Products with <20 reviews: {len(low_yield)} -> {low_yield}")

    print("\n== 3. Running Two-Pass LLM Review Classification ==")
    labels, scopes = run_llm_passes(reviews_by_prod, secrets)

    print("\n== 4. Computing Wilson Scores, Seller Gate, ROC AUCs & Reliability ==")
    payload = score_and_export(catalog, reviews_by_prod, sellers_by_prod, labels, scopes)

    p = payload["pooled"]
    print(
        f"\nPOOLED ({p['total_products']} products, {p['total_clean_reviews']} clean reviews, "
        f"{p['total_promo_dropped']} promo dropped, {p['total_sellers_flagged']} sellers gated):"
    )
    print(
        f"  ROC AUC -> Amazon Stars: {p['auc_amz_stars']:.3f} | "
        f"Review-Only Wilson: {p['auc_review_only_wilson']:.3f} | "
        f"Seller-Gated Wilson: {p['auc_seller_gated_wilson']:.3f}"
    )
    print(
        f"  Top-4 Slop (of 12)     -> Amazon: {p['amz_top4_slop_total']} | "
        f"Review-Only: {p['review_only_top4_slop_total']} | Seller-Gated: {p['nonslop_top4_slop_total']}"
    )
    print(
        f"  Top-4 Non-Craft (of 12)-> Amazon: {p['amz_top4_intrusions_total']} | "
        f"Review-Only: {p['review_only_top4_intrusions_total']} | Seller-Gated: {p['nonslop_top4_intrusions_total']}"
    )
    for c in payload["categories"]:
        m = c["metrics"]
        print(
            f"\n[{c['category_title']}] AUC Amz={m['auc_amz_stars']:.3f} -> RevOnly={m['auc_review_only_wilson']:.3f} "
            f"-> SellerGated={m['auc_seller_gated_wilson']:.3f} | "
            f"Top4 Slop {m['amz_top4_slop']}->{m['review_only_top4_slop']}->{m['nonslop_top4_slop']} | "
            f"Gated={m['sellers_flagged']}"
        )
        for r in c["rows"]:
            gate_lbl = "GATED" if r["seller_flagged"] else "OK   "
            print(
                f"  SC#{r['nonslop_rank']:2d} (Amz#{r['amz_rank']:2d}, {r['rank_shift']:+2d}) "
                f"[{r['tier']:5s}|{gate_lbl}] {r['name'][:34]:34s} "
                f"n={r['clean_reviews']:3d} strict={r['strict_share']:5.1%} low={r['wilson_low']:5.1%} "
                f"fail={r['failure_share']:4.0%} amz={r['amz_stars']:.1f}* | {r['seller_summary'][:45]}"
            )


if __name__ == "__main__":
    main()
