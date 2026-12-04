# CLAUDE.md — SUMMA CURA (`summacura.com`)

Read **`PLAYBOOK.md`** in full before planning or modifying code—it is the authoritative spec for pivoting `summacura.com` into a zero-affiliate specimen guide to enduring home, kitchen, and personal instruments.

## Key Files
- `PLAYBOOK.md` — Product thesis, 2-gate + Wilson ranking formula, verified scraping pitfalls, copperplate pipeline, monetization, and Wave 1 launch queue (`vacuum-cleaners`, `humidifiers`, `toasters`, `steam-irons`).
- `tools/bench_nonslop_reviews.py` — Working reference implementation of Serper discovery, Webshare multi-marketplace `/dp/` + Target Redsky + Best Buy UGC review harvesting, Amazon `/sp` seller-address + USPTO/Justia trademark provenance gate, and 2-pass `anthropic/claude-haiku-4.5` classification + Wilson scoring.
- `tools/illustrate_100.py` — Copperplate etching generator (`gpt-image-2` + `neutralise_to_webp` for `#261B14` ink on `#FFFFFF` blended onto `#F5F1E6`).
- `build.py` & `verify.py` — Static site compiler (`./dist`) and strict HTML/SVG/link/banned-term verifier.
- `render.yaml` — Render Static Site config (`python3 build.py`, publish `./dist`).

## Rules & Guardrails
1. **Secrets:** Never hardcode or commit API keys. Read `SERPER_API_KEY`, `WEBSHARE_PROXY`, `WAJ_OPENROUTER_API_KEY`, `OPENROUTER_API_KEY`, `AHREFS_KEY` from `~/Documents/Python Projects/foundationalseo.com/.env` and `SCRAPERAPI_API_KEY`, `OPENAI_KEY_MAIN` from `~/Documents/Python Projects/ai_sending_tool_v2/env_secrets.py`.
2. **Do Not Scrape `/product-reviews/` HTML:** Amazon login-walls it globally. Use global `/dp/` across marketplaces, Target Redsky JSON, and Best Buy UGC (`curl_cffi`), and strip variant-bleed via `format-strip`.
3. **Never Commit Raw Caches:** Keep `raw_cache/`, `illus_raw/`, `refs/`, and `dist/` gitignored.
4. **Always Verify Before Pushing:** Run `python3 build.py && python3 verify.py` and confirm exit code `0` (watch `BANNED_TERMS` in `verify.py`, e.g., always write `Summa Cura` with a space, never `SummaCura`).
5. **Deploy:** Render auto-deploys on `git push origin main`.
