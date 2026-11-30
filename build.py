#!/usr/bin/env python3
"""
SUMMA CURA (summacura.com) — Static Site Compiler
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


SHARED_CSS = """
:root {
  --bg: #f5f1e8;
  --surface: #faf8f3;
  --surface-alt: #efe9dc;
  --ink: #1e1b17;
  --ink-muted: #5d554a;
  --ink-soft: #857c6f;
  --rule: #dcd4c4;
  --rule-strong: #bfb49f;
  --forest: #2d4034;
  --forest-soft: #e6ece8;
  --terracotta: #b5402d;
  --brass: #967d44;
  --serif: 'Cormorant Garamond', Georgia, 'Times New Roman', serif;
  --sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

html {
  background: var(--bg);
  color: var(--ink);
  font-family: var(--sans);
  font-size: 16px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

body {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

a {
  color: inherit;
  text-decoration-color: var(--rule-strong);
  text-underline-offset: 3px;
  transition: color 0.15s ease, text-decoration-color 0.15s ease;
}
a:hover {
  color: var(--terracotta);
  text-decoration-color: var(--terracotta);
}

.wrap {
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 24px;
}

/* Topbar & Masthead */
.topbar {
  border-bottom: 1px solid var(--rule);
  font-size: 0.76rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-muted);
  padding: 10px 0;
}
.topbar-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.topbar-nav {
  display: flex;
  gap: 20px;
}
.topbar-nav a {
  text-decoration: none;
  font-weight: 500;
}
.topbar-nav a:hover, .topbar-nav a.active {
  color: var(--ink);
  text-decoration: underline;
}

.masthead {
  padding: 48px 0 36px;
  border-bottom: 1px solid var(--ink);
  text-align: center;
}
.brand-mark {
  font-family: var(--serif);
  font-weight: 500;
  font-size: clamp(2.4rem, 5vw, 3.8rem);
  letter-spacing: 0.26em;
  text-indent: 0.26em;
  text-transform: uppercase;
  line-height: 1.05;
  color: var(--ink);
  text-decoration: none;
  display: inline-block;
}
.brand-mark:hover {
  color: var(--ink);
}
.brand-latin {
  margin-top: 10px;
  font-family: var(--serif);
  font-style: italic;
  font-size: 1.15rem;
  color: var(--ink-muted);
}
.brand-deck {
  max-width: 680px;
  margin: 18px auto 0;
  font-size: 0.98rem;
  color: var(--ink-muted);
  line-height: 1.65;
}
.independence-strip {
  margin-top: 20px;
  display: inline-flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px 18px;
  font-size: 0.74rem;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  color: var(--forest);
  background: var(--forest-soft);
  border: 1px solid #cad6ce;
  padding: 7px 16px;
  border-radius: 2px;
}

/* Controls & Filter Bar */
.controls {
  padding: 22px 0;
  border-bottom: 1px solid var(--rule);
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.cat-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.cat-pill {
  appearance: none;
  background: transparent;
  border: 1px solid var(--rule-strong);
  color: var(--ink-muted);
  font-family: var(--sans);
  font-size: 0.8rem;
  font-weight: 500;
  padding: 6px 13px;
  border-radius: 2px;
  cursor: pointer;
  text-decoration: none;
  transition: all 0.14s ease;
}
.cat-pill:hover {
  border-color: var(--ink);
  color: var(--ink);
}
.cat-pill.active {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--bg);
}
.toolbar-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.search-input {
  flex: 1;
  min-width: 220px;
  max-width: 380px;
  background: var(--surface);
  border: 1px solid var(--rule-strong);
  padding: 8px 12px;
  font-family: var(--sans);
  font-size: 0.86rem;
  color: var(--ink);
  border-radius: 2px;
}
.search-input:focus {
  outline: none;
  border-color: var(--ink);
}
.view-toggle {
  display: inline-flex;
  border: 1px solid var(--rule-strong);
  border-radius: 2px;
  overflow: hidden;
}
.view-btn {
  background: var(--surface);
  border: none;
  padding: 7px 13px;
  font-size: 0.76rem;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--ink-muted);
  cursor: pointer;
  font-weight: 500;
}
.view-btn + .view-btn {
  border-left: 1px solid var(--rule-strong);
}
.view-btn.active {
  background: var(--forest);
  color: #fff;
}

/* Entry Cards */
.entries-grid {
  padding: 32px 0 48px;
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}
.entry-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 28px 30px;
  transition: border-color 0.16s ease;
}
.entry-card:hover {
  border-color: var(--brass);
}
.entry-meta-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.entry-num {
  font-family: var(--serif);
  font-style: italic;
  font-size: 1.05rem;
  color: var(--terracotta);
  font-weight: 600;
}
.entry-verdict {
  font-size: 0.72rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  font-weight: 600;
  color: var(--forest);
  background: var(--forest-soft);
  padding: 3px 9px;
  border-radius: 2px;
}
.entry-title {
  font-family: var(--serif);
  font-size: clamp(1.55rem, 2.6vw, 2rem);
  font-weight: 600;
  line-height: 1.2;
  margin-bottom: 4px;
}
.entry-title a {
  text-decoration: none;
}
.entry-title a:hover {
  color: var(--terracotta);
}
.entry-maker {
  font-size: 0.9rem;
  color: var(--ink-muted);
  margin-bottom: 18px;
}
.entry-maker strong {
  color: var(--ink);
  font-weight: 600;
}

.constraint-box {
  background: var(--bg);
  border-left: 3px solid var(--brass);
  padding: 12px 16px;
  margin-bottom: 16px;
  font-size: 0.9rem;
}
.constraint-label {
  display: block;
  font-size: 0.69rem;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  font-weight: 700;
  color: var(--brass);
  margin-bottom: 3px;
}

.entry-why {
  font-size: 0.95rem;
  color: var(--ink);
  line-height: 1.68;
  margin-bottom: 20px;
}

.upgrade-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  padding: 11px 14px;
  background: var(--surface-alt);
  border: 1px solid var(--rule);
  font-size: 0.82rem;
  margin-bottom: 18px;
}
.upgrade-tag {
  font-size: 0.68rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  font-weight: 700;
  color: var(--ink-muted);
  margin-right: 4px;
}
.up-step {
  color: var(--ink-muted);
  text-decoration: line-through;
  text-decoration-color: var(--rule-strong);
}
.up-arrow {
  color: var(--terracotta);
  font-weight: 600;
}
.up-final {
  color: var(--forest);
  font-weight: 700;
}

.entry-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding-top: 14px;
  border-top: 1px solid var(--rule);
  font-size: 0.8rem;
  color: var(--ink-muted);
}
.entry-links {
  display: flex;
  gap: 16px;
  align-items: center;
}
.direct-link {
  font-weight: 600;
  color: var(--ink);
}

/* Compact Sheet View */
.sheet-table-wrap {
  display: none;
  padding: 28px 0 48px;
  overflow-x: auto;
}
body.mode-sheet .entries-grid { display: none; }
body.mode-sheet .sheet-table-wrap { display: block; }

.sheet-table {
  width: 100%;
  border-collapse: collapse;
  background: var(--surface);
  border: 1px solid var(--rule);
  font-size: 0.85rem;
}
.sheet-table th {
  text-align: left;
  font-size: 0.7rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--ink-muted);
  background: var(--surface-alt);
  padding: 11px 14px;
  border-bottom: 1px solid var(--ink);
  white-space: nowrap;
}
.sheet-table td {
  padding: 13px 14px;
  border-bottom: 1px solid var(--rule);
  vertical-align: top;
}
.sheet-table tr:hover td {
  background: #f4efe3;
}

/* Category Directory Strip & Past Masters */
.section-head {
  padding-top: 36px;
  border-top: 1px solid var(--ink);
  margin-bottom: 20px;
}
.section-title {
  font-family: var(--serif);
  font-size: 1.85rem;
  font-weight: 600;
}
.section-sub {
  font-size: 0.92rem;
  color: var(--ink-muted);
  margin-top: 4px;
}
.cat-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 16px;
  margin-bottom: 48px;
}
.cat-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 20px;
  text-decoration: none;
  display: block;
}
.cat-card:hover {
  border-color: var(--ink);
}
.cat-card h3 {
  font-family: var(--serif);
  font-size: 1.3rem;
  margin-bottom: 6px;
  color: var(--ink);
}
.cat-card p {
  font-size: 0.84rem;
  color: var(--ink-muted);
  line-height: 1.55;
}

.archive-box {
  background: var(--surface-alt);
  border: 1px solid var(--rule-strong);
  padding: 24px 28px;
  margin-bottom: 56px;
}
.archive-badge {
  display: inline-block;
  font-size: 0.69rem;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  font-weight: 700;
  color: var(--terracotta);
  margin-bottom: 6px;
}
.archive-box h3 {
  font-family: var(--serif);
  font-size: 1.45rem;
  margin-bottom: 6px;
}
.archive-box p {
  font-size: 0.9rem;
  color: var(--ink-muted);
}

/* Detail & Prose Pages */
.prose-wrap {
  max-width: 760px;
  margin: 0 auto;
  padding: 44px 24px 64px;
}
.breadcrumb {
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--ink-muted);
  margin-bottom: 18px;
}
.prose h1 {
  font-family: var(--serif);
  font-size: clamp(2rem, 4vw, 2.8rem);
  line-height: 1.15;
  margin-bottom: 12px;
}
.prose h2 {
  font-family: var(--serif);
  font-size: 1.65rem;
  margin: 34px 0 12px;
  padding-top: 20px;
  border-top: 1px solid var(--rule);
}
.prose p {
  margin-bottom: 16px;
  font-size: 0.98rem;
  line-height: 1.72;
}
.prose ul {
  margin: 0 0 18px 20px;
}
.prose li {
  margin-bottom: 8px;
}
.spec-dl {
  display: grid;
  grid-template-columns: 170px 1fr;
  gap: 10px 18px;
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 20px 24px;
  margin: 24px 0;
  font-size: 0.9rem;
}
.spec-dl dt {
  font-size: 0.73rem;
  text-transform: uppercase;
  letter-spacing: 0.07em;
  color: var(--ink-muted);
  font-weight: 600;
  padding-top: 2px;
}
.embed-box {
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 20px;
  margin-top: 24px;
  display: flex;
  gap: 20px;
  align-items: center;
  flex-wrap: wrap;
}
.embed-code {
  flex: 1;
  min-width: 240px;
  background: var(--bg);
  border: 1px solid var(--rule-strong);
  padding: 10px;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.76rem;
  color: var(--ink);
  overflow-x: auto;
}

.avoid-callout {
  background: #f8edea;
  border-left: 3px solid var(--terracotta);
  padding: 14px 18px;
  margin: 20px 0 28px;
  font-size: 0.9rem;
}
.avoid-callout strong {
  display: block;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--terracotta);
  margin-bottom: 4px;
}

footer {
  margin-top: auto;
  border-top: 1px solid var(--ink);
  padding: 32px 0 40px;
  font-size: 0.82rem;
  color: var(--ink-muted);
}
.footer-inner {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
}

@media (max-width: 640px) {
  .entry-card { padding: 20px; }
  .spec-dl { grid-template-columns: 1fr; gap: 4px; }
  .spec-dl dd { margin-bottom: 10px; }
}
"""


def head_html(title: str, description: str, canonical_path: str, json_ld: dict | None = None) -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    ld_block = ""
    if json_ld:
        ld_block = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
    return f"""<!DOCTYPE html>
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
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,400;1,600&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>{SHARED_CSS}</style>
  {ld_block}
</head>
"""


def nav_html(active: str = "index") -> str:
    idx_cls = ' class="active"' if active == "index" else ""
    met_cls = ' class="active"' if active == "method" else ""
    return f"""
  <div class="topbar">
    <div class="wrap topbar-inner">
      <span>Non-Pay-to-Play Global Craft Standard · Est. MMXXVI</span>
      <nav class="topbar-nav">
        <a href="/"{idx_cls}>The Canon</a>
        <a href="/#categories">Categories</a>
        <a href="/method/"{met_cls}>Method &amp; Charter</a>
      </nav>
    </div>
  </div>
"""


def footer_html() -> str:
    return """
  <footer>
    <div class="wrap footer-inner">
      <div>
        <strong style="letter-spacing:0.14em;color:var(--ink);">SUMMA CURA</strong> — <em>With the Highest Care.</em><br>
        Zero paid placements. Zero affiliate links. Zero application fees.
      </div>
      <div>
        <a href="/">Canon</a> &nbsp;·&nbsp;
        <a href="/method/">Methodology &amp; Medallion</a> &nbsp;·&nbsp;
        <a href="/sitemap.xml">Sitemap</a>
      </div>
    </div>
  </footer>
"""


def render_card(entry: dict, cat_map: dict) -> str:
    cat = cat_map[entry["category"]]
    return f"""
    <article class="entry-card" data-cat="{esc(entry['category'])}" data-search="{esc((entry['name'] + ' ' + entry['maker'] + ' ' + entry['location'] + ' ' + entry['constraint'] + ' ' + entry['upgrade_from']).lower())}">
      <div class="entry-meta-top">
        <span class="entry-num">No. {esc(entry['id'])} · <a href="/categories/{esc(cat['slug'])}/">{esc(cat['short'])}</a></span>
        <span class="entry-verdict">{esc(entry['verdict'])}</span>
      </div>
      <h2 class="entry-title"><a href="/entries/{esc(entry['slug'])}/">{esc(entry['name'])}</a></h2>
      <div class="entry-maker"><strong>{esc(entry['maker'])}</strong> · {esc(entry['location'])} · <span>{esc(entry['scale'])}</span></div>
      <div class="constraint-box">
        <span class="constraint-label">Uncompromising Constraint (Back of the Drawer)</span>
        {esc(entry['constraint'])}
      </div>
      <p class="entry-why">{esc(entry['why'])}</p>
      <div class="upgrade-bar">
        <span class="upgrade-tag">Upgrade Graph:</span>
        <span class="up-step">{esc(entry['upgrade_from'])}</span>
        <span class="up-arrow">→</span>
        <span class="up-step">{esc(entry['upgrade_mid'])}</span>
        <span class="up-arrow">→</span>
        <span class="up-final">{esc(entry['upgrade_to'])}</span>
      </div>
      <div class="entry-footer">
        <span>{esc(entry['encounter'])} · Est. {esc(entry['year_founded'])}</span>
        <div class="entry-links">
          <a href="/entries/{esc(entry['slug'])}/">Craft Anatomy</a>
          <a class="direct-link" href="{esc(entry['url'])}" target="_blank" rel="noopener">Visit Workshop ↗</a>
        </div>
      </div>
    </article>
"""


def build_badge_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="76" viewBox="0 0 240 76" role="img" aria-label="Summa Cura Reference Standard">
  <rect x="1.5" y="1.5" width="237" height="73" rx="2" fill="#FAF8F3" stroke="#967D44" stroke-width="1.5"/>
  <rect x="5.5" y="5.5" width="229" height="65" rx="1" fill="none" stroke="#DCD4C4" stroke-width="1"/>
  <text x="120" y="25" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="9.5" letter-spacing="2.6" fill="#2D4034">REFERENCE STANDARD</text>
  <text x="120" y="46" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-size="16" font-weight="bold" letter-spacing="4.2" fill="#1E1B17">SUMMA CURA</text>
  <text x="120" y="61" text-anchor="middle" font-family="-apple-system, BlinkMacSystemFont, 'Inter', sans-serif" font-size="8" letter-spacing="1.4" fill="#5D554A">NON-PAY-TO-PLAY · SUMMACURA.COM</text>
</svg>
"""


def build_favicon_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="8" fill="#1E1B17"/>
  <rect x="5" y="5" width="54" height="54" rx="4" fill="none" stroke="#967D44" stroke-width="1.8"/>
  <text x="32" y="41" text-anchor="middle" font-family="Georgia, serif" font-size="25" letter-spacing="1.5" fill="#F5F1E8">SC</text>
</svg>
"""


def build_home(data: dict, cat_map: dict) -> str:
    entries = data["entries"]
    categories = data["categories"]
    past = data["past_masters"][0]

    pills = ['<button class="cat-pill active" data-filter="all">All (' + str(len(entries)) + ')</button>']
    for c in categories:
        count = sum(1 for e in entries if e["category"] == c["slug"])
        pills.append(f'<button class="cat-pill" data-filter="{esc(c["slug"])}">{esc(c["short"])} ({count})</button>')

    cards_html = "".join(render_card(e, cat_map) for e in entries)

    rows_html = []
    for e in entries:
        cat = cat_map[e["category"]]
        rows_html.append(f"""
        <tr data-cat="{esc(e['category'])}" data-search="{esc((e['name'] + ' ' + e['maker'] + ' ' + e['location'] + ' ' + e['constraint']).lower())}">
          <td><span class="entry-num">{esc(e['id'])}</span></td>
          <td><strong><a href="/entries/{esc(e['slug'])}/">{esc(e['name'])}</a></strong><br><span style="color:var(--ink-muted);font-size:0.8rem;">{esc(e['maker'])} · {esc(e['location'])}</span></td>
          <td><a href="/categories/{esc(cat['slug'])}/">{esc(cat['short'])}</a></td>
          <td>{esc(e['constraint'])}</td>
          <td style="white-space:nowrap;"><span class="up-step">{esc(e['upgrade_from'])}</span> <span class="up-arrow">→</span> <span class="up-final">{esc(e['upgrade_to'])}</span></td>
          <td style="white-space:nowrap;"><a class="direct-link" href="{esc(e['url'])}" target="_blank" rel="noopener">Direct ↗</a></td>
        </tr>""")

    cat_cards = "".join(
        f'<a class="cat-card" href="/categories/{esc(c["slug"])}/">'
        f'<h3>{esc(c["name"])}</h3><p>{esc(c["description"])}</p></a>'
        for c in categories
    )

    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "SUMMA CURA — Global Reference Standards in Craft",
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
            "SUMMA CURA — Objects, Provisions & Works Made With the Highest Care",
            "The non-pay-to-play index of uncompromisingly crafted objects, single-ingredient provisions, workshops, books, and recorded music—ranked by where experienced practitioners stop upgrading.",
            "/",
            json_ld,
        )
        + f"""<body>
  {nav_html("index")}
  <header class="masthead">
    <div class="wrap">
      <a href="/" class="brand-mark">SUMMA CURA</a>
      <div class="brand-latin">Latin: “With the Highest Care” — down to the unseen back of the drawer.</div>
      <p class="brand-deck">
        Star ratings reward cheap convenience; affiliate lists reward commission margins.
        <strong>Summa Cura</strong> maps the terminal works across objects, provisions, books, and recorded music—what obsessed practitioners upgrade <em>to</em>, and never upgrade away from.
      </p>
      <div class="independence-strip">
        <span>✓ Zero Affiliate Links</span>
        <span>✓ No Paid Placements or Applications</span>
        <span>✓ Verified Liveness &amp; Ownership</span>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="controls" aria-label="Filter entries">
      <div class="cat-pills" id="catPills">
        {"".join(pills)}
      </div>
      <div class="toolbar-row">
        <input type="search" id="searchBox" class="search-input" placeholder="Filter by maker, material, place, or what it replaces…">
        <div class="view-toggle" role="group" aria-label="Display mode">
          <button class="view-btn active" data-view="cards">Editorial Cards</button>
          <button class="view-btn" data-view="sheet">Compact Sheet</button>
        </div>
      </div>
    </section>

    <section class="entries-grid" id="entriesGrid">
      {cards_html}
    </section>

    <section class="sheet-table-wrap">
      <table class="sheet-table">
        <thead>
          <tr>
            <th>No.</th>
            <th>Work &amp; Maker</th>
            <th>Discipline</th>
            <th>Uncompromising Constraint</th>
            <th>Upgrade Terminal</th>
            <th>Source</th>
          </tr>
        </thead>
        <tbody id="sheetBody">
          {"".join(rows_html)}
        </tbody>
      </table>
    </section>

    <section id="categories" class="section-head">
      <h2 class="section-title">Browse by Craft Discipline</h2>
      <p class="section-sub">Dedicated category benchmarks and private-equity / enshittification watchlists.</p>
    </section>
    <div class="cat-cards">
      {cat_cards}
    </div>

    <section class="archive-box" aria-label="Past Masters Archive">
      <span class="archive-badge">Liveness Watchdog · Hall of Past Masters</span>
      <h3>{esc(past['name'])} — {esc(past['maker'])} ({esc(past['years'])})</h3>
      <p>{esc(past['note'])}</p>
    </section>
  </main>

  {footer_html()}
  <script>
    (function() {{
      const pills = document.querySelectorAll('.cat-pill');
      const cards = document.querySelectorAll('#entriesGrid .entry-card');
      const rows = document.querySelectorAll('#sheetBody tr');
      const searchBox = document.getElementById('searchBox');
      const viewBtns = document.querySelectorAll('.view-btn');
      let activeCat = new URLSearchParams(location.search).get('cat') || 'all';

      function apply() {{
        const q = (searchBox.value || '').trim().toLowerCase();
        pills.forEach(p => p.classList.toggle('active', p.dataset.filter === activeCat));
        cards.forEach(el => {{
          const catOk = activeCat === 'all' || el.dataset.cat === activeCat;
          const qOk = !q || el.dataset.search.includes(q);
          el.style.display = (catOk && qOk) ? '' : 'none';
        }});
        rows.forEach(el => {{
          const catOk = activeCat === 'all' || el.dataset.cat === activeCat;
          const qOk = !q || el.dataset.search.includes(q);
          el.style.display = (catOk && qOk) ? '' : 'none';
        }});
      }}

      pills.forEach(p => p.addEventListener('click', () => {{
        activeCat = p.dataset.filter;
        const url = new URL(location.href);
        if (activeCat === 'all') url.searchParams.delete('cat');
        else url.searchParams.set('cat', activeCat);
        history.replaceState(null, '', url);
        apply();
      }}));

      searchBox.addEventListener('input', apply);

      viewBtns.forEach(btn => btn.addEventListener('click', () => {{
        viewBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        document.body.classList.toggle('mode-sheet', btn.dataset.view === 'sheet');
      }}));

      apply();
    }})();
  </script>
</body>
</html>
"""
    )


def build_category_page(cat: dict, entries: list[dict], cat_map: dict) -> str:
    cat_entries = [e for e in entries if e["category"] == cat["slug"]]
    cards = "".join(render_card(e, cat_map) for e in cat_entries)
    path = f"/categories/{cat['slug']}/"
    json_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"Best {cat['name']} — SUMMA CURA",
        "url": f"{SITE_URL}{path}",
        "numberOfItems": len(cat_entries),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": e["name"], "url": f"{SITE_URL}/entries/{e['slug']}/"}
            for i, e in enumerate(cat_entries)
        ],
    }
    return (
        head_html(
            f"{cat['name']} — Reference Craft Standards | SUMMA CURA",
            cat["description"],
            path,
            json_ld,
        )
        + f"""<body>
  {nav_html()}
  <main class="wrap" style="padding-top:38px;">
    <div class="breadcrumb"><a href="/">SUMMA CURA</a> &nbsp;/&nbsp; Discipline</div>
    <h1 style="font-family:var(--serif);font-size:clamp(2rem,4vw,2.8rem);line-height:1.15;">{esc(cat['name'])}</h1>
    <p style="max-width:720px;color:var(--ink-muted);margin-top:8px;font-size:1rem;">{esc(cat['description'])}</p>
    <div class="avoid-callout">
      <strong>Slop &amp; Enshittification Watch</strong>
      {esc(cat['avoid_note'])}
    </div>
    <section class="entries-grid" style="padding-top:8px;">
      {cards}
    </section>
  </main>
  {footer_html()}
</body>
</html>
"""
    )


def build_entry_page(entry: dict, cat_map: dict) -> str:
    cat = cat_map[entry["category"]]
    path = f"/entries/{entry['slug']}/"
    embed_snippet = (
        f'<a href="{SITE_URL}{path}" rel="noopener">'
        f'<img src="{SITE_URL}/badge.svg" alt="Summa Cura Reference Standard — {esc(entry["maker"])}" width="240" height="76">'
        f"</a>"
    )
    return (
        head_html(
            f"{entry['name']} by {entry['maker']} | SUMMA CURA",
            entry["constraint"],
            path,
        )
        + f"""<body>
  {nav_html()}
  <main class="prose-wrap prose">
    <div class="breadcrumb">
      <a href="/">SUMMA CURA</a> &nbsp;/&nbsp;
      <a href="/categories/{esc(cat['slug'])}/">{esc(cat['short'])}</a> &nbsp;/&nbsp; No. {esc(entry['id'])}
    </div>
    <span class="entry-verdict" style="display:inline-block;margin-bottom:12px;">{esc(entry['verdict'])}</span>
    <h1>{esc(entry['name'])}</h1>
    <p style="color:var(--ink-muted);font-size:1.05rem;"><strong>{esc(entry['maker'])}</strong> · {esc(entry['location'])}</p>

    <dl class="spec-dl">
      <dt>Workshop Scale</dt>
      <dd>{esc(entry['scale'])} (Est. {esc(entry['year_founded'])})</dd>
      <dt>Hard Constraint</dt>
      <dd>{esc(entry['constraint'])}</dd>
      <dt>Upgrade Graph</dt>
      <dd><span class="up-step">{esc(entry['upgrade_from'])}</span> → <span class="up-step">{esc(entry['upgrade_mid'])}</span> → <strong style="color:var(--forest);">{esc(entry['upgrade_to'])}</strong></dd>
      <dt>How to Experience</dt>
      <dd>{esc(entry['encounter'])}</dd>
      <dt>Direct Link</dt>
      <dd><a class="direct-link" href="{esc(entry['url'])}" target="_blank" rel="noopener">{esc(entry['url'])} ↗</a> <span style="color:var(--ink-soft);font-size:0.8rem;">(0% affiliate)</span></dd>
    </dl>

    <h2>Why It Holds the Standard</h2>
    <p>{esc(entry['why'])}</p>

    <h2>Official Workshop Medallion</h2>
    <p>Listed makers may display the non-pay-to-play <strong>Summa Cura</strong> medallion without fee or license obligation. Usage never alters standing.</p>
    <div class="embed-box">
      <img src="/badge.svg" alt="Summa Cura Medallion" width="220" height="70">
      <pre class="embed-code">{esc(embed_snippet)}</pre>
    </div>
  </main>
  {footer_html()}
</body>
</html>
"""
    )


def build_method_page() -> str:
    return (
        head_html(
            "Methodology & Charter | SUMMA CURA",
            "How Summa Cura identifies terminal best-in-class craft using pairwise practitioner upgrade graphs, unseen-detail constraints, and strict non-pay-to-play rules.",
            "/method/",
        )
        + f"""<body>
  {nav_html("method")}
  <main class="prose-wrap prose">
    <div class="breadcrumb"><a href="/">SUMMA CURA</a> &nbsp;/&nbsp; Methodology &amp; Charter</div>
    <h1>How We Identify Work Made <em>Summa Cura</em></h1>
    <p>
      Standard product reviews are structurally broken. On mass marketplaces, a €15 disposable nonstick pan, a €22 paper-bleeding notebook, and a €4 jar of palm-oil hazelnut spread all carry <strong>4.7 to 4.8 stars</strong> across tens of thousands of reviews—because first-time buyers rate them in isolation before experiencing what lies beyond them. Meanwhile, commercial review sites optimize for forty-dollar affiliate conversion.
    </p>

    <h2>1. The Directed Upgrade Graph</h2>
    <p>
      Whenever an experienced practitioner has actually owned, used, or tasted <em>both</em> Product A and Product B, they leave a directed transition in the public record—across specialist forums, blind tastings (such as <em>Gambero Rosso</em>), luthier and watchmaker teardowns, and craft journals:
    </p>
    <ul>
      <li><code>Moleskine</code> → <code>Leuchtturm1917</code> → <strong>Midori MD Paper</strong></li>
      <li><code>PTFE Nonstick / Hybrid Pans</code> → <code>Matfer</code> → <strong>Darto One-Piece Carbon Steel</strong></li>
      <li><code>Palm-Oil Spreads</code> → <code>Venchi / Novi</code> → <strong>Papa dei Boschi 100% Piemonte IGP</strong></li>
      <li><code>Cemented Footwear / Outsourced Heritage Labels</code> → <strong>Crockett &amp; Jones / Dehen 1920</strong></li>
    </ul>
    <p>
      Fitting a Bradley-Terry model over verified dual-experience transitions exposes mass-market hype immediately (high volume, >90% outbound defection to serious craft) and isolates <strong>Terminal Sinks</strong>: the works people land on and never upgrade away from. Time-slicing recent transitions also acts as an automatic radar when private equity acquires a heritage name and quietly hollows out its materials.
    </p>

    <h2>2. No Plywood on the Back of the Drawer</h2>
    <p>
      Every listed maker must pass a structural constraint check: what expensive, slow, or unscalable step do they refuse to optimize away, even where casual buyers will never look? Wide-spaced 100-year hazelnut trees; exposed Smyth-sewn mull spines; in-house escapements; all-analog tape-to-lacquer mastering; 1960 backwards compatibility.
    </p>

    <h2>3. On Surrounding Yourself With Craft</h2>
    <p>
      Surrounding yourself with uncompromisingly made things—the cup you drink coffee from, the pan you cook eggs in, the bread on the table, the book in your hand—quietly recalibrates what you tolerate in your own work. Moving slow and compounding beats moving fast and making disposable slop. If a workshop closed tomorrow and another supplier could step in seamlessly without anything specific vanishing from the world, it does not belong here.
    </p>

    <h2>4. Ironclad Independence Rules</h2>
    <ul>
      <li><strong>No paid placements or sponsorships:</strong> Inclusion cannot be bought at any price.</li>
      <li><strong>Zero affiliate links:</strong> Every outbound link points straight to the workshop or primary purveyor without tracking parameters or commission cuts.</li>
      <li><strong>No applications or entry fees:</strong> Workshops cannot self-nominate or pay for evaluation.</li>
      <li><strong>Continuous liveness verification:</strong> Small workshops change when their human makers change; closed legends move to our <em>Hall of Past Masters</em> rather than rotting as dead recommendations.</li>
    </ul>
  </main>
  {footer_html()}
</body>
</html>
"""
    )


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    cat_map = {c["slug"]: c for c in data["categories"]}

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    # Core pages
    (DIST / "index.html").write_text(build_home(data, cat_map), encoding="utf-8")

    method_dir = DIST / "method"
    method_dir.mkdir()
    (method_dir / "index.html").write_text(build_method_page(), encoding="utf-8")

    urls = ["/", "/method/"]

    # Categories
    for cat in data["categories"]:
        cdir = DIST / "categories" / cat["slug"]
        cdir.mkdir(parents=True)
        (cdir / "index.html").write_text(build_category_page(cat, data["entries"], cat_map), encoding="utf-8")
        urls.append(f"/categories/{cat['slug']}/")

    # Entries
    for entry in data["entries"]:
        edir = DIST / "entries" / entry["slug"]
        edir.mkdir(parents=True)
        (edir / "index.html").write_text(build_entry_page(entry, cat_map), encoding="utf-8")
        urls.append(f"/entries/{entry['slug']}/")

    # Assets & SEO
    (DIST / "badge.svg").write_text(build_badge_svg(), encoding="utf-8")
    (DIST / "favicon.svg").write_text(build_favicon_svg(), encoding="utf-8")
    (DIST / "404.html").write_text(
        head_html("Page Not Found | SUMMA CURA", "Page not found.", "/404.html")
        + f'<body>{nav_html()}<main class="prose-wrap prose"><h1>404 — Page Not Found</h1><p><a href="/">Return to the Summa Cura Canon →</a></p></main>{footer_html()}</body></html>',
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
    print(f"Built SUMMA CURA static site: {len(urls)} pages in {DIST}")


if __name__ == "__main__":
    main()
