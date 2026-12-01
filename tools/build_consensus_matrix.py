import json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "coffee-roasters" / "purveyor_rosters.json"

def fetch_shopify_collections(base_url):
    titles = []
    for page in (1, 2, 3):
        try:
            req = urllib.request.Request(f"{base_url}/collections.json?limit=250&page={page}", headers={"User-Agent": "Mozilla/5.0"})
            d = json.loads(urllib.request.urlopen(req, timeout=12).read())
            cols = d.get("collections", [])
            if not cols:
                break
            titles.extend(c.get("title", "").strip() for c in cols if c.get("title"))
        except Exception:
            break
    return sorted(set(titles))

rosters = {}
for name, url in [
    ("dayglow_us", "https://dayglow.coffee"),
    ("sigma_uk", "https://sigmacoffee.co.uk"),
    ("eightounce_ca", "https://eightouncecoffee.ca"),
    ("kurasu_jp", "https://kurasu.kyoto"),
    ("pullandpour_us", "https://pullandpourcoffee.com"),
    ("kumacoffee", "https://www.kumacoffee.com"),
    ("fellow_drops", "https://fellowproducts.com"),
]:
    cols = fetch_shopify_collections(url)
    rosters[name] = cols
    print(f"{name}: {len(cols)} collections")

# Cleanly parse Roastful Top 100 HTML (strip script/style)
try:
    req = urllib.request.Request("https://www.roastful.com/top-roasters", headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
    html_clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", html_clean)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    rosters["roastful_lines"] = lines[:600]
    print(f"roastful_lines: {len(lines)} lines")
except Exception as e:
    print("roastful error:", e)

# Fetch top Reddit r/pourover roaster recommendation threads via .json
raw = json.loads((ROOT / "data/coffee-roasters/raw_signals.json").read_text())
reddit_urls = []
for k, items in raw.items():
    if isinstance(items, list):
        for it in items:
            if isinstance(it, dict) and "reddit.com/r/pourover/comments/" in it.get("link", ""):
                u = it["link"].split("?")[0].rstrip("/") + ".json?limit=200"
                if u not in reddit_urls:
                    reddit_urls.append(u)

reddit_comments = []
for u in reddit_urls[:10]:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "SummaCuraResearch/1.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=10).read())
        if isinstance(data, list) and len(data) > 1:
            for child in data[1].get("data", {}).get("children", []):
                body = child.get("data", {}).get("body", "")
                score = child.get("data", {}).get("score", 0)
                if body and score >= 2:
                    reddit_comments.append({"score": score, "body": body[:600]})
    except Exception as e:
        pass
print(f"Fetched {len(reddit_comments)} upvoted r/pourover comments across {len(reddit_urls[:10])} threads")
rosters["reddit_pourover_comments"] = reddit_comments

OUT.write_text(json.dumps(rosters, indent=2, ensure_ascii=False))
