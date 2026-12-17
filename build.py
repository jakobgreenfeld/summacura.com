#!/usr/bin/env python3
"""
SUMMA CURA (summacura.com) static site compiler.
Compiles data/laureates.json + data/photos.json + static/photos/ into ./dist using Python 3 stdlib only.

Design: a printed poster on grey card stock. One serif family (EB Garamond) set roman with
italic emphasis, one grotesk (Inter Tight) used only for the giant fitted display word, ink on
paper, no colour accents, no boxes, no buttons. Every page is composed on a single vertical
axis at 50% of the measure.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "laureates.json"
STATIC_PHOTOS = ROOT / "static" / "photos"
PHOTOS = json.loads((ROOT / "data" / "photos.json").read_text(encoding="utf-8"))
DIST = ROOT / "dist"
SITE_URL = "https://summacura.com"
TODAY = date.today().isoformat()

PAPER = "#DEDBD5"
INK = "#16120E"

HOME_PLATE = "teruyasu-fujiwara"
HOME_THUMB = "yamachiku"

WING_META = {
    "larder": {
        "slug": "larder",
        "title": "The Larder",
        "title_html": "The <em>Larder</em>",
        "giant": "Larder",
        "label": "Single-origin <em>food and drink</em>",
        "lead": "Growers, brewers, salters, millers and roasters who devote an entire house to one harvest, vat or crop.",
    },
    "workshop": {
        "slug": "workshop",
        "title": "The Workshop",
        "title_html": "The <em>Workshop</em>",
        "giant": "Workshop",
        "label": "Tools, cutlery, <em>clay and linen</em>",
        "lead": "Forges, potteries, brushmakers, mills and toolworks making working instruments in one material.",
    },
}

COUNTRY_ADJ = {
    "Italy": "Italian",
    "Japan": "Japanese",
    "Spain": "Spanish",
    "Norway": "Norwegian",
    "United States": "American",
    "United Kingdom": "British",
    "Austria": "Austrian",
}

COUNTRY_SHORT = {"United Kingdom": "UK", "United States": "USA"}

NUM_WORDS = {5: "Five", 6: "Six", 7: "Seven", 12: "Twelve", 24: "Twenty-four"}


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


def rich(text: str) -> str:
    """Escape, then turn *phrase* markers from the data into italics."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", esc(text))


def plain(text: str) -> str:
    return text.replace("*", "")


def name_html(e: dict) -> str:
    n, m = esc(e["name"]), esc(e["mark"])
    return n.replace(m, f"<em>{m}</em>", 1)


def craft_label(e: dict) -> str:
    adj = COUNTRY_ADJ.get(e["country"], e["country"])
    return f"{esc(adj)} <em>{esc(e['craft'])}</em>"


def place_line(e: dict) -> str:
    bits = []
    if e.get("native"):
        bits.append(f'<span lang="ja">{esc(e["native"])}</span>')
    bits.append(esc(e["place"]))
    bits.append(f"<em>{esc(e['founded'])}</em>")
    return "(" + ", ".join(bits) + ")"


def giant_html(word: str) -> str:
    # No-JS fallback size; the fit script below sets the exact width.
    vw = min(92 / (0.6 * max(len(word), 1)), 38)
    return f'<p class="giant" aria-hidden="true"><span style="font-size:{vw:.2f}vw">{esc(word)}</span></p>'


def standalone_badge_svg(entry: dict, season: str) -> str:
    """Self-contained unranked Summa Cura laureate seal, ink on paper."""
    arc = entry["short_arc"].upper()
    n_arc = len(arc)
    if n_arc <= 14:
        top_fs, top_ls = 10, 2.2
    elif n_arc <= 19:
        top_fs, top_ls = 9.2, 1.5
    else:
        top_fs, top_ls = 8.4, 1.0

    country_lbl = COUNTRY_SHORT.get(entry["country"], entry["country"]).upper()
    bot_label = f"LAUREATE {season} · {country_lbl}"
    if len(bot_label) > 28:
        bot_label = f"LAUREATE {season}"
    founded = entry["founded"]
    title_label = esc(f"{entry['name']} · Summa Cura Laureate ({season})")
    serif = "Georgia, 'Times New Roman', serif"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" width="200" height="200" role="img" aria-label="{title_label}">
  <title>{title_label}</title>
  <defs>
    <path id="topArc" d="M 36 120 A 84 84 0 0 1 204 120"/>
    <path id="botArc" d="M 27 120 A 93 93 0 0 0 213 120"/>
  </defs>
  <circle cx="120" cy="120" r="116" fill="#E4E1DB" stroke="{INK}" stroke-width="1.6"/>
  <circle cx="120" cy="120" r="70" fill="none" stroke="{INK}" stroke-width="0.8"/>
  <text font-family="{serif}" font-size="{top_fs}" letter-spacing="{top_ls}" fill="{INK}">
    <textPath href="#topArc" startOffset="50%" text-anchor="middle">{esc(arc)}</textPath>
  </text>
  <text font-family="{serif}" font-size="9" letter-spacing="1.8" fill="{INK}">
    <textPath href="#botArc" startOffset="50%" text-anchor="middle">{esc(bot_label)}</textPath>
  </text>
  <circle cx="31" cy="120" r="1.6" fill="{INK}"/>
  <circle cx="209" cy="120" r="1.6" fill="{INK}"/>
  <text x="120" y="117" text-anchor="middle" font-family="{serif}" font-size="27" fill="{INK}">Summa</text>
  <text x="120" y="143" text-anchor="middle" font-family="{serif}" font-size="27" font-style="italic" fill="{INK}">Cura</text>
  <text x="120" y="164" text-anchor="middle" font-family="{serif}" font-size="10" font-style="italic" fill="{INK}">{esc(founded)}</text>
</svg>
"""


SITE_CSS = """
:root {
  --paper: #DEDBD5;
  --ink: #16120E;
  --serif: "EB Garamond", "Noto Serif JP", "Hiragino Mincho ProN", "Yu Mincho", Garamond, Georgia, serif;
  --grot: "Inter Tight", "Helvetica Neue", Helvetica, Arial, sans-serif;
  --m: clamp(16px, 2.2vw, 34px);
  --max: 1520px;
  --text: clamp(18px, 1.3vw, 22px);
  --small: clamp(15px, 1.02vw, 17px);
  --title: clamp(46px, 5.2vw, 84px);
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: var(--paper);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 0.09 0 0 0 0 0.07 0 0 0 0 0.05 0 0 0 .07 0'/%3E%3C/filter%3E%3Crect width='220' height='220' filter='url(%23n)'/%3E%3C/svg%3E");
  color: var(--ink);
  font: 400 var(--text)/1.28 var(--serif);
  font-variant-numeric: oldstyle-nums;
  -webkit-font-smoothing: antialiased;
}
a { color: inherit; text-decoration: none; }
h1, h2, h3, p, ul, ol, dl, dd, figure { margin: 0; padding: 0; font-weight: 400; }
ul, ol { list-style: none; }
em { font-style: italic; }
img { display: block; max-width: 100%; height: auto; }
::selection { background: var(--ink); color: var(--paper); }

.frame { width: 100%; max-width: var(--max); margin: 0 auto; padding: 0 var(--m); }
.axis { display: grid; grid-template-columns: 1fr 1fr; column-gap: var(--m); }
.r { grid-column: 2; }
.u { text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: .16em; }
.u:hover { text-decoration-thickness: 2px; }

/* Masthead */
.mast { padding-top: 14px; padding-bottom: 14px; font-size: var(--small); line-height: 1.2; align-items: baseline; }
.mast nav { display: flex; flex-wrap: wrap; gap: 4px 1.5em; }
.mast nav a:hover, .mast nav a[aria-current] { font-style: italic; }

/* Photographs: black-and-white prints of each workshop, 4:5 */
.photo { aspect-ratio: 4 / 5; width: 100%; object-fit: cover; background: #C9C5BD; }
.fig { position: relative; }
.credit { position: absolute; left: 100%; bottom: 0; margin-left: 6px; writing-mode: vertical-rl; transform: rotate(180deg); font-size: 12px; line-height: 1; white-space: nowrap; }
.credit a:hover { text-decoration: underline; }

/* Poster */
.poster { padding-top: clamp(8px, 1.4vw, 20px); }
.poster-top { grid-template-rows: auto 1fr; row-gap: 24px; }
.poster-top .fig { grid-column: 1; grid-row: 1 / 3; }
.poster-top .label { grid-column: 2; grid-row: 1; font-size: var(--small); line-height: 1.2; }
.poster-top .head { grid-column: 2; grid-row: 2; align-self: end; }
.poster-top.noimg { grid-template-rows: auto; }
.poster-top.noimg .head { grid-row: 1; padding-top: clamp(80px, 12vw, 200px); }
h1, .h1 { font-size: var(--title); line-height: .96; letter-spacing: -.018em; font-variant-numeric: lining-nums; }
.sub { margin-top: .35em; font-size: clamp(19px, 1.55vw, 26px); line-height: 1.2; }
.sub [lang="ja"] { font-size: .92em; letter-spacing: .04em; }

.body { margin-top: clamp(28px, 3.4vw, 56px); }
.body::after { content: ""; display: block; clear: both; }
.body .float { float: left; width: calc(50% + var(--m) / 2); height: 5.12em; display: flex; justify-content: flex-end; align-items: flex-start; gap: 8px; padding-right: var(--m); }
.body .float img { height: 5.12em; width: auto; }
.body .float img[src$=".svg"] { mix-blend-mode: multiply; }
.vcap { writing-mode: vertical-rl; transform: rotate(180deg); font-size: 12.5px; line-height: 1.05; text-align: right; height: 5.12em; overflow: hidden; }
.body p { line-height: 1.28; }
.body p + p { margin-top: .6em; }

.giant { margin-top: clamp(28px, 4vw, 70px); font-family: var(--grot); font-weight: 500; line-height: .79; letter-spacing: -.055em; white-space: nowrap; overflow: hidden; padding-bottom: .02em; }
.giant span { display: inline-block; margin-left: -.045em; padding-bottom: .21em; }

/* Sections: heading sits left of the axis, content to the right */
.sec { margin-top: clamp(64px, 8vw, 140px); }
.sec > h2, .sec .k { grid-column: 1; text-align: right; font-style: italic; font-size: var(--text); line-height: 1.28; }
.sec > h2 { padding-top: .05em; }
.sec .v { grid-column: 2; }
.sec .v p + p { margin-top: .6em; }
.sec .row { display: contents; }
.giant + .sec { margin-top: clamp(24px, 3vw, 56px); }
.facts { row-gap: .5em; }
.lede { font-size: clamp(24px, 2.1vw, 34px); line-height: 1.15; letter-spacing: -.005em; }
.lede + p { margin-top: .6em; }
.links a, .links button { margin-right: .9em; white-space: nowrap; }

/* Index of laureates */
.wing-head { margin-top: clamp(80px, 10vw, 170px); align-items: end; }
.wing-head h2 { font-size: var(--title); line-height: .96; letter-spacing: -.018em; }
.wing-head p { max-width: 30em; }
.grid { margin-top: clamp(28px, 3vw, 48px); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: clamp(32px, 3.6vw, 64px) var(--m); }
.card h3 { margin-top: 10px; font-size: clamp(22px, 1.75vw, 29px); line-height: 1.02; letter-spacing: -.01em; }
.card p { margin-top: 5px; font-size: var(--small); line-height: 1.22; }
.card a:hover h3 { text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: .14em; }

/* Wing page roster beside the title */
.roster { font-size: var(--small); line-height: 1.32; columns: 2; column-gap: var(--m); }
.roster li { break-inside: avoid; }
.roster a:hover { font-style: italic; }

/* Full entries on wing pages */
.entry { margin-top: clamp(90px, 11vw, 190px); scroll-margin-top: 24px; }
.poster + .entry { margin-top: clamp(40px, 5vw, 90px); }
.entry .poster-top .head h2 { font-size: clamp(38px, 3.9vw, 64px); line-height: .98; letter-spacing: -.016em; }
.entry .text { margin-top: clamp(22px, 2.4vw, 36px); }
.entry .text p + p { margin-top: .6em; }

/* Seal page */
.seal-big { justify-self: end; width: min(260px, 100%); }
.tool label, .tool .k2 { display: block; font-style: italic; margin-top: 1.1em; }
.tool label:first-child { margin-top: 0; }
.tool select, .tool textarea { width: 100%; max-width: 34em; color: var(--ink); background: transparent; border: 0; border-bottom: 1px solid var(--ink); border-radius: 0; padding: 6px 0; font: inherit; }
.tool select { -webkit-appearance: none; appearance: none; cursor: pointer; }
.tool textarea { font: 13px/1.5 ui-monospace, SFMono-Regular, Menlo, monospace; resize: vertical; border: 1px solid var(--ink); padding: 10px; margin-top: 6px; }
.tool select:focus, .tool textarea:focus { outline: 1px solid var(--ink); outline-offset: 2px; }
.tool .act { margin-top: 1em; }
.tool button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }

/* Footer */
.foot { margin-top: auto; padding-top: clamp(90px, 10vw, 170px); padding-bottom: 18px; font-size: var(--small); line-height: 1.3; align-items: end; }
.foot nav { display: flex; flex-wrap: wrap; gap: 4px 1.5em; }
.foot nav a:hover { font-style: italic; }

@media (max-width: 1100px) {
  .grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 760px) {
  .axis { grid-template-columns: 1fr; }
  .r, .sec > h2, .sec .k, .sec .v, .poster-top .fig, .poster-top .label, .poster-top .head { grid-column: 1; grid-row: auto; text-align: left; }
  .poster-top .label { order: -1; }
  .poster-top.noimg .head { padding-top: 40px; }
  .mast nav { margin-top: 8px; gap: 4px 1.1em; }
  .body .float { display: none; }
  .sec > h2, .sec .k { margin-top: 1em; }
  .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .roster { columns: 1; margin-top: 28px; }
  .seal-big { justify-self: start; width: 180px; margin-bottom: 28px; }
  .foot nav { margin-top: 8px; }
}
"""

FIT_JS = """<script>
(function () {
  var els = document.querySelectorAll('.giant span');
  function fit() {
    for (var i = 0; i < els.length; i++) {
      var s = els[i], w = s.parentNode.clientWidth;
      s.style.fontSize = '100px';
      var fs = 100 * w / s.getBoundingClientRect().width;
      s.style.fontSize = Math.min(fs, w * 0.42) + 'px';
    }
  }
  fit();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  window.addEventListener('resize', fit);
})();
</script>"""


def head_html(title: str, description: str, canonical_path: str, json_ld: dict | None = None, jp_text: str = "") -> str:
    canonical = f"{SITE_URL}{canonical_path}"
    ld_block = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>' if json_ld else ""
    jp_font = (
        f'<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+JP:wght@400&text={quote(jp_text)}&display=swap" rel="stylesheet">'
        if jp_text
        else ""
    )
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
  <meta property="og:site_name" content="Summa Cura">
  <meta name="theme-color" content="{PAPER}">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;1,400;1,500&family=Inter+Tight:wght@500&display=swap" rel="stylesheet">
  {jp_font}
  <style>{SITE_CSS}</style>
  {ld_block}
</head>
"""


NAV = (
    ("larder", "/larder/", "The Larder"),
    ("workshop", "/workshop/", "The Workshop"),
    ("criteria", "/criteria/", "Criteria"),
    ("workshops", "/workshops/", "Seals"),
    ("about", "/about/", "About"),
)


def header_html(active: str = "") -> str:
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{href}"{cur if key == active else ""}>{label}</a>' for key, href, label in NAV)
    return f"""<header class="frame axis mast">
  <a href="/">Summa <em>Cura</em></a>
  <nav class="r">{links}</nav>
</header>
"""


def footer_html(laureates: list[dict], season: str) -> str:
    links = "".join(f'<a href="{href}">{label}</a>' for _, href, label in NAV)
    return f"""<footer class="frame axis foot">
  <p>Summa <em>Cura</em>, Munich, {esc(season)}. {len(laureates)} laureates, unranked, no affiliate links.</p>
  <nav class="r">{links}</nav>
</footer>
{FIT_JS}
"""


def photo_fig(e: dict, loading: str, link: bool = False) -> str:
    p = PHOTOS[e["slug"]]
    img = f'<img class="photo" src="/photos/{esc(e["slug"])}.webp" alt="{esc(e["name"])}, {esc(e["city"])}" width="1200" height="1500" {loading}>'
    if link:
        img = f'<a href="/laureates/{esc(e["slug"])}/">{img}</a>'
    credit = f'<figcaption class="credit">Photograph: <a href="{esc(p["page"])}" target="_blank" rel="noopener">{esc(p["credit"])}</a></figcaption>'
    return f'<figure class="fig">{img}{credit}</figure>'


def card_html(e: dict) -> str:
    return (
        f'<li class="card"><a href="/laureates/{esc(e["slug"])}/">'
        f'<img class="photo" src="/photos/{esc(e["slug"])}.webp" alt="{esc(e["name"])}, {esc(e["city"])}" width="1200" height="1500" loading="lazy">'
        f'<h3>{name_html(e)}</h3>'
        f'</a>'
        f'<p><em>{esc(e["craft"])}</em>, {esc(e["city"])}</p>'
        f"</li>"
    )


def order_links_html(e: dict) -> str:
    out = [f'<a class="u" href="{esc(ref_url(e["url"]))}" target="_blank" rel="noopener">{esc(e["name"])}</a>']
    for st in e.get("stockists", []):
        if st["url"].rstrip("/") != e["url"].rstrip("/"):
            out.append(f'<a class="u" href="{esc(ref_url(st["url"]))}" target="_blank" rel="noopener">{esc(st["name"])}</a>')
    return "".join(out)


def facts_html(e: dict, season: str, heading_tag: str = "p") -> str:
    """Flagship, catalog and stockists, keyed left of the axis."""
    wing = WING_META[e["wing"]]
    rows = [
        ("Flagship", f'<p class="lede"><em>{esc(e["king_name"])}</em></p><p>{esc(e["king_spec"])}. {esc(e["king_price"])}.</p>'),
        ("Catalog", f"<p>{esc(e['catalog_scope'])}.</p>"),
        ("Order from", f'<p class="links">{order_links_html(e)}</p>'),
        (
            "Distinction",
            f'<p>Summa Cura laureate {esc(season)}, <a class="u" href="/{wing["slug"]}/">{esc(wing["title"])}</a>, {esc(e["shelf"])}.</p>',
        ),
    ]
    return "".join(
        f'<div class="row"><{heading_tag} class="k">{k}</{heading_tag}><div class="v">{v}</div></div>' for k, v in rows
    )


def build_home(data: dict) -> str:
    season = data["season"]
    laureates = data["laureates"]
    n_countries = len({x["country"] for x in laureates})
    plate = next(x for x in laureates if x["slug"] == HOME_PLATE)
    thumb = next(x for x in laureates if x["slug"] == HOME_THUMB)
    n_l = sum(1 for x in laureates if x["wing"] == "larder")
    n_w = sum(1 for x in laureates if x["wing"] == "workshop")

    json_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Summa Cura",
        "url": f"{SITE_URL}/",
        "description": "Unranked craft distinction for independent single-crop growers and workshops.",
    }

    wings = []
    for wing in ("larder", "workshop"):
        meta = WING_META[wing]
        entries = [x for x in laureates if x["wing"] == wing]
        wings.append(
            f"""<section class="frame">
  <div class="axis wing-head">
    <h2><a href="/{meta['slug']}/">{meta['title_html']}</a></h2>
    <p class="r">{esc(meta['lead'])} <a class="u" href="/{meta['slug']}/">{len(entries)} entries with flagships and stockists</a></p>
  </div>
  <ul class="grid">{"".join(card_html(e) for e in entries)}</ul>
</section>"""
        )

    return (
        head_html(
            f"Summa Cura: Unranked Laureates of Single-Craft Workshops ({season})",
            f"Summa Cura honors {len(laureates)} independent workshops and single-crop food houses across {n_countries} countries with zero affiliate links.",
            "/",
            json_ld,
        )
        + f"""<body>
{header_html()}
<main>
  <section class="frame poster">
    <div class="axis poster-top">
      {photo_fig(plate, 'fetchpriority="high"', link=True)}
      <p class="label">Unranked <em>Distinction</em></p>
      <div class="head">
        <h1>Summa <em>Cura</em></h1>
        <p class="sub">(Munich, <em>{esc(season)}</em>, {len(laureates)} laureates)</p>
      </div>
    </div>
    <div class="body">
      <a class="float" href="/laureates/{esc(thumb['slug'])}/"><span class="vcap">{esc(thumb['name'])}<br><em>{esc(thumb['city'])}</em></span><img src="/photos/{esc(thumb['slug'])}.webp" alt="" width="1200" height="1500"></a>
      <p>Summa Cura is an unranked distinction for independent workshops and growers that give a whole house to <em>one material, one crop or one tool</em>. The {esc(season)} edition names {NUM_WORDS.get(len(laureates), len(laureates)).lower()} laureates in {NUM_WORDS.get(n_countries, n_countries).lower()} countries: {NUM_WORDS.get(n_l, n_l).lower()} food houses in <a class="u" href="/larder/"><em>The Larder</em></a> and {NUM_WORDS.get(n_w, n_w).lower()} toolmakers in <a class="u" href="/workshop/"><em>The Workshop</em></a>. Each one owns its orchard, vat room, kiln or forge, keeps at least nine tenths of its catalog in that single craft, and sells a flagship object you can order today. No house can apply or pay to be listed, and every link goes straight to the maker or a named <em>specialist stockist</em>, with no affiliate codes.</p>
    </div>
    {giant_html("Summa Cura")}
  </section>
  {"".join(wings)}
</main>
{footer_html(laureates, season)}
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
        "name": f"{meta['title']} ({season}), Summa Cura",
        "url": f"{SITE_URL}{path}",
        "numberOfItems": n,
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": e["name"], "url": f"{SITE_URL}/laureates/{e['slug']}/"}
            for i, e in enumerate(entries)
        ],
    }

    roster = "".join(
        f'<li><a href="#{esc(e["slug"])}">{name_html(e)}</a>, {esc(e["city"])}</li>' for e in entries
    )

    articles = []
    for e in entries:
        articles.append(
            f"""<article class="frame entry" id="{esc(e['slug'])}">
    <div class="axis poster-top">
      {photo_fig(e, 'loading="lazy"', link=True)}
      <p class="label">{craft_label(e)}</p>
      <div class="head">
        <h2><a href="/laureates/{esc(e['slug'])}/">{name_html(e)}</a></h2>
        <p class="sub">{place_line(e)}</p>
      </div>
    </div>
    <div class="axis text"><p class="r">{rich(e['desc'])}</p></div>
    <div class="axis sec facts" style="margin-top:clamp(22px,2.4vw,36px)">{facts_html(e, season)}</div>
  </article>"""
        )

    jp = "".join(e.get("native", "") for e in entries)
    return (
        head_html(
            f"{meta['title']} ({season}) | Summa Cura",
            f"{meta['title']}: {meta['lead']}",
            path,
            json_ld,
            jp_text=jp,
        )
        + f"""<body>
{header_html(wing)}
<main>
  <section class="frame poster">
    <div class="axis poster-top">
      <ul class="fig roster" style="align-self:end">{roster}</ul>
      <p class="label">{meta['label']}</p>
      <div class="head">
        <h1>{meta['title_html']}</h1>
        <p class="sub">({esc(season)}, <em>{n} laureates</em>, {n_countries} countries)</p>
      </div>
    </div>
    <div class="axis body"><p class="r">{esc(meta['lead'])} Each entry names the flagship object, what it is made of, what it costs, and where to order it.</p></div>
    {giant_html(meta['giant'])}
  </section>
  {"".join(articles)}
</main>
{footer_html(laureates, season)}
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

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": entry["name"],
        "url": entry["url"],
        "description": f"{entry['name']} ({entry['place']}): Summa Cura Laureate ({season}), {entry['craft']}.",
    }

    return (
        head_html(
            f"{entry['name']}, {entry['craft']} | Summa Cura",
            f"{entry['name']} ({entry['place']}): Summa Cura Laureate ({season}). Flagship: {entry['king_name']}.",
            path,
            json_ld,
            jp_text=entry.get("native", ""),
        )
        + f"""<body>
{header_html(entry["wing"])}
<main>
  <article class="frame poster">
    <div class="axis poster-top">
      {photo_fig(entry, 'fetchpriority="high"')}
      <p class="label">{craft_label(entry)}</p>
      <div class="head">
        <h1>{name_html(entry)}</h1>
        <p class="sub">{place_line(entry)}</p>
      </div>
    </div>
    <div class="body">
      <a class="float" href="/workshops/?w={esc(entry['slug'])}"><span class="vcap">Laureate seal<br><em>{esc(season)}</em></span><img src="/badges/{esc(entry['slug'])}.svg" alt="" width="200" height="200"></a>
      <p>{rich(entry['desc'])}</p>
    </div>
    {giant_html(entry['mark'])}
    <div class="axis sec facts">{facts_html(entry, season)}</div>
  </article>
  <section class="frame">
    <div class="axis sec"><h2>Also in <a class="u" href="/{wing_meta['slug']}/">{esc(wing_meta['title'])}</a></h2></div>
    <ul class="grid">{"".join(card_html(p) for p in peers)}</ul>
  </section>
</main>
{footer_html(laureates, season)}
</body>
</html>
"""
    )


def text_page(active: str, label: str, title_html: str, sub: str, lead: str, giant: str, sections: list[tuple[str, str]], extra: str = "") -> str:
    secs = "".join(f'<section class="axis sec"><h2>{h}</h2><div class="v">{body}</div></section>' for h, body in sections)
    return f"""<body>
{header_html(active)}
<main>
  <article class="frame poster">
    <div class="axis poster-top noimg">
      <p class="label">{label}</p>
      <div class="head">
        <h1>{title_html}</h1>
        {f'<p class="sub">{sub}</p>' if sub else ''}
      </div>
    </div>
    <div class="axis body"><p class="r">{lead}</p></div>
    {giant_html(giant)}
    {extra}
    {secs}
  </article>
</main>
"""


def build_criteria_page(laureates: list[dict], season: str) -> str:
    reqs = (
        f"<p><em>One material or one craft.</em> The workshop exists to do one thing properly, such as wooden-vat soy sauce, bronze-die durum pasta, wild bamboo chopsticks or forged carbon-steel shears.</p>"
        f"<p><em>A small, disciplined catalog.</em> At least ninety percent of output belongs to that single craft. Houses that branch into branded hoodies, scented candles, tote bags, gift hampers or broad lifestyle merchandise are left out.</p>"
        f"<p><em>Hands on the work.</em> The founder, family or independent workshop owns and runs its own orchard, vat room, kiln, loom or forge. Toll manufacturing, white-label co-packing, and conglomerate or private-equity ownership rule a candidate out.</p>"
        f"<p><em>An obtainable flagship.</em> Every laureate makes one clear flagship product whose ingredients or materials make no concessions, sold at an honest price directly or through named specialist importers.</p>"
    )
    excl = (
        "<p>Multinational food and beverage groups and venture-backed direct-to-consumer brands.</p>"
        "<p>Import-branded private labels and generic hardware resellers.</p>"
        "<p>Mass-market appliance makers, which are better judged on defect statistics than on workshop craft.</p>"
    )
    return (
        head_html(
            "Selection Criteria | Summa Cura",
            "How Summa Cura chooses laureates: single-craft devotion, small disciplined catalogs, direct hands-on production, and an obtainable flagship object.",
            "/criteria/",
        )
        + text_page(
            "criteria",
            f"Standards, <em>{esc(season)}</em>",
            "Selection <em>criteria</em>",
            f"(four requirements, <em>no quotas</em>)",
            "Summa Cura is an unranked distinction. There are no quotas per country or category, and no business can apply, send samples or pay to be listed.",
            "Criteria",
            [("Requirements", reqs), ("Exclusions", excl)],
        )
        + footer_html(laureates, season)
        + "</body>\n</html>\n"
    )


def build_workshops_page(laureates: list[dict], season: str) -> str:
    groups = []
    for wing in ("larder", "workshop"):
        meta = WING_META[wing]
        opts = "".join(
            f'<option value="{esc(e["slug"])}" data-name="{esc(e["name"])}">{esc(e["name"])} ({esc(e["country"])})</option>'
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

    tool = f"""<section class="axis sec">
      <img id="sealPreview" class="seal-big" src="/badges/{esc(e0['slug'])}.svg" alt="Summa Cura laureate seal" width="200" height="200">
      <div class="v tool">
        <label for="wsSelect">Laureate</label>
        <select id="wsSelect">{"".join(groups)}</select>
        <p class="k2">Citation</p>
        <p id="citeLine">{esc(e0["name"])}, Summa Cura Laureate ({esc(season)})</p>
        <label for="embedCode">HTML</label>
        <textarea id="embedCode" rows="4" readonly>{esc(init_code)}</textarea>
        <p class="act links"><button type="button" class="u" id="copyBtn">Copy the HTML</button><a class="u" id="svgDownload" href="/badges/{esc(e0['slug'])}.svg" download>Download the SVG</a></p>
      </div>
    </section>"""

    commercial = (
        "<p>Using the seal on retail packaging, print catalogs, paid advertising or point-of-sale displays requires an annual licence, from €1,500 to €5,000 depending on reach. Licences are offered only after publication.</p>"
        "<p>A 20 x 20 cm brushed brass plaque engraved with the workshop name and Summa Cura year costs €190.</p>"
        '<p>Licences, plaques and corrections: <a class="u" href="mailto:editorial@summacura.com">editorial@summacura.com</a>, written from the workshop\'s own domain.</p>'
    )

    script = f"""<script>
(function() {{
  var sel = document.getElementById('wsSelect'), img = document.getElementById('sealPreview');
  var dl = document.getElementById('svgDownload'), code = document.getElementById('embedCode');
  var cite = document.getElementById('citeLine'), copyBtn = document.getElementById('copyBtn');
  var season = "{esc(season)}";
  function update() {{
    var opt = sel.options[sel.selectedIndex], slug = opt.value, name = opt.dataset.name;
    var svgPath = '/badges/' + slug + '.svg';
    img.src = svgPath; dl.href = svgPath;
    cite.textContent = name + ', Summa Cura Laureate (' + season + ')';
    code.value = '<a href="{SITE_URL}/laureates/' + slug + '/" title="' + name + ', Summa Cura Laureate (' + season + ')"><img src="{SITE_URL}' + svgPath + '" alt="' + name + ' · Summa Cura Laureate (' + season + ')" width="160" height="160"></a>';
  }}
  var w = new URLSearchParams(location.search).get('w');
  if (w) for (var i = 0; i < sel.options.length; i++) if (sel.options[i].value === w) {{ sel.selectedIndex = i; break; }}
  update();
  sel.addEventListener('change', update);
  copyBtn.addEventListener('click', function () {{
    navigator.clipboard.writeText(code.value);
    copyBtn.textContent = 'Copied';
    setTimeout(function () {{ copyBtn.textContent = 'Copy the HTML'; }}, 1800);
  }});
}})();
</script>"""

    return (
        head_html(
            "Official Seals for Laureates | Summa Cura",
            "Embeddable vector seals, citation lines, commercial seal licensing, and brushed brass plaques for Summa Cura laureates.",
            "/workshops/",
        )
        + text_page(
            "workshops",
            "For <em>listed workshops</em>",
            "Laureate <em>seals</em>",
            f"(free on the web, <em>{esc(season)}</em>)",
            "Every listed workshop may show its Summa Cura seal on its own website or press page at no cost. Inclusion cannot be bought, applied for or sponsored.",
            "Seals",
            [("Commercial use", commercial)],
            extra=tool,
        )
        + footer_html(laureates, season)
        + script
        + "\n</body>\n</html>\n"
    )


def build_about_page(laureates: list[dict], season: str) -> str:
    found = (
        "<p>Candidates come from the producer rosters of specialist importers, cutlery dealers and regional agricultural guides. "
        "Each one is then checked on its own website and catalog: it must work in one material or crop, avoid lifestyle merchandise, "
        "own its production and sell a flagship item that can be ordered.</p>"
    )
    indep = (
        "<p>There are no affiliate parameters, sponsored inclusions or paid placements. Outbound links go directly to each workshop "
        "or to verified specialist stockists. Workshops may embed their web seal free of charge; packaging licences and brass plaques "
        'are offered only after publication. See the <a class="u" href="/criteria/">criteria</a>.</p>'
    )
    return (
        head_html(
            "About | Summa Cura",
            "About Summa Cura: an independent Munich publication honoring single-craft workshops and growers, with zero affiliate links.",
            "/about/",
        )
        + text_page(
            "about",
            f"Munich, <em>{esc(season)}</em>",
            "About Summa <em>Cura</em>",
            f"(independent, <em>unranked</em>)",
            f"Summa Cura is an independent publication based in Munich that awards an unranked distinction to small food producers and tool workshops devoted to a single craft. The {esc(season)} edition lists {len(laureates)} laureates.",
            "About",
            [("How workshops are found", found), ("Independence", indep)],
        )
        + footer_html(laureates, season)
        + "</body>\n</html>\n"
    )


def build_404(laureates: list[dict], season: str) -> str:
    return (
        head_html("Page Not Found | Summa Cura", "Page not found.", "/404.html")
        + text_page(
            "",
            "Error <em>404</em>",
            "Page <em>not found</em>",
            "",
            'This address does not exist. <a class="u" href="/">All laureates</a>.',
            "404",
            [],
        )
        + footer_html(laureates, season)
        + "</body>\n</html>\n"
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
                    f"Flagship: {e['king_name']} ({e['king_price']}). {SITE_URL}/laureates/{e['slug']}/"
                )
        lines.append("")
    return "\n".join(lines) + "\n"


def build_favicon_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" fill="{PAPER}"/>
  <text x="17" y="46" text-anchor="middle" font-family="Georgia, serif" font-size="40" fill="{INK}">S</text>
  <text x="43" y="46" text-anchor="middle" font-family="Georgia, serif" font-size="40" font-style="italic" fill="{INK}">c</text>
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

    shutil.copytree(STATIC_PHOTOS, DIST / "photos")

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
    (DIST / "404.html").write_text(build_404(laureates, season), encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    sitemap_items = "\n".join(f"  <url><loc>{SITE_URL}{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n',
        encoding="utf-8",
    )
    print(f"Built Summa Cura: {len(laureates)} unranked laureates, {len(urls)} pages, and {len(laureates)} SVG seals in {DIST}")


if __name__ == "__main__":
    main()
