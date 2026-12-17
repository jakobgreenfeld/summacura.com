#!/usr/bin/env python3
"""
SUMMA CURA - Field-Scout Harvester & No-Hedging Maker Domain Auditor.

Modes:
  python3 tools/scout_artisans.py --harvest
      Scrapes/queries specialist field-scouts into data/raw_cache/scout_rosters.json
      and computes cross-scout co-citation counts.

  python3 tools/scout_artisans.py --audit <domain_or_json>
      Audits a single maker domain (e.g. papadeiboschi.com) or a JSON file of
      candidates (each with url + optional stockists), checking HTTP liveness,
      Shopify collections/products or sitemap/shop links, catalog size signals,
      hedging red flags, and price/product snippets. Writes results to
      data/raw_cache/audited_candidates.json.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_CACHE = ROOT / "data" / "raw_cache"
SCOUTS_OUT = RAW_CACHE / "scout_rosters.json"
AUDIT_OUT = RAW_CACHE / "audited_candidates.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,de;q=0.8,it;q=0.8,ja;q=0.7",
}

HEDGING_TERMS = (
    "hoodie",
    "sweatshirt",
    "tote bag",
    "scented candle",
    "merchandise",
    "merch shop",
    "gift hamper",
    "branded apparel",
    "lifestyle collection",
    "brand ambassador",
)

SCOUT_SOURCES = [
    {
        "id": "thejapanesepantry",
        "name": "The Japanese Pantry",
        "type": "html_links",
        "urls": [
            "https://thejapanesepantry.com/pages/our-producers",
            "https://thejapanesepantry.com/collections.json?limit=250",
        ],
    },
    {
        "id": "gustiamo",
        "name": "Gustiamo",
        "type": "html_links",
        "urls": [
            "https://www.gustiamo.com/our-producers/",
            "https://www.gustiamo.com/category/producers/",
        ],
    },
    {
        "id": "maitrephilippe",
        "name": "Maitre Philippe & Filles",
        "type": "shopify_or_html",
        "urls": [
            "https://www.maitrephilippe.de/collections.json?limit=250",
            "https://www.maitrephilippe.de/pages/unsere-produzenten",
        ],
    },
    {
        "id": "dinsesculinarium",
        "name": "Dinses Culinarium",
        "type": "html_links",
        "urls": [
            "https://www.dinsesculinarium.de/hersteller/",
            "https://www.dinsesculinarium.de/",
        ],
    },
    {
        "id": "bernalcutlery",
        "name": "Bernal Cutlery",
        "type": "shopify_or_html",
        "urls": [
            "https://bernalcutlery.com/collections.json?limit=250",
            "https://bernalcutlery.com/pages/makers",
        ],
    },
    {
        "id": "toirokitchen",
        "name": "Toiro Kitchen",
        "type": "shopify_or_html",
        "urls": [
            "https://toirokitchen.com/collections.json?limit=250",
            "https://toirokitchen.com/pages/artisans",
        ],
    },
    {
        "id": "rikumo",
        "name": "Rikumo",
        "type": "shopify_or_html",
        "urls": [
            "https://www.rikumo.com/collections.json?limit=250",
            "https://www.rikumo.com/pages/makers",
        ],
    },
    {
        "id": "labourandwait",
        "name": "Labour and Wait",
        "type": "shopify_or_html",
        "urls": [
            "https://www.labourandwait.co.uk/collections.json?limit=250",
            "https://www.labourandwait.co.uk/collections/all",
        ],
    },
    {
        "id": "manufactum",
        "name": "Manufactum",
        "type": "serper_and_html",
        "urls": ["https://www.manufactum.de/"],
        "serper_queries": [
            'site:manufactum.de "Papa dei Boschi"',
            'site:manufactum.de "Schröckenfux" OR "Ernest Wright" OR "Pallarès"',
            'site:manufactum.de "Kamenoko" OR "Vieböck"',
        ],
    },
]


def load_secrets() -> dict[str, str]:
    secrets: dict[str, str] = {}
    env_path = Path.home() / "Documents" / "Python Projects" / "foundationalseo.com" / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            secrets[k.strip()] = v.strip().strip('"').strip("'")
    py_path = Path.home() / "Documents" / "Python Projects" / "ai_sending_tool_v2" / "env_secrets.py"
    if py_path.exists():
        txt = py_path.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'["\']([A-Z0-9_]+)["\']\s*:\s*["\']([^"\']+)["\']', txt):
            secrets.setdefault(m.group(1), m.group(2))
    return secrets


def clean_text(raw_html: str) -> str:
    txt = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def extract_title(raw_html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.S | re.I)
    return html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""


def fetch_url(url: str, timeout: int = 18) -> dict:
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        return {
            "url": url,
            "final_url": r.url,
            "status": r.status_code,
            "ok": 200 <= r.status_code < 400,
            "text": r.text if "text" in r.headers.get("Content-Type", "text") or "json" in r.headers.get("Content-Type", "") or r.text.lstrip().startswith(("<", "{", "[")) else "",
            "content_type": r.headers.get("Content-Type", ""),
        }
    except Exception as exc:
        return {"url": url, "final_url": url, "status": 0, "ok": False, "error": str(exc)[:180], "text": ""}


def serper_search(query: str, api_key: str, num: int = 10) -> list[dict]:
    if not api_key:
        return []
    try:
        r = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": query, "num": num},
            timeout=15,
        )
        return [
            {"title": x.get("title", ""), "link": x.get("link", ""), "snippet": x.get("snippet", "")}
            for x in r.json().get("organic", [])
        ]
    except Exception:
        return []


def harvest_scouts() -> dict:
    secrets = load_secrets()
    serper_key = secrets.get("SERPER_API_KEY", "")
    rosters: dict[str, dict] = {}
    co_citations: Counter[str] = Counter()
    by_scout: dict[str, list[str]] = defaultdict(list)

    for src in SCOUT_SOURCES:
        sid = src["id"]
        entries: list[str] = []
        url_statuses: list[dict] = []

        for u in src["urls"]:
            res = fetch_url(u)
            url_statuses.append({"url": u, "final_url": res["final_url"], "status": res["status"], "ok": res["ok"]})
            if not res["ok"] or not res["text"]:
                continue
            if u.endswith(".json") or "collections.json" in u:
                try:
                    data = json.loads(res["text"])
                    for col in data.get("collections", []):
                        t = (col.get("title") or "").strip()
                        if t:
                            entries.append(t)
                except Exception:
                    pass
            else:
                for m in re.finditer(r"<(?:h2|h3|h4|a)[^>]*>([^<]{3,80})</(?:h2|h3|h4|a)>", res["text"], flags=re.I):
                    cand = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
                    if cand and not any(x in cand.lower() for x in ("cart", "login", "account", "search", "menu", "privacy", "cookie")):
                        entries.append(cand)

        serper_hits = []
        for q in src.get("serper_queries", []):
            hits = serper_search(q, serper_key, num=8)
            serper_hits.append({"query": q, "hits": hits})
            for h in hits:
                if h.get("title"):
                    entries.append(h["title"])

        deduped = list(dict.fromkeys(entries))[:250]
        for e in deduped:
            norm = re.sub(r"[^a-z0-9]+", " ", e.lower()).strip()
            if len(norm) >= 4:
                by_scout[norm].append(sid)
        rosters[sid] = {
            "name": src["name"],
            "urls": url_statuses,
            "entry_count": len(deduped),
            "entries": deduped,
            "serper_hits": serper_hits,
        }
        print(f"Scout {sid:18s}: {len(deduped):3d} entries | statuses={[s['status'] for s in url_statuses]}")

    for name, sids in by_scout.items():
        uniq = sorted(set(sids))
        if len(uniq) >= 2:
            co_citations[name] = len(uniq)

    out = {
        "harvested_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "scouts": rosters,
        "co_citations": [{"name": k, "scout_count": v} for k, v in co_citations.most_common(120)],
    }
    RAW_CACHE.mkdir(parents=True, exist_ok=True)
    SCOUTS_OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved scout rosters to {SCOUTS_OUT}")
    return out


def audit_single_domain(item: dict) -> dict:
    raw_url = item["url"] if item["url"].startswith("http") else f"https://{item['url']}"
    home = fetch_url(raw_url)
    base = home["final_url"] or raw_url
    parsed = urlsplit(base)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    page_title = extract_title(home["text"]) if home["text"] else ""
    body_text = clean_text(home["text"]) if home["text"] else ""
    lower_body = body_text.lower()

    hedge_hits = [term for term in HEDGING_TERMS if term in lower_body]
    prices = re.findall(r"(?:€|\$|£|¥)\s?\d+(?:[.,]\d{2})?|\d+(?:[.,]\d{2})?\s?(?:€|EUR|USD|GBP|円)", body_text)

    # Probe Shopify products.json or sitemap.xml for catalog footprint
    shopify_products = None
    prod_res = fetch_url(urljoin(origin, "/products.json?limit=250"), timeout=10)
    if prod_res["ok"] and prod_res["text"].lstrip().startswith("{"):
        try:
            pj = json.loads(prod_res["text"])
            if isinstance(pj.get("products"), list):
                shopify_products = len(pj["products"])
                for p in pj["products"]:
                    pt = (p.get("title") or "").lower()
                    for term in HEDGING_TERMS:
                        if term in pt and term not in hedge_hits:
                            hedge_hits.append(term)
        except Exception:
            pass

    sitemap_urls = None
    if shopify_products is None:
        sm = fetch_url(urljoin(origin, "/sitemap.xml"), timeout=10)
        if sm["ok"] and "<loc>" in sm["text"]:
            sitemap_urls = len(re.findall(r"<loc>", sm["text"]))

    stockist_checks = []
    for st in item.get("stockists", []):
        s_res = fetch_url(st["url"], timeout=15)
        stockist_checks.append(
            {
                "name": st["name"],
                "url": st["url"],
                "final_url": s_res["final_url"],
                "status": s_res["status"],
                "ok": s_res["ok"],
                "title": extract_title(s_res["text"])[:100] if s_res["text"] else "",
            }
        )

    return {
        "slug": item.get("slug") or parsed.netloc,
        "name": item.get("name") or parsed.netloc,
        "input_url": raw_url,
        "final_url": home["final_url"],
        "http_status": home["status"],
        "ok": home["ok"],
        "error": home.get("error", ""),
        "page_title": page_title[:140],
        "shopify_product_count": shopify_products,
        "sitemap_loc_count": sitemap_urls,
        "hedge_flags": hedge_hits,
        "sample_prices": list(dict.fromkeys(prices))[:8],
        "stockist_checks": stockist_checks,
    }


def run_audit(target: str) -> list[dict]:
    p = Path(target)
    if p.exists() and p.is_file():
        raw = json.loads(p.read_text(encoding="utf-8"))
        items = raw["laureates"] if isinstance(raw, dict) and "laureates" in raw else raw
    else:
        items = [{"slug": target, "name": target, "url": target}]

    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(audit_single_domain, it): it for it in items}
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            st_ok = sum(1 for s in res["stockist_checks"] if s["ok"])
            st_tot = len(res["stockist_checks"])
            print(
                f"{'OK  ' if res['ok'] else 'FAIL'} [{res['http_status']:3d}] {res['slug']:24s} "
                f"-> {res['final_url'][:55]:55s} | stockists={st_ok}/{st_tot} | hedges={res['hedge_flags']}"
            )

    order = {it.get("slug") or it["url"]: i for i, it in enumerate(items)}
    results.sort(key=lambda r: order.get(r["slug"], 9999))
    RAW_CACHE.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved audit report to {AUDIT_OUT}")
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description="Summa Cura field-scout harvester & maker domain auditor")
    ap.add_argument("--harvest", action="store_true", help="Harvest scout rosters into data/raw_cache/scout_rosters.json")
    ap.add_argument("--audit", metavar="DOMAIN_OR_JSON", help="Audit a maker domain or JSON list of candidates")
    args = ap.parse_args()
    if not args.harvest and not args.audit:
        ap.print_help()
        return
    if args.harvest:
        harvest_scouts()
    if args.audit:
        run_audit(args.audit)


if __name__ == "__main__":
    main()
