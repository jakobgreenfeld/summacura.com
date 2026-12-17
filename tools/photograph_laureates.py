#!/usr/bin/env python3
"""Turn each laureate's real workshop photograph into a black-and-white print.

data/photos.json maps slug -> {url, page, credit, focus:[x, y]}. The original is cached in
data/raw_cache/photos/<slug>.jpg (downloaded from `url` if missing), cropped to 4:5 around
`focus`, converted to a high-contrast monochrome print with grain in the site's ink and paper
tones, and written to static/photos/<slug>.webp (1200x1500).

Usage: python3 tools/photograph_laureates.py [slug ...]
"""
from __future__ import annotations

import io
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "data" / "photos.json"
RAW = ROOT / "data" / "raw_cache" / "photos"
OUT = ROOT / "static" / "photos"
W, H = 1200, 1500
INK = np.array([22, 18, 14], dtype=np.float32)
PAPER = np.array([236, 233, 226], dtype=np.float32)


def load(slug: str, url: str) -> Image.Image:
    path = RAW / f"{slug}.jpg"
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGB")
        RAW.mkdir(parents=True, exist_ok=True)
        im.save(path, quality=95)
    return Image.open(path).convert("RGB")


def crop(im: Image.Image, fx: float, fy: float, zoom: float = 1.0) -> Image.Image:
    w, h = im.size
    cw = min(w, h * W / H) / zoom
    ch = cw * H / W
    x = min(max(fx * w - cw / 2, 0), w - cw)
    y = min(max(fy * h - ch / 2, 0), h - ch)
    return im.crop((round(x), round(y), round(x + cw), round(y + ch))).resize((W, H), Image.LANCZOS)


def fit(im: Image.Image, scale: float) -> Image.Image:
    """Product shot on a plain ground: place the whole object inside the 4:5 frame."""
    a = np.asarray(im)
    corners = np.concatenate([a[:8, :8].reshape(-1, 3), a[:8, -8:].reshape(-1, 3), a[-8:, :8].reshape(-1, 3), a[-8:, -8:].reshape(-1, 3)])
    ground = tuple(int(v) for v in np.median(corners, axis=0))
    canvas = Image.new("RGB", (W, H), ground)
    diff = np.abs(a.astype(np.int16) - np.array(ground, dtype=np.int16)).max(axis=2) > 24
    ys, xs = np.nonzero(diff)
    if len(xs):
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    obj = im.copy()
    obj.thumbnail((int(W * scale), int(H * scale)), Image.LANCZOS)
    if obj.width < W * scale and obj.height < H * scale:
        r = min(W * scale / obj.width, H * scale / obj.height)
        obj = im.resize((int(obj.width * r), int(obj.height * r)), Image.LANCZOS)
    canvas.paste(obj, ((W - obj.width) // 2, (H - obj.height) // 2))
    return canvas


def print_tone(im: Image.Image, seed: int) -> Image.Image:
    g = np.asarray(im.convert("L"), dtype=np.float32)
    lo, hi = np.percentile(g, 1.0), np.percentile(g, 99.4)
    g = np.clip((g - lo) / max(hi - lo, 1.0), 0, 1)
    g = g * g * (3 - 2 * g) * 0.55 + g * 0.45  # gentle S-curve for deep blacks
    g = g ** 1.12
    rng = np.random.default_rng(seed)
    grain = Image.fromarray((rng.normal(128, 30, g.shape)).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    g = np.clip(g + (np.asarray(grain, dtype=np.float32) - 128) / 255 * 0.11, 0, 1)
    rgb = INK + (PAPER - INK) * g[..., None]
    return Image.fromarray(rgb.clip(0, 255).astype(np.uint8))


def main() -> None:
    data = json.loads(PHOTOS.read_text(encoding="utf-8"))
    only = set(sys.argv[1:])
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (slug, p) in enumerate(sorted(data.items())):
        if only and slug not in only:
            continue
        fx, fy = p.get("focus", [0.5, 0.5])
        src = load(slug, p["url"])
        im = fit(src, p["fit"]) if p.get("fit") else crop(src, fx, fy, p.get("zoom", 1.0))
        print_tone(im, seed=i).save(OUT / f"{slug}.webp", quality=80, method=6)
        print(slug, (OUT / f"{slug}.webp").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
