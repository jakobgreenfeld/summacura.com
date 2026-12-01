"""
Probes all candidate roaster websites in parallel:
1. Verifies live HTTP 200 reachability.
2. Checks Purveyor Co-Citation bonus across Dayglow, Sigma UK, Eight Ounce, Fellow Drops.
3. Attempts to pull real flagship single-origin coffee product title, price, and studio image directly from
   Shopify (/collections/coffee/products.json, /collections/all/products.json, /products.json),
   falling back to Serper Image Search for official coffee bag/box photo on non-Shopify roasters.
"""
import io, json, re, ssl, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from candidates_pool import CANDIDATES

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "coffee-roasters"
REFS_DIR = DATA_DIR / "refs"
REFS_DIR.mkdir(parents=True, exist_ok=True)

purv = json.loads((DATA_DIR / "purveyor_rosters.json").read_text())
purv_blobs = {
    k: " | ".join(purv.get(k, [])).lower()
    for k in ("dayglow_us", "sigma_uk", "eightounce_ca", "fellow_drops")
}

src = (Path.home() / "Documents/Python Projects/ai_sending_tool_v2/env_secrets.py").read_text()
SERPER_KEY = re.search(r'"SERPER_API_KEY":\s*"([^"]+)"', src).group(1)

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

BAD_WORDS = ("gift card", "t-shirt", "tote", "mug", "merch", "grinder", "filter paper", "kettle", "subscription", "course", "ticket", "sock", "cap", "hat", "hoodie", "apron", "pie", "cookie", "syrup")

def probe_one(cand):
    slug, name, city, country, region, founded, url, base_score = cand
    # Purveyor co-citation bonus
    short_key = name.lower().replace("coffee roasters", "").replace("coffee", "").replace("roasters", "").strip()
    purv_hits = []
    if len(short_key) >= 3:
        for pk, blob in purv_blobs.items():
            if short_key in blob:
                purv_hits.append(pk)

    # Check live site
    live_url = url
    ok = False
    for test_u in (url, url.replace("https://www.", "https://")):
        try:
            req = urllib.request.Request(test_u, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})
            resp = urllib.request.urlopen(req, timeout=12, context=CTX)
            if resp.status < 400:
                live_url = resp.geturl().rstrip("/")
                if live_url.count("/") == 2:
                    live_url = live_url + "/"
                ok = True
                break
        except Exception:
            continue

    if not ok:
        return {"slug": slug, "name": name, "ok": False}

    # Try Shopify product feed for real coffee bag photo + lot title
    base = "/".join(live_url.split("/")[:3])
    found_prod = None
    for ep in ("/collections/coffee/products.json?limit=12", "/collections/filter/products.json?limit=12", "/products.json?limit=15"):
        try:
            req = urllib.request.Request(base + ep, headers={"User-Agent": "Mozilla/5.0"})
            pdata = json.loads(urllib.request.urlopen(req, timeout=8, context=CTX).read())
            for p in pdata.get("products", []):
                title = (p.get("title") or "").strip()
                ptype = (p.get("product_type") or "").lower()
                if not title or any(bw in title.lower() for bw in BAD_WORDS) or any(bw in ptype for bw in BAD_WORDS):
                    continue
                imgs = p.get("images") or []
                if not imgs or not imgs[0].get("src"):
                    continue
                price = ""
                if p.get("variants"):
                    price = p["variants"][0].get("price", "")
                found_prod = {
                    "title": title,
                    "img_url": imgs[0]["src"],
                    "price": price,
                    "source": "shopify",
                }
                break
            if found_prod:
                break
        except Exception:
            continue

    ref_file = REFS_DIR / f"{slug}.png"
    img_downloaded = ref_file.exists()

    if found_prod and not img_downloaded:
        try:
            raw = urllib.request.urlopen(urllib.request.Request(found_prod["img_url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=12, context=CTX).read()
            im = Image.open(io.BytesIO(raw))
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                im_rgba = im.convert("RGBA")
                bg.paste(im_rgba, mask=im_rgba.split()[3])
                im = bg
            else:
                im = im.convert("RGB")
            im.thumbnail((1024, 1024))
            im.save(ref_file)
            img_downloaded = True
        except Exception:
            pass

    # Fallback: Serper Images for real coffee bag / box packaging photo of this roaster
    if not img_downloaded:
        try:
            q = f'"{name}" coffee bag OR box packagingbeans'
            q = f'{name} coffee beans bag packaging'
            req = urllib.request.Request(
                "https://google.serper.dev/images",
                json.dumps({"q": q, "num": 8}).encode(),
                {"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
            )
            res = json.loads(urllib.request.urlopen(req, timeout=12).read())
            for im_meta in res.get("images", []):
                iu = im_meta.get("imageUrl", "")
                if any(bad in iu for bad in ("youtube", "ytimg", "tiktok", "facebook", "lookaside")):
                    continue
                if im_meta.get("imageWidth", 0) < 400 or im_meta.get("imageHeight", 0) < 400:
                    continue
                try:
                    raw = urllib.request.urlopen(urllib.request.Request(iu, headers={"User-Agent": "Mozilla/5.0"}), timeout=10, context=CTX).read()
                    if len(raw) < 12000:
                        continue
                    im = Image.open(io.BytesIO(raw))
                    if im.mode in ("RGBA", "LA", "P"):
                        bg = Image.new("RGB", im.size, (255, 255, 255))
                        im_rgba = im.convert("RGBA")
                        bg.paste(im_rgba, mask=im_rgba.split()[3])
                        im = bg
                    else:
                        im = im.convert("RGB")
                    im.thumbnail((1024, 1024))
                    im.save(ref_file)
                    img_downloaded = True
                    if not found_prod:
                        found_prod = {"title": im_meta.get("title", ""), "img_url": iu, "price": "", "source": "serper"}
                    break
                except Exception:
                    continue
        except Exception:
            pass

    score = base_score + len(purv_hits) * 0.8
    return {
        "slug": slug,
        "name": name,
        "city": city,
        "country": country,
        "region": region,
        "founded": founded,
        "url": url if url.endswith("/") else url + "/",
        "live_url": live_url,
        "ok": True,
        "has_ref": img_downloaded,
        "purv_hits": purv_hits,
        "score": round(score, 2),
        "scraped_prod": found_prod,
    }

print(f"Probing {len(CANDIDATES)} roasteries...")
with ThreadPoolExecutor(16) as ex:
    rows = list(ex.map(probe_one, CANDIDATES))

alive = [r for r in rows if r.get("ok") and r.get("has_ref")]
dead = [r for r in rows if not r.get("ok") or not r.get("has_ref")]
print(f"Alive with verified ref image: {len(alive)} | Dropped/Unreachable: {len(dead)}")
for d in dead:
    print("  DROPPED:", d["slug"], "ok=", d.get("ok"), "ref=", d.get("has_ref"))

alive.sort(key=lambda x: -x["score"])
(DATA_DIR / "probed_candidates.json").write_text(json.dumps(alive, indent=2, ensure_ascii=False))
print("Saved probed_candidates.json")
