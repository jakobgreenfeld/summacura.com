"""
Step 1: Empirical discovery & co-citation signal sweep for Specialty Coffee Roasters.
Queries multi-roaster gatekeeper purveyors (Dayglow, Eight Ounce, Sigma Coffee, Coffeevine,
Koffee Mameya, Roastful, Sprudge, European Coffee Trip) + practitioner consensus threads
(r/pourover, r/coffee, Home-Barista) via Serper to ground the Top 100 selection in real data.
"""
import json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "coffee-roasters" / "raw_signals.json"

src = (Path.home() / "Documents/Python Projects/ai_sending_tool_v2/env_secrets.py").read_text()
SERPER_KEY = re.search(r'"SERPER_API_KEY":\s*"([^"]+)"', src).group(1)

QUERIES = [
    # Multi-roaster gatekeepers & global rankings
    "site:dayglow.coffee/collections",
    "site:eightouncecoffee.ca/collections coffee roasters",
    "site:sigmacoffee.co.uk/collections roasters",
    "site:thecoffeevine.com roasters",
    "site:roastful.com top coffee roasters",
    "site:europeancoffeetrip.com roasters awards",
    "Koffee Mameya Tokyo roasters list",
    # Practitioner consensus ("best roaster", "endgame roaster")
    "site:reddit.com/r/pourover best coffee roasters world 2025 OR 2026",
    "site:reddit.com/r/pourover top 5 favorite roasters",
    "site:reddit.com/r/pourover best Japanese coffee roasters",
    "site:reddit.com/r/pourover best Australian coffee roasters",
    "site:reddit.com/r/pourover best European coffee roasters",
    "site:reddit.com/r/pourover best Canadian US coffee roasters",
    "site:reddit.com/r/pourover best Asian Taiwan Korea coffee roasters",
    "site:reddit.com/r/pourover underrated specialty coffee roasters",
    "site:home-barista.com best light roast specialty coffee roasters",
]

results = {}
for q in QUERIES:
    req = urllib.request.Request(
        "https://google.serper.dev/search",
        json.dumps({"q": q, "num": 10}).encode(),
        {"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
    )
    res = json.loads(urllib.request.urlopen(req, timeout=15).read())
    results[q] = [
        {"title": x.get("title"), "link": x.get("link"), "snippet": x.get("snippet")}
        for x in res.get("organic", [])
    ]
    print(f"Queried: {q} -> {len(results[q])} hits")

# Also scrape live collection lists from Dayglow, Sigma Coffee UK, and Roastful if accessible
for name, url in [
    ("dayglow_collections", "https://dayglow.coffee/collections.json?limit=250"),
    ("sigma_collections", "https://sigmacoffee.co.uk/collections.json?limit=250"),
    ("eightounce_collections", "https://eightouncecoffee.ca/collections.json?limit=250"),
]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        d = json.loads(urllib.request.urlopen(req, timeout=15).read())
        cols = [c.get("title") for c in d.get("collections", [])]
        results[name] = cols
        print(f"Purveyor {name}: {len(cols)} collections")
    except Exception as e:
        print(f"Purveyor {name} error: {e}")

OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False))
print("Saved signals to", OUT)
