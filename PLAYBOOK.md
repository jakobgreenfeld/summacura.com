# SUMMA CURA — Non-Slop Product Editions Playbook

> **Mission:** Rebuild `summacura.com` from the quick Coffee Roasters mockup into an independent, zero-affiliate specimen guide to **Everyday Home, Kitchen & Personal Machines & Instruments That Still Last** (*With the Highest Care*).
> **Core Method:** Port Worth a Journey's disciplined *"one denominator, two hard gates, one Wilson number"* design—adapted for physical hardware where Day-1 unboxing reviews lie.

---

## 1. Product Thesis & Site Architecture

- **Editorial Pivot:** Pivot `summacura.com` into a multi-edition specimen guide of enduring physical instruments (appliances, cookware, cutlery, grooming, stationery).
- **Retiring the Coffee Roasters Mockup:** Keep `coffee-roasters` intact only until the Wave 1 Instrument editions are compiled, or archive/redirect `/coffee-roasters/*` via `render.yaml` once live editions ship.
- **Multi-Edition Homepage (`/`):** Showcase all published editions, flagship `N° 1` copperplate plates across categories, total buyer reviews audited across the site, and total white-label / high-failure bestsellers disqualified.
- **List Size Rule (`12–25`, never padded to `100`):** Everyone worldwide can buy `#1`, so there are not 100 great toasters or humidifiers. Each edition ranks only the `12–25` surviving models that pass all gates (`lst["size"]` set per category).
  - **Required code update:** Update `verify.py` (currently hardcoded to `list(range(1, 101))` at line 63) to validate `ranks == list(range(1, len(lst["entries"]) + 1))` and `10 <= len(lst["entries"]) <= 30` (matching `lst["size"]`).
- **Keep Separate Tracks Clean:** Never mix micro-batch bench workshops (non-Amazon artisans) with retail-distributed machines in the same Wilson denominator.

---

## 2. The Ranking Rule: Two Hard Gates + One Wilson Number

No arbitrary category weights, no press-count inflation, no star averages. Reference implementation already in repo: `tools/bench_nonslop_reviews.py`.

### Gate 1 — Single-Model Eligibility & Maker Provenance (`audit_sellers`)
1. **Single Instrument Only:** Must be the exact standalone model, currently sold new—never a 15-piece set, bundle, spare part, or accessory. Max `1` model per brand per list (or `2` if distinct mechanisms, e.g., bagged canister vs upright vacuum, explicitly stated in `eligible`).
2. **Automated Seller + USPTO Provenance Audit:**
   - Extract 3P buy-box `seller=([A-Z0-9]{10,16})` IDs across up to `3` canonical ASINs on `www.amazon.com/dp/<asin>` via `WEBSHARE_PROXY`, then fetch `https://www.amazon.com/sp?ie=UTF8&seller=<ID>` to parse `Business Name`, `Business Address`, and 2-letter ISO `seller_country`.
   - Query `site:trademarks.justia.com "<brand>"` via `SERPER_API_KEY` to extract `tm_owner` and `tm_year`.
   - **Auto-disqualify (`seller_flagged = True`) if ANY hold:**
     - `cn_hk_fba_seller`: `seller_country in ("CN", "HK")` *(Note: Taiwan `TW` e.g. `1ZPRESSO CO., LTD`, `King Grinder Co Ltd`, plus `JP`, `DE`, `FR`, `CH`, `GB`, `IT`, `US` are **not** flagged.)*
     - `cn_tech_or_pinyin_shell`: `business_name` or `tm_owner` matches unspaced Pinyin (`youxiangongsi`, `(?:shenzhen|guangzhou|yiwu|dongguan)shi`), CN FBA hubs (`Shenzhen`, `Changsha`, `Wenzhou`, `Jinhua`, `Yangjiang`, `Yiwu`, `Zhejiang`, `Guangdong`), or non-maker shell suffixes (`Network Technology`, `Biotechnology`, `Information Technology`, `E-Commerce`, `Shuaishuai Technologies`).
     - `individual_fba_trademark`: `tm_owner` matches `^[A-Z]{2,15},\s*[A-Z][A-Za-z\s-]{1,20}$` (e.g. `CHAO, YE`) filed `>= 2016`, `seller_country not in ("TW", "JP", "DE", "US", "FR", "CH", "GB")`, and zero major brick-and-mortar retail presence (`tcin is None and bb_sku is None`).
     - `dropship_or_sourcing_shell`: Registered-agent WY mail-drop (`109 E 17th St.*Cheyenne` or `30 N Gould St.*Sheridan`) OR `tm_owner` matching `Media LLC` / `Marketing LLC` / `Global Sourcing Limited` without genuine retail/manufacturing roots.
3. **Minimum Clean Sample Gate:** Require `>= 60` clean, non-promotional, single-model text reviews (`>= 100` preferred on high-volume appliances).

### Gate 2 — Physical Durability Ceiling (`failure_share`)
1. **Promo / Vine Purge First:** Drop every review flagged by regex (`Vine Customer`, `free product`, `in exchange for`, `promotional consideration`, `incentivized`, `Hey, Bullseye`, `produkttest`, `kostenlos erhalten`) or Pass 1 LLM `promo == true` before calculating denominators. Report `promo_dropped_pct`.
2. **Durability Ceiling:** Any model whose recent un-incentivized buyer reviews exceed the physical failure ceiling **cannot appear on the ranked list** and moves to the **Audited & Disqualified Bestsellers** ledger:
   - **`<= 0.18` (`18%`)** for motorized / heated appliances (vacuums, humidifiers, toasters, steam irons, hair dryers, coffee brewers)
   - **`<= 0.15` (`15%`)** for non-motorized tools & cookware (chef's knives, skillets, razors, pens/pencils)
   - Defects counted: `broke_early`, `wear_or_degradation`, `poor_performance`, `cheap_build` (`overpriced` is tracked separately, not counted as physical failure).

### The Score — 95% Wilson Lower Bound (`z = 1.96`) of Strict Enduring / Upgrade Praise
- Classifier: `anthropic/claude-haiku-4.5` via OpenRouter (`temperature=0`, batches of 20).
- **Pass 1:** 6-rung sentiment ladder (`best_ever`, `great`, `good`, `mixed`, `disappointed`, `never_again`) + experienced defect tags `p` + `promo` boolean.
- **Pass 2 (on all `best_ever` reviews):** Disambiguate `obj` and `scope`:
  - `obj == "product"`: praises actual engineering, build, performance, or durability. **Important v2 prompt refinement (from pilot):** if a buyer says *"punches above its weight / beats $300 rivals at half the price"*, classify as `"product"` (do NOT penalize giant-killers like Victorinox, Tojiro, or KINGrinder!). Classify as `"price_qualified"` *only* when price excuses mediocrity (*"flimsy, but great for $15"*).
  - `scope in ("named_upgrade", "ever_owned", "long_term")`: explicitly beats/replaces a prior owned model, calls it the best/last X they will ever own, or reports `6+` months / multi-year ownership with enduring performance (`"day_one"` unboxing hype is excluded).
- **Final Ranking:** Rank all Gate-1 + Gate-2 survivors strictly by:
  $$\text{wilson\_low}(k_{\text{strict}}, n_{\text{clean}}) = \frac{p + \frac{z^2}{2n} - z\sqrt{\frac{p(1-p)}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}, \quad p = \frac{k_{\text{strict}}}{n_{\text{clean}}}, \; z = 1.96$$

---

## 3. Verified Data Sources, API Keys & Technical Pitfalls

**Never hardcode or commit API keys.** Load at runtime from:
- `/Users/jakob/Documents/Python Projects/foundationalseo.com/.env`: `SERPER_API_KEY`, `WEBSHARE_PROXY`, `WAJ_OPENROUTER_API_KEY`, `OPENROUTER_API_KEY`, `AHREFS_KEY`
- `/Users/jakob/Documents/Python Projects/ai_sending_tool_v2/env_secrets.py`: `SCRAPERAPI_API_KEY`, `OPENAI_KEY_MAIN`

### Critical Scraping & API Pitfalls (Already Verified Live)
1. **NEVER scrape `/product-reviews/<ASIN>` HTML unauthenticated:** Amazon login-walls `/product-reviews/` globally—even ScrapingBee returns `200` empty shells (`0` reviews).
2. **Canonical ASIN Discovery:** Query Serper with `site:amazon.com <query>` (NOT `site:amazon.com/dp`, which misses `/<slug>/dp/<ASIN>` URLs). Also probe `site:amazon.de` / `site:amazon.co.jp` for European/Japanese hidden champions (*Sebo, Miele, Venta, Ritterwerk, Rowenta DE, Zojirushi, Panasonic JP*). Verify `total_ratings` via ScraperAPI `/structured/amazon/product?country_code=us` (or Webshare `/dp/` fallback) and pick the **canonical parent ASIN** with real volume, avoiding 24-review orphan 3P SKUs.
3. **Global Amazon Multi-Marketplace `/dp/<ASIN>` Harvest (`WEBSHARE_PROXY`):** Pull embedded `data-hook="review"` blocks across `www.amazon.ca`, `.de`, `.co.jp`, `.co.uk`, `.fr`, `.it`, `.es`, `.com.au`, `.com.mx`. If `< 25` reviews are returned, fall back to ScraperAPI `/structured/amazon/product` (`reviews` array).
4. **Variant-Bleed Stripping (Mandatory):** Amazon silently merges reviews across `10" Pan`, `3Qt Sauté Pan`, and `10-Piece Set` onto one parent page. Parse `data-hook="format-strip"` (and `variation` in JSON) on every Amazon review and **discard reviews written for sets, bundles, or wrong sizes/models**.
5. **Chronological Verified Retailer JSON Pagination (Target + Best Buy):**
   - **Target Redsky (`sortBy=most_recent`, `size=30`, `page=0..5`):**
     `https://r2d2.target.com/ggc/v2/summary?key=9f36aeafbe60771e321a7cc95a78140772ab3e96&hasOnlyPhotos=false&includes=reviews&page={pg}&reviewedId={TCIN}&reviewType=PRODUCT&size=30&sortBy=most_recent&verifiedOnly=false`
   - **Best Buy UGC (`sort=MOST_RECENT`, `pageSize=20`, `page=1..5`, requires `curl_cffi.requests.get(..., impersonate="chrome")`):**
     `https://www.bestbuy.com/ugc/v2/reviews?page={pg}&pageSize=20&sku={SKU}&sort=MOST_RECENT`
   - *(If an Amazon-only SKU still has `< 60` clean text reviews after multi-marketplace `/dp/` + Target + Best Buy, add deep chronological Amazon pagination via DataForSEO Merchant Amazon Reviews or Apify `junglee/amazon-reviews-scraper` before finalizing the list.)*
6. **OpenRouter Model ID:** Use `anthropic/claude-haiku-4.5` (`google/gemini-2.5-flash` returns `404` on OpenRouter).

---

## 4. Copperplate Illustration Pipeline

Reuse `tools/illustrate_100.py` for every ranked model (`N° 1` .. `N° K`):
1. Fetch 1 clean product reference photo on white/neutral background (`data/<slug>/refs/<item-slug>.png`).
2. Call OpenAI `/v1/images/edits` (`model="gpt-image-2"`, `quality="medium"`, `size="1536x1024"`, `OPENAI_KEY_MAIN`) using the 19th-century Manufactum copperplate engraving prompt (`#261B14` espresso-sepia ink on `#FFFFFF`, single isolated machine/instrument, no hands, no clutter, 3:2 landscape).
3. Run `neutralise_to_webp` to lock the paper background to `#FFFFFF` and ink to `#261B14`, resize to `<= 900x600` WebP, and write to `static/illus/<category>/<item-slug>.webp` so CSS `mix-blend-mode: multiply` blends cleanly onto `#F5F1E6` cotton rag paper.

---

## 5. Category Page & "Disqualified Bestsellers" Architecture

Every category page `/<category>/` renders two structured sections + CSV export:
1. **Ranked Specimen Ledger (`N° 1` .. `N° K`):**
   - Copperplate etching (`900x600`), Maker + Factory/HQ + Founding Year, Amazon Seller/Trademark verification status, `wilson_low` + `strict_share` (`k/n`), `failure_share` + top defect tags, 1 verbatim long-term/upgrade buyer quote, direct manufacturer URL (`?utm_source=summacura.com&utm_medium=referral` — **zero affiliate parameters**), and link to standalone SVG Seal `/badges/<category>/<slug>.svg`.
2. **Audited & Disqualified Bestsellers Ledger (`#disqualified`):**
   - Printed directly underneath the ranked list: every popular `4.3★+` Amazon/retailer bestseller audited in the same category that failed Gate 1 or Gate 2—showing its **Amazon ★ & Rating Count**, **Registered Amazon `/sp` Business Name + Country**, **USPTO Trademark Owner + Year**, **Promo/Vine % Stripped**, **Recent Physical Failure %**, and the **exact disqualification reason**.
3. **Public Audit Trail:** Downloadable `/data/<category>-scores.csv`, snapshot date, model/prompt version, and corrections email (`editorial@summacura.com`).

---

## 6. Monetization Architecture (100% Zero-Affiliate)

Keep `verify.py`'s ban on affiliate parameters (`tag=`, `aff=`, `ref=`). Monetize cleanly via `/workshops/` (and optional `/makers/` alias):
1. **Free Editorial Citation & Site Badge:** Ranked makers may embed the SVG seal on their own website or press page at no cost.
2. **Commercial Seal Licensing (*Stiftung Warentest* Model):** Using the official vector Summa Cura Copperplate Seal (`N° 1 · Audited Buyer Failure Rate <X%`) in **Amazon A+ Content images, paid Meta/Google ad creatives, retail packaging, or point-of-sale displays** requires a flat annual license (€1,500–€5,000/yr), offered strictly **after** publication with zero influence on scores.
3. **20 × 20 cm Brushed Brass Showroom Plaque (€190)** for physical showrooms/workshops.
4. **The 2027 Summa Cura Print Compendium** (400-page illustrated object ledger via LuaLaTeX + Gelato, zero ads, zero affiliate links) pitched in the site footer and bottom of every list.

---

## 7. Wave 1 Launch Queue (Live Ahrefs Demand & Candidate Pools)

Build and publish in this exact order:

1. **Vacuum Cleaners** (`/vacuum-cleaners/` — `best vacuum cleaner`: `97,000/mo` global, `58,000/mo` US, `KD 6`, target **Top 15–20** of ~35 audited)
   - *Makers/Craft candidates:* **Miele** (Complete C3, Classic C1, Blizzard CX1), **Sebo** (Felix, Airbelt K3, E3), **Numatic** (Henry HVR160), **Riccar** (Prima/Tandem Air), **Kenmore** (600 Series / Elite)
   - *Mainstream & Slop traps to audit:* Dyson (V15, Gen5, Ball Animal 3), Shark (Stratos, Navigator NV352), Bissell (Zing, CleanView), LG CordZero, Tineco, Levoit LVAC-200, INSE, VACTIDY, PRETTYCARE
2. **Humidifiers** (`/humidifiers/` — `best humidifier`: `28,000/mo` global, `23,000/mo` US, `KD 7`, target **Top 12–15** of ~30 audited)
   - *Makers/Craft candidates:* **Venta** (LW25, LW45 Airwasher DE), **Carepod** (One, Cube Stainless), **Zojirushi** (EE-DCC50 / EE-RR Steam JP), **Vornado** (Evap40, Evap2), **Stadler Form** (Oskar, Karl CH), **Boneco** (CH), **Canopy** (Bedside, Large), **Miro**
   - *Mainstream & Slop traps to audit:* Levoit (Classic 300S, LV600S), Dreo, Honeywell HCM350, Vicks Warm Mist, Homedics, Pure Enrichment MistAire, raydrop / GENIANI / Everlasting Comfort FBA clones
3. **Toasters** (`/toasters/` — `best toaster`: `23,000/mo` global, `15,000/mo` US, `KD 12`, target **Top 15** of ~30 audited)
   - *Makers/Craft candidates:* **Dualit** (Classic 2-Slice, 4-Slice UK), **Ritterwerk** (Volcano 5 DE), **Panasonic** (FlashXpress NB-G110P JP), **Balmuda** (The Toaster JP), **Breville** (Die-Cast, A Bit More), **Zwilling** (Enfinigy), **Smeg**, **KitchenAid** (Pro Line)
   - *Mainstream & Slop traps to audit:* Cuisinart CPT-180/CPT-122, Oster, Black+Decker, Bella, Mueller Austria, Keenstone / WHALL / REDMOND FBA touchscreen clones
4. **Steam Irons** (`/steam-irons/` — `best steam iron`: `11,000/mo` global, `2,600/mo` US, `KD 0`, target **Top 12–15** of ~25 audited)
   - *Makers/Craft candidates:* **Rowenta** (DW8080, DW9280, DG8624 Made-in-Germany DE), **Laurastar** (Lift CH), **Reliable** (Velocity 270IR), **Oliso** (TG1600 ProPlus), **Braun** (TexStyle 7/9), **Panasonic** (NI-WL600 Cordless JP), **Philips** (Azur)
   - *Mainstream & Slop traps to audit:* CHI, Sunbeam, Black+Decker Classic, PurSteam, BEAUTURAL, Sundu / Rowenta CN-clones

**Fast-Follow Queue (Editions 5–10):**
- **8-Inch Chef's Knives** (`/chefs-knives/` — `10,000/mo`, `KD 4` — already `0.917` AUC in pilot; expand `US + DE + JP`)
- **Uncoated Carbon Steel & Cast Iron Skillets** (`/uncoated-skillets/` — `16,700/mo`, `KD 3–12`)
- **Hair Dryers** (`/hair-dryers/` — `45,000/mo`, `KD 4`)
- **Drip Coffee Makers & Electric Kettles** (`/drip-coffee-makers/`, `/electric-kettles/` — `34,000/mo`, `KD 9–11`)
- **Mechanical Pencils & Fountain Pens** (`/mechanical-pencils/`, `/fountain-pens/` — `28,500/mo`, `KD 3–6`)
- **Safety Razors** (`/safety-razors/` — `8,200/mo`, `KD 1`)

---

## 8. `verify.py` Guardrails & Shipping Workflow

- **Banned Copy Terms (`verify.py` scans every `.html` under `dist/`):**
  Never emit `"SummaCura"` (always two words: `"Summa Cura"`), `"Upgrade Graph"`, `"Upgrade Terminal"`, `"MMXXVI"`, `"Back of the Drawer"`, `"Bradley-Terry"`, `"Enshittification"`, `"enshittification"`, `"Non-Pay-to-Play"`, `"NON-PAY-TO-PLAY"`, `"Yasakagama"`, `"Closed Workshops"`, `"dead recommendation"`, `"Past Masters"`, `"Leading Across"`, `"independent independent"`, `"never mixing"`, `"TOP 60"`, or `"With the honest catch"`—**including inside verbatim customer review quotes** (run `sanitize_quote()` on every quote before rendering).
- **Mandatory Pre-Push Check:**
  ```bash
  python3 build.py && python3 verify.py
  ```
- **Gitignore:** Keep `data/*/raw_cache/`, `data/*/illus_raw/`, `data/*/refs/`, and `dist/` out of git. Commit structured outputs (`data/`, `static/illus/`, `build.py`, `verify.py`, `tools/`) cleanly and `git push origin main` (auto-deploys static site on Render).
