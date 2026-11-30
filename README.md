# summacura.com — SUMMA CURA

Static broadsheet & Guild Hallmark site for **SUMMA CURA** (*With the Highest Care*). Deployed on Render Static Sites (`python3 build.py`, publish directory: `dist`).

## Structure

- `data/lists.json` — 4 single-discipline ranked editions (`watchmakers`, `shoemakers`, `coffee-roasters`, `literary-presses`), 15 verified independent makers per list.
- `build.py` — Zero-dependency Python 3 compiler rendering `/`, `/lists/`, `/eligibility/`, `/about/`, list pages, maker pages, `sitemap.xml`, `robots.txt`, and `favicon.svg` into `./dist`.
- `verify.py` — Validates ranks, links, XML/SVG syntax, copy rules, and zero affiliate parameters.

## Commands

```bash
python3 build.py && python3 verify.py
```
