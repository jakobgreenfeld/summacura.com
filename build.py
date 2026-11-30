#!/usr/bin/env python3
"""
SUMMA CURA (summacura.com) — Static Broadsheet Compiler
Compiles data/canon.json into ./dist with zero external dependencies.
"""

import html
import json
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "canon.json"
DIST = ROOT / "dist"
SITE_URL = "https://summacura.com"
TODAY = date.today().isoformat()


def esc(val: str) -> str:
    return html.escape(str(val), quote=True)


SITE_CSS = """
/* SUMMA CURA — Broadsheet Edition
   Oxford ivory paper (#F8F7F3), deep book ink (#14181D), Venetian oxblood (#8C2D19),
   unified book serif (EB Garamond), ruled columns, zero boxed SaaS cards. */
:root {
  --bg: #F8F7F3;
  --ink: #14181D;
  --muted: #5C626B;
  --rule: #D6D4CC;
  --accent: #8C2D19;
  --tint: rgba(20, 24, 29, 0.04);
  --serif: "EB Garamond", Baskerville, "Iowan Old Style", Georgia, serif;
  --pad: clamp(18px, 4vw, 48px);
  --max: 1140px;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0C1015;
    --ink: #E8E6DF;
    --muted: #8E95A0;
    --rule: #252C36;
    --accent: #C85A42;
    --tint: rgba(232, 230, 223, 0.05);
  }
}

* { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-text-size-adjust: 100%; }
body {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  color: var(--ink);
  font: 400 18px/1.52 var(--serif);
  -webkit-font-smoothing: antialiased;
  font-feature-settings: "kern" 1, "liga" 1;
}
a { color: inherit; text-decoration: none; }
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
  letter-spacing: .09em;
  white-space: nowrap;
}
.wordmark .fleuron {
  display: inline-block;
  color: var(--accent);
  font-size: .56em;
  vertical-align: .2em;
  margin-right: .42em;
  letter-spacing: 0;
}
nav.mast-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 22px;
  color: var(--muted);
}
nav.mast-nav a:hover, nav.mast-nav a.active {
  color: var(--ink);
}

/* Editorial Hero */
.hero {
  padding-top: clamp(34px, 5vw, 62px);
  padding-bottom: 28px;
}
.kicker {
  color: var(--muted);
  margin-bottom: 12px;
}
.kicker a:hover { color: var(--ink); }
.hero h1 {
  font-size: clamp(36px, 5.2vw, 64px);
  line-height: 1.02;
  font-weight: 500;
  letter-spacing: -.02em;
  max-width: 16em;
  text-wrap: balance;
}
.scope {
  margin-top: 16px;
  font-size: 21px;
  line-height: 1.44;
  color: var(--muted);
  max-width: 52ch;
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
  font-size: 27px;
  line-height: 1;
  font-weight: 500;
  font-variant-numeric: lining-nums;
}
.figures dd { color: var(--muted); }

/* Ruled Filter & Search Bar */
.list-bar {
  margin-top: 18px;
  border-top: 2px solid var(--ink);
  border-bottom: 1px solid var(--rule);
  padding: 12px 0;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 14px 28px;
}
.filter-links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 18px;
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

.find-box {
  width: 260px;
  max-width: 100%;
}
.find-box input {
  width: 100%;
  font: italic 400 17px var(--serif);
  padding: 3px 0;
  border: 0;
  border-bottom: 1px solid var(--rule);
  background: transparent;
  color: var(--ink);
  outline: none;
}
.find-box input:focus { border-bottom-color: var(--ink); }

/* Broadsheet Entry Rows (Zero Boxed Cards) */
.entry-row {
  display: grid;
  grid-template-columns: 88px minmax(0, 1fr) 170px;
  column-gap: 28px;
  padding: 28px 0 30px;
  border-bottom: 1px solid var(--rule);
  align-items: start;
}
.entry-ord {
  font-size: 22px;
  font-weight: 500;
  color: var(--accent);
  font-variant-numeric: lining-nums;
  line-height: 1.15;
}
.entry-cat-link {
  display: block;
  margin-top: 5px;
  font-size: 11px;
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.entry-cat-link:hover { color: var(--ink); }

.entry-body h2 {
  font-size: clamp(24px, 2.5vw, 32px);
  line-height: 1.1;
  font-weight: 500;
  letter-spacing: -.014em;
}
.entry-body h2 a:hover {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 4px;
}
.entry-by {
  margin-top: 5px;
  font-style: italic;
  font-size: 18px;
  color: var(--muted);
}
.entry-desc {
  margin-top: 12px;
  font-size: 18.5px;
  line-height: 1.5;
  max-width: 62ch;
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
  padding-top: 5px;
  line-height: 1.55;
}
.entry-meta span {
  display: block;
}

/* Ruled 4-Column Category Index (Zero Boxed Cards) */
.sec-head {
  margin-top: 56px;
  border-top: 2px solid var(--ink);
  padding-top: 10px;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 20px;
}
.cat-band {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  row-gap: 32px;
  padding-top: 24px;
}
.cat-col {
  padding: 0 20px;
  border-left: 1px solid var(--rule);
  display: flex;
  flex-direction: column;
}
.cat-col:nth-child(4n+1) { padding-left: 0; border-left: 0; }
.cat-col:nth-child(4n) { padding-right: 0; }
.cat-col-kicker {
  font-size: 11px;
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
}
.cat-col h3 {
  font-size: 23px;
  font-weight: 500;
  line-height: 1.15;
  margin: 4px 0 8px;
}
.cat-col h3 a:hover {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}
.cat-col p {
  font-size: 16.5px;
  line-height: 1.45;
  color: var(--muted);
}

/* Detail Page Spec Rows & Almanac Lines */
.spec-rows {
  border-top: 2px solid var(--ink);
  margin: 28px 0 28px;
  max-width: 640px;
}
.spec-rows div {
  display: grid;
  grid-template-columns: 150px 1fr;
  gap: 18px;
  align-items: baseline;
  padding: 12px 0;
  border-bottom: 1px solid var(--rule);
}
.spec-rows dt {
  font-size: 12px;
  letter-spacing: .11em;
  text-transform: uppercase;
  color: var(--muted);
}
.spec-rows dd { font-size: 18.5px; }

.btn-ink {
  display: inline-block;
  padding: 11px 22px;
  background: var(--ink);
  color: var(--bg);
  border: 1px solid var(--ink);
  font: 500 12px var(--serif);
  letter-spacing: .13em;
  text-transform: uppercase;
}
.btn-ink.ghost { background: transparent; color: var(--ink); }
.btn-ink.ghost:hover { background: var(--ink); color: var(--bg); }

.lines ol { margin-top: 6px; }
.lines li { border-bottom: 1px solid var(--rule); }
.lines li a {
  display: grid;
  grid-template-columns: 64px minmax(0, 1.3fr) minmax(0, 1fr) auto;
  gap: 4px 24px;
  align-items: baseline;
  padding: 14px 0;
}
.lines u {
  text-decoration: none;
  font-size: 16px;
  color: var(--accent);
  font-weight: 500;
  font-variant-numeric: lining-nums;
}
.lines span {
  font-size: 22px;
  line-height: 1.16;
  font-weight: 500;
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

/* Prose Pages (/about/, /eligibility/) */
.about-page { padding-top: clamp(34px, 5vw, 62px); }
.about-page h1 {
  font-size: clamp(38px, 5.4vw, 68px);
  line-height: 1;
  font-weight: 500;
  letter-spacing: -.02em;
}
.about-page .lead-p {
  margin-top: 24px;
  max-width: 35em;
  font-size: clamp(21px, 2.2vw, 25px);
  line-height: 1.4;
}
.about-page section { max-width: 62ch; margin-top: 40px; }
.about-page h2 {
  font-size: 12px;
  font-weight: 500;
  letter-spacing: .12em;
  text-transform: uppercase;
  border-top: 2px solid var(--ink);
  padding-top: 9px;
  margin-bottom: 14px;
}
.about-page p { font-size: 20px; line-height: 1.54; }
.about-page p + p { margin-top: 12px; }
.about-page ul li {
  font-size: 19px;
  line-height: 1.46;
  padding: 10px 0 10px 20px;
  position: relative;
  border-bottom: 1px solid var(--rule);
}
.about-page ul li::before {
  content: "–";
  position: absolute;
  left: 0;
  color: var(--muted);
}

/* Three Ruled Doors Above Footer */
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
.doors span { font-size: 20px; line-height: 1.24; font-weight: 500; }
.doors span::after { content: " →"; color: var(--muted); }
.doors a:hover span {
  text-decoration: underline;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}

/* Footer — Double Oxford Rule */
.bottom {
  margin-top: 72px;
  padding-bottom: 52px;
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) repeat(2, minmax(0, 1fr));
  gap: 22px 32px;
  align-items: start;
}
.bottom::before {
  content: "";
  grid-column: 1 / -1;
  border-top: 3px double var(--ink);
}
.bottom-house .wordmark { font-size: 24px; }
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
  .cat-band { grid-template-columns: 1fr 1fr; }
  .cat-col:nth-child(odd) { padding-left: 0; border-left: 0; }
  .entry-row { grid-template-columns: 74px minmax(0, 1fr); }
  .entry-meta { display: none; }
  .lines li a { grid-template-columns: 52px 1fr; gap: 2px 12px; }
  .lines i { grid-column: 2; }
  .lines b { display: none; }
  .doors { grid-template-columns: 1fr; }
  .doors a { border-left: 0; padding: 12px 0 18px; }
  .bottom { grid-template-columns: 1fr 1fr; }
  .bottom-house { grid-column: 1 / -1; }
}
@media (max-width: 560px) {
  .cat-band { grid-template-columns: 1fr; }
  .cat-col { padding: 0; border-left: 0; }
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
    idx_cls = ' class="active"' if active == "index" else ""
    elg_cls = ' class="active"' if active == "eligibility" else ""
    abt_cls = ' class="active"' if active == "about" else ""
    return f"""
<header class="mast">
  <div class="mast-in">
    <a href="/" class="wordmark"><span class="fleuron" aria-hidden="true">❖</span>SUMMA CURA</a>
    <nav class="mast-nav">
      <a href="/"{idx_cls}>Index</a>
      <a href="/#categories">Categories</a>
      <a href="/eligibility/"{elg_cls}>Eligibility</a>
      <a href="/about/"{abt_cls}>About</a>
    </nav>
  </div>
</header>
"""


def footer_html(categories: list[dict]) -> str:
    cat_links = "\n    ".join(
        f'<a href="/categories/{esc(c["slug"])}/">{esc(c["short"])}</a>' for c in categories
    )
    return f"""
<footer class="bottom">
  <div class="bottom-house">
    <a href="/" class="wordmark"><span class="fleuron" aria-hidden="true">❖</span>SUMMA CURA</a>
    <p>Latin: <i>With the highest care</i> · Edited in Munich · 2026/27 Edition</p>
  </div>
  <nav>
    <h3>Categories</h3>
    {cat_links}
  </nav>
  <nav>
    <h3>The Guide</h3>
    <a href="/">Full index</a>
    <a href="/eligibility/">Eligibility criteria</a>
    <a href="/about/">About</a>
  </nav>
</footer>
"""


def render_entry_row(entry: dict, cat_map: dict) -> str:
    cat = cat_map[entry["category"]]
    search_blob = (
        f"{entry['name']} {entry['maker']} {entry['location']} "
        f"{entry['subkind']} {entry['materials']} {entry['desc']}"
    ).lower()
    return f"""
  <li class="entry-row" data-cat="{esc(entry['category'])}" data-search="{esc(search_blob)}">
    <div>
      <a href="/entries/{esc(entry['slug'])}/" class="entry-ord">N° {esc(entry['id'])}</a>
      <a href="/categories/{esc(cat['slug'])}/" class="entry-cat-link">{esc(cat['short'])}</a>
    </div>
    <div class="entry-body">
      <h2><a href="/entries/{esc(entry['slug'])}/">{esc(entry['name'])}</a></h2>
      <p class="entry-by">{esc(entry['maker'])} · {esc(entry['location'])}</p>
      <p class="entry-desc">{esc(entry['desc'])}</p>
      <div class="entry-links">
        <a href="/entries/{esc(entry['slug'])}/">Specifications</a>
        <a href="{esc(entry['url'])}" target="_blank" rel="noopener">Website ↗</a>
      </div>
    </div>
    <div class="entry-meta">
      <span>{esc(entry['subkind'])}</span>
      <span>{esc(entry['founded'])}</span>
    </div>
  </li>"""


def build_favicon_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="#14181D"/>
  <rect x="5" y="5" width="54" height="54" fill="none" stroke="#D6D4CC" stroke-width="1.2"/>
  <text x="32" y="41" text-anchor="middle" font-family="Georgia, serif" font-size="24" letter-spacing="1.5" fill="#F8F7F3">SC</text>
</svg>
"""


def build_badge_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="76" viewBox="0 0 240 76" role="img" aria-label="Summa Cura 2026/27">
  <rect x="1.5" y="1.5" width="237" height="73" fill="#F8F7F3" stroke="#14181D" stroke-width="1.5"/>
  <rect x="5.5" y="5.5" width="229" height="65" fill="none" stroke="#D6D4CC" stroke-width="1"/>
  <text x="120" y="25" text-anchor="middle" font-family="Georgia, serif" font-size="9.5" letter-spacing="2.4" fill="#8C2D19">SELECTED · 2026/27</text>
  <text x="120" y="46" text-anchor="middle" font-family="Georgia, serif" font-size="16" letter-spacing="3.6" fill="#14181D">SUMMA CURA</text>
  <text x="120" y="61" text-anchor="middle" font-family="Georgia, serif" font-size="9" letter-spacing="1.6" fill="#5C626B">SUMMACURA.COM</text>
</svg>
"""


def build_home(data: dict, cat_map: dict) -> str:
    entries = data["entries"]
    categories = data["categories"]

    filter_btns = [f'<button class="filter-btn active" data-filter="all">All <i>{len(entries)}</i></button>']
    for c in categories:
        count = sum(1 for e in entries if e["category"] == c["slug"])
        filter_btns.append(
            f'<button class="filter-btn" data-filter="{esc(c["slug"])}">{esc(c["short"])} <i>{count}</i></button>'
        )

    rows_html = "".join(render_entry_row(e, cat_map) for e in entries)

    cat_cols = []
    for c in categories:
        count = sum(1 for e in entries if e["category"] == c["slug"])
        noun = "entry" if count == 1 else "entries"
        cat_cols.append(
            f'<div class="cat-col">'
            f'<span class="cat-col-kicker">{count} {noun}</span>'
            f'<h3><a href="/categories/{esc(c["slug"])}/">{esc(c["name"])}</a></h3>'
            f'<p>{esc(c["description"])}</p>'
            f'</div>'
        )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "SUMMA CURA — 2026/27 Edition",
        "url": f"{SITE_URL}/",
        "numberOfItems": len(entries),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx + 1,
                "name": f"{e['name']} — {e['maker']}",
                "url": f"{SITE_URL}/entries/{e['slug']}/",
            }
            for idx, e in enumerate(entries)
        ],
    }

    return (
        head_html(
            "SUMMA CURA — Objects, Food, Books & Music Made With the Highest Care",
            "Summa Cura: An independent guide to everyday objects, single-estate food, books, and recorded music made without shortcuts.",
            "/",
            json_ld,
        )
        + f"""<body>
{header_html("index")}
<main class="wrap">
  <section class="hero">
    <p class="kicker">2026/27 Edition · Latin: <i>With the Highest Care</i></p>
    <h1>Everyday objects, food, books, and music made without shortcuts.</h1>
    <p class="scope">
      A curated guide to independent workshops, family orchards, small presses, and record labels still doing the slow parts of the work properly.
    </p>
    <dl class="figures">
      <div><dt>{len(entries)}</dt><dd>listed works</dd></div>
      <div><dt>{len(categories)}</dt><dd>categories</dd></div>
      <div><dt>0</dt><dd>paid placements or affiliate links</dd></div>
    </dl>
  </section>

  <div class="list-bar">
    <div class="filter-links" id="catFilters">
      {"".join(filter_btns)}
    </div>
    <div class="find-box">
      <input type="search" id="searchBox" placeholder="Find a maker, object, or place…" autocomplete="off" spellcheck="false">
    </div>
  </div>

  <ol id="entryList">
    {rows_html}
  </ol>

  <section id="categories">
    <div class="sec-head">
      <h2 class="caps">Eight Categories in the 2026/27 Guide</h2>
    </div>
    <div class="cat-band">
      {"".join(cat_cols)}
    </div>
  </section>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/eligibility/">
      <b>Eligibility</b>
      <span>What this guide admits and what it excludes</span>
    </a>
    <a href="/about/">
      <b>About</b>
      <span>How entries are chosen and kept independent</span>
    </a>
    <a href="/#categories">
      <b>Categories</b>
      <span>Explore all {len(categories)} craft disciplines in the 2026/27 edition</span>
    </a>
  </section>
</main>
{footer_html(categories)}
<script>
(function() {{
  const btns = document.querySelectorAll('#catFilters .filter-btn');
  const rows = document.querySelectorAll('#entryList .entry-row');
  const inp = document.getElementById('searchBox');
  let activeCat = new URLSearchParams(location.search).get('cat') || 'all';

  function apply() {{
    const q = (inp.value || '').trim().toLowerCase();
    btns.forEach(b => b.classList.toggle('active', b.dataset.filter === activeCat));
    rows.forEach(r => {{
      const catOk = activeCat === 'all' || r.dataset.cat === activeCat;
      const qOk = !q || r.dataset.search.includes(q);
      r.style.display = (catOk && qOk) ? '' : 'none';
    }});
  }}

  btns.forEach(btn => btn.addEventListener('click', () => {{
    activeCat = btn.dataset.filter;
    const url = new URL(location.href);
    if (activeCat === 'all') url.searchParams.delete('cat');
    else url.searchParams.set('cat', activeCat);
    history.replaceState(null, '', url);
    apply();
  }}));

  inp.addEventListener('input', apply);
  apply();
}})();
</script>
</body>
</html>
"""
    )


def build_category_page(cat: dict, entries: list[dict], categories: list[dict], cat_map: dict) -> str:
    cat_entries = [e for e in entries if e["category"] == cat["slug"]]
    rows = "".join(render_entry_row(e, cat_map) for e in cat_entries)
    path = f"/categories/{cat['slug']}/"
    noun = "listed work" if len(cat_entries) == 1 else "listed works"
    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{cat['name']} — SUMMA CURA",
        "url": f"{SITE_URL}{path}",
        "numberOfItems": len(cat_entries),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": e["name"], "url": f"{SITE_URL}/entries/{e['slug']}/"}
            for i, e in enumerate(cat_entries)
        ],
    }
    return (
        head_html(
            f"{cat['name']} | SUMMA CURA",
            cat["description"],
            path,
            json_ld,
        )
        + f"""<body>
{header_html()}
<main class="wrap">
  <section class="hero">
    <p class="kicker"><a href="/#categories">Categories</a> · 2026/27 Edition</p>
    <h1>{esc(cat['name'])}</h1>
    <p class="scope">{esc(cat['description'])}</p>
    <dl class="figures">
      <div><dt>{len(cat_entries)}</dt><dd>{noun}</dd></div>
      <div><dt>0</dt><dd>paid placements</dd></div>
    </dl>
  </section>

  <div class="list-bar">
    <span class="caps">Selected Works</span>
  </div>

  <ol>
    {rows}
  </ol>

  <section class="doors" aria-label="More from Summa Cura">
    <a href="/">
      <b>Full Index</b>
      <span>Browse all {len(entries)} works across {len(categories)} categories</span>
    </a>
    <a href="/eligibility/">
      <b>Eligibility</b>
      <span>What this guide admits and what it excludes</span>
    </a>
    <a href="/about/">
      <b>About</b>
      <span>Edited in Munich with zero affiliate links or ads</span>
    </a>
  </section>
</main>
{footer_html(categories)}
</body>
</html>
"""
    )


def build_entry_page(entry: dict, entries: list[dict], categories: list[dict], cat_map: dict) -> str:
    cat = cat_map[entry["category"]]
    path = f"/entries/{entry['slug']}/"
    idx = next(i for i, x in enumerate(entries) if x["slug"] == entry["slug"])
    neighbors = [entries[j] for j in (idx - 1, idx + 1) if 0 <= j < len(entries)]
    neighbor_rows = "".join(
        f'<li><a href="/entries/{esc(n["slug"])}/">'
        f'<u>N° {esc(n["id"])}</u>'
        f'<span>{esc(n["name"])}</span>'
        f'<i>{esc(n["maker"])}</i>'
        f'<b class="caps">{esc(cat_map[n["category"]]["short"])}</b>'
        f'</a></li>'
        for n in neighbors
    )

    return (
        head_html(
            f"{entry['name']} — {entry['maker']} | SUMMA CURA",
            entry["desc"],
            path,
        )
        + f"""<body>
{header_html()}
<main class="wrap">
  <section class="hero">
    <p class="kicker"><a href="/categories/{esc(cat['slug'])}/">{esc(cat['name'])}</a> · N° {esc(entry['id'])}</p>
    <h1>{esc(entry['name'])}</h1>
    <p class="scope" style="font-style:italic;margin-top:10px;">{esc(entry['maker'])} · {esc(entry['location'])}</p>
    <p style="font-size:20.5px;line-height:1.54;max-width:56ch;margin-top:22px;">{esc(entry['desc'])}</p>

    <dl class="spec-rows">
      <div><dt>Maker</dt><dd>{esc(entry['maker'])} ({esc(entry['founded'])})</dd></div>
      <div><dt>Origin</dt><dd>{esc(entry['location'])}</dd></div>
      <div><dt>Craft &amp; Materials</dt><dd>{esc(entry['materials'])}</dd></div>
      <div><dt>Availability</dt><dd>{esc(entry['availability'])}</dd></div>
    </dl>

    <div style="display:flex;flex-wrap:wrap;gap:14px;margin-top:24px;">
      <a href="{esc(entry['url'])}" target="_blank" rel="noopener" class="btn-ink">Visit maker ↗</a>
      <a href="/categories/{esc(cat['slug'])}/" class="btn-ink ghost">More in {esc(cat['short'])}</a>
      <a href="/" class="btn-ink ghost">Full Index</a>
    </div>
  </section>

  <section class="lines" style="margin-top:28px;">
    <div class="sec-head">
      <h2 class="caps">Adjacent in the Index</h2>
      <a href="/" class="caps">All {len(entries)} works →</a>
    </div>
    <ol>
      {neighbor_rows}
    </ol>
  </section>
</main>
{footer_html(categories)}
</body>
</html>
"""
    )


def build_about_page(categories: list[dict]) -> str:
    return (
        head_html(
            "About | SUMMA CURA",
            "About Summa Cura: an independent guide to everyday objects, food, books, and music made with the highest care.",
            "/about/",
        )
        + f"""<body>
{header_html("about")}
<main class="wrap">
  <article class="about-page">
    <p class="kicker">Munich</p>
    <h1>About</h1>
    <p class="lead-p">
      Online star ratings flatten almost everything: a disposable nonstick pan, a notebook whose paper bleeds through, and a jar of palm-oil hazelnut spread all sit around 4.7 stars across thousands of first-week reviews. Summa Cura is a guide to things made properly.
    </p>

    <section>
      <h2>How works are chosen</h2>
      <p>
        Edited in Munich, Germany, Summa Cura catalogs everyday objects, single-estate food, books, and recorded music made without shortcuts—often by small family workshops, estates, and independent publishers that do not buy ads, wholesale on mass marketplaces, or hire PR agencies.
      </p>
      <p>
        Every entry earns its place through concrete material and process choices: single-ingredient harvests, solid metal and repairable joinery, sewn bindings that lie flat, in-house mechanical calibers, or vinyl records cut straight from the original master tapes.
      </p>
    </section>

    <section>
      <h2>Independence</h2>
      <p>
        Inclusion comes from the work itself, and from nothing else. No maker can apply, nominate a product, or pay to enter the guide. We carry no display advertising, use zero affiliate or referral links, and hold no stake in any workshop we list.
      </p>
    </section>
  </article>
</main>
{footer_html(categories)}
</body>
</html>
"""
    )


def build_eligibility_page(categories: list[dict], canonical_path: str = "/eligibility/") -> str:
    return (
        head_html(
            "Eligibility Criteria | SUMMA CURA",
            "What Summa Cura admits and what it excludes across objects, provisions, print, and recorded music.",
            canonical_path,
        )
        + f"""<body>
{header_html("eligibility")}
<main class="wrap">
  <article class="about-page">
    <p class="kicker">Standards</p>
    <h1>Eligibility criteria</h1>
    <p class="lead-p">
      The same rules apply to every workshop, orchard, publisher, and label in the guide. No maker can apply, submit samples for placement, or pay to be listed.
    </p>

    <section>
      <h2>What we require</h2>
      <ul>
        <li>Active, verifiable production under the maker’s direct oversight—never white-labeled commodity goods sold behind a heritage story.</li>
        <li>Concrete material integrity: solid, repairable materials in tools, clothing, and furniture; whole agricultural ingredients without industrial emulsifiers or palm oil in food; sewn flat-lay bindings or archival mastering in print and music.</li>
        <li>Long-term continuity: workshops and editions with a sustained track record rather than one-off crowdfunding drops or limited hype collaborations.</li>
      </ul>
    </section>

    <section>
      <h2>What we exclude</h2>
      <ul>
        <li>Products with synthetic nonstick coatings, glued unrepairable soles, or particleboard cores hidden beneath thin wood veneer.</li>
        <li>Heritage brands acquired by private equity or licensing groups that have quietly moved production offshore or degraded materials while keeping legacy pricing.</li>
        <li>Any commercial relationship: we never use affiliate parameters, referral codes, sponsored placements, or paid review programs.</li>
      </ul>
    </section>
  </article>
</main>
{footer_html(categories)}
</body>
</html>
"""
    )


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    categories = data["categories"]
    entries = data["entries"]
    cat_map = {c["slug"]: c for c in categories}

    DIST.mkdir(parents=True, exist_ok=True)
    for child in DIST.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

    # Core pages
    (DIST / "index.html").write_text(build_home(data, cat_map), encoding="utf-8")

    for slug, html_str in (
        ("about", build_about_page(categories)),
        ("eligibility", build_eligibility_page(categories, "/eligibility/")),
        ("method", build_eligibility_page(categories, "/eligibility/")),
    ):
        d = DIST / slug
        d.mkdir()
        (d / "index.html").write_text(html_str, encoding="utf-8")

    urls = ["/", "/about/", "/eligibility/"]

    # Categories
    for cat in categories:
        cdir = DIST / "categories" / cat["slug"]
        cdir.mkdir(parents=True)
        (cdir / "index.html").write_text(
            build_category_page(cat, entries, categories, cat_map), encoding="utf-8"
        )
        urls.append(f"/categories/{cat['slug']}/")

    # Entries
    for entry in entries:
        edir = DIST / "entries" / entry["slug"]
        edir.mkdir(parents=True)
        (edir / "index.html").write_text(
            build_entry_page(entry, entries, categories, cat_map), encoding="utf-8"
        )
        urls.append(f"/entries/{entry['slug']}/")

    # Assets & SEO
    (DIST / "badge.svg").write_text(build_badge_svg(), encoding="utf-8")
    (DIST / "favicon.svg").write_text(build_favicon_svg(), encoding="utf-8")
    (DIST / "404.html").write_text(
        head_html("Page Not Found | SUMMA CURA", "Page not found.", "/404.html")
        + f'<body>{header_html()}<main class="wrap"><article class="about-page"><h1>404 — Page not found</h1><p class="lead-p"><a href="/">Return to Summa Cura →</a></p></article></main>{footer_html(categories)}</body></html>',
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
