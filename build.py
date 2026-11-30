#!/usr/bin/env python3
"""
SUMMA CURA (summacura.com) — Static Broadsheet & Guild Hallmark Compiler
Compiles data/lists.json into ./dist with zero external dependencies.
Each list ranks strictly one comparable craft discipline (never mixing categories).
"""

import html
import json
import math
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "lists.json"
DIST = ROOT / "dist"
SITE_URL = "https://summacura.com"
TODAY = date.today().isoformat()

BRASS_STOPS = ["#b89b5e", "#efe2be", "#9b7e43", "#f6edd3", "#b19355", "#dfcda0"]
FOREST = "#15261E"
FOREST_DEEP = "#0B1510"
OXBLOOD = "#8C2D19"


def esc(val: str) -> str:
    return html.escape(str(val), quote=True)


def slugify(text: str) -> str:
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "item"


def cushion_oct(x: float, y: float, w: float, h: float, c: float) -> str:
    """Chamfered square Guild Assay Hallmark border."""
    x2, y2 = x + w, y + h
    return (
        f"M{x + c:.2f} {y:.2f}L{x2 - c:.2f} {y:.2f}L{x2:.2f} {y + c:.2f}"
        f"L{x2:.2f} {y2 - c:.2f}L{x2 - c:.2f} {y2:.2f}L{x + c:.2f} {y2:.2f}"
        f"L{x:.2f} {y2 - c:.2f}L{x:.2f} {y + c:.2f}Z"
    )


def rosette_guilloche(cx: float, cy: float, r: float, amp: float, lobes: int, strands: int) -> str:
    """Phase-shifted rose-engine guilloché engraving."""
    steps = lobes * 14
    paths = []
    for k in range(strands):
        ph = 2.0 * math.pi * k / strands
        pts = []
        for i in range(steps):
            t = 2.0 * math.pi * i / steps
            rr = r + amp * math.sin(lobes * t + ph)
            px = cx + rr * math.cos(t)
            py = cy + rr * math.sin(t)
            pts.append(f"{px:.2f} {py:.2f}")
        paths.append("M" + "L".join(pts) + "Z")
    return "".join(paths)


def fleuron_path(cx: float, cy: float, r: float) -> str:
    w = r * 0.25
    return (
        f"M{cx:.2f} {cy - r:.2f}Q{cx + w:.2f} {cy - w:.2f} {cx + r:.2f} {cy:.2f}"
        f"Q{cx + w:.2f} {cy + w:.2f} {cx:.2f} {cy + r:.2f}Q{cx - w:.2f} {cy + w:.2f} {cx - r:.2f} {cy:.2f}"
        f"Q{cx - w:.2f} {cy - w:.2f} {cx:.2f} {cy - r:.2f}Z"
    )


def build_seal_defs() -> str:
    stops = "".join(
        f'<stop offset="{i / (len(BRASS_STOPS) - 1):.2f}" stop-color="{c}"/>'
        for i, c in enumerate(BRASS_STOPS)
    )
    lg_weave = rosette_guilloche(160, 160, 122, 8.5, 20, 8)
    in_weave = rosette_guilloche(160, 160, 74, 6.0, 16, 8)
    sm_weave = rosette_guilloche(80, 80, 58, 4.5, 16, 6)

    return f"""<svg class="sealdefs" width="0" height="0" aria-hidden="true" focusable="false">
<defs>
  <linearGradient id="sc-brass" x1="0" y1="0" x2="1" y2="1">{stops}</linearGradient>
  <linearGradient id="sc-brass-r" x1="1" y1="0" x2="0" y2="1">{stops}</linearGradient>
  <radialGradient id="sc-ivory" cx="42%" cy="32%" r="78%">
    <stop offset="0" stop-color="#FDFCF8"/>
    <stop offset="0.72" stop-color="#F5F2E9"/>
    <stop offset="1" stop-color="#E6E0D0"/>
  </radialGradient>
  <radialGradient id="sc-forest" cx="38%" cy="30%" r="85%">
    <stop offset="0" stop-color="#1D3328"/>
    <stop offset="1" stop-color="{FOREST_DEEP}"/>
  </radialGradient>

  <path id="sc-arc-top" d="M 60 160 A 100 100 0 0 1 260 160"/>
  <path id="sc-arc-bot" d="M 54 160 A 106 106 0 0 0 266 160"/>

  <mask id="sc-mask-lg"><path d="{lg_weave}" fill="none" stroke="#fff" stroke-width="0.9"/></mask>
  <mask id="sc-mask-sm"><path d="{sm_weave}" fill="none" stroke="#fff" stroke-width="0.9"/></mask>

  <symbol id="sc-stamp" viewBox="0 0 160 160">
    <path d="{cushion_oct(5, 5, 150, 150, 22)}" fill="url(#sc-brass)"/>
    <path d="{cushion_oct(9.5, 9.5, 141, 141, 18)}" fill="url(#sc-forest)"/>
    <path d="{cushion_oct(13.5, 13.5, 133, 133, 15)}" fill="none" stroke="url(#sc-brass)" stroke-width="0.9" opacity="0.78"/>
    <rect x="0" y="0" width="160" height="160" fill="url(#sc-brass-r)" mask="url(#sc-mask-sm)"/>
    <circle cx="80" cy="80" r="49" fill="url(#sc-brass)"/>
    <circle cx="80" cy="80" r="46.5" fill="url(#sc-ivory)"/>
    <circle cx="80" cy="80" r="42" fill="none" stroke="{FOREST}" stroke-width="0.65" stroke-dasharray="1.2 3"/>
  </symbol>

  <symbol id="sc-medal" viewBox="0 0 320 320">
    <path d="{cushion_oct(8, 8, 304, 304, 42)}" fill="url(#sc-brass)"/>
    <path d="{cushion_oct(16, 16, 288, 288, 36)}" fill="url(#sc-forest)"/>
    <path d="{cushion_oct(23, 23, 274, 274, 31)}" fill="none" stroke="url(#sc-brass)" stroke-width="1.15"/>
    <rect x="0" y="0" width="320" height="320" fill="url(#sc-brass-r)" mask="url(#sc-mask-lg)"/>
    <circle cx="160" cy="160" r="115" fill="url(#sc-brass)"/>
    <circle cx="160" cy="160" r="111.5" fill="url(#sc-ivory)"/>
    <circle cx="160" cy="160" r="87" fill="none" stroke="{FOREST}" stroke-width="0.85"/>
    <path d="{in_weave}" fill="none" stroke="#8F8A7C" stroke-width="0.55" opacity="0.65"/>
    <circle cx="160" cy="160" r="61" fill="url(#sc-ivory)"/>
    <circle cx="160" cy="160" r="57" fill="none" stroke="{OXBLOOD}" stroke-width="0.8" stroke-dasharray="1.2 3.6"/>
  </symbol>
</defs>
</svg>"""


def stamp_svg(rank: int, season: str) -> str:
    s = str(rank)
    fs = 40 if len(s) <= 2 else 31
    y = 92 if len(s) <= 2 else 90
    return (
        f'<svg class="seal" viewBox="0 0 160 160" role="img" aria-label="N° {rank}">'
        f'<use href="#sc-stamp"/>'
        f'<text x="80" y="54" text-anchor="middle" class="s-no">N°</text>'
        f'<text x="80" y="{y}" text-anchor="middle" class="s-rank" style="font-size:{fs}px">{s}</text>'
        f'<text x="80" y="114" text-anchor="middle" class="s-year">{esc(season)}</text>'
        f'</svg>'
    )


def medal_svg(arc_top: str, center_num: str | int, season: str, is_rank: bool = True) -> str:
    arc = esc(arc_top.upper())
    bot = esc(f"SUMMA CURA · {season}")
    s = str(center_num)
    n = len(arc_top)
    arc_fs = 10.6 if n >= 26 else (11.6 if n >= 22 else 12.5)
    arc_ls = 1.2 if n >= 26 else 1.8
    if is_rank:
        fs = 66 if len(s) == 1 else 56
        center = (
            f'<text x="160" y="131" text-anchor="middle" class="m-no">N°</text>'
            f'<text x="160" y="185" text-anchor="middle" class="m-num" style="font-size:{fs}px">{esc(s)}</text>'
        )
    else:
        center = (
            f'<text x="160" y="131" text-anchor="middle" class="m-no">TOP</text>'
            f'<text x="160" y="185" text-anchor="middle" class="m-num" style="font-size:56px">{esc(s)}</text>'
        )
    fl_l = fleuron_path(60, 160, 4.8)
    fl_r = fleuron_path(260, 160, 4.8)
    return (
        f'<svg class="medal" viewBox="0 0 320 320" role="img" aria-label="{arc}">'
        f'<use href="#sc-medal"/>'
        f'<text class="m-arc" style="font-size:{arc_fs}px;letter-spacing:{arc_ls}px">'
        f'<textPath href="#sc-arc-top" startOffset="50%" text-anchor="middle">{arc}</textPath></text>'
        f'<text class="m-arc" style="font-size:11.5px;letter-spacing:2.4px">'
        f'<textPath href="#sc-arc-bot" startOffset="50%" text-anchor="middle">{bot}</textPath></text>'
        f'<path d="{fl_l}" fill="{OXBLOOD}"/><path d="{fl_r}" fill="{OXBLOOD}"/>'
        f'{center}'
        f'</svg>'
    )


SITE_CSS = """
/* SUMMA CURA — Broadsheet & Guild Hallmark Annual
   Oxford ivory paper (#F8F7F3), deep forest-slate ink (#141D18), Venetian oxblood (#8C2D19),
   one unified book serif (EB Garamond), ruled columns, zero boxed cards, zero mixed categories. */
:root {
  --bg: #F8F7F3;
  --ink: #141D18;
  --muted: #5B645F;
  --rule: #D6D4CC;
  --accent: #8C2D19;
  --tint: rgba(20, 29, 24, 0.045);
  --serif: "EB Garamond", Baskerville, "Iowan Old Style", Georgia, serif;
  --pad: clamp(18px, 4vw, 48px);
  --max: 1180px;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0B100E;
    --ink: #E8E6DF;
    --muted: #8E9892;
    --rule: #232D28;
    --accent: #C85A42;
    --tint: rgba(232, 230, 223, 0.05);
  }
}

* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  color: var(--ink);
  font: 400 18px/1.5 var(--serif);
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

.caps, .kicker, .mast-nav, .filter-links, .doors b, .lines b, .figures dd {
  font-size: 12px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
}

/* Hallmark SVGs */
.sealdefs { position: absolute; width: 0; height: 0; overflow: hidden; }
.seal {
  display: block;
  width: 100%;
  height: auto;
  filter: drop-shadow(0 1px 2px rgba(15, 25, 20, .20)) drop-shadow(0 5px 10px rgba(15, 25, 20, .10));
}
.seal .s-no { font: 600 11.5px var(--serif); letter-spacing: .14em; fill: #8C2D19; }
.seal .s-rank { font: 500 40px var(--serif); fill: #141D18; }
.seal .s-year { font: 600 9.5px var(--serif); letter-spacing: .13em; fill: #5B645F; }

.medal {
  display: block;
  width: 100%;
  height: auto;
  filter: drop-shadow(0 2px 4px rgba(15, 25, 20, .22)) drop-shadow(0 8px 18px rgba(15, 25, 20, .12));
}
.medal .m-arc { font: 600 12px var(--serif); fill: #141D18; }
.medal .m-no { font: 600 13.5px var(--serif); letter-spacing: .16em; fill: #8C2D19; }
.medal .m-num { font: 500 58px var(--serif); fill: #141D18; }

/* Masthead — Oxford Heavy-Over-Thin Rule */
.mast-in {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 24px;
  flex-wrap: wrap;
  padding: 22px 0 14px;
  border-top: 3px solid var(--ink);
  margin-top: 14px;
  border-bottom: 1px solid var(--ink);
}
.wordmark {
  font: 500 32px/1 var(--serif);
  letter-spacing: .08em;
  white-space: nowrap;
}
.wordmark .fleuron {
  display: inline-block;
  color: var(--accent);
  font-size: .56em;
  vertical-align: .2em;
  margin-right: .4em;
  letter-spacing: 0;
}
nav.mast-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  color: var(--muted);
}
nav.mast-nav a:hover, nav.mast-nav a.active { color: var(--ink); }

/* Section Header Rule */
.sec-head {
  border-top: 2px solid var(--ink);
  padding-top: 9px;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 20px;
}
.sec-head a { color: var(--muted); }
.sec-head a:hover { color: var(--ink); }
.sec-head a::after { content: " →"; }

/* Front Page — Ruled 4-Column Edition Broadsheet (One Pure Craft Discipline Per Column) */
.editions-band {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  padding-top: 32px;
  padding-bottom: 12px;
}
.ed-col {
  padding: 0 22px;
  border-left: 1px solid var(--rule);
  display: flex;
  flex-direction: column;
}
.ed-col:first-child { padding-left: 0; border-left: 0; }
.ed-col:last-child { padding-right: 0; }

.ed-cartouche {
  width: 58%;
  max-width: 148px;
  margin: 0 auto 18px;
  transition: transform .25s ease;
}
.ed-col:hover .ed-cartouche { transform: translateY(-3px); }

.ed-kicker {
  font-size: 11px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
  text-align: center;
}
.ed-title {
  font-size: 24px;
  font-weight: 500;
  line-height: 1.14;
  letter-spacing: -.012em;
  text-align: center;
  margin: 5px 0 18px;
}
.ed-title a:hover {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 4px;
}
.ed-top5 { border-top: 1px solid var(--ink); }
.ed-top5 li { border-bottom: 1px solid var(--rule); }
.ed-top5 a {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 8px;
  padding: 10px 0 9px;
  align-items: baseline;
}
.ed-top5 u {
  text-decoration: none;
  font-size: 14px;
  font-weight: 600;
  color: var(--accent);
  font-variant-numeric: lining-nums;
}
.ed-top5 li:nth-child(n+2) u { color: var(--muted); font-weight: 500; }
.ed-top5 b {
  font-weight: 500;
  font-size: 17.5px;
  line-height: 1.2;
  display: block;
}
.ed-top5 a:hover b {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}
.ed-top5 i {
  font-style: italic;
  font-size: 14.5px;
  color: var(--muted);
  display: block;
  margin-top: 1px;
}
.ed-all {
  margin-top: 14px;
  font-size: 11.5px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--ink);
  align-self: flex-start;
  border-bottom: 1px solid var(--ink);
  padding-bottom: 1px;
}
.ed-all::after { content: " →"; }

/* Search + Almanac Lines */
.search-strip {
  margin-top: 52px;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 24px;
  flex-wrap: wrap;
  border-top: 2px solid var(--ink);
  padding-top: 10px;
}
.find-box {
  position: relative;
  width: 320px;
  max-width: 100%;
}
.find-box input {
  width: 100%;
  font: italic 400 17px var(--serif);
  padding: 5px 0;
  border: 0;
  border-bottom: 1px solid var(--muted);
  background: transparent;
  color: var(--ink);
  outline: none;
}
.find-box input:focus { border-bottom-color: var(--ink); }
.find-results {
  position: absolute;
  left: 0; right: 0; top: 100%;
  z-index: 25;
  background: var(--bg);
  border: 1px solid var(--ink);
  max-height: 300px;
  overflow-y: auto;
  display: none;
}
.find-results a {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 12px;
  border-bottom: 1px solid var(--rule);
  font-size: 16px;
}
.find-results a:hover { background: var(--tint); }
.find-results small { color: var(--muted); font-style: italic; }

.lines ol { margin-top: 6px; }
.lines li { border-bottom: 1px solid var(--rule); }
.lines li a {
  display: grid;
  grid-template-columns: 68px minmax(0, 1.2fr) minmax(0, 1.1fr) auto;
  gap: 4px 24px;
  align-items: baseline;
  padding: 15px 0 14px;
}
.lines u {
  text-decoration: none;
  font-size: 16px;
  color: var(--accent);
  font-weight: 600;
  white-space: nowrap;
  font-variant-numeric: lining-nums;
}
.lines span {
  font-size: 23px;
  line-height: 1.15;
  font-weight: 500;
  letter-spacing: -.01em;
}
.lines i {
  font-style: italic;
  color: var(--muted);
  font-size: 17px;
}
.lines b {
  color: var(--muted);
  text-align: right;
  white-space: nowrap;
}
.lines li a:hover span {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}

/* Three Ruled Doors */
.doors {
  margin-top: 64px;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
}
.doors a {
  border-top: 2px solid var(--ink);
  border-left: 1px solid var(--rule);
  padding: 13px 20px 6px;
  display: grid;
  gap: 7px;
  align-content: start;
}
.doors a:first-child { border-left: 0; padding-left: 0; }
.doors b { color: var(--muted); }
.doors span { font-size: 21px; line-height: 1.22; font-weight: 500; }
.doors span::after { content: " →"; color: var(--muted); }
.doors a:hover span {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}

/* Dedicated Single-Category List Page */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 210px;
  gap: 48px;
  align-items: end;
  padding-top: clamp(36px, 5.5vw, 64px);
  padding-bottom: 34px;
}
.kicker { color: var(--muted); margin-bottom: 12px; }
.kicker a:hover { color: var(--ink); }
.hero h1 {
  font-size: clamp(38px, 5.4vw, 68px);
  line-height: 1;
  font-weight: 500;
  letter-spacing: -.022em;
  max-width: 14em;
  text-wrap: balance;
}
.scope {
  margin-top: 18px;
  font-size: 21px;
  color: var(--muted);
  max-width: 48ch;
}
.figures {
  display: flex;
  flex-wrap: wrap;
  row-gap: 12px;
  margin-top: 26px;
}
.figures div {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 0 22px;
  border-left: 1px solid var(--rule);
}
.figures div:first-child { padding-left: 0; border-left: 0; }
.figures dt {
  font-size: 28px;
  line-height: 1;
  font-weight: 500;
  font-variant-numeric: lining-nums;
}
.figures dd { color: var(--muted); }

.list-bar {
  margin-top: 28px;
  border-top: 2px solid var(--ink);
  border-bottom: 1px solid var(--rule);
  padding: 10px 0;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 12px 28px;
}
.filter-links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 20px;
}
.filter-btn {
  background: none;
  border: 0;
  padding: 0 0 2px;
  font: inherit;
  letter-spacing: inherit;
  text-transform: inherit;
  color: var(--muted);
  cursor: pointer;
}
.filter-btn:hover { color: var(--ink); }
.filter-btn.active {
  color: var(--ink);
  border-bottom: 1px solid var(--ink);
}
.filter-btn i { font-style: normal; opacity: .68; }

.entry-row {
  display: grid;
  grid-template-columns: 92px minmax(0, 1fr) 190px;
  column-gap: 30px;
  padding: 28px 0 30px;
  border-bottom: 1px solid var(--rule);
  align-items: start;
}
.entry-seal { width: 82px; display: block; }
.entry-body h2 {
  font-size: clamp(25px, 2.6vw, 34px);
  line-height: 1.08;
  font-weight: 500;
  letter-spacing: -.014em;
}
.entry-body h2 a:hover {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 4px;
}
.entry-by {
  margin-top: 6px;
  font-style: italic;
  font-size: 18px;
  color: var(--muted);
}
.entry-desc {
  margin-top: 12px;
  font-size: 18.5px;
  line-height: 1.48;
  max-width: 60ch;
}
.entry-links {
  margin-top: 14px;
  display: flex;
  gap: 22px;
  font-size: 12px;
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.entry-links a {
  border-bottom: 1px solid var(--rule);
  padding-bottom: 1px;
}
.entry-links a:hover { color: var(--ink); border-bottom-color: var(--ink); }
.entry-meta {
  font-size: 11.5px;
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
  text-align: right;
  padding-top: 6px;
  line-height: 1.5;
}
.entry-meta span { display: block; }

/* Single Maker Detail */
.spec-rows { border-top: 2px solid var(--ink); margin: 24px 0 26px; max-width: 580px; }
.spec-rows div {
  display: grid;
  grid-template-columns: 145px 1fr;
  gap: 16px;
  align-items: baseline;
  padding: 12px 0;
  border-bottom: 1px solid var(--rule);
}
.spec-rows dt { font-size: 12px; letter-spacing: .11em; text-transform: uppercase; color: var(--muted); }
.spec-rows dd { font-size: 18.5px; }

.btn-ink {
  display: inline-block;
  padding: 11px 24px;
  background: var(--ink);
  color: var(--bg);
  border: 1px solid var(--ink);
  font: 500 12.5px var(--serif);
  letter-spacing: .13em;
  text-transform: uppercase;
  cursor: pointer;
}
.btn-ink.ghost { background: transparent; color: var(--ink); }
.btn-ink.ghost:hover { background: var(--ink); color: var(--bg); }

/* Prose Pages (/about/, /eligibility/) */
.about-page { padding-top: clamp(36px, 5.5vw, 64px); }
.about-page h1 {
  font-size: clamp(38px, 5.6vw, 68px);
  line-height: 1;
  font-weight: 500;
  letter-spacing: -.022em;
}
.about-page .lead-p {
  margin-top: 26px;
  max-width: 35em;
  font-size: clamp(21px, 2.2vw, 25px);
  line-height: 1.38;
}
.about-page section { max-width: 62ch; margin-top: 42px; }
.about-page h2 {
  font-size: 12px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
  border-top: 2px solid var(--ink);
  padding-top: 9px;
  margin-bottom: 14px;
}
.about-page p { font-size: 20px; line-height: 1.52; }
.about-page p + p { margin-top: 12px; }
.about-page ul li {
  font-size: 19px;
  line-height: 1.44;
  padding: 10px 0 10px 20px;
  position: relative;
  border-bottom: 1px solid var(--rule);
}
.about-page ul li::before { content: "–"; position: absolute; left: 0; color: var(--muted); }

/* Footer — Double Oxford Rule */
.bottom {
  margin-top: auto;
  padding-top: 72px;
  padding-bottom: 56px;
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) repeat(2, minmax(0, 1fr));
  gap: 22px 32px;
  align-items: start;
}
.bottom::before {
  content: "";
  grid-column: 1 / -1;
  border-top: 3px double var(--ink);
}
.bottom-house .wordmark { font-size: 26px; }
.bottom-house p { margin-top: 8px; font-size: 15.5px; color: var(--muted); }
.bottom nav {
  display: grid;
  gap: 8px;
  font-size: 12px;
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.bottom nav h3 { font: inherit; letter-spacing: inherit; color: var(--ink); margin-bottom: 2px; }
.bottom nav a:hover { color: var(--ink); }

@media (max-width: 920px) {
  .editions-band { grid-template-columns: 1fr 1fr; row-gap: 40px; }
  .ed-col:nth-child(3) { padding-left: 0; border-left: 0; }
  .hero { grid-template-columns: 1fr; }
  .hero > div:last-child { max-width: 190px; }
  .lines li a { grid-template-columns: 52px 1fr; gap: 2px 12px; }
  .lines i { grid-column: 2; }
  .lines b { display: none; }
  .doors { grid-template-columns: 1fr; }
  .doors a { border-left: 0; padding: 12px 0 18px; }
  .bottom { grid-template-columns: 1fr 1fr; }
  .bottom-house { grid-column: 1 / -1; }
  .entry-row { grid-template-columns: 74px minmax(0, 1fr); }
  .entry-meta { display: none; }
}
@media (max-width: 560px) {
  .editions-band { grid-template-columns: 1fr; }
  .ed-col { padding: 0; border-left: 0; }
  .spec-rows div { grid-template-columns: 1fr; gap: 3px; }
}
"""


def head_html(title: str, description: str, canonical_path: str, json_ld: dict | None = None) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    ld_block = ""
    if json_ld:
        ld_block = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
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
  <link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&display=swap" rel="stylesheet">
  <style>{SITE_CSS}</style>
  {ld_block}
</head>
"""


def header_html(active: str = "") -> str:
    lst_cls = ' class="active"' if active == "lists" else ""
    elg_cls = ' class="active"' if active == "eligibility" else ""
    abt_cls = ' class="active"' if active == "about" else ""
    return f"""{build_seal_defs()}
<header class="mast">
  <div class="mast-in">
    <a href="/" class="wordmark"><span class="fleuron" aria-hidden="true">❖</span>SUMMA CURA</a>
    <nav class="mast-nav">
      <a href="/lists/"{lst_cls}>Lists</a>
      <a href="/eligibility/"{elg_cls}>Eligibility</a>
      <a href="/about/"{abt_cls}>About</a>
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
    <p>Edited in Munich · {esc(season)} Edition</p>
  </div>
  <nav>
    <h3>Lists</h3>
    {list_links}
  </nav>
  <nav>
    <h3>The Guide</h3>
    <a href="/lists/">All lists</a>
    <a href="/eligibility/">Eligibility criteria</a>
    <a href="/about/">About</a>
  </nav>
</footer>
"""


def build_home(data: dict) -> str:
    season = data["season"]
    lists = data["lists"]
    total_ranked = sum(len(lst["entries"]) for lst in lists)

    cols_html = []
    for lst in lists:
        n = len(lst["entries"])
        top_items = []
        for r in lst["entries"][:6]:
            top_items.append(
                f'<li><a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">'
                f'<u>N° {r["rank"]}</u>'
                f'<span><b>{esc(r["name"])}</b><i>{esc(r["byline"])}</i></span>'
                f'</a></li>'
            )
        cols_html.append(
            f'<div class="ed-col">'
            f'<a href="/{esc(lst["slug"])}/" class="ed-cartouche" aria-label="{esc(lst["title"])}">'
            f'{medal_svg(lst["arc"], n, season, False)}'
            f'</a>'
            f'<span class="ed-kicker">{esc(lst["pillar"])} · {esc(season)}</span>'
            f'<h2 class="ed-title"><a href="/{esc(lst["slug"])}/">{n} {esc(lst["short"])}</a></h2>'
            f'<ol class="ed-top5">{"".join(top_items)}</ol>'
            f'<a href="/{esc(lst["slug"])}/" class="ed-all">All {n}</a>'
            f'</div>'
        )

    lead_lines = []
    search_index = []
    for lst in lists:
        for r in lst["entries"]:
            search_index.append(
                {
                    "name": r["name"],
                    "byline": r["byline"],
                    "rank": r["rank"],
                    "list": lst["short"],
                    "href": f"/{lst['slug']}/{r['slug']}/",
                }
            )
        for r in lst["entries"][:3]:
            lead_lines.append(
                f'<li><a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">'
                f'<u>N° {r["rank"]}</u>'
                f'<span>{esc(r["name"])}</span>'
                f'<i>{esc(r["byline"])}</i>'
                f'<b class="caps">{esc(lst["short"])}</b>'
                f'</a></li>'
            )

    return (
        head_html(
            "SUMMA CURA — Ranked Guides to Independent Watchmakers, Shoemakers, Roasters & Presses",
            "Summa Cura: Specialist ranked lists of the world’s best independent watchmakers, welted shoemakers, specialty coffee roasters, and literary presses.",
            "/",
        )
        + f"""<body>
{header_html()}
<main class="wrap">
  <section class="editions-band" aria-label="{esc(season)} Editions">
    {"".join(cols_html)}
  </section>

  <section class="lines">
    <div class="search-strip">
      <h2 class="caps">Leading Across the {esc(season)} Edition</h2>
      <div class="find-box">
        <input type="search" id="homeSearch" placeholder="Find a workshop, roastery, or press…" autocomplete="off" spellcheck="false">
        <div class="find-results" id="homeResults"></div>
      </div>
    </div>
    <ol>
      {"".join(lead_lines)}
    </ol>
  </section>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/eligibility/">
      <b>Eligibility &amp; Standards</b>
      <span>One craft at a time—conglomerates and white-label brands excluded</span>
    </a>
    <a href="/lists/">
      <b>The {esc(season)} Guide</b>
      <span>{len(lists)} specialist lists naming {total_ranked} independent workshops &amp; houses</span>
    </a>
    <a href="/about/">
      <b>About Summa Cura</b>
      <span>Edited in Munich with zero ads, paid placements, or affiliate links</span>
    </a>
  </section>
</main>
{footer_html(lists, season)}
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
      x.byline.toLowerCase().includes(q) ||
      x.list.toLowerCase().includes(q)
    ).slice(0, 10);
    if (!hits.length) {{ box.style.display = 'none'; return; }}
    box.innerHTML = hits.map(x => `<a href="${{x.href}}"><span>N° ${{x.rank}} · ${{x.name}}</span><small>${{x.list}}</small></a>`).join('');
    box.style.display = 'block';
  }});
}})();
</script>
</body>
</html>
"""
    )


def build_lists_index(data: dict) -> str:
    season = data["season"]
    lists = data["lists"]
    total_ranked = sum(len(lst["entries"]) for lst in lists)

    cols_html = []
    for lst in lists:
        n = len(lst["entries"])
        top_items = [
            f'<li><a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">'
            f'<u>N° {r["rank"]}</u>'
            f'<span><b>{esc(r["name"])}</b><i>{esc(r["byline"])}</i></span>'
            f'</a></li>'
            for r in lst["entries"][:5]
        ]
        cols_html.append(
            f'<div class="ed-col">'
            f'<a href="/{esc(lst["slug"])}/" class="ed-cartouche">'
            f'{medal_svg(lst["arc"], n, season, False)}'
            f'</a>'
            f'<span class="ed-kicker">{esc(lst["pillar"])}</span>'
            f'<h2 class="ed-title"><a href="/{esc(lst["slug"])}/">{n} {esc(lst["short"])}</a></h2>'
            f'<p style="font-size:16.5px;color:var(--muted);text-align:center;margin-bottom:18px;">{esc(lst["scope"])}</p>'
            f'<ol class="ed-top5">{"".join(top_items)}</ol>'
            f'<a href="/{esc(lst["slug"])}/" class="ed-all">All {n}</a>'
            f'</div>'
        )

    return (
        head_html(
            f"All Lists ({len(lists)} Specialist Rankings) | SUMMA CURA",
            f"{len(lists)} specialist craft rankings naming {total_ranked} independent workshops and houses.",
            "/lists/",
        )
        + f"""<body>
{header_html("lists")}
<main class="wrap">
  <section class="hero">
    <div>
      <p class="kicker">{esc(season)} Edition · Munich</p>
      <h1>Specialist Craft Lists</h1>
      <p class="scope">{len(lists)} single-discipline lists naming {total_ranked} independent workshops, roasteries, and publishing houses worldwide—never mixing categories.</p>
    </div>
    <div>
      {medal_svg("SUMMA CURA GUIDE", total_ranked, season, False)}
    </div>
  </section>

  <section class="editions-band" style="border-top:2px solid var(--ink);padding-top:32px;">
    {"".join(cols_html)}
  </section>
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_list_page(lst: dict, lists: list[dict], season: str) -> str:
    entries = lst["entries"]
    n = len(entries)
    path = f"/{lst['slug']}/"

    # Country facets with >= 2 entries
    countries: dict[str, list[str]] = {}
    for r in entries:
        countries.setdefault(r["country"], []).append(r["slug"])
    facets = [
        (slugify(country), country, slugs)
        for country, slugs in sorted(countries.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if 2 <= len(slugs) < n
    ]

    facet_btns = [f'<button class="filter-btn active" data-filter="all">All <i>{n}</i></button>']
    for f_slug, f_label, f_slugs in facets:
        facet_btns.append(f'<button class="filter-btn" data-filter="{esc(f_slug)}">{esc(f_label)} <i>{len(f_slugs)}</i></button>')
    facet_btns.append(f'<button class="filter-btn" id="orderBtn">Order: 1 → {n}</button>')

    rows_html = []
    for r in entries:
        row_facets = " ".join(f_slug for f_slug, _, f_slugs in facets if r["slug"] in f_slugs)
        rows_html.append(
            f'<li class="entry-row" data-rank="{r["rank"]}" data-facets="{esc(row_facets)}">'
            f'<a href="/{esc(lst["slug"])}/{esc(r["slug"])}/" class="entry-seal" aria-label="N° {r["rank"]}">'
            f'{stamp_svg(r["rank"], season)}'
            f'</a>'
            f'<div class="entry-body">'
            f'<h2><a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">{esc(r["name"])}</a></h2>'
            f'<p class="entry-by">{esc(r["byline"])}</p>'
            f'<p class="entry-desc">{esc(r["desc"])}</p>'
            f'<div class="entry-links">'
            f'<a href="/{esc(lst["slug"])}/{esc(r["slug"])}/">Specifications</a>'
            f'<a href="{esc(r["url"])}" target="_blank" rel="noopener">Website ↗</a>'
            f'</div>'
            f'</div>'
            f'<div class="entry-meta">'
            f'<span>{esc(r["country"])}</span>'
            f'<span>{esc(r["founded"])}</span>'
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
{header_html()}
<main class="wrap">
  <section class="hero">
    <div>
      <p class="kicker"><a href="/lists/">Lists</a> · {esc(season)}</p>
      <h1>{esc(lst['title'])}</h1>
      <p class="scope">{esc(lst['scope'])}</p>
      <dl class="figures">
        <div><dt>{n}</dt><dd>independent {esc(lst['short'].lower())}</dd></div>
        <div><dt>0</dt><dd>paid placements</dd></div>
      </dl>
    </div>
    <div>
      {medal_svg(lst['arc'], n, season, False)}
    </div>
  </section>

  <div class="list-bar" id="facets">
    <span class="caps">The List</span>
    <div class="filter-links">
      {"".join(facet_btns)}
    </div>
  </div>

  <ol id="rankList">
    {"".join(rows_html)}
  </ol>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/eligibility/#{esc(lst['slug'])}">
      <b>Eligibility</b>
      <span>What this list admits and what it excludes</span>
    </a>
    <a href="/lists/">
      <b>All Lists</b>
      <span>Explore all {len(lists)} specialist lists in the {esc(season)} guide</span>
    </a>
    <a href="/about/">
      <b>About</b>
      <span>How works are chosen and kept independent</span>
    </a>
  </section>
</main>
{footer_html(lists, season)}
<script>
(function() {{
  const list = document.getElementById('rankList');
  const rows = Array.from(list.querySelectorAll('.entry-row'));
  const btns = document.querySelectorAll('.filter-btn[data-filter]');
  const orderBtn = document.getElementById('orderBtn');
  const total = rows.length;
  let asc = true;

  btns.forEach(btn => {{
    btn.addEventListener('click', () => {{
      btns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const f = btn.dataset.filter;
      rows.forEach(r => {{
        if (f === 'all') {{ r.style.display = ''; return; }}
        r.style.display = (' ' + r.dataset.facets + ' ').includes(' ' + f + ' ') ? '' : 'none';
      }});
    }});
  }});

  if (orderBtn) {{
    orderBtn.addEventListener('click', () => {{
      asc = !asc;
      orderBtn.textContent = asc ? `Order: 1 → ${{total}}` : `Order: ${{total}} → 1`;
      rows.slice().sort((a, b) => {{
        const ra = parseInt(a.dataset.rank, 10), rb = parseInt(b.dataset.rank, 10);
        return asc ? (ra - rb) : (rb - ra);
      }}).forEach(el => list.appendChild(el));
    }});
  }}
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

    neighbor_rows = "".join(
        f'<li><a href="/{esc(lst["slug"])}/{esc(nb["slug"])}/">'
        f'<u>N° {nb["rank"]}</u>'
        f'<span>{esc(nb["name"])}</span>'
        f'<i>{esc(nb["byline"])}</i>'
        f'<b class="caps">{esc(nb["country"])}</b>'
        f'</a></li>'
        for nb in neighbors
    )

    return (
        head_html(
            f"{entry['name']} — N° {entry['rank']} in {lst['title']} | SUMMA CURA",
            f"{entry['name']} ({entry['byline']}) is ranked N° {entry['rank']} in {lst['title']} ({season}) by Summa Cura.",
            path,
        )
        + f"""<body>
{header_html()}
<main class="wrap">
  <section class="hero">
    <div>
      <p class="kicker"><a href="/{esc(lst['slug'])}/">{esc(lst['title'])}</a> · {esc(season)}</p>
      <h1>{esc(entry['name'])}</h1>
      <p class="scope" style="font-style:italic;margin-top:10px;">{esc(entry['byline'])}</p>
      <p style="font-size:20px;line-height:1.52;max-width:54ch;margin-top:20px;">{esc(entry['desc'])}</p>

      <dl class="spec-rows">
        <div><dt>Origin</dt><dd>{esc(entry['country'])}</dd></div>
        <div><dt>Founded</dt><dd>{esc(entry['founded'])}</dd></div>
        <div><dt>Signature Craft</dt><dd>{esc(entry['craft'])}</dd></div>
      </dl>

      <div style="margin-top:26px;display:flex;flex-wrap:wrap;gap:14px;">
        <a href="{esc(entry['url'])}" target="_blank" rel="noopener" class="btn-ink">Visit {esc(lst['medium'].lower())} ↗</a>
        <a href="/{esc(lst['slug'])}/" class="btn-ink ghost">Full Top {n} {esc(lst['short'])}</a>
      </div>
    </div>
    <div>
      {medal_svg(lst['arc'], entry['rank'], season, True)}
    </div>
  </section>

  <section class="lines" style="margin-top:36px;">
    <div class="sec-head">
      <h2 class="caps">Adjacent on {n} {esc(lst['short'])}</h2>
      <a href="/{esc(lst['slug'])}/" class="caps">Full list</a>
    </div>
    <ol>
      {neighbor_rows}
    </ol>
  </section>
</main>
{footer_html(lists, season)}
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
            f'<h2>{len(lst["entries"])} {esc(lst["short"])}</h2>'
            f'<ul>{rules}</ul>'
            f'</section>'
        )

    return (
        head_html(
            "Eligibility Criteria | SUMMA CURA",
            "Eligibility rules and conglomerate exclusions for each specialist craft list in Summa Cura.",
            "/eligibility/",
        )
        + f"""<body>
{header_html("eligibility")}
<main class="wrap">
  <article class="about-page">
    <p class="kicker">Standards</p>
    <h1>Eligibility criteria</h1>
    <p class="lead-p">
      Each list ranks strictly one discipline so specialists are judged only against peers of the same craft. No workshop, roastery, or publisher can apply, nominate itself, or pay to enter a list.
    </p>
    {"".join(sections)}
  </article>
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
            "About Summa Cura: specialist ranked lists of independent workshops, roasteries, and publishers.",
            "/about/",
        )
        + f"""<body>
{header_html("about")}
<main class="wrap">
  <article class="about-page">
    <p class="kicker">Munich</p>
    <h1>About</h1>
    <p class="lead-p">
      Marketplace star ratings flatten almost everything, and commercial review sites gravitate toward whatever pays the highest affiliate commission. Summa Cura is a guide to independent makers doing the slow parts of the work properly.
    </p>

    <section>
      <h2>One craft at a time</h2>
      <p>
        Edited in Munich, Germany, we publish specialist ranked lists—one distinct craft discipline per list, never mixing categories—so mechanical watchmakers stand beside watchmakers, welted shoemakers beside shoemakers, specialty coffee roasters beside roasters, and independent literary presses beside presses.
      </p>
      <p>
        Every list excludes multinational luxury conglomerates, private-equity roll-ups that have hollowed out production, and white-label assemblers, focusing on active workshops and houses where craft decisions remain in independent hands.
      </p>
    </section>

    <section>
      <h2>Independence</h2>
      <p>
        A place on a list comes from the work and the eligibility criteria, and from nothing else. No maker can apply, submit samples, or pay to enter a list, rise on it, or stay on it. We carry no display advertising, use zero affiliate or referral links, and hold no stake in any business we rank.
      </p>
    </section>
  </article>
</main>
{footer_html(lists, season)}
</body>
</html>
"""
    )


def build_favicon_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="#15261E"/>
  <rect x="5" y="5" width="54" height="54" fill="none" stroke="#DFCDA0" stroke-width="1.4"/>
  <text x="32" y="41" text-anchor="middle" font-family="Georgia, serif" font-size="24" letter-spacing="1.5" fill="#F8F7F3">SC</text>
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

    (DIST / "index.html").write_text(build_home(data), encoding="utf-8")

    for slug, html_str in (
        ("lists", build_lists_index(data)),
        ("eligibility", build_eligibility_page(data)),
        ("about", build_about_page(data)),
    ):
        d = DIST / slug
        d.mkdir()
        (d / "index.html").write_text(html_str, encoding="utf-8")

    urls = ["/", "/lists/", "/eligibility/", "/about/"]

    for lst in lists:
        ldir = DIST / lst["slug"]
        ldir.mkdir(parents=True)
        (ldir / "index.html").write_text(build_list_page(lst, lists, season), encoding="utf-8")
        urls.append(f"/{lst['slug']}/")

        for entry in lst["entries"]:
            edir = ldir / entry["slug"]
            edir.mkdir(parents=True)
            (edir / "index.html").write_text(
                build_entry_page(entry, lst, lists, season), encoding="utf-8"
            )
            urls.append(f"/{lst['slug']}/{entry['slug']}/")

    (DIST / "favicon.svg").write_text(build_favicon_svg(), encoding="utf-8")
    (DIST / "404.html").write_text(
        head_html("Page Not Found | SUMMA CURA", "Page not found.", "/404.html")
        + f'<body>{header_html()}<main class="wrap"><article class="about-page"><h1>404 — Page not found</h1><p class="lead-p"><a href="/">Return to Summa Cura →</a></p></article></main>{footer_html(lists, season)}</body></html>',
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
    print(f"Built SUMMA CURA static site: {len(urls)} canonical pages in {DIST}")


if __name__ == "__main__":
    main()
