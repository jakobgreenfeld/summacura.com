# summacura.com — SUMMA CURA

Static Manufactum-style Specimen Ledger & Monochrome Copperplate Guide for **SUMMA CURA** (*With the Highest Care*). Deployed on Render Static Sites (`python3 build.py`, publish directory: `dist`).

## Structure

- `data/lists.json` — Inaugural 2026/27 edition: **The World’s 100 Best Specialty Coffee Roasters** (`100` verified independent roasteries across `28` countries, each anchored by its signature seasonal lot, origin, and shipping ledger).
- `static/illus/coffee-roasters/*.webp` — `100` monochrome espresso-sepia copperplate etchings drawn from each workshop’s real coffee packaging and paper-normalised for seamless CSS `multiply` blending onto `#F5F1E6` cotton rag paper.
- `build.py` — Zero-dependency Python 3 compiler rendering `/`, `/coffee-roasters/`, `100` workshop pages (`/coffee-roasters/<slug>/`), `100` standalone vector workshop seals (`/badges/coffee-roasters/<slug>.svg`), `/workshops/`, `/lists/`, `/eligibility/`, `/about/`, `/llms.txt`, `sitemap.xml`, `robots.txt`, and `favicon.svg` into `./dist`.
- `verify.py` — Validates contiguous `1..100` ranks, all `100` `.webp` copperplate etchings, all `100` `.svg` seals, internal `href`/`src` links across every HTML page, XML/SVG syntax, and banned-slop copy rules.
- `tools/` — Empirical multi-roaster purveyor sweep, HTTP liveness + storefront probe, copperplate etching pipeline (`illustrate_100.py`), and dataset compiler (`compile_roasters_data.py`).

## Commands

```bash
python3 build.py && python3 verify.py
```
