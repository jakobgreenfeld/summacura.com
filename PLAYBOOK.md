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

## 4. Photographs (`tools/photograph_laureates.py`)

Every laureate is shown with a real photograph of its maker, workshop or flagship object, never a generated image. `data/photos.json` records each picture's source image URL, the page it came from (credited under the photo as "Photograph: <domain>"), and its crop focus.

1. Find candidates with Serper Images, querying the house name with its town and craft, and the native-script name for Japanese houses. Prefer, in order: the maker at work or in portrait, the workshop itself, then the flagship object.
2. Keep only pictures whose source page is about that house (the maker's own site, a stockist's producer page, or a press feature naming it).
3. Run `python3 tools/photograph_laureates.py [slug ...]`: it crops to 4:5 around `focus` (or, with `fit`, places a product shot whole on its own ground), converts to a black-and-white print with grain in ink `#16120E` and paper `#ECE9E2`, and writes `static/photos/<slug>.webp` at 1200x1500. Originals are cached in `data/raw_cache/photos/`.

## 5. Zero-Affiliate Economics (`/workshops/`)

`verify.py` bans affiliate parameters (`tag=`, `aff=`, `ref=`, etc.) across every outbound URL.

1. **Free Website Citation & SVG Seal:** Every laureate may embed its `/badges/<slug>.svg` seal on its own website or press page at no cost.
2. **Commercial Seal Licensing:** Displaying the official Summa Cura seal on retail packaging, print catalogs, paid ads, or point-of-sale displays requires an annual licence (€1,500 to €5,000), offered strictly after publication.
3. **Brushed Brass Showroom Plaque (€190):** 20 x 20 cm engraved brass plaque for physical workshops and tasting rooms (`editorial@summacura.com`).
