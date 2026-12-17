#!/usr/bin/env python3
"""
SUMMA CURA - Copperplate Etching Pipeline for Unranked Laureates.

Usage:
  python3 tools/illustrate_laureates.py [slug ...]

For every laureate in data/laureates.json missing static/illus/laureates/<slug>.webp:
  1. Fetch a clean product reference photo of its Konigsprodukt via Serper Images
     into data/raw_cache/refs/<slug>.png.
  2. Call OpenAI /v1/images/edits (model="gpt-image-2", quality="medium", size="1536x1024")
     using the 19th-century Manufactum copperplate engraving prompt -> data/raw_cache/illus_raw/<slug>.png.
     If no clean reference image can be downloaded, fall back to /v1/images/generations.
  3. Neutralise paper borders to pure #FFFFFF and ink strictly to #261B14 espresso-sepia,
     resize <= 900x600 WebP -> static/illus/laureates/<slug>.webp.
"""

from __future__ import annotations

import base64
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scout_artisans as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "laureates.json"
REFS_DIR = ROOT / "data" / "raw_cache" / "refs"
RAW_DIR = ROOT / "data" / "raw_cache" / "illus_raw"
OUT_DIR = ROOT / "static" / "illus" / "laureates"

SECRETS = S.load_secrets()
OPENAI_KEY = SECRETS["OPENAI_KEY_MAIN"]
SERPER_KEY = SECRETS.get("SERPER_API_KEY", "")

EDIT_PROMPT = """Pure monochrome 19th-century banknote and Manufactum catalogue copperplate line engraving (antique steel intaglio etching style).
Isolate and draw ONLY the single {noun} shown in the reference photo for {name}, resting at a calm three-quarter still-life angle, true to its real proportions, shape, label geometry, and material details.
Remove everything else from the reference: no human hands, no people, no shelves, no boxes or extra clutter, no price tags, no infographic text or badges.
STRICTLY ONE INK COLOUR ONLY: deep warm espresso-sepia ink (#261B14) on pure solid white paper (#FFFFFF).
ZERO colour washes, ZERO colour fills: render all form, texture, metal, wood, glass, clay, or fabric and a soft tabletop shadow purely through crisp stippling, parallel hatching, and cross-hatching engraving lines.
Keep any primary maker label cleanly legible if present on the object; simplify tiny micro-text into neat engraved hairline rules.
Generous pure solid white margins (#FFFFFF) on all four sides, no border box, no frame. Landscape 3:2."""

GEN_PROMPT = """Pure monochrome 19th-century banknote and Manufactum catalogue copperplate line engraving (antique steel intaglio etching style).
Draw ONLY a single {noun} ({king_name} by {name}), resting cleanly at a calm three-quarter still-life angle in the center of the page.
No human hands, no people, no shelves, no background clutter, no text callouts, no border box, no frame.
STRICTLY ONE INK COLOUR ONLY: deep warm espresso-sepia ink (#261B14) on pure solid white paper (#FFFFFF).
ZERO colour washes, ZERO colour fills: render form, material texture, and a soft tabletop shadow purely through crisp stippling, parallel hatching, and cross-hatching engraving lines.
Generous pure solid white margins (#FFFFFF) on all four sides. Landscape 3:2."""


def neutralise_to_webp(png_path: Path, webp_path: Path) -> None:
    a = np.asarray(Image.open(png_path).convert("RGB")).astype(np.float32)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    h, w = lum.shape
    m = max(4, int(min(h, w) * 0.035))
    border = np.concatenate([lum[:m].ravel(), lum[-m:].ravel(), lum[:, :m].ravel(), lum[:, -m:].ravel()])
    paper = max(float(np.percentile(border, 85)), 180.0)
    t = np.clip(lum / paper, 0.0, 1.0)
    ink = np.array([38.0, 27.0, 20.0], dtype=np.float32)
    white = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    rgb = ink[None, None, :] * (1.0 - t[:, :, None]) + white[None, None, :] * t[:, :, None]
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    im.thumbnail((900, 600), Image.Resampling.LANCZOS)
    webp_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(webp_path, "WEBP", quality=86)


def serper_images(q: str) -> list[str]:
    if not SERPER_KEY:
        return []
    try:
        r = requests.post(
            "https://google.serper.dev/images",
            headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
            json={"q": q, "num": 6},
            timeout=15,
        )
        return [i["imageUrl"] for i in r.json().get("images", []) if i.get("imageUrl")][:6]
    except Exception:
        return []


def fetch_ref(url: str, out: Path) -> bool:
    for _ in range(2):
        try:
            r = requests.get(url, headers=S.HEADERS, timeout=20)
            if r.status_code == 200 and len(r.content) > 5000:
                im = Image.open(io.BytesIO(r.content))
                if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                    bg = Image.new("RGB", im.size, (255, 255, 255))
                    rgba = im.convert("RGBA")
                    bg.paste(rgba, mask=rgba.split()[3])
                    im = bg
                else:
                    im = im.convert("RGB")
                im.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
                out.parent.mkdir(parents=True, exist_ok=True)
                im.save(out, "PNG")
                return True
        except Exception:
            pass
    return False


def etch_from_ref(ref: Path, raw: Path, prompt: str) -> str:
    err = "unknown error"
    for _ in range(3):
        try:
            r = requests.post(
                "https://api.openai.com/v1/images/edits",
                headers={"Authorization": f"Bearer {OPENAI_KEY}"},
                data={"model": "gpt-image-2", "prompt": prompt, "quality": "medium", "size": "1536x1024"},
                files={"image[]": ("ref.png", ref.read_bytes(), "image/png")},
                timeout=300,
            )
            j = r.json()
            if "data" in j:
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_bytes(base64.b64decode(j["data"][0]["b64_json"]))
                return "ok"
            err = j.get("error", {}).get("message", str(j))[:180]
        except Exception as exc:
            err = str(exc)[:180]
    return f"error: {err}"


def etch_from_prompt(raw: Path, prompt: str) -> str:
    err = "unknown error"
    for _ in range(3):
        try:
            r = requests.post(
                "https://api.openai.com/v1/images/generations",
                headers={"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type": "application/json"},
                json={"model": "gpt-image-2", "prompt": prompt, "quality": "medium", "size": "1536x1024"},
                timeout=300,
            )
            j = r.json()
            if "data" in j:
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_bytes(base64.b64decode(j["data"][0]["b64_json"]))
                return "ok"
            err = j.get("error", {}).get("message", str(j))[:180]
        except Exception as exc:
            err = str(exc)[:180]
    return f"error: {err}"


def process_one(item: dict) -> str:
    slug = item["slug"]
    out = OUT_DIR / f"{slug}.webp"
    raw = RAW_DIR / f"{slug}.png"
    ref = REFS_DIR / f"{slug}.png"

    if out.exists() and out.stat().st_size >= 5000 and not raw.exists():
        return f"KEEP    {slug} ({out.stat().st_size // 1024} KB)"

    if not raw.exists():
        if not ref.exists():
            urls = serper_images(f"{item['name']} {item['king_name']} product")
            urls += serper_images(f"{item['name']} {item['king_name']}")
            for u in urls:
                if fetch_ref(u, ref):
                    break
        if ref.exists():
            prompt = EDIT_PROMPT.format(noun=item["illus_noun"], name=item["name"])
            res = etch_from_ref(ref, raw, prompt)
            if res != "ok":
                return f"FAILED  {slug}: {res}"
        else:
            prompt = GEN_PROMPT.format(noun=item["illus_noun"], king_name=item["king_name"], name=item["name"])
            res = etch_from_prompt(raw, prompt)
            if res != "ok":
                return f"FAILED  {slug}: {res}"

    neutralise_to_webp(raw, out)
    return f"OK      {slug} ({out.stat().st_size // 1024} KB)"


def main() -> None:
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    only = set(sys.argv[1:])
    items = [x for x in data["laureates"] if not only or x["slug"] in only]
    if only:
        for s in only:
            p = OUT_DIR / f"{s}.webp"
            if p.exists():
                p.unlink()
    with ThreadPoolExecutor(max_workers=6) as ex:
        for line in ex.map(process_one, items):
            print(" ", line, flush=True)


if __name__ == "__main__":
    main()
