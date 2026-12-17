# SUMMA CURA - Unranked Artisan Distinction Playbook

> **Thesis:** Recognize independent workshops and single-crop growers who commit their working lives to one material or one tool without hedging into lifestyle merchandise, co-packers, or conglomerate rollups.

---

## 1. Editorial Model: Unranked Distinction, Two Wings

Summa Cura works like *summa cum laude*: inclusion itself is the honor, with zero numeric rankings (`N° 1..N`), zero country quotas, and zero category padding. Every laureate is filed under one of two wings:

1. **The Larder (`/larder/`):** Growers, brewers, salters, millers, and roasters devoting an entire house to one harvest, vat, or crop (for example *Papa dei Boschi*, *Pastificio Faella*, *Oka Naosaburo Shoten*, *Acetaia San Giacomo*, *Tim Wendelboe*).
2. **The Workshop (`/workshop/`):** Forges, potteries, brushmakers, wire-weavers, mills, and toolworks making enduring working instruments in one material (for example *Yamachiku*, *Ernest Wright*, *Tajika Haruo Ironworks*, *Nagatani-en*, *Sensenwerk Schröckenfux*, *Lie-Nielsen Toolworks*).

---

## 2. The Four No-Hedging Requirements

1. **One material or one craft:** The workshop exists to do one thing all the way down.
2. **Small, disciplined catalog:** At least 90% of output belongs to that single craft. Any house expanding into hoodies, tote bags, scented candles, gift hampers, or broad lifestyle merchandise is excluded.
3. **Hands on the work:** The founder, family, or independent workshop owns and runs its own orchard, vat room, kiln, loom, or forge. Toll manufacturing, white-label co-packing, and conglomerate or private-equity ownership disqualify a candidate.
4. **Obtainable flagship object (Konigsprodukt):** Every laureate makes one clear flagship product whose ingredients or materials make no concessions, sold at an honest price directly or through named specialist stockists.

---

## 3. Sourcing Recipe: Scout the Scouts (`tools/scout_artisans.py`)

Open-web product searches return SEO-heavy DTC brands and Amazon private labels. Instead, Summa Cura inverts the discovery graph:

1. **Harvest Field-Scout Rosters (`--harvest`):** Pull producer rosters from specialist human scouts and craft importers (`The Japanese Pantry`, `Gustiamo`, `Maître Philippe & Filles`, `Dinses Culinarium`, `Bernal Cutlery`, `Toiro Kitchen`, `Rikumo`, `Labour and Wait`, `Manufactum` Manufaktur credits) into `data/raw_cache/scout_rosters.json` and track cross-scout co-citations.
2. **Audit the Maker's Own Domain (`--audit`):** Verify HTTP liveness, inspect the workshop's live catalog footprint (`/products.json`, `/sitemap.xml`, homepage copy), flag hedging terms (`hoodie`, `tote bag`, `scented candle`, `merch`, `gift hamper`), and confirm live direct + stockist URLs and prices before adding an entry to `data/laureates.json`.

---

## 4. Images (`tools/generate_plates.py`)

Every laureate gets one original black-and-white object study of its flagship, generated from text alone with `gpt-image-2` (no reference photos, so nothing is derived from anyone else's pictures). `data/objects.json` describes each flagship object.

1. The look is a deadpan large-format still life (Irving Penn, Bernd and Hilla Becher): one object, dead centre, straight-on, plain pale grey backdrop, flat daylight, sharp throughout. No hands, no people, no props, no mood lighting, no sepia, no text, labels or logos.
2. Run `python3 tools/generate_plates.py` (missing only) or `--redo <slug>`; raw PNGs land in `data/raw_cache/gen/`.
3. The same run crops to 4:5, tones to ink `#16120E` and paper `#ECE9E2` with grain, and writes `static/photos/<slug>.webp` at 1200x1500. Look at every result and regenerate any object that is the wrong shape or carries text.
4. Never use third-party photographs (maker sites, press, shops): they are copyrighted.

## 5. Zero-Affiliate Economics (`/workshops/`)

`verify.py` bans affiliate parameters (`tag=`, `aff=`, `ref=`, etc.) across every outbound URL.

1. **Free Website Citation & SVG Seal:** Every laureate may embed its `/badges/<slug>.svg` seal on its own website or press page at no cost.
2. **Commercial Seal Licensing:** Displaying the official Summa Cura seal on retail packaging, print catalogs, paid ads, or point-of-sale displays requires an annual licence (€1,500 to €5,000), offered strictly after publication.
3. **Brushed Brass Showroom Plaque (€190):** 20 x 20 cm engraved brass plaque for physical workshops and tasting rooms (`editorial@summacura.com`).
