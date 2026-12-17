#!/usr/bin/env python3
"""Generate one original black-and-white object study of each laureate's flagship.

Text-only generation (no reference photos), so every image is new and owned by us.
data/objects.json maps slug -> a description of the flagship object.
Raw output: data/raw_cache/gen/<slug>.png. Final print: static/photos/<slug>.webp (1200x1500, 4:5).

Usage:
  python3 tools/generate_plates.py            # generate missing, then print all
  python3 tools/generate_plates.py --redo a b # regenerate the named slugs
  python3 tools/generate_plates.py --print    # only re-run the print treatment
"""
from __future__ import annotations

import base64
import concurrent.futures as cf
import json
import sys
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scout_artisans as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OBJECTS = ROOT / "data" / "objects.json"
RAW = ROOT / "data" / "raw_cache" / "gen"
OUT = ROOT / "static" / "photos"
W, H = 1200, 1500
INK = np.array([22, 18, 14], dtype=np.float32)
PAPER = np.array([236, 233, 226], dtype=np.float32)

STYLE = (
    "Black-and-white large-format 8x10 view-camera photograph in the manner of an Irving Penn or Bernd and Hilla Becher object study. "
    "One single object, {obj}, standing alone, dead centre, shot straight-on at eye level, on a plain seamless pale grey paper backdrop. "
    "Flat, even north-window daylight, small soft contact shadow, everything sharp front to back at f/45, deadpan and documentary, "
    "no styling, no props, no hands, no drama. Fine grain, full tonal range, neutral grey (not sepia). No text, no labels, no logos."
)


def generate(slug: str, obj: str, key: str) -> str:
    err = ""
    for _ in range(3):
        try:
            r = requests.post(
                "https://api.openai.com/v1/images/generations",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"model": "gpt-image-2", "prompt": STYLE.format(obj=obj), "quality": "high", "size": "1024x1536"},
                timeout=400,
            )
            j = r.json()
            if "data" in j:
                RAW.mkdir(parents=True, exist_ok=True)
                (RAW / f"{slug}.png").write_bytes(base64.b64decode(j["data"][0]["b64_json"]))
                return f"ok    {slug}"
            err = j.get("error", {}).get("message", str(j))[:200]
        except Exception as exc:  # noqa: BLE001
            err = str(exc)[:200]
    return f"FAIL  {slug}: {err}"


def print_tone(im: Image.Image, seed: int) -> Image.Image:
    w, h = im.size
    ch = w * H / W
    if ch <= h:
        y = (h - ch) / 2
        im = im.crop((0, round(y), w, round(y + ch)))
    im = im.resize((W, H), Image.LANCZOS)
    g = np.asarray(im.convert("L"), dtype=np.float32)
    lo, hi = np.percentile(g, 0.8), np.percentile(g, 99.5)
    g = np.clip((g - lo) / max(hi - lo, 1.0), 0, 1)
    g = g * g * (3 - 2 * g) * 0.5 + g * 0.5
    g = g ** 1.08
    rng = np.random.default_rng(seed)
    grain = Image.fromarray(rng.normal(128, 30, g.shape).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    g = np.clip(g + (np.asarray(grain, dtype=np.float32) - 128) / 255 * 0.09, 0, 1)
    return Image.fromarray((INK + (PAPER - INK) * g[..., None]).clip(0, 255).astype(np.uint8))


def main() -> None:
    objects = json.loads(OBJECTS.read_text(encoding="utf-8"))
    args = sys.argv[1:]
    if "--print" not in args:
        redo = set(a for a in args if not a.startswith("--"))
        todo = [s for s in objects if s in redo or (not redo and not (RAW / f"{s}.png").exists())]
        key = S.load_secrets()["OPENAI_KEY_MAIN"]
        with cf.ThreadPoolExecutor(8) as ex:
            for line in ex.map(lambda s: generate(s, objects[s], key), todo):
                print(line, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for i, slug in enumerate(sorted(objects)):
        src = RAW / f"{slug}.png"
        if src.exists():
            print_tone(Image.open(src).convert("RGB"), seed=i).save(OUT / f"{slug}.webp", quality=80, method=6)


if __name__ == "__main__":
    main()
