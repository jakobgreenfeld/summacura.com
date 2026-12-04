#!/usr/bin/env python3
"""
SUMMA CURA (summacura.com) — Manufactum Specimen Ledger & Copperplate Guide Compiler
Compiles data/lists.json + static/illus/ into ./dist with zero external dependencies.
"""

import html
import json
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "lists.json"
STATIC_ILLUS = ROOT / "static" / "illus"
DIST = ROOT / "dist"
SITE_URL = "https://summacura.com"
TODAY = date.today().isoformat()


def esc(val: str) -> str:
    return html.escape(str(val), quote=True)


def slugify(text: str) -> str:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "item"


def ref_url(url: str) -> str:
    """Tag outbound workshop links cleanly so makers see Summa Cura referrals in analytics."""
    parts = urlsplit(url)
    if "utm_source=" in parts.query:
        return url
    q = parts.query + ("&" if parts.query else "") + "utm_source=summacura.com&utm_medium=referral"
    return urlunsplit(parts._replace(query=q))


def standalone_badge_svg(rank: int, name: str, arc: str, season: str) -> str:
    """Self-contained embeddable SVG Workshop Seal for ranked makers."""
    rk = str(rank)
    num_fs = 54 if len(rk) <= 2 else 42
    num_y = 140 if len(rk) <= 2 else 136
    title_label = esc(f"N° {rank} — {name} · {arc} ({season}) · SUMMA CURA")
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
  <text font-family="Georgia, 'Times New Roman', serif" font-size="9.6" font-weight="600" letter-spacing="1.8" fill="#1C1916">
    <textPath href="#topArc" startOffset="50%" text-anchor="middle">{esc(arc)}</textPath>
  </text>
  <text font-family="Georgia, 'Times New Roman', serif" font-size="9.8" font-weight="600" letter-spacing="2.1" fill="#8E2F1B">
    <textPath href="#botArc" startOffset="50%" text-anchor="middle">SUMMA CURA · {esc(season)}</textPath>
  </text>
  <text x="32" y="123" text-anchor="middle" font-family="Georgia, serif" font-size="9" fill="#8E2F1B">❖</text>
  <text x="208" y="123" text-anchor="middle" font-family="Georgia, serif" font-size="9" fill="#8E2F1B">❖</text>
  <text x="120" y="96" text-anchor="middle" font-family="Georgia, serif" font-size="11" font-weight="600" letter-spacing="2" fill="#8E2F1B">N°</text>
  <text x="120" y="{num_y}" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="{num_fs}" font-weight="500" fill="#1C1916">{esc(rk)}</text>
</svg>
"""


SITE_CSS = """
/* SUMMA CURA — Manufactum Specimen Ledger & Monochrome Copperplate Guide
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
  gap: 18px 26px;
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

/* List & Edition Hero */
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
  font-size: clamp(36px, 5vw, 62px);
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

/* Filter & Search Controls */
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
  min-width: 68px;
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
  max-width: 380px;
  background: rgba(255, 255, 255, 0.45);
  border: 1px solid var(--rule);
  padding: 8px 12px;
  font: 400 15px/1.2 var(--serif);
  color: var(--ink);
}
.inline-search:focus { outline: none; border-color: var(--ink); background: rgba(255, 255, 255, 0.75); }

/* Specimen Ledger Row (Direction 1) */
.ledger-row {
  display: grid;
  grid-template-columns: 76px minmax(0, 1.15fr) minmax(280px, 0.92fr);
  gap: 28px 34px;
  padding: 36px 0;
  border-bottom: 1px solid var(--rule);
  align-items: start;
}
.ledger-row > div:last-child {
  align-self: center;
}
.rank-stamp {
  text-align: center;
  align-self: start;
  padding-top: 6px;
}
.rank-stamp .no-kicker {
  font: 500 10px/1 var(--mono);
  letter-spacing: .16em;
  color: var(--accent);
  display: block;
}
.rank-stamp .no-num {
  font-family: var(--serif);
  font-variant-numeric: lining-nums;
  font-size: 44px;
  line-height: 1;
  font-weight: 500;
  display: block;
  margin: 5px 0 8px;
}
.rank-stamp .no-rule {
  width: 28px;
  height: 1px;
  background: var(--rule);
  margin: 0 auto 6px;
}
.rank-stamp .no-yr {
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
.row-desc {
  margin-top: 13px;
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
  gap: 20px;
  font: 500 11px/1 var(--sans);
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.row-foot a { border-bottom: 1px solid var(--rule); padding-bottom: 2px; }
.row-foot a:hover { color: var(--ink); border-color: var(--ink); }

/* Homepage Showcase Grid & Regional Leaders */
.home-lead-band {
  padding: clamp(34px, 5vw, 56px) 0 36px;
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

.specimen-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 28px 26px;
  padding-top: 26px;
}
.spec-card {
  display: flex;
  flex-direction: column;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--rule);
}
.spec-card-top {
  display: flex;
  justify-content: space-between;
  font: 500 10.5px/1 var(--mono);
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 8px;
}
.spec-card-top b { color: var(--accent); font-weight: 500; }
.spec-card h3 {
  margin-top: 10px;
  font-size: 23px;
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
.spec-card .sc-lot {
  margin-top: 8px;
  font: 400 11px/1.35 var(--mono);
  color: var(--ink);
}

.leaders-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 18px 24px;
  padding: 22px 0 8px;
}
.leader-item {
  border-left: 1px solid var(--rule);
  padding-left: 16px;
}
.leader-item:first-child { border-left: 0; padding-left: 0; }
.leader-item small {
  display: block;
  font: 500 9.5px/1.2 var(--mono);
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--accent);
}
.leader-item strong {
  display: block;
  margin-top: 5px;
  font-size: 21px;
  font-weight: 500;
  line-height: 1.12;
}
.leader-item span {
  display: block;
  margin-top: 2px;
  font-style: italic;
  font-size: 15.5px;
  color: var(--muted);
}

/* Search Box on Home */
.search-band {
  margin-top: 44px;
  padding: 20px 24px;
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

/* Forthcoming Editions & Doors */
.forth-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 20px 26px;
  padding-top: 22px;
}
.forth-card {
  border-left: 1px solid var(--rule);
  padding-left: 18px;
}
.forth-card:first-child { border-left: 0; padding-left: 0; }
.forth-card small {
  font: 500 10px/1 var(--mono);
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--muted);
}
.forth-card h3 {
  margin-top: 6px;
  font-size: 20px;
  font-weight: 500;
  line-height: 1.18;
}
.forth-card p {
  margin-top: 6px;
  font-size: 16px;
  line-height: 1.4;
  color: var(--muted);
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

/* Single Workshop Profile Page */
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
  max-width: 720px;
  border-top: 1px solid var(--rule);
}
.spec-ledger div {
  display: grid;
  grid-template-columns: 170px 1fr;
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

.neighbor-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
  padding-top: 22px;
}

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
  max-width: 36em;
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
  padding: 10px 0 10px 20px;
  position: relative;
  border-bottom: 1px solid var(--rule);
}
.about-page ul li::before { content: "–"; position: absolute; left: 0; color: var(--accent); }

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
.bottom-house p { margin-top: 8px; font-size: 16px; color: var(--muted); max-width: 38ch; }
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
  .rank-stamp { display: flex; align-items: baseline; gap: 10px; text-align: left; padding-top: 0; }
  .rank-stamp .no-num { font-size: 32px; margin: 0; }
  .rank-stamp .no-rule { display: none; }
  .specimen-grid, .forth-grid, .neighbor-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .leaders-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .leader-item { border-left: 0; padding-left: 0; }
  .doors { grid-template-columns: 1fr; }
  .doors a { border-left: 0; padding: 16px 0; border-bottom: 1px solid var(--rule); }
  .embed-panel { grid-template-columns: 1fr; }
}
@media (max-width: 580px) {
  .list-hero { grid-template-columns: 1fr; }
  .hero-stats { justify-content: flex-start; text-align: left; }
  .hero-stats div:first-child { border-left: 0; padding-left: 0; }
  .sig-box, .specimen-grid, .forth-grid, .neighbor-grid { grid-template-columns: 1fr; }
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
      <a href="/coffee-roasters/"{cls("coffee-roasters")}>Coffee Roasters</a>
      <a href="/lists/"{cls("lists")}>Editions</a>
      <a href="/workshops/"{cls("workshops")}>For Workshops</a>
      <a href="/eligibility/"{cls("eligibility")}>Eligibility</a>
      <a href="/about/"{cls("about")}>About</a>
    </nav>
  </div>
</header>
"""


def footer_html(lists: list[dict], season: str) -> str:
    list_links = "\n    ".join(
        f'<a href="/{esc(lst["slug"])}/">{len(lst["entries"])} {esc(lst["short"])}</a>' for lst in lists
    )
    return f"""
<footer class="bottom">
  <div class="bottom-house">
    <a href="/" class="wordmark"><span class="fleuron" aria-hidden="true">❖</span>SUMMA CURA</a>
    <p>Independent craft editions &amp; specimen ledgers · Edited in Munich · {esc(season)}</p>
  </div>
  <nav>
    <h3>Published Editions</h3>
    {list_links}
    <a href="/lists/">Edition schedule</a>
  </nav>
  <nav>
    <h3>The House</h3>
    <a href="/workshops/">For listed workshops</a>
    <a href="/eligibility/">Eligibility &amp; exclusions</a>
    <a href="/about/">About Summa Cura</a>
  </nav>
</footer>
"""


def build_home(data: dict) -> str:
    season = data["season"]
    lst = data["lists"][0]
    entries = lst["entries"]
    n = len(entries)
    num_countries = len({e["country"] for e in entries})

    top8_cards = []
    for idx, r in enumerate(entries[:8]):
        loading = 'fetchpriority="high"' if idx < 2 else 'loading="lazy"'
        top8_cards.append(
            f'<article class="spec-card">'
            f'<div class="spec-card-top"><b>N° {r["rank"]}</b><span>{esc(r["country"])}</span></div>'
            f'<a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">'
            f'<img class="art-plate" src="/illus/{esc(lst["slug"])}/{esc(r["slug"])}.webp" alt="{esc(r["name"])} — {esc(r["sig_name"])}" width="900" height="600" {loading}>'
            f'</a>'
            f'<h3><a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">{esc(r["name"])}</a></h3>'
            f'<p class="sc-place">{esc(r["city"])}, {esc(r["country"])}</p>'
            f'<p class="sc-lot">{esc(r["sig_name"])}</p>'
            f'</article>'
        )

    # Regional #1 leaders
    reg_leaders = []
    seen_reg = set()
    for r in entries:
        if r["region"] not in seen_reg:
            seen_reg.add(r["region"])
            reg_leaders.append(
                f'<a href="/{esc(lst["slug"])}/{esc(r["slug"])}/" class="leader-item">'
                f'<small>N° 1 in {esc(r["region"])}</small>'
                f'<strong>{esc(r["name"])}</strong>'
                f'<span>N° {r["rank"]} World · {esc(r["city"])}</span>'
                f'</a>'
            )

    forth_cards = "".join(
        f'<div class="forth-card">'
        f'<small>{esc(f["pillar"])} · In Audit</small>'
        f'<h3>{esc(f["title"])}</h3>'
        f'<p>{esc(f["note"])}</p>'
        f'</div>'
        for f in data.get("forthcoming", [])
    )

    search_index = [
        {
            "name": r["name"],
            "place": r["place"],
            "lot": r["sig_name"],
            "rank": r["rank"],
            "href": f"/{lst['slug']}/{r['slug']}/",
        }
        for r in entries
    ]

    r1 = entries[0]
    json_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "SUMMA CURA",
        "url": f"{SITE_URL}/",
        "description": "Ranked specimen guides to independent workshops and roasteries whose craft ships worldwide.",
    }

    return (
        head_html(
            f"SUMMA CURA — Independent Craft Guides & The World’s 100 Best Specialty Coffee Roasters ({season})",
            "Summa Cura ranks independent workshops whose craft ships to your door—anchored by each house’s signature piece and copperplate specimen ledger.",
            "/",
            json_ld,
        )
        + f"""<body>
{header_html()}
<main class="wrap">
  <section class="home-lead-band">
    <div>
      <p class="eyebrow">{esc(season)} Inaugural Edition · {n} Workshops Across {num_countries} Countries</p>
      <h1>{esc(lst["title"])}</h1>
      <p class="lead">Independent roasteries buying farm-traceable lots and roasting in-house—ranked by multi-roaster purveyor stockists and specialist brewer consensus, anchored by each workshop’s signature seasonal coffee.</p>
      <div class="cta-row">
        <a href="/{esc(lst["slug"])}/" class="btn-ink">Read All {n} Roasters →</a>
        <a href="/eligibility/" class="btn-ink ghost">Eligibility &amp; Exclusions</a>
      </div>
    </div>
    <div>
      <a href="/{esc(lst["slug"])}/{esc(r1["slug"])}/">
        <img class="art-plate" src="/illus/{esc(lst["slug"])}/{esc(r1["slug"])}.webp" alt="{esc(r1["name"])} — {esc(r1["sig_name"])}" width="900" height="600" fetchpriority="high">
      </a>
      <p class="caps" style="text-align:center;margin-top:6px;">N° 1 · {esc(r1["name"])} ({esc(r1["place"])}) — {esc(r1["sig_name"])}</p>
    </div>
  </section>

  <div class="search-band">
    <span class="eyebrow">Search the {esc(season)} Ledger</span>
    <div class="find-box">
      <input type="search" id="homeSearch" placeholder="Find a roastery, city, country, or signature lot…" autocomplete="off" spellcheck="false">
      <div class="find-results" id="homeResults"></div>
    </div>
  </div>

  <div class="sec-bar">
    <h2 class="eyebrow">Leading Workshops · N° 1 – N° 8</h2>
    <a href="/{esc(lst["slug"])}/" class="caps">Full 1–{n} Specimen Ledger →</a>
  </div>
  <section class="specimen-grid">
    {"".join(top8_cards)}
  </section>

  <div class="sec-bar">
    <h2 class="eyebrow">Regional N° 1 Houses</h2>
    <a href="/{esc(lst["slug"])}/#filters" class="caps">Filter by Country &amp; Region →</a>
  </div>
  <section class="leaders-strip">
    {"".join(reg_leaders)}
  </section>

  <div class="sec-bar">
    <h2 class="eyebrow">Next Editions in Audit ({esc(season)})</h2>
    <a href="/lists/" class="caps">Edition Schedule →</a>
  </div>
  <section class="forth-grid">
    {forth_cards}
  </section>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/{esc(lst["slug"])}/">
      <b>Edition I · Coffee Roasters</b>
      <span>All {n} independent roasteries, copperplate plates, and signature lots</span>
    </a>
    <a href="/workshops/">
      <b>For Listed Workshops</b>
      <span>Official vector rank seals, citation lines, and brushed brass workshop plaques</span>
    </a>
    <a href="/eligibility/">
      <b>Strict Independence Gate</b>
      <span>Why conglomerate-acquired brands and toll roasters are excluded</span>
    </a>
  </section>
</main>
{footer_html(data["lists"], season)}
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
      x.lot.toLowerCase().includes(q)
    ).slice(0, 10);
    if (!hits.length) {{ box.style.display = 'none'; return; }}
    box.innerHTML = hits.map(x => `<a href="${{x.href}}"><span>N° ${{x.rank}} · ${{x.name}} <i>(${{x.place}})</i></span><small>${{x.lot}}</small></a>`).join('');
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


def build_list_page(lst: dict, lists: list[dict], season: str) -> str:
    entries = lst["entries"]
    n = len(entries)
    path = f"/{lst['slug']}/"
    num_countries = len({r["country"] for r in entries})

    regions: dict[str, int] = {}
    countries: dict[str, int] = {}
    for r in entries:
        regions[r["region"]] = regions.get(r["region"], 0) + 1
        countries[r["country"]] = countries.get(r["country"], 0) + 1

    reg_btns = [f'<button class="filter-btn active" data-reg="all">All <i>{n}</i></button>']
    for reg, cnt in sorted(regions.items(), key=lambda kv: -kv[1]):
        reg_btns.append(f'<button class="filter-btn" data-reg="{esc(slugify(reg))}">{esc(reg)} <i>{cnt}</i></button>')

    top_countries = [kv for kv in sorted(countries.items(), key=lambda kv: (-kv[1], kv[0])) if kv[1] >= 3]
    cty_btns = [f'<button class="filter-btn active" data-cty="all">All Countries <i>{num_countries}</i></button>']
    for cty, cnt in top_countries:
        cty_btns.append(f'<button class="filter-btn" data-cty="{esc(slugify(cty))}">{esc(cty)} <i>{cnt}</i></button>')

    rows_html = []
    for idx, r in enumerate(entries):
        loading = 'fetchpriority="high"' if idx < 2 else 'loading="lazy"'
        honour_html = "".join(f'<span class="honour-tag">· {esc(h)}</span>' for h in r.get("honours", []))
        search_blob = f"{r['name']} {r['city']} {r['country']} {r['sig_name']} {r['sig_origin']}".lower()
        rows_html.append(
            f'<li class="ledger-row" id="{esc(r["slug"])}" data-rank="{r["rank"]}" '
            f'data-reg="{esc(slugify(r["region"]))}" data-cty="{esc(slugify(r["country"]))}" '
            f'data-q="{esc(search_blob)}">'
            f'<div class="rank-stamp">'
            f'<span class="no-kicker">SUMMA</span>'
            f'<span class="no-num">{r["rank"]}</span>'
            f'<div class="no-rule"></div>'
            f'<span class="no-yr">{esc(season)}</span>'
            f'</div>'
            f'<div class="row-main">'
            f'<h2><a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">{esc(r["name"])}</a></h2>'
            f'<div class="row-sub">'
            f'<span class="row-place">{esc(r["city"])}, {esc(r["country"])} · {esc(r["founded"])}</span>'
            f'{honour_html}'
            f'</div>'
            f'<p class="row-desc">{esc(r["desc"])}</p>'
            f'<dl class="sig-box">'
            f'<div><dt>Signature Lot</dt><dd>{esc(r["sig_name"])}</dd></div>'
            f'<div><dt>Origin</dt><dd>{esc(r["sig_origin"])}</dd></div>'
            f'<div><dt>Format</dt><dd>{esc(r["sig_spec"])}</dd></div>'
            f'</dl>'
            f'<div class="row-foot">'
            f'<a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">Workshop Ledger →</a>'
            f'<a href="{esc(ref_url(r["url"]))}" target="_blank" rel="noopener">Order Direct ↗</a>'
            f'</div>'
            f'</div>'
            f'<div>'
            f'<a href="/{esc(lst["slug"])}/{esc(r["slug"])}/" aria-label="{esc(r["name"])} specimen plate">'
            f'<img class="art-plate" src="/illus/{esc(lst["slug"])}/{esc(r["slug"])}.webp" '
            f'alt="{esc(r["name"])} — {esc(r["sig_name"])}" width="900" height="600" {loading}>'
            f'</a>'
            f'</div>'
            f'</li>'
        )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{lst['title']} ({season}) — SUMMA CURA",
        "url": f"{SITE_URL}{path}",
        "numberOfItems": n,
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": r["rank"],
                "name": r["name"],
                "url": f"{SITE_URL}/{lst['slug']}/{r['slug']}/",
            }
            for r in entries
        ],
    }

    return (
        head_html(
            f"{lst['title']} ({season}) | SUMMA CURA",
            f"{lst['title']}: {lst['scope']}",
            path,
            json_ld,
        )
        + f"""<body>
{header_html(lst["slug"])}
<main class="wrap">
  <section class="list-hero">
    <div>
      <p class="eyebrow">{esc(season)} Edition · Roasted to Order &amp; Shipped Direct</p>
      <h1>{esc(lst["title"])}</h1>
      <p class="lead">{esc(lst["scope"])}</p>
    </div>
    <div class="hero-stats">
      <div><b>{n}</b><span>{esc(lst["unit"])}</span></div>
      <div><b>{num_countries}</b><span>Countries</span></div>
    </div>
  </section>

  <div class="controls-bar" id="filters">
    <div class="filter-group">
      <span class="filter-label">Region</span>
      {"".join(reg_btns)}
    </div>
    <div class="filter-group">
      <span class="filter-label">Country</span>
      {"".join(cty_btns)}
    </div>
    <div class="toolbar-bottom">
      <input type="search" class="inline-search" id="listSearch" placeholder="Filter by roastery, city, country, or coffee lot…" autocomplete="off">
      <div style="display:flex;gap:18px;align-items:baseline;">
        <span class="caps" id="countLabel">Showing {n} of {n}</span>
        <button class="filter-btn" id="orderBtn">Order: 1 → {n}</button>
      </div>
    </div>
  </div>

  <ol id="rankList">
    {"".join(rows_html)}
  </ol>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/workshops/">
      <b>Listed on This Edition?</b>
      <span>Download your official N° 1–{n} SVG seal or request a brushed brass workshop plaque</span>
    </a>
    <a href="/eligibility/#{esc(lst['slug'])}">
      <b>Eligibility &amp; Exclusions</b>
      <span>Why conglomerate-owned coffee brands and toll roasters are disqualified</span>
    </a>
    <a href="/about/">
      <b>About Summa Cura</b>
      <span>How purveyor stockist rosters and brewer consensus shape each edition</span>
    </a>
  </section>
</main>
{footer_html(lists, season)}
<script>
(function() {{
  const list = document.getElementById('rankList');
  const rows = Array.from(list.querySelectorAll('.ledger-row'));
  const regBtns = document.querySelectorAll('[data-reg]');
  const ctyBtns = document.querySelectorAll('[data-cty]');
  const searchInp = document.getElementById('listSearch');
  const countLbl = document.getElementById('countLabel');
  const orderBtn = document.getElementById('orderBtn');
  const total = rows.length;
  let curReg = 'all', curCty = 'all', curQ = '', asc = true;

  function apply() {{
    let vis = 0;
    rows.forEach(r => {{
      const okReg = (curReg === 'all') || (r.dataset.reg === curReg);
      const okCty = (curCty === 'all') || (r.dataset.cty === curCty);
      const okQ = !curQ || r.dataset.q.includes(curQ);
      const show = okReg && okCty && okQ;
      r.style.display = show ? '' : 'none';
      if (show) vis++;
    }});
    countLbl.textContent = `Showing ${{vis}} of ${{total}}`;
  }}

  regBtns.forEach(b => b.addEventListener('click', () => {{
    regBtns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    curReg = b.dataset.reg;
    curCty = 'all';
    ctyBtns.forEach(x => x.classList.toggle('active', x.dataset.cty === 'all'));
    apply();
  }}));

  ctyBtns.forEach(b => b.addEventListener('click', () => {{
    ctyBtns.forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    curCty = b.dataset.cty;
    curReg = 'all';
    regBtns.forEach(x => x.classList.toggle('active', x.dataset.reg === 'all'));
    apply();
  }}));

  searchInp.addEventListener('input', () => {{
    curQ = searchInp.value.trim().toLowerCase();
    apply();
  }});

  orderBtn.addEventListener('click', () => {{
    asc = !asc;
    orderBtn.textContent = asc ? `Order: 1 → ${{total}}` : `Order: ${{total}} → 1`;
    rows.slice().sort((a, b) => {{
      const ra = parseInt(a.dataset.rank, 10), rb = parseInt(b.dataset.rank, 10);
      return asc ? (ra - rb) : (rb - ra);
    }}).forEach(el => list.appendChild(el));
  }});
}})();
</script>
</body>
</html>
"""
    )


def build_entry_page(entry: dict, lst: dict, lists: list[dict], season: str) -> str:
    entries = lst["entries"]
    n = len(entries)
    path = f"/{lst['slug']}/{entry['slug']}/"
    idx = next(i for i, x in enumerate(entries) if x["slug"] == entry["slug"])
    neighbors = [entries[j] for j in (idx - 2, idx - 1, idx + 1, idx + 2) if 0 <= j < n]

    honour_line = " · ".join([f"N° {entry['rank']} in the World"] + entry.get("honours", []))
    nb_cards = "".join(
        f'<article class="spec-card">'
        f'<div class="spec-card-top"><b>N° {nb["rank"]}</b><span>{esc(nb["country"])}</span></div>'
        f'<a href="/{esc(lst["slug"])}/{esc(nb["slug"])}/">'
        f'<img class="art-plate" src="/illus/{esc(lst["slug"])}/{esc(nb["slug"])}.webp" alt="{esc(nb["name"])}" width="900" height="600" loading="lazy">'
        f'</a>'
        f'<h3><a href="/{esc(lst["slug"])}/{esc(nb["slug"])}/">{esc(nb["name"])}</a></h3>'
        f'<p class="sc-place">{esc(nb["place"])}</p>'
        f'</article>'
        for nb in neighbors
    )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": entry["name"],
        "url": entry["url"],
        "description": f"{entry['name']} ({entry['place']}) — Ranked N° {entry['rank']} in {lst['title']} ({season}) by Summa Cura.",
    }

    return (
        head_html(
            f"{entry['name']} — N° {entry['rank']} in {lst['title']} | SUMMA CURA",
            f"{entry['name']} ({entry['place']}) is ranked N° {entry['rank']} in {lst['title']} ({season}). Signature lot: {entry['sig_name']}.",
            path,
            json_ld,
        )
        + f"""<body>
{header_html(lst["slug"])}
<main class="wrap">
  <section class="entry-hero">
    <div>
      <p class="eyebrow"><a href="/{esc(lst["slug"])}/">{esc(lst["title"])}</a> · {esc(season)}</p>
      <h1>{esc(entry["name"])}</h1>
      <p class="row-place" style="margin-top:8px;font-size:20px;">{esc(entry["place"])} · {esc(entry["founded"])}</p>
      <p class="honour-tag" style="margin-top:10px;display:block;">{esc(honour_line)}</p>
      <p style="margin-top:18px;font-size:20.5px;line-height:1.52;max-width:54ch;">{esc(entry["desc"])}</p>
      <div class="cta-row">
        <a href="{esc(ref_url(entry["url"]))}" target="_blank" rel="noopener" class="btn-ink">Order Direct from Workshop ↗</a>
        <a href="/workshops/?w={esc(entry["slug"])}" class="btn-ink ghost">Official N° {entry["rank"]} Seal</a>
      </div>
    </div>
    <div>
      <img class="art-plate" src="/illus/{esc(lst["slug"])}/{esc(entry["slug"])}.webp" alt="{esc(entry["name"])} — {esc(entry["sig_name"])}" width="900" height="600" fetchpriority="high">
    </div>
  </section>

  <dl class="spec-ledger">
    <div><dt>World Standing</dt><dd>N° {entry["rank"]} of {n} · {esc(lst["title"])} ({esc(season)})</dd></div>
    <div><dt>Signature Lot</dt><dd>{esc(entry["sig_name"])}</dd></div>
    <div><dt>Origin</dt><dd>{esc(entry["sig_origin"])}</dd></div>
    <div><dt>Release Format</dt><dd>{esc(entry["sig_spec"])}</dd></div>
    <div><dt>Roastery</dt><dd>{esc(entry["place"])} ({esc(entry["founded"])})</dd></div>
    <div><dt>Good to Know</dt><dd>{esc(entry["know"])}</dd></div>
  </dl>

  <div class="sec-bar">
    <h2 class="eyebrow">Adjacent on the {esc(season)} Ledger</h2>
    <a href="/{esc(lst["slug"])}/#{esc(entry["slug"])}" class="caps">View in Full 1–{n} List →</a>
  </div>
  <section class="neighbor-grid">
    {nb_cards}
  </section>
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_lists_index(data: dict) -> str:
    season = data["season"]
    lists = data["lists"]
    lst = lists[0]
    n = len(lst["entries"])
    num_countries = len({e["country"] for e in lst["entries"]})

    forth_rows = "".join(
        f'<li><strong>{esc(f["title"])}</strong> — <em>{esc(f["pillar"])}</em>. {esc(f["note"])} (In audit for {esc(season)}).</li>'
        for f in data.get("forthcoming", [])
    )

    return (
        head_html(
            f"Editions ({season}) | SUMMA CURA",
            f"Published and forthcoming single-discipline craft editions in Summa Cura ({season}).",
            "/lists/",
        )
        + f"""<body>
{header_html("lists")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">{esc(season)} Guide · Munich</p>
    <h1>Editions</h1>
    <p class="lead-p">Each Summa Cura edition evaluates one independent craft discipline at a time and pairs every ranked workshop with a monochrome copperplate etching of its signature work.</p>

    <section>
      <h2>Published ({esc(season)})</h2>
      <ul>
        <li>
          <a href="/{esc(lst["slug"])}/" style="font-weight:600;text-decoration:underline;text-underline-offset:3px;">{esc(lst["title"])}</a>
          — {n} independent roasteries across {num_countries} countries.
        </li>
      </ul>
    </section>

    <section>
      <h2>In Preparation ({esc(season)})</h2>
      <ul>
        {forth_rows}
      </ul>
    </section>
  </article>
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_workshops_page(data: dict) -> str:
    season = data["season"]
    lists = data["lists"]
    lst = lists[0]
    entries = lst["entries"]

    opts = "".join(
        f'<option value="{esc(r["slug"])}" data-rank="{r["rank"]}" data-name="{esc(r["name"])}">'
        f'N° {r["rank"]} — {esc(r["name"])} ({esc(r["place"])})</option>'
        for r in entries
    )

    r0 = entries[0]
    init_badge = f"{SITE_URL}/badges/{lst['slug']}/{r0['slug']}.svg"
    init_href = f"{SITE_URL}/{lst['slug']}/{r0['slug']}/"
    init_code = f'<a href="{init_href}" title="N° 1 in {lst["title"]} ({season}) — Summa Cura"><img src="{init_badge}" alt="N° 1 — {r0["name"]} · Summa Cura {season}" width="160" height="160"></a>'

    return (
        head_html(
            "For Listed Workshops — Official Seals & Plaques | SUMMA CURA",
            "Official embeddable vector rank seals, citation lines, and workshop plaques for houses listed in Summa Cura.",
            "/workshops/",
        )
        + f"""<body>
{header_html("workshops")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">For Ranked Houses</p>
    <h1>Official Workshop Seals</h1>
    <p class="lead-p">Every workshop ranked in Summa Cura may display its vector rank seal on its website, press page, or wholesale sheet at no cost. Inclusion cannot be bought, applied for, or sponsored.</p>

    <div class="embed-panel">
      <div style="text-align:center;">
        <img id="sealPreview" src="/badges/{esc(lst['slug'])}/{esc(r0['slug'])}.svg" alt="Summa Cura Workshop Seal" width="180" height="180">
      </div>
      <div>
        <label for="wsSelect" class="caps" style="display:block;margin-bottom:6px;">Select Your Workshop</label>
        <select id="wsSelect" class="embed-select">{opts}</select>
        <p class="caps" style="margin-top:14px;">Standard Press Citation</p>
        <p id="citeLine" style="margin-top:4px;font-style:italic;font-size:18px;">N° 1, {esc(lst["title"])} ({esc(season)}), Summa Cura</p>
        <p class="caps" style="margin-top:14px;">HTML Embed Snippet</p>
        <textarea id="embedCode" class="code-snippet" rows="3" readonly>{esc(init_code)}</textarea>
        <div style="margin-top:10px;display:flex;gap:12px;align-items:center;">
          <button type="button" class="btn-ink" id="copyBtn">Copy Embed Code</button>
          <a id="svgDownload" href="/badges/{esc(lst['slug'])}/{esc(r0['slug'])}.svg" download class="btn-ink ghost">Download SVG</a>
        </div>
      </div>
    </div>

    <section>
      <h2>Workshop Wall Plaques &amp; Corrections</h2>
      <p>Listed roasteries and workshops may also order a 20 × 20 cm brushed brass or archival cotton wall plaque bearing their exact rank, city, and edition year, produced at print cost plus fulfillment.</p>
      <p>To request a physical workshop plaque or submit a factual correction to a signature lot, founding year, or address, write to <a href="mailto:editorial@summacura.com" style="text-decoration:underline;">editorial@summacura.com</a> from your workshop domain.</p>
    </section>
  </article>
</main>
{footer_html(lists, season)}
<script>
(function() {{
  const sel = document.getElementById('wsSelect');
  const img = document.getElementById('sealPreview');
  const dl = document.getElementById('svgDownload');
  const code = document.getElementById('embedCode');
  const cite = document.getElementById('citeLine');
  const copyBtn = document.getElementById('copyBtn');
  const slugBase = "{esc(lst['slug'])}";
  const listTitle = "{esc(lst['title'])}";
  const season = "{esc(season)}";

  function update() {{
    const opt = sel.options[sel.selectedIndex];
    const slug = opt.value;
    const rank = opt.dataset.rank;
    const name = opt.dataset.name;
    const svgPath = `/badges/${{slugBase}}/${{slug}}.svg`;
    const fullSvg = `{SITE_URL}${{svgPath}}`;
    const fullEntry = `{SITE_URL}/${{slugBase}}/${{slug}}/`;
    img.src = svgPath;
    dl.href = svgPath;
    cite.textContent = `N° ${{rank}}, ${{listTitle}} (${{season}}), Summa Cura`;
    code.value = `<a href="${{fullEntry}}" title="N° ${{rank}} in ${{listTitle}} (${{season}}) — Summa Cura"><img src="${{fullSvg}}" alt="N° ${{rank}} — ${{name}} · Summa Cura ${{season}}" width="160" height="160"></a>`;
  }}

  const params = new URLSearchParams(window.location.search);
  const w = params.get('w');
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
    setTimeout(() => {{ copyBtn.textContent = 'Copy Embed Code'; }}, 1800);
  }});
}})();
</script>
</body>
</html>
"""
    )


def build_eligibility_page(data: dict) -> str:
    season = data["season"]
    lists = data["lists"]
    sections = []
    for lst in lists:
        rules = "".join(f"<li>{esc(rule)}</li>" for rule in lst["eligible"])
        sections.append(
            f'<section id="{esc(lst["slug"])}">'
            f'<h2>{esc(lst["title"])}</h2>'
            f'<ul>{rules}</ul>'
            f'</section>'
        )

    return (
        head_html(
            "Eligibility Criteria & Conglomerate Exclusions | SUMMA CURA",
            "Admission gates and conglomerate ownership exclusions for Summa Cura editions.",
            "/eligibility/",
        )
        + f"""<body>
{header_html("eligibility")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">Standards</p>
    <h1>Eligibility criteria</h1>
    <p class="lead-p">The same rules apply to every house we evaluate. No business can apply, submit samples, or pay to enter a list, rise on it, or remain on it.</p>
    {"".join(sections)}
  </article>
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_nonslop_pilot_page(bench_data: dict, lists: list[dict], season: str) -> str:
    """Internal lab preview: Non-Slop Review Parsing Pilot (noindex, excluded from sitemap)."""
    pooled = bench_data["pooled"]
    base_head = head_html(
        "Non-Slop Review Parsing Pilot (3 Categories) | SUMMA CURA Lab",
        "Empirical 3-category pilot applying Worth a Journey's two-pass buyer review classification to consumer products.",
        "/lab/nonslop-pilot/",
    ).replace(
        "<meta name=\"viewport\"",
        "<meta name=\"robots\" content=\"noindex,nofollow\">\n  <meta name=\"viewport\"",
        1,
    )

    extra_css = """<style>
.pilot-hero { padding: 36px 0 28px; border-bottom: 2px solid var(--ink); }
.pilot-hero h1 { margin-top: 8px; font-size: clamp(32px, 4.4vw, 52px); font-weight: 500; line-height: 1.06; }
.pilot-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-top: 26px; }
.pilot-stat { padding: 16px 18px; background: var(--panel); border-top: 2px solid var(--ink); }
.pilot-stat small { display: block; font: 500 10px/1.2 var(--mono); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.pilot-stat strong { display: block; margin-top: 6px; font-size: 28px; font-weight: 500; line-height: 1.1; }
.pilot-stat span { display: block; margin-top: 4px; font-size: 14.5px; color: var(--muted); }
.cat-block { margin-top: 48px; }
.cat-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 12px 24px; padding-bottom: 12px; border-bottom: 2px solid var(--ink); }
.cat-head h2 { font-size: 28px; font-weight: 500; }
.cat-meta { font: 500 11px/1.4 var(--mono); letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
.pilot-table-wrap { overflow-x: auto; margin-top: 10px; }
.pilot-table { width: 100%; border-collapse: collapse; font-size: 15.5px; }
.pilot-table th { text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--ink); font: 600 10px/1.2 var(--sans); letter-spacing: .1em; text-transform: uppercase; color: var(--muted); white-space: nowrap; }
.pilot-table td { padding: 12px 8px; border-bottom: 1px solid var(--rule); vertical-align: top; }
.tier-pill { display: inline-block; padding: 2px 7px; font: 500 10px/1.3 var(--mono); text-transform: uppercase; letter-spacing: .06em; border: 1px solid var(--rule); }
.tier-craft { border-color: #1F4734; color: #1F4734; background: rgba(31,71,52,0.08); }
.tier-mid { border-color: #8A6A2B; color: #74551B; background: rgba(138,106,43,0.08); }
.tier-slop { border-color: var(--accent); color: var(--accent); background: rgba(142,47,27,0.08); }
.gate-pill { display: inline-block; padding: 2px 6px; font: 600 9.5px/1.3 var(--mono); text-transform: uppercase; letter-spacing: .06em; border: 1px solid var(--accent); color: #fff; background: var(--accent); }
.gate-ok { display: inline-block; padding: 2px 6px; font: 500 9.5px/1.3 var(--mono); text-transform: uppercase; letter-spacing: .06em; border: 1px solid #1F4734; color: #1F4734; background: rgba(31,71,52,0.06); }
.row-gated { opacity: 0.72; background: rgba(142,47,27,0.03); }
.shift-up { color: #1F4734; font-family: var(--mono); font-size: 12px; font-weight: 500; }
.shift-down { color: var(--accent); font-family: var(--mono); font-size: 12px; font-weight: 500; }
.quote-line { margin-top: 5px; font-size: 14px; line-height: 1.38; color: var(--muted); }
.quote-line b { color: var(--ink); font-weight: 500; }
@media (max-width: 820px) { .pilot-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>"""
    base_head = base_head.replace("</head>", extra_css + "\n</head>", 1)

    cat_sections = []
    for cat in bench_data["categories"]:
        m = cat["metrics"]
        rows_html = []
        for r in cat["rows"]:
            shift = r["rank_shift"]
            shift_cls = "shift-up" if shift > 0 else ("shift-down" if shift < 0 else "")
            shift_txt = f"+{shift}" if shift > 0 else str(shift)
            defects_txt = ", ".join(r.get("top_defects", [])) or "none flagged"
            is_gated = bool(r.get("seller_flagged"))
            row_cls = "row-gated" if is_gated else ""
            flags_txt = ", ".join(r.get("seller_flags", []))
            gate_badge = (
                f'<span class="gate-pill">GATED · {esc(flags_txt or "SHELL")}</span>'
                if is_gated
                else '<span class="gate-ok">ELIGIBLE</span>'
            )
            seller_sum = esc(r.get("seller_summary") or "Amazon 1P / Retail")
            quotes_html = ""
            if r.get("best_quote"):
                quotes_html += f'<div class="quote-line"><b>Strict praise:</b> “{esc(r["best_quote"])}”</div>'
            if r.get("flaw_quote"):
                quotes_html += f'<div class="quote-line"><b>Defect signal:</b> “{esc(r["flaw_quote"])}”</div>'
            rows_html.append(
                f"<tr class='{row_cls}'>"
                f"<td style='font-family:var(--mono);font-weight:500;'>N° {r['nonslop_rank']}</td>"
                f"<td style='font-family:var(--mono);'>#{r['amz_rank']} <span class='{shift_cls}'>({shift_txt})</span></td>"
                f"<td><strong>{esc(r['name'])}</strong> <span class='tier-pill tier-{esc(r['tier'])}'>{esc(r['tier'])}</span>{quotes_html}</td>"
                f"<td>{gate_badge}<div class='quote-line' style='font-family:var(--mono);font-size:11.5px;margin-top:4px;'>{seller_sum}</div></td>"
                f"<td style='font-family:var(--mono);white-space:nowrap;'>{r['amz_stars']:.1f}★ <small style='color:var(--muted)'>({r['amz_ratings']:,})</small></td>"
                f"<td style='font-family:var(--mono);'>{r['clean_reviews']}<br><small style='color:var(--muted)'>-{r['promo_dropped']} promo</small></td>"
                f"<td style='font-family:var(--mono);'><strong>{r['wilson_low']*100:.1f}%</strong><br><small style='color:var(--muted)'>{r['strict_share']*100:.1f}% ({r['strict_count']}/{r['clean_reviews']})</small></td>"
                f"<td style='font-family:var(--mono);'>{r['failure_share']*100:.0f}%<br><small style='color:var(--muted)'>{esc(defects_txt)}</small></td>"
                f"</tr>"
            )

        auc_rev = m.get("auc_review_only_wilson", m["auc_wilson_low"])
        auc_gated = m.get("auc_seller_gated_wilson", auc_rev)
        cat_sections.append(
            f"""<section class="cat-block" id="{esc(cat['category'])}">
  <div class="cat-head">
    <div>
      <h2>{esc(cat['category_title'])}</h2>
      <p style="color:var(--muted);font-style:italic;margin-top:2px;">{esc(cat['subtitle'])}</p>
    </div>
    <div class="cat-meta">
      AUC: {m['auc_amz_stars']:.3f} (★) → {auc_rev:.3f} (Reviews) → {auc_gated:.3f} (Seller-Gated) ·
      Top-4 Slop: {m.get('amz_top4_slop', 0)} → {m.get('nonslop_top4_slop', 0)} ·
      Gated: {m.get('sellers_flagged', 0)}
    </div>
  </div>
  <div class="pilot-table-wrap">
    <table class="pilot-table">
      <thead>
        <tr>
          <th>SC</th>
          <th>Amz (Δ)</th>
          <th>Product &amp; Buyer Evidence</th>
          <th>Seller &amp; Trademark Provenance</th>
          <th>Amazon</th>
          <th>Clean n</th>
          <th>Wilson Low (Strict)</th>
          <th>Failure % &amp; Defects</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>
</section>"""
        )

    auc_rev_p = pooled.get("auc_review_only_wilson", pooled["auc_wilson_low"])
    auc_gated_p = pooled.get("auc_seller_gated_wilson", auc_rev_p)
    sellers_flagged_p = pooled.get("total_sellers_flagged", 0)
    return (
        base_head
        + f"""<body>
{header_html()}
<main class="wrap">
  <section class="pilot-hero">
    <p class="eyebrow">Lab Experiment · Non-Indexed Research Prototype</p>
    <h1>Non-Slop Product Review &amp; Seller Provenance Pilot</h1>
    <p class="lead-p">Combining Worth a Journey’s two-pass review classification and 95% Wilson lower bound with live Amazon <code>/sp</code> seller-address &amp; USPTO trademark provenance filtering across <strong>{pooled['total_products']} products</strong> ({pooled['total_clean_reviews']:,} clean reviews, {pooled['total_promo_dropped']} promo dropped, {sellers_flagged_p} white-label sellers gated).</p>
    <div class="pilot-stats">
      <div class="pilot-stat">
        <small>Pooled Craft AUC (Amazon ★)</small>
        <strong>{pooled['auc_amz_stars']:.3f}</strong>
        <span>Random coin-flip on stars alone</span>
      </div>
      <div class="pilot-stat">
        <small>Reviews Only → Seller-Gated AUC</small>
        <strong>{auc_rev_p:.3f} → {auc_gated_p:.3f}</strong>
        <span>Up to 0.917 AUC in Chef’s Knives</span>
      </div>
      <div class="pilot-stat">
        <small>White-Label Sellers Gated</small>
        <strong>{sellers_flagged_p} / 30</strong>
        <span>0 false positives on craft makers; 0 Top-4 slop</span>
      </div>
      <div class="pilot-stat">
        <small>Promo / Vine Reviews Filtered</small>
        <strong>{pooled['total_promo_dropped']}</strong>
        <span>Regex + Claude Haiku 4.5 2-pass filter</span>
      </div>
    </div>
  </section>
  {"".join(cat_sections)}
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_about_page(data: dict) -> str:
    season = data["season"]
    lists = data["lists"]
    return (
        head_html(
            "About | SUMMA CURA",
            "About Summa Cura: ranked specimen guides to independent workshops and roasteries whose craft ships worldwide.",
            "/about/",
        )
        + f"""<body>
{header_html("about")}
<main class="wrap">
  <article class="about-page">
    <p class="eyebrow">Munich · {esc(season)}</p>
    <h1>About Summa Cura</h1>
    <p class="lead-p">Commercial review sites recommend whichever brand pays the highest affiliate commission, and legacy magazines keep praising heritage labels years after private-equity roll-ups move production offshore. Summa Cura is an independent specimen guide to workshops still doing the work properly.</p>

    <section>
      <h2>How Editions Are Compiled</h2>
      <p>Edited in Munich, Germany, Summa Cura focuses on workshops whose craft ships to your door—starting with specialty coffee roasters and expanding into kitchen bladesmiths, welted shoemakers, independent watchmakers, and woollen mills.</p>
      <p>Rather than relying on mass consumer star ratings, each edition cross-references the stockist rosters of the world’s strictest multi-brand purveyors with specialist practitioner discussions, then verifies independent ownership and in-house production.</p>
    </section>

    <section>
      <h2>Specimen Plates &amp; Independence</h2>
      <p>Every ranked workshop is anchored by a concrete signature release and an archival monochrome copperplate etching drawn from the real piece. We carry no display advertising, run no paid placements, and hold no financial stake in any workshop we rank.</p>
    </section>
  </article>
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_llms_txt(data: dict) -> str:
    season = data["season"]
    lst = data["lists"][0]
    lines = [
        f"# SUMMA CURA ({SITE_URL})",
        f"> Independent craft specimen guide ({season} Edition, edited in Munich).",
        "",
        f"## {lst['title']} ({SITE_URL}/{lst['slug']}/)",
        lst["scope"],
        "",
    ]
    for r in lst["entries"]:
        lines.append(
            f"{r['rank']}. {r['name']} ({r['place']}) — Signature lot: {r['sig_name']} ({r['sig_origin']}). {SITE_URL}/{lst['slug']}/{r['slug']}/"
        )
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
    lists = data["lists"]

    DIST.mkdir(parents=True, exist_ok=True)
    for child in DIST.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

    # Copy copperplate etchings into dist/illus/
    if STATIC_ILLUS.exists():
        shutil.copytree(STATIC_ILLUS, DIST / "illus")

    (DIST / "index.html").write_text(build_home(data), encoding="utf-8")

    for slug, html_str in (
        ("lists", build_lists_index(data)),
        ("workshops", build_workshops_page(data)),
        ("eligibility", build_eligibility_page(data)),
        ("about", build_about_page(data)),
    ):
        d = DIST / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(html_str, encoding="utf-8")

    urls = ["/", "/lists/", "/workshops/", "/eligibility/", "/about/"]

    for lst in lists:
        ldir = DIST / lst["slug"]
        ldir.mkdir(parents=True, exist_ok=True)
        (ldir / "index.html").write_text(build_list_page(lst, lists, season), encoding="utf-8")
        urls.append(f"/{lst['slug']}/")

        bdir = DIST / "badges" / lst["slug"]
        bdir.mkdir(parents=True, exist_ok=True)

        for entry in lst["entries"]:
            edir = ldir / entry["slug"]
            edir.mkdir(parents=True, exist_ok=True)
            (edir / "index.html").write_text(
                build_entry_page(entry, lst, lists, season), encoding="utf-8"
            )
            urls.append(f"/{lst['slug']}/{entry['slug']}/")

            (bdir / f"{entry['slug']}.svg").write_text(
                standalone_badge_svg(entry["rank"], entry["name"], lst["arc"], season),
                encoding="utf-8",
            )

    (DIST / "llms.txt").write_text(build_llms_txt(data), encoding="utf-8")
    (DIST / "favicon.svg").write_text(build_favicon_svg(), encoding="utf-8")

    # Optional non-indexed Lab Pilot page (excluded from sitemap.xml)
    pilot_json = ROOT / "data" / "bench_nonslop" / "results.json"
    if pilot_json.exists():
        bench_data = json.loads(pilot_json.read_text(encoding="utf-8"))
        pilot_html = build_nonslop_pilot_page(bench_data, lists, season)
        lab_dir = DIST / "lab" / "nonslop-pilot"
        lab_dir.mkdir(parents=True, exist_ok=True)
        (lab_dir / "index.html").write_text(pilot_html, encoding="utf-8")
        if (ROOT / "proposals_static").exists():
            (ROOT / "proposals_static" / "nonslop-pilot.html").write_text(pilot_html, encoding="utf-8")
    (DIST / "404.html").write_text(
        head_html("Page Not Found | SUMMA CURA", "Page not found.", "/404.html")
        + f'<body>{header_html()}<main class="wrap"><article class="about-page"><h1>404 — Page not found</h1><p class="lead-p"><a href="/coffee-roasters/">Explore The World’s 100 Best Specialty Coffee Roasters →</a></p></article></main>{footer_html(lists, season)}</body></html>',
        encoding="utf-8",
    )
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")

    sitemap_items = "\n".join(
        f"  <url><loc>{SITE_URL}{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls
    )
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    print(f"Built SUMMA CURA Specimen Ledger: {len(urls)} canonical pages + 100 etchings + 100 SVG seals in {DIST}")


if __name__ == "__main__":
    main()
