#!/usr/bin/env python3
"""
SUMMA CURA (summacura.com) - Unranked Artisan Specimen Ledger & Copperplate Compiler.
Compiles data/laureates.json + static/illus/laureates/ into ./dist using Python 3 stdlib only.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "laureates.json"
STATIC_ILLUS = ROOT / "static" / "illus" / "laureates"
DIST = ROOT / "dist"
SITE_URL = "https://summacura.com"
TODAY = date.today().isoformat()

WING_META = {
    "larder": {
        "slug": "larder",
        "title": "The Larder",
        "eyebrow": "Single-Origin Food & Drink",
        "lead": "Twelve growers, brewers, salters, millers, and roasters who devote an entire house to one harvest, vat, or crop.",
    },
    "workshop": {
        "slug": "workshop",
        "title": "The Workshop",
        "eyebrow": "Tools, Cutlery, Clay & Linen",
        "lead": "Twelve forges, potteries, brushmakers, mills, and toolworks making enduring working instruments in one material.",
    },
}

COUNTRY_SHORT = {
    "United Kingdom": "UK",
    "United States": "USA",
}


def esc(val: str) -> str:
    return html.escape(str(val), quote=True)


def slugify(text: str) -> str:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "item"


def ref_url(url: str) -> str:
    """Tag outbound maker and stockist links cleanly so workshops see Summa Cura referrals."""
    parts = urlsplit(url)
    if "utm_source=" in parts.query:
        return url
    q = parts.query + ("&" if parts.query else "") + "utm_source=summacura.com&utm_medium=referral"
    return urlunsplit(parts._replace(query=q))


def standalone_badge_svg(entry: dict, season: str) -> str:
    """Self-contained unranked Summa Cura Laureate SVG seal."""
    arc = entry["short_arc"].upper()
    n_arc = len(arc)
    if n_arc <= 14:
        top_fs, top_ls = 9.6, 1.8
    elif n_arc <= 19:
        top_fs, top_ls = 8.8, 1.3
    else:
        top_fs, top_ls = 8.0, 0.9

    country_lbl = COUNTRY_SHORT.get(entry["country"], entry["country"]).upper()
    bot_label = f"LAUREATE · {season} · {country_lbl}"
    if len(bot_label) > 28:
        bot_label = f"LAUREATE · {season}"
    bot_fs = 9.2 if len(bot_label) <= 24 else 8.4
    bot_ls = 1.6 if len(bot_label) <= 24 else 1.2

    founded = entry["founded"].upper()
    founded_fs = 9.5 if len(founded) <= 12 else 8.2
    title_label = esc(f"{entry['name']} · Summa Cura Laureate ({season})")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" width="200" height="200" role="img" aria-label="{title_label}">
  <title>{title_label}</title>
  <defs>
    <path id="topArc" d="M 35 120 A 85 85 0 0 1 205 120"/>
    <path id="botArc" d="M 29 120 A 91 91 0 0 0 211 120"/>
  </defs>
  <circle cx="120" cy="120" r="115" fill="#F5F1E6" stroke="#1C1916" stroke-width="2"/>
  <circle cx="120" cy="120" r="109" fill="none" stroke="#8E2F1B" stroke-width="0.9"/>
  <circle cx="120" cy="120" r="71" fill="none" stroke="#1C1916" stroke-width="1"/>
  <circle cx="120" cy="120" r="66.5" fill="none" stroke="#8E2F1B" stroke-width="0.8" stroke-dasharray="1.5 3.5"/>
  <text font-family="Georgia, 'Times New Roman', serif" font-size="{top_fs}" font-weight="600" letter-spacing="{top_ls}" fill="#1C1916">
    <textPath href="#topArc" startOffset="50%" text-anchor="middle">{esc(arc)}</textPath>
  </text>
  <text font-family="Georgia, 'Times New Roman', serif" font-size="{bot_fs}" font-weight="600" letter-spacing="{bot_ls}" fill="#8E2F1B">
    <textPath href="#botArc" startOffset="50%" text-anchor="middle">{esc(bot_label)}</textPath>
  </text>
  <text x="32" y="123" text-anchor="middle" font-family="Georgia, serif" font-size="9" fill="#8E2F1B">❖</text>
  <text x="208" y="123" text-anchor="middle" font-family="Georgia, serif" font-size="9" fill="#8E2F1B">❖</text>
  <text x="120" y="88" text-anchor="middle" font-family="Georgia, serif" font-size="11" fill="#8E2F1B">❖</text>
  <text x="120" y="114" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="21" font-weight="500" letter-spacing="2.4" fill="#1C1916">SUMMA</text>
  <text x="120" y="136" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="21" font-weight="500" letter-spacing="2.8" fill="#1C1916">CURA</text>
  <line x1="94" y1="145" x2="146" y2="145" stroke="#8E2F1B" stroke-width="0.9"/>
  <text x="120" y="161" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="{founded_fs}" font-weight="600" letter-spacing="1.4" fill="#8E2F1B">{esc(founded)}</text>
</svg>
"""


SITE_CSS = """
/* SUMMA CURA - Unranked Artisan Specimen Ledger & Copperplate Guide
   Unbleached cotton rag paper (#F5F1E6), iron-gall ink (#1C1916), Venetian oxblood (#8E2F1B).
   Fixed warm paper tone guarantees seamless mix-blend-mode: multiply across every plate. */
:root {
  --bg: #F5F1E6;
  --ink: #1C1916;
  --muted: #655E54;
  --rule: #D8CFC0;
  --accent: #8E2F1B;
  --panel: rgba(28, 25, 22, 0.036);
  --serif: "EB Garamond", Baskerville, "Iowan Old Style", Georgia, serif;
  --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --pad: clamp(18px, 4vw, 48px);
  --max: 1180px;
}

* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; color-scheme: light; }
body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  color: var(--ink);
  font: 400 19px/1.5 var(--serif);
  -webkit-font-smoothing: antialiased;
  font-feature-settings: "kern" 1, "liga" 1;
}
a { color: inherit; text-decoration: none; }
h1, h2, h3, h4, p, ol, ul, dl, dd, figure { margin: 0; padding: 0; }
ol, ul { list-style: none; }

.wrap, .mast, .bottom {
  width: 100%;
  max-width: calc(var(--max) + 2 * var(--pad));
  margin: 0 auto;
  padding: 0 var(--pad);
}

/* Masthead */
.mast-in {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 14px 24px;
  padding: 24px 0 18px;
  border-bottom: 1px solid var(--rule);
}
.wordmark {
  font-family: var(--serif);
  font-size: 23px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
}
.wordmark .fleuron { color: var(--accent); margin-right: 8px; }
.mast-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 18px 24px;
  font: 500 11.5px/1 var(--sans);
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
}
.mast-nav a:hover, .mast-nav a.active { color: var(--ink); }
.mast-nav a.active { border-bottom: 1px solid var(--ink); padding-bottom: 3px; }

/* Eyebrows & Micro-Caps */
.eyebrow {
  font: 500 11px/1.3 var(--sans);
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--accent);
}
.caps {
  font: 500 11px/1.3 var(--sans);
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
}

/* Seamless Copperplate Etching Multiply Blend */
.art-plate {
  width: 100%;
  height: auto;
  aspect-ratio: 3 / 2;
  object-fit: contain;
  display: block;
  mix-blend-mode: multiply;
}

/* Home & Wing Heroes */
.home-lead-band {
  padding: clamp(32px, 5vw, 52px) 0 36px;
  border-bottom: 2px solid var(--ink);
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(300px, 0.85fr);
  gap: 32px 48px;
  align-items: center;
}
.home-lead-band h1 {
  margin-top: 12px;
  font-size: clamp(36px, 4.8vw, 58px);
  font-weight: 500;
  line-height: 1.03;
  letter-spacing: -.018em;
  font-variant-numeric: lining-nums;
}
.home-lead-band p.lead {
  margin-top: 16px;
  font-size: 20px;
  line-height: 1.48;
  color: var(--muted);
  max-width: 52ch;
}
.cta-row {
  margin-top: 24px;
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  align-items: center;
}
.btn-ink {
  display: inline-block;
  padding: 12px 24px;
  background: var(--ink);
  color: var(--bg);
  border: 1px solid var(--ink);
  font: 500 11.5px/1 var(--sans);
  letter-spacing: .13em;
  text-transform: uppercase;
  cursor: pointer;
}
.btn-ink:hover { opacity: .9; }
.btn-ink.ghost { background: transparent; color: var(--ink); }
.btn-ink.ghost:hover { background: var(--ink); color: var(--bg); }

.list-hero {
  padding: clamp(34px, 5vw, 54px) 0 34px;
  border-bottom: 2px solid var(--ink);
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 28px 40px;
  align-items: end;
}
.list-hero h1 {
  margin-top: 12px;
  font-family: var(--serif);
  font-variant-numeric: lining-nums;
  font-size: clamp(36px, 5vw, 60px);
  font-weight: 500;
  line-height: 1.02;
  letter-spacing: -.018em;
  max-width: 18ch;
}
.list-hero .lead {
  margin-top: 16px;
  font-size: clamp(18.5px, 2vw, 21px);
  line-height: 1.46;
  color: var(--muted);
  max-width: 56ch;
}
.hero-stats {
  display: flex;
  gap: 24px;
  text-align: right;
}
.hero-stats div {
  border-left: 1px solid var(--rule);
  padding-left: 20px;
}
.hero-stats b {
  display: block;
  font-family: var(--serif);
  font-variant-numeric: lining-nums;
  font-size: 36px;
  font-weight: 500;
  line-height: 1;
}
.hero-stats span {
  display: block;
  margin-top: 4px;
  font: 500 10.5px/1.3 var(--sans);
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
}

/* Search Band & Filters */
.search-band {
  margin-top: 34px;
  padding: 18px 22px;
  background: var(--panel);
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px 28px;
}
.find-box { position: relative; flex: 1; min-width: 260px; }
.find-box input {
  width: 100%;
  padding: 10px 14px;
  background: rgba(255,255,255,0.65);
  border: 1px solid var(--rule);
  font: 400 18px/1.2 var(--serif);
  color: var(--ink);
}
.find-box input:focus { outline: none; border-color: var(--ink); background: #fff; }
.find-results {
  display: none;
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  z-index: 50;
  background: var(--bg);
  border: 1px solid var(--ink);
  box-shadow: 0 10px 28px rgba(28, 25, 22, 0.14);
}
.find-results a {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--rule);
  font-size: 17px;
}
.find-results a:hover { background: var(--panel); }
.find-results small {
  font: 400 10.5px/1 var(--mono);
  color: var(--muted);
  text-transform: uppercase;
}

.controls-bar {
  padding: 16px 0;
  border-bottom: 1px solid var(--rule);
  display: grid;
  gap: 12px;
}
.filter-group {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px 16px;
}
.filter-label {
  font: 500 10px/1 var(--mono);
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
  min-width: 72px;
}
.filter-btn {
  background: none;
  border: 0;
  padding: 2px 0;
  font: 500 11.5px/1.3 var(--sans);
  letter-spacing: .08em;
  text-transform: uppercase;
  color: var(--muted);
  cursor: pointer;
}
.filter-btn:hover { color: var(--ink); }
.filter-btn.active {
  color: var(--ink);
  border-bottom: 1.5px solid var(--accent);
}
.filter-btn i { font-style: normal; opacity: .65; font-weight: 400; }

.toolbar-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px 24px;
  padding-top: 4px;
}
.inline-search {
  flex: 1;
  min-width: 240px;
  max-width: 400px;
  background: rgba(255, 255, 255, 0.45);
  border: 1px solid var(--rule);
  padding: 8px 12px;
  font: 400 15px/1.2 var(--serif);
  color: var(--ink);
}
.inline-search:focus { outline: none; border-color: var(--ink); background: rgba(255, 255, 255, 0.75); }

/* Specimen Ledger Row */
.ledger-row {
  display: grid;
  grid-template-columns: 78px minmax(0, 1.15fr) minmax(280px, 0.92fr);
  gap: 28px 34px;
  padding: 36px 0;
  border-bottom: 1px solid var(--rule);
  align-items: start;
}
.ledger-row > div:last-child { align-self: center; }

.seal-stamp {
  text-align: center;
  align-self: start;
  padding-top: 6px;
}
.seal-stamp .sc-fleur {
  font-size: 16px;
  line-height: 1;
  color: var(--accent);
  display: block;
}
.seal-stamp .sc-word {
  font: 500 10px/1.25 var(--mono);
  letter-spacing: .16em;
  color: var(--ink);
  display: block;
  margin-top: 6px;
}
.seal-stamp .sc-rule {
  width: 28px;
  height: 1px;
  background: var(--rule);
  margin: 7px auto 6px;
}
.seal-stamp .sc-yr {
  font: 400 9.5px/1 var(--mono);
  color: var(--muted);
  letter-spacing: .08em;
}

.row-main h2 {
  font-family: var(--serif);
  font-size: clamp(27px, 2.9vw, 37px);
  font-weight: 500;
  line-height: 1.07;
  letter-spacing: -.012em;
}
.row-main h2 a:hover {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 4px;
}
.row-sub {
  margin-top: 5px;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px 14px;
}
.row-place {
  font-style: italic;
  font-size: 18px;
  color: var(--muted);
}
.honour-tag {
  font: 500 10px/1 var(--mono);
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--accent);
}
.scope-line {
  margin-top: 6px;
  font: 500 10.5px/1.3 var(--mono);
  letter-spacing: .06em;
  text-transform: uppercase;
  color: var(--muted);
}
.row-desc {
  margin-top: 12px;
  font-size: 19px;
  line-height: 1.5;
  max-width: 58ch;
}
.sig-box {
  margin-top: 18px;
  padding: 13px 16px;
  background: var(--panel);
  border-left: 2px solid var(--accent);
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px 18px;
}
.sig-box dt {
  font: 500 9.5px/1.2 var(--mono);
  text-transform: uppercase;
  letter-spacing: .1em;
  color: var(--muted);
}
.sig-box dd {
  margin-top: 3px;
  font-size: 16.5px;
  line-height: 1.28;
  font-weight: 500;
}
.row-foot {
  margin-top: 14px;
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  font: 500 11px/1 var(--sans);
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.row-foot a { border-bottom: 1px solid var(--rule); padding-bottom: 2px; }
.row-foot a:hover { color: var(--ink); border-color: var(--ink); }

.sec-bar {
  margin-top: 48px;
  padding-top: 12px;
  border-top: 2px solid var(--ink);
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 12px;
}

.specimen-grid, .neighbor-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 24px 22px;
  padding-top: 22px;
}
.spec-card {
  display: flex;
  flex-direction: column;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--rule);
}
.spec-card-top {
  display: flex;
  justify-content: space-between;
  font: 500 10px/1 var(--mono);
  letter-spacing: .09em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 8px;
}
.spec-card-top b { color: var(--accent); font-weight: 500; }
.spec-card h3 {
  margin-top: 10px;
  font-size: 22px;
  font-weight: 500;
  line-height: 1.12;
}
.spec-card h3 a:hover { text-decoration: underline; text-underline-offset: 3px; }
.spec-card .sc-place {
  font-style: italic;
  font-size: 16px;
  color: var(--muted);
  margin-top: 2px;
}

.doors {
  margin-top: 56px;
  border-top: 2px solid var(--ink);
  border-bottom: 1px solid var(--rule);
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.doors a {
  padding: 22px 24px;
  border-left: 1px solid var(--rule);
  display: block;
}
.doors a:first-child { border-left: 0; padding-left: 0; }
.doors b {
  display: block;
  font: 600 11px/1.3 var(--sans);
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--accent);
}
.doors span {
  display: block;
  margin-top: 6px;
  font-size: 18px;
  line-height: 1.38;
}

/* Single Laureate Monograph Page */
.entry-hero {
  padding: clamp(34px, 5vw, 54px) 0 38px;
  border-bottom: 2px solid var(--ink);
  display: grid;
  grid-template-columns: minmax(0, 1.08fr) minmax(300px, 0.92fr);
  gap: 32px 44px;
  align-items: center;
}
.entry-hero h1 {
  margin-top: 10px;
  font-size: clamp(38px, 5vw, 60px);
  font-weight: 500;
  line-height: 1.02;
  letter-spacing: -.018em;
}
.spec-ledger {
  margin-top: 32px;
  max-width: 760px;
  border-top: 1px solid var(--rule);
}
.spec-ledger div {
  display: grid;
  grid-template-columns: 185px 1fr;
  gap: 18px;
  padding: 13px 0;
  border-bottom: 1px solid var(--rule);
  align-items: baseline;
}
.spec-ledger dt {
  font: 500 10.5px/1.2 var(--mono);
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--muted);
}
.spec-ledger dd { font-size: 19px; line-height: 1.42; }
.spec-ledger dd a { text-decoration: underline; text-underline-offset: 3px; margin-right: 14px; }

/* Prose & Workshops Embed Page */
.about-page { padding-top: clamp(36px, 5vw, 58px); }
.about-page h1 {
  margin-top: 10px;
  font-size: clamp(38px, 5vw, 60px);
  font-weight: 500;
  line-height: 1.02;
  font-variant-numeric: lining-nums;
}
.about-page .lead-p {
  margin-top: 20px;
  max-width: 38em;
  font-size: clamp(20px, 2.2vw, 24px);
  line-height: 1.42;
  color: var(--muted);
}
.about-page section { max-width: 64ch; margin-top: 40px; }
.about-page h2 {
  font: 600 11.5px/1.3 var(--sans);
  letter-spacing: .12em;
  text-transform: uppercase;
  border-top: 2px solid var(--ink);
  padding-top: 10px;
  margin-bottom: 14px;
}
.about-page p + p { margin-top: 12px; }
.about-page ul li {
  padding: 10px 0 10px 22px;
  position: relative;
  border-bottom: 1px solid var(--rule);
}
.about-page ul li::before { content: "❖"; font-size: 11px; position: absolute; left: 0; top: 13px; color: var(--accent); }

.embed-panel {
  margin-top: 28px;
  padding: 26px;
  background: var(--panel);
  border: 1px solid var(--rule);
  display: grid;
  grid-template-columns: 210px minmax(0, 1fr);
  gap: 28px;
  align-items: center;
  max-width: 820px;
}
.embed-select {
  width: 100%;
  max-width: 440px;
  padding: 10px 12px;
  font: 400 18px/1.2 var(--serif);
  background: #fff;
  border: 1px solid var(--ink);
  color: var(--ink);
}
.code-snippet {
  width: 100%;
  margin-top: 10px;
  padding: 12px;
  font: 400 12px/1.45 var(--mono);
  background: rgba(255,255,255,0.75);
  border: 1px solid var(--rule);
  color: var(--ink);
  resize: vertical;
}

/* Footer */
.bottom {
  margin-top: auto;
  padding-top: 72px;
  padding-bottom: 54px;
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) repeat(2, minmax(0, 1fr));
  gap: 22px 32px;
}
.bottom::before {
  content: "";
  grid-column: 1 / -1;
  border-top: 3px double var(--ink);
}
.bottom-house p { margin-top: 8px; font-size: 16px; color: var(--muted); max-width: 40ch; }
.bottom nav {
  display: grid;
  gap: 8px;
  align-content: start;
  font: 500 11px/1.3 var(--sans);
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.bottom nav h3 { font: inherit; letter-spacing: inherit; color: var(--ink); margin-bottom: 3px; }
.bottom nav a:hover { color: var(--ink); }

@media (max-width: 960px) {
  .ledger-row, .home-lead-band, .entry-hero { grid-template-columns: 1fr; }
  .seal-stamp { display: flex; align-items: baseline; gap: 10px; text-align: left; padding-top: 0; }
  .seal-stamp .sc-rule { display: none; }
  .specimen-grid, .neighbor-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .doors { grid-template-columns: 1fr; }
  .doors a { border-left: 0; padding: 16px 0; border-bottom: 1px solid var(--rule); }
  .embed-panel { grid-template-columns: 1fr; }
}
@media (max-width: 580px) {
  .list-hero { grid-template-columns: 1fr; }
  .hero-stats { justify-content: flex-start; text-align: left; }
  .hero-stats div:first-child { border-left: 0; padding-left: 0; }
  .sig-box, .specimen-grid, .neighbor-grid { grid-template-columns: 1fr; }
  .spec-ledger div { grid-template-columns: 1fr; gap: 4px; }
  .bottom { grid-template-columns: 1fr 1fr; }
  .bottom-house { grid-column: 1 / -1; }
}
"""


def head_html(title: str, description: str, canonical_path: str, json_ld: dict | None = None) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    ld_block = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>' if json_ld else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="SUMMA CURA">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <style>{SITE_CSS}</style>
  {ld_block}
</head>
"""


def header_html(active: str = "") -> str:
    def cls(name: str) -> str:
        return ' class="active"' if active == name else ""

    return f"""<header class="mast">
  <div class="mast-in">
    <a href="/" class="wordmark"><span class="fleuron" aria-hidden="true">❖</span>SUMMA CURA</a>
    <nav class="mast-nav">
      <a href="/"{cls("all")}>All Laureates</a>
      <a href="/larder/"{cls("larder")}>The Larder</a>
      <a href="/workshop/"{cls("workshop")}>The Workshop</a>
      <a href="/criteria/"{cls("criteria")}>Criteria</a>
      <a href="/workshops/"{cls("workshops")}>For Laureates</a>
      <a href="/about/"{cls("about")}>About</a>
    </nav>
  </div>
</header>
"""


def footer_html(laureates: list[dict], season: str) -> str:
    n_larder = sum(1 for x in laureates if x["wing"] == "larder")
    n_work = sum(1 for x in laureates if x["wing"] == "workshop")
    return f"""
<footer class="bottom">
  <div class="bottom-house">
    <a href="/" class="wordmark"><span class="fleuron" aria-hidden="true">❖</span>SUMMA CURA</a>
    <p>Unranked distinction for single-craft workshops and growers · Edited in Munich · {esc(season)}</p>
  </div>
  <nav>
    <h3>Laureate Ledgers</h3>
    <a href="/">All Laureates ({len(laureates)})</a>
    <a href="/larder/">The Larder ({n_larder})</a>
    <a href="/workshop/">The Workshop ({n_work})</a>
  </nav>
  <nav>
    <h3>The House</h3>
    <a href="/criteria/">Selection Criteria</a>
    <a href="/workshops/">For Laureates &amp; Seals</a>
    <a href="/about/">About Summa Cura</a>
  </nav>
</footer>
"""


def ledger_rows_html(entries: list[dict], season: str) -> str:
    rows = []
    for idx, e in enumerate(entries):
        loading = 'fetchpriority="high"' if idx < 2 else 'loading="lazy"'
        wing_title = WING_META[e["wing"]]["title"]
        stock_links = "".join(
            f'<a href="{esc(ref_url(st["url"]))}" target="_blank" rel="noopener">{esc(st["name"])} ↗</a>'
            for st in e.get("stockists", [])
            if st["url"].rstrip("/") != e["url"].rstrip("/")
        )
        search_blob = (
            f"{e['name']} {e['craft']} {e['shelf']} {e['city']} {e['country']} "
            f"{e['king_name']} {e['catalog_scope']}"
        ).lower()
        rows.append(
            f'<li class="ledger-row" id="{esc(e["slug"])}" '
            f'data-wing="{esc(e["wing"])}" data-shelf="{esc(slugify(e["shelf"]))}" '
            f'data-cty="{esc(slugify(e["country"]))}" data-q="{esc(search_blob)}">'
            f'<div class="seal-stamp" aria-hidden="true">'
            f'<span class="sc-fleur">❖</span>'
            f'<span class="sc-word">SUMMA<br>CURA</span>'
            f'<div class="sc-rule"></div>'
            f'<span class="sc-yr">{esc(season)}</span>'
            f'</div>'
            f'<div class="row-main">'
            f'<h2><a href="/laureates/{esc(e["slug"])}/">{esc(e["name"])}</a></h2>'
            f'<div class="row-sub">'
            f'<span class="row-place">{esc(e["place"])} · {esc(e["founded"])}</span>'
            f'<span class="honour-tag">· {esc(e["craft"])}</span>'
            f'</div>'
            f'<p class="scope-line">{esc(wing_title)} · {esc(e["shelf"])} · Catalog: {esc(e["catalog_scope"])}</p>'
            f'<p class="row-desc">{esc(e["desc"])}</p>'
            f'<dl class="sig-box">'
            f'<div><dt>King Product</dt><dd>{esc(e["king_name"])}</dd></div>'
            f'<div><dt>Composition / Spec</dt><dd>{esc(e["king_spec"])}</dd></div>'
            f'<div><dt>Typical Price</dt><dd>{esc(e["king_price"])}</dd></div>'
            f'</dl>'
            f'<div class="row-foot">'
            f'<a href="/laureates/{esc(e["slug"])}/">Monograph →</a>'
            f'<a href="{esc(ref_url(e["url"]))}" target="_blank" rel="noopener">Workshop Direct ↗</a>'
            f'{stock_links}'
            f'</div>'
            f'</div>'
            f'<div>'
            f'<a href="/laureates/{esc(e["slug"])}/" aria-label="{esc(e["name"])} copperplate plate">'
            f'<img class="art-plate" src="/illus/laureates/{esc(e["slug"])}.webp" '
            f'alt="{esc(e["name"])}: {esc(e["king_name"])}" width="900" height="600" {loading}>'
            f'</a>'
            f'</div>'
            f'</li>'
        )
    return "\n".join(rows)


def filter_controls_html(entries: list[dict], show_wing_filter: bool) -> str:
    n = len(entries)
    wings_html = ""
    if show_wing_filter:
        n_larder = sum(1 for x in entries if x["wing"] == "larder")
        n_work = sum(1 for x in entries if x["wing"] == "workshop")
        wings_html = (
            f'<div class="filter-group">'
            f'<span class="filter-label">Wing</span>'
            f'<button class="filter-btn active" data-wing="all">All <i>{n}</i></button>'
            f'<button class="filter-btn" data-wing="larder">The Larder <i>{n_larder}</i></button>'
            f'<button class="filter-btn" data-wing="workshop">The Workshop <i>{n_work}</i></button>'
            f'</div>'
        )

    shelves: dict[str, int] = {}
    countries: dict[str, int] = {}
    for e in entries:
        shelves[e["shelf"]] = shelves.get(e["shelf"], 0) + 1
        countries[e["country"]] = countries.get(e["country"], 0) + 1

    shelf_btns = [f'<button class="filter-btn active" data-shelf="all">All <i>{len(shelves)}</i></button>']
    for sh, cnt in sorted(shelves.items(), key=lambda kv: (-kv[1], kv[0])):
        shelf_btns.append(f'<button class="filter-btn" data-shelf="{esc(slugify(sh))}">{esc(sh)} <i>{cnt}</i></button>')

    cty_btns = [f'<button class="filter-btn active" data-cty="all">All <i>{len(countries)}</i></button>']
    for cty, cnt in sorted(countries.items(), key=lambda kv: (-kv[1], kv[0])):
        cty_btns.append(f'<button class="filter-btn" data-cty="{esc(slugify(cty))}">{esc(cty)} <i>{cnt}</i></button>')

    return f"""
  <div class="controls-bar" id="filters">
    {wings_html}
    <div class="filter-group">
      <span class="filter-label">Shelf</span>
      {"".join(shelf_btns)}
    </div>
    <div class="filter-group">
      <span class="filter-label">Country</span>
      {"".join(cty_btns)}
    </div>
    <div class="toolbar-bottom">
      <input type="search" class="inline-search" id="listSearch" placeholder="Filter by workshop, town, craft, or product…" autocomplete="off">
      <span class="caps" id="countLabel">Showing {n} of {n}</span>
    </div>
  </div>
"""


def filter_script_html() -> str:
    return """<script>
(function() {
  const rows = Array.from(document.querySelectorAll('.ledger-row'));
  const wingBtns = document.querySelectorAll('[data-wing]');
  const shelfBtns = document.querySelectorAll('[data-shelf]');
  const ctyBtns = document.querySelectorAll('[data-cty]');
  const searchInp = document.getElementById('listSearch');
  const countLbl = document.getElementById('countLabel');
  const total = rows.length;
  let curWing = 'all', curShelf = 'all', curCty = 'all', curQ = '';

  function apply() {
    let vis = 0;
    rows.forEach(r => {
      const okWing = (curWing === 'all') || (r.dataset.wing === curWing);
      const okShelf = (curShelf === 'all') || (r.dataset.shelf === curShelf);
      const okCty = (curCty === 'all') || (r.dataset.cty === curCty);
      const okQ = !curQ || r.dataset.q.includes(curQ);
      const show = okWing && okShelf && okCty && okQ;
      r.style.display = show ? '' : 'none';
      if (show) vis++;
    });
    countLbl.textContent = `Showing ${vis} of ${total}`;
  }

  wingBtns.forEach(b => b.addEventListener('click', () => {
    wingBtns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    curWing = b.dataset.wing;
    apply();
  }));
  shelfBtns.forEach(b => b.addEventListener('click', () => {
    shelfBtns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    curShelf = b.dataset.shelf;
    apply();
  }));
  ctyBtns.forEach(b => b.addEventListener('click', () => {
    ctyBtns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    curCty = b.dataset.cty;
    apply();
  }));
  if (searchInp) {
    searchInp.addEventListener('input', () => {
      curQ = searchInp.value.trim().toLowerCase();
      apply();
    });
  }
})();
</script>"""


def build_home(data: dict) -> str:
    season = data["season"]
    laureates = data["laureates"]
    lead = laureates[0]
    n_countries = len({x["country"] for x in laureates})

    search_index = [
        {
            "name": x["name"],
            "place": x["place"],
            "craft": x["craft"],
            "king": x["king_name"],
            "href": f"/laureates/{x['slug']}/",
        }
        for x in laureates
    ]

    json_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "SUMMA CURA",
        "url": f"{SITE_URL}/",
        "description": "Unranked craft distinction for independent single-crop growers and workshops.",
    }

    lead_copy = (
        f"Summa Cura is an unranked craft distinction recognizing {len(laureates)} independent workshops and growers "
        f"across {n_countries} countries that devote an entire house to one material, harvest, or working tool. "
        f"No lifestyle merchandise, no conglomerate owners, and no affiliate links."
    )

    return (
        head_html(
            f"SUMMA CURA · Unranked Laureates of Single-Craft Workshops ({season})",
            f"Summa Cura honors {len(laureates)} independent workshops and single-crop food houses across {n_countries} countries with zero affiliate links.",
            "/",
            json_ld,
        )
        + f"""<body>
{header_html("all")}
<main class="wrap">
  <section class="home-lead-band">
    <div>
      <p class="eyebrow">{esc(season)} Edition · Unranked Distinction · {len(laureates)} Laureates</p>
      <h1>Workshops with one craft and no hedges</h1>
      <p class="lead">{esc(lead_copy)}</p>
      <div class="cta-row">
        <a href="/larder/" class="btn-ink">The Larder (12) →</a>
        <a href="/workshop/" class="btn-ink ghost">The Workshop (12)</a>
        <a href="/criteria/" class="btn-ink ghost">Criteria</a>
      </div>
    </div>
    <div>
      <a href="/laureates/{esc(lead["slug"])}/">
        <img class="art-plate" src="/illus/laureates/{esc(lead["slug"])}.webp" alt="{esc(lead["name"])}: {esc(lead["king_name"])}" width="900" height="600" fetchpriority="high">
      </a>
      <p class="caps" style="text-align:center;margin-top:6px;">{esc(lead["name"])} · {esc(lead["king_name"])}</p>
    </div>
  </section>

  <div class="search-band">
    <span class="eyebrow">Find a laureate</span>
    <div class="find-box">
      <input type="search" id="homeSearch" placeholder="Search workshop, craft, town, or product…" autocomplete="off" spellcheck="false">
      <div class="find-results" id="homeResults"></div>
    </div>
  </div>

  {filter_controls_html(laureates, show_wing_filter=True)}

  <ol id="laureateList">
    {ledger_rows_html(laureates, season)}
  </ol>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/larder/">
      <b>The Larder</b>
      <span>Twelve single-crop growers, brewers, salters, and roasters you can order from today</span>
    </a>
    <a href="/workshop/">
      <b>The Workshop</b>
      <span>Twelve forges, potteries, brushmakers, and mills building one tool for life</span>
    </a>
    <a href="/workshops/">
      <b>For Laureates</b>
      <span>Download the official Summa Cura SVG seal or order a brushed brass plaque</span>
    </a>
  </section>
</main>
{footer_html(laureates, season)}
{filter_script_html()}
<script>
(function() {{
  const INDEX = {json.dumps(search_index, ensure_ascii=False)};
  const inp = document.getElementById('homeSearch');
  const box = document.getElementById('homeResults');
  if (!inp || !box) return;
  inp.addEventListener('input', () => {{
    const q = inp.value.trim().toLowerCase();
    if (!q) {{ box.style.display = 'none'; return; }}
    const hits = INDEX.filter(x =>
      x.name.toLowerCase().includes(q) ||
      x.place.toLowerCase().includes(q) ||
      x.craft.toLowerCase().includes(q) ||
      x.king.toLowerCase().includes(q)
    ).slice(0, 10);
    if (!hits.length) {{ box.style.display = 'none'; return; }}
    box.innerHTML = hits.map(x => `<a href="${{x.href}}"><span>${{x.name}} <i>(${{x.place}})</i></span><small>${{x.king}}</small></a>`).join('');
    box.style.display = 'block';
  }});
  document.addEventListener('click', (e) => {{
    if (!box.contains(e.target) && e.target !== inp) box.style.display = 'none';
  }});
}})();
</script>
</body>
</html>
"""
    )


def build_wing_page(wing: str, laureates: list[dict], season: str) -> str:
    meta = WING_META[wing]
    entries = [x for x in laureates if x["wing"] == wing]
    n = len(entries)
    n_countries = len({x["country"] for x in entries})
    path = f"/{meta['slug']}/"

    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{meta['title']} ({season}), SUMMA CURA",
        "url": f"{SITE_URL}{path}",
        "numberOfItems": n,
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": e["name"], "url": f"{SITE_URL}/laureates/{e['slug']}/"}
            for i, e in enumerate(entries)
        ],
    }

    return (
        head_html(
            f"{meta['title']} ({season}) | SUMMA CURA",
            f"{meta['title']}: {meta['lead']}",
            path,
            json_ld,
        )
        + f"""<body>
{header_html(wing)}
<main class="wrap">
  <section class="list-hero">
    <div>
      <p class="eyebrow">{esc(season)} Edition · {esc(meta["eyebrow"])}</p>
      <h1>{esc(meta["title"])}</h1>
      <p class="lead">{esc(meta["lead"])}</p>
    </div>
    <div class="hero-stats">
      <div><b>{n}</b><span>Laureates</span></div>
      <div><b>{n_countries}</b><span>Countries</span></div>
    </div>
  </section>

  {filter_controls_html(entries, show_wing_filter=False)}

  <ol id="laureateList">
    {ledger_rows_html(entries, season)}
  </ol>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/">
      <b>Full Ledger</b>
      <span>Browse all {len(laureates)} Summa Cura laureates across food and tools</span>
    </a>
    <a href="/criteria/">
      <b>Selection Criteria</b>
      <span>Read the four non-negotiable standards required of every laureate</span>
    </a>
    <a href="/workshops/">
      <b>For Laureates</b>
      <span>Embed the official SVG seal on a listed workshop site at no cost</span>
    </a>
  </section>
</main>
{footer_html(laureates, season)}
{filter_script_html()}
</body>
</html>
"""
    )


def build_entry_page(entry: dict, laureates: list[dict], season: str) -> str:
    wing_meta = WING_META[entry["wing"]]
    path = f"/laureates/{entry['slug']}/"

    same_wing = [x for x in laureates if x["wing"] == entry["wing"] and x["slug"] != entry["slug"]]
    same_shelf = [x for x in same_wing if x["shelf"] == entry["shelf"]]
    others = [x for x in same_wing if x["shelf"] != entry["shelf"]]
    peers = (same_shelf + others)[:4]

    peer_cards = "".join(
        f'<article class="spec-card">'
        f'<div class="spec-card-top"><b>{esc(p["shelf"])}</b><span>{esc(p["country"])}</span></div>'
        f'<a href="/laureates/{esc(p["slug"])}/">'
        f'<img class="art-plate" src="/illus/laureates/{esc(p["slug"])}.webp" alt="{esc(p["name"])}" width="900" height="600" loading="lazy">'
        f'</a>'
        f'<h3><a href="/laureates/{esc(p["slug"])}/">{esc(p["name"])}</a></h3>'
        f'<p class="sc-place">{esc(p["place"])}</p>'
        f'</article>'
        for p in peers
    )

    order_links = [
        f'<a href="{esc(ref_url(entry["url"]))}" target="_blank" rel="noopener">Workshop Direct ↗</a>'
    ]
    for st in entry.get("stockists", []):
        if st["url"].rstrip("/") != entry["url"].rstrip("/"):
            order_links.append(
                f'<a href="{esc(ref_url(st["url"]))}" target="_blank" rel="noopener">{esc(st["name"])} ↗</a>'
            )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": entry["name"],
        "url": entry["url"],
        "description": f"{entry['name']} ({entry['place']}): Summa Cura Laureate ({season}), {entry['craft']}.",
    }

    return (
        head_html(
            f"{entry['name']} · {entry['craft']} | SUMMA CURA",
            f"{entry['name']} ({entry['place']}): Summa Cura Laureate ({season}). King product: {entry['king_name']}.",
            path,
            json_ld,
        )
        + f"""<body>
{header_html(entry["wing"])}
<main class="wrap">
  <section class="entry-hero">
    <div>
      <p class="eyebrow"><a href="/{esc(wing_meta["slug"])}/">{esc(wing_meta["title"])}</a> · {esc(entry["shelf"])} · {esc(season)}</p>
      <h1>{esc(entry["name"])}</h1>
      <p class="row-place" style="margin-top:8px;font-size:20px;">{esc(entry["place"])} · {esc(entry["founded"])}</p>
      <p class="honour-tag" style="margin-top:10px;display:block;">Summa Cura Laureate · {esc(entry["craft"])}</p>
      <p style="margin-top:18px;font-size:20.5px;line-height:1.52;max-width:54ch;">{esc(entry["desc"])}</p>
      <div class="cta-row">
        <a href="{esc(ref_url(entry["url"]))}" target="_blank" rel="noopener" class="btn-ink">Visit Workshop ↗</a>
        <a href="/workshops/?w={esc(entry["slug"])}" class="btn-ink ghost">Official Laureate Seal</a>
      </div>
    </div>
    <div>
      <img class="art-plate" src="/illus/laureates/{esc(entry["slug"])}.webp" alt="{esc(entry["name"])}: {esc(entry["king_name"])}" width="900" height="600" fetchpriority="high">
    </div>
  </section>

  <dl class="spec-ledger">
    <div><dt>Distinction</dt><dd>Summa Cura Laureate ({esc(season)})</dd></div>
    <div><dt>Wing &amp; Shelf</dt><dd><a href="/{esc(wing_meta["slug"])}/">{esc(wing_meta["title"])}</a> · {esc(entry["shelf"])}</dd></div>
    <div><dt>Craft</dt><dd>{esc(entry["craft"])}</dd></div>
    <div><dt>Workshop</dt><dd>{esc(entry["place"])} ({esc(entry["founded"])})</dd></div>
    <div><dt>Catalog Scope</dt><dd>{esc(entry["catalog_scope"])}</dd></div>
    <div><dt>King Product</dt><dd>{esc(entry["king_name"])}</dd></div>
    <div><dt>Composition / Spec</dt><dd>{esc(entry["king_spec"])}</dd></div>
    <div><dt>Typical Price</dt><dd>{esc(entry["king_price"])}</dd></div>
    <div><dt>Where to Order</dt><dd>{"".join(order_links)}</dd></div>
  </dl>

  <div class="sec-bar">
    <h2 class="eyebrow">Peer Laureates in {esc(wing_meta["title"])}</h2>
    <a href="/{esc(wing_meta["slug"])}/" class="caps">All {esc(wing_meta["title"])} Laureates →</a>
  </div>
  <section class="neighbor-grid">
    {peer_cards}
  </section>
</main>
{footer_html(laureates, season)}
</body>
</html>
"""
    )


def build_criteria_page(laureates: list[dict], season: str) -> str:
    return (
        head_html(
            "Selection Criteria | SUMMA CURA",
            "How Summa Cura chooses laureates: single-craft devotion, small disciplined catalogs, direct hands-on production, and an obtainable flagship object.",
            "/criteria/",
        )
        + f"""<body>
{header_html("criteria")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">Standards · {esc(season)}</p>
    <h1>Selection criteria</h1>
    <p class="lead-p">Summa Cura is an unranked distinction. There are no quotas per country or category, and no business can apply, send samples, or pay to be listed.</p>

    <section>
      <h2>Four requirements for inclusion</h2>
      <ul>
        <li><strong>One material or one craft:</strong> The workshop exists to do one thing properly, such as wooden-vat soy sauce, bronze-die durum pasta, wild bamboo chopsticks, or forged carbon shears.</li>
        <li><strong>Small, disciplined catalog:</strong> At least ninety percent of output belongs to that single craft. Houses that diversify into branded hoodies, scented candles, tote bags, gift hampers, or broad lifestyle merchandise are excluded.</li>
        <li><strong>Hands on the work:</strong> The founder, family, or independent workshop owns and operates its own orchard, vat room, kiln, loom, or forge. Toll manufacturing, white-label co-packing, and conglomerate or private-equity ownership disqualify a candidate.</li>
        <li><strong>Obtainable flagship object:</strong> Every laureate makes one clear flagship product whose ingredients or materials make no concessions, sold at an honest price directly or through named specialist importers.</li>
      </ul>
    </section>

    <section>
      <h2>Explicit exclusions</h2>
      <ul>
        <li>Multinational food and beverage rollups and venture-backed direct-to-consumer brands.</li>
        <li>Import-branded Amazon private labels and generic hardware resellers.</li>
        <li>Mass-market appliance manufacturers evaluated elsewhere by defect statistics rather than workshop craft.</li>
      </ul>
    </section>
  </article>
</main>
{footer_html(laureates, season)}
</body>
</html>
"""
    )


def build_workshops_page(laureates: list[dict], season: str) -> str:
    groups = []
    for wing in ("larder", "workshop"):
        meta = WING_META[wing]
        opts = "".join(
            f'<option value="{esc(e["slug"])}" data-name="{esc(e["name"])}" '
            f'data-craft="{esc(e["craft"])}">{esc(e["name"])} ({esc(e["country"])})</option>'
            for e in laureates
            if e["wing"] == wing
        )
        groups.append(f'<optgroup label="{esc(meta["title"])}">{opts}</optgroup>')

    e0 = laureates[0]
    init_badge = f"{SITE_URL}/badges/{e0['slug']}.svg"
    init_href = f"{SITE_URL}/laureates/{e0['slug']}/"
    init_code = (
        f'<a href="{init_href}" title="{e0["name"]}, Summa Cura Laureate ({season})">'
        f'<img src="{init_badge}" alt="{e0["name"]} · Summa Cura Laureate ({season})" width="160" height="160"></a>'
    )

    return (
        head_html(
            "Official Seals for Laureates | SUMMA CURA",
            "Embeddable vector seals, citation lines, commercial seal licensing, and brushed brass plaques for Summa Cura laureates.",
            "/workshops/",
        )
        + f"""<body>
{header_html("workshops")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">For listed workshops</p>
    <h1>Official laureate seals</h1>
    <p class="lead-p">Every listed workshop may display its official Summa Cura seal on its own website or press page at no cost. Inclusion cannot be bought, applied for, or sponsored.</p>

    <div class="embed-panel">
      <div style="text-align:center;">
        <img id="sealPreview" src="/badges/{esc(e0["slug"])}.svg" alt="Summa Cura laureate seal" width="180" height="180">
      </div>
      <div>
        <label for="wsSelect" class="caps" style="display:block;margin-bottom:6px;">Laureate workshop</label>
        <select id="wsSelect" class="embed-select">{"".join(groups)}</select>
        <p class="caps" style="margin-top:14px;">Citation</p>
        <p id="citeLine" style="margin-top:4px;font-style:italic;font-size:18px;">{esc(e0["name"])}, Summa Cura Laureate ({esc(season)})</p>
        <p class="caps" style="margin-top:14px;">HTML embed</p>
        <textarea id="embedCode" class="code-snippet" rows="3" readonly>{esc(init_code)}</textarea>
        <div style="margin-top:10px;display:flex;gap:12px;align-items:center;">
          <button type="button" class="btn-ink" id="copyBtn">Copy embed code</button>
          <a id="svgDownload" href="/badges/{esc(e0["slug"])}.svg" download class="btn-ink ghost">Download SVG</a>
        </div>
      </div>
    </div>

    <section>
      <h2>Commercial use &amp; workshop plaque</h2>
      <p>Using the seal in retail packaging, print catalogs, paid advertising, or point-of-sale displays requires an annual licence (€1,500 to €5,000 depending on reach). Licences are offered strictly after publication.</p>
      <p>A 20 x 20 cm brushed brass plaque engraved with the workshop name and Summa Cura year costs €190.</p>
      <p>Licences, plaques, and factual corrections: <a href="mailto:editorial@summacura.com" style="text-decoration:underline;">editorial@summacura.com</a>, from the workshop's own domain.</p>
    </section>
  </article>
</main>
{footer_html(laureates, season)}
<script>
(function() {{
  const sel = document.getElementById('wsSelect');
  const img = document.getElementById('sealPreview');
  const dl = document.getElementById('svgDownload');
  const code = document.getElementById('embedCode');
  const cite = document.getElementById('citeLine');
  const copyBtn = document.getElementById('copyBtn');
  const season = "{esc(season)}";

  function update() {{
    const opt = sel.options[sel.selectedIndex];
    const slug = opt.value;
    const name = opt.dataset.name;
    const svgPath = `/badges/${{slug}}.svg`;
    const fullSvg = `{SITE_URL}${{svgPath}}`;
    const fullEntry = `{SITE_URL}/laureates/${{slug}}/`;
    img.src = svgPath;
    dl.href = svgPath;
    cite.textContent = `${{name}}, Summa Cura Laureate (${{season}})`;
    code.value = `<a href="${{fullEntry}}" title="${{name}}, Summa Cura Laureate (${{season}})"><img src="${{fullSvg}}" alt="${{name}} · Summa Cura Laureate (${{season}})" width="160" height="160"></a>`;
  }}

  const w = new URLSearchParams(window.location.search).get('w');
  if (w) {{
    for (let i = 0; i < sel.options.length; i++) {{
      if (sel.options[i].value === w) {{ sel.selectedIndex = i; break; }}
    }}
  }}
  update();
  sel.addEventListener('change', update);
  copyBtn.addEventListener('click', () => {{
    navigator.clipboard.writeText(code.value);
    copyBtn.textContent = 'Copied ✓';
    setTimeout(() => {{ copyBtn.textContent = 'Copy embed code'; }}, 1800);
  }});
}})();
</script>
</body>
</html>
"""
    )


def build_about_page(laureates: list[dict], season: str) -> str:
    return (
        head_html(
            "About | SUMMA CURA",
            "About Summa Cura: an independent Munich catalog honoring single-craft workshops and growers, with zero affiliate links.",
            "/about/",
        )
        + f"""<body>
{header_html("about")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">Munich · {esc(season)}</p>
    <h1>About Summa Cura</h1>
    <p class="lead-p">Summa Cura is an independent publication based in Munich that awards an unranked distinction to small food producers and tool workshops devoted to a single craft.</p>

    <section>
      <h2>How workshops are found</h2>
      <p>Candidates are drawn from the producer rosters of specialist importers, cutlery dealers, and regional agricultural guides, then audited on their own websites and product catalogs. Every listed house must work in one material or crop, avoid lifestyle merchandise, own its production, and sell an obtainable flagship item.</p>
    </section>

    <section>
      <h2>Independence</h2>
      <p>There are no affiliate parameters, no sponsored inclusions, and no paid placements. Outbound links go directly to each workshop or to verified specialist stockists. Workshops may embed their web seal free of charge; commercial packaging licences and brass plaques are offered only after publication.</p>
    </section>
  </article>
</main>
{footer_html(laureates, season)}
</body>
</html>
"""
    )


def build_llms_txt(data: dict) -> str:
    season = data["season"]
    laureates = data["laureates"]
    lines = [
        f"# SUMMA CURA ({SITE_URL})",
        f"> Unranked distinction for independent single-craft workshops and single-crop food producers ({season}, edited in Munich).",
        "",
    ]
    for wing in ("larder", "workshop"):
        meta = WING_META[wing]
        lines.append(f"## {meta['title']} ({SITE_URL}/{meta['slug']}/)")
        lines.append(meta["lead"])
        for e in laureates:
            if e["wing"] == wing:
                lines.append(
                    f"- {e['name']} ({e['place']}, {e['founded']}): {e['craft']}. "
                    f"King product: {e['king_name']} ({e['king_price']}). {SITE_URL}/laureates/{e['slug']}/"
                )
        lines.append("")
    return "\n".join(lines) + "\n"


def build_favicon_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="#F5F1E6"/>
  <rect x="4" y="4" width="56" height="56" fill="none" stroke="#1C1916" stroke-width="2"/>
  <rect x="8" y="8" width="48" height="48" fill="none" stroke="#8E2F1B" stroke-width="1"/>
  <text x="32" y="41" text-anchor="middle" font-family="Georgia, serif" font-size="23" font-weight="500" letter-spacing="1.2" fill="#1C1916">SC</text>
</svg>
"""


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    season = data["season"]
    laureates = data["laureates"]

    DIST.mkdir(parents=True, exist_ok=True)
    for child in DIST.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

    if STATIC_ILLUS.exists():
        shutil.copytree(STATIC_ILLUS, DIST / "illus" / "laureates")

    (DIST / "index.html").write_text(build_home(data), encoding="utf-8")

    for slug, html_str in (
        ("larder", build_wing_page("larder", laureates, season)),
        ("workshop", build_wing_page("workshop", laureates, season)),
        ("criteria", build_criteria_page(laureates, season)),
        ("workshops", build_workshops_page(laureates, season)),
        ("about", build_about_page(laureates, season)),
    ):
        d = DIST / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(html_str, encoding="utf-8")

    urls = ["/", "/larder/", "/workshop/", "/criteria/", "/workshops/", "/about/"]
    bdir = DIST / "badges"
    bdir.mkdir(parents=True, exist_ok=True)

    for entry in laureates:
        edir = DIST / "laureates" / entry["slug"]
        edir.mkdir(parents=True, exist_ok=True)
        (edir / "index.html").write_text(build_entry_page(entry, laureates, season), encoding="utf-8")
        urls.append(f"/laureates/{entry['slug']}/")
        (bdir / f"{entry['slug']}.svg").write_text(standalone_badge_svg(entry, season), encoding="utf-8")

    (DIST / "llms.txt").write_text(build_llms_txt(data), encoding="utf-8")
    (DIST / "favicon.svg").write_text(build_favicon_svg(), encoding="utf-8")
    (DIST / "404.html").write_text(
        head_html("Page Not Found | SUMMA CURA", "Page not found.", "/404.html")
        + f'<body>{header_html()}<main class="wrap"><article class="about-page"><h1>404 · Page not found</h1><p class="lead-p"><a href="/">All laureates →</a></p></article></main>{footer_html(laureates, season)}</body></html>',
        encoding="utf-8",
    )
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{SITE_URL}{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    print(f"Built SUMMA CURA: {len(laureates)} unranked laureates, {len(urls)} pages, and {len(laureates)} SVG seals in {DIST}")


if __name__ == "__main__":
    main()
