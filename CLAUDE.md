# CLAUDE.md - SUMMA CURA (`summacura.com`)

Read **`PLAYBOOK.md`** before planning or modifying code. It specifies the unranked **Summa Cura** craft distinction, field-scout sourcing, No-Hedging audit rules, and image pipeline.

## Key Files
- `PLAYBOOK.md` - Editorial thesis, four No-Hedging criteria, field-scout discovery recipe, image pipeline, and seal licensing model.
- `data/laureates.json` - Verified unranked laureates across two wings (`larder` and `workshop`).
- `tools/scout_artisans.py` - Field-scout roster harvester (`--harvest`) and live maker-domain / stockist auditor (`--audit`).
- `tools/generate_plates.py` + `data/objects.json` - Original black-and-white object studies of each flagship (gpt-image-2, text-only prompts, deadpan Penn/Becher still life on grey, no hands, no text) printed to 4:5 in `static/photos/`. Never use third-party photographs: they are copyrighted.
- `build.py` & `verify.py` - Zero-dependency Python 3 stdlib compiler (`./dist`) and strict HTML/SVG/link/banned-term verifier.
- `render.yaml` - Render Static Site config (`python3 build.py`, publish `./dist`).

## Rules & Guardrails
1. **Secrets:** Never hardcode or commit API keys. Read `SERPER_API_KEY` from `~/Documents/Python Projects/foundationalseo.com/.env` and `OPENAI_KEY_MAIN` from `~/Documents/Python Projects/ai_sending_tool_v2/env_secrets.py`.
2. **Unranked Only:** Summa Cura is an unranked distinction modeled on *summa cum laude*. Never reintroduce rank numbers (`N° 1`), category quotas, or padded Top-100 lists.
3. **Zero Em/En Dashes & Zero Affiliate Params:** Keep `\u2014`, `\u2013`, and affiliate URL parameters out of all copy, data, code, and generated HTML/SVG files.
4. **Never Commit Raw Caches:** Keep `data/raw_cache/`, `data/**/illus_raw/`, `data/**/refs/`, and `dist/` gitignored.
5. **Always Verify Before Pushing:** Run `python3 build.py && python3 verify.py` and confirm exit code `0`.
6. **Deploy:** Render auto-deploys on `git push origin main`.

## Design system (poster style, 2026-12-17)
Modeled on an editorial architect poster: grey card paper `#DEDBD5` with grain, ink `#16120E`, EB Garamond roman with italic emphasis, Inter Tight only for the giant fitted display word (`giant_html`). Everything sits on one vertical axis at 50% (`.axis`). No colour accents, boxes, buttons, caps labels or eyebrows. Each laureate needs `mark` (the italic word in its name, also the giant word); `native` holds verified native-script names; `*phrase*` in `desc` renders as italics.
