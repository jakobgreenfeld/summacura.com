# summacura.com - SUMMA CURA

Static specimen ledger and monochrome copperplate guide for **SUMMA CURA** (*With the Highest Care*), an unranked craft distinction recognizing independent single-craft workshops and single-crop food producers. Deployed on Render Static Sites (`python3 build.py`, publish directory: `dist`).

## Structure

- `data/laureates.json` - Verified unranked laureates across two wings: **The Larder** (12 food and drink producers) and **The Workshop** (12 tool, cutlery, clay, brush, copper, and linen workshops).
- `static/illus/laureates/*.webp` - Monochrome espresso-sepia (`#261B14`) copperplate etchings of each laureate's flagship object on pure white (`#FFFFFF`) margins for CSS `multiply` blending onto `#F5F1E6` cotton rag paper.
- `build.py` - Python 3 standard-library compiler rendering `/`, `/larder/`, `/workshop/`, `/laureates/<slug>/`, `/badges/<slug>.svg`, `/criteria/`, `/workshops/`, `/about/`, `/llms.txt`, `sitemap.xml`, `robots.txt`, and `favicon.svg` into `./dist`.
- `verify.py` - Validates laureate schema, all `.webp` copperplate plates, all `.svg` seals, internal `href`/`src` links across every HTML page, XML/SVG syntax, zero affiliate params, and banned copy rules (including zero em/en dashes and zero rank badges).
- `tools/` - Field-scout roster harvester and maker-domain auditor (`scout_artisans.py`), plus copperplate etching generator (`illustrate_laureates.py`).

## Commands

```bash
python3 build.py && python3 verify.py
```
