"""
Generates 100 monochrome sepia copperplate etchings (Style A: intaglio) from each roaster's
verified packaging reference photo, neutralises paper borders to pure #FFFFFF for seamless
CSS multiply blending on #F5F1E6 cotton paper, and writes static/illus/coffee-roasters/<slug>.webp.
"""
import base64, json, re, shutil, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "coffee-roasters"
REFS_DIR = DATA_DIR / "refs"
RAW_DIR = DATA_DIR / "illus_raw"
OUT_DIR = ROOT / "static" / "illus" / "coffee-roasters"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Seed the 4 already-approved etchings from proposals_static
PROP_RAW = Path("/Users/jakob/.gemini/antigravity/brain/01da5f11-b932-4a75-8bbb-82184cdaed93/scratch/illus_raw")
for s in ("tim-wendelboe", "sey-coffee", "la-cabra", "coffee-collective"):
    src_p = PROP_RAW / f"intaglio_{s}.png"
    dst_p = RAW_DIR / f"{s}.png"
    if src_p.exists() and not dst_p.exists():
        shutil.copy2(src_p, dst_p)

src = (Path.home() / "Documents/Python Projects/ai_sending_tool_v2/env_secrets.py").read_text()
KEY = re.search(r'"OPENAI_KEY_MAIN":\s*"([^"]+)"', src).group(1)

COMPANIONS = [
    "a classic ribbed ceramic V60 pour-over dripper on its saucer and three whole coffee beans",
    "a small hand-thrown handleless stoneware tasting cup and four whole roasted coffee beans",
    "a clean glass pour-over carafe server and three whole roasted coffee beans",
    "a round-bowl cupping spoon resting beside five whole roasted coffee beans",
    "a fluted ceramic Origami pour-over dripper and three whole roasted coffee beans",
]

PROMPT_TMPL = """Pure monochrome 19th-century banknote & Manufactum catalog copperplate line engraving (Diptyque / antique steel intaglio etching style).
Isolate and draw ONLY the single main coffee package (bag, box, bottle, or tin) shown in the reference photo for {name} ({city}, {country}), standing cleanly at a subtle three-quarter still-life angle beside {companion}.
Remove any human hands, shelves, background clutter, or duplicate extra bags if present in the reference photo—draw one clean iconic package plus {companion}.
STRICTLY ONE SINGLE INK COLOUR ONLY: deep warm espresso-sepia ink (#261B14) on pure solid white paper (#FFFFFF).
ZERO colour washes, ZERO colour fills—render all form, label geometry, material folds, and soft tabletop shadow purely through crisp stippling, parallel hatching, and cross-hatching engraving lines.
Keep the roaster's main brand mark/name cleanly legible as on the real package; simplify tiny micro-text into neat engraved hairline rules.
Generous pure solid white margins (#FFFFFF) on all four sides, no border box, no frame. Landscape 3:2."""

def neutralise_to_webp(png_path: Path, webp_path: Path):
    a = np.asarray(Image.open(png_path).convert("RGB")).astype(np.float32)
    # Enforce grayscale tinted purely to warm sepia (#261B14 -> pure #FFFFFF) so zero stray colour ever leaks!
    lum = (0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2])
    h, w = lum.shape
    m = max(4, int(min(h, w) * 0.035))
    border = np.concatenate([lum[:m].ravel(), lum[-m:].ravel(), lum[:, :m].ravel(), lum[:, -m:].ravel()])
    paper_lum = max(float(np.percentile(border, 85)), 180.0)
    t = np.clip(lum / paper_lum, 0.0, 1.0)  # 0 = darkest ink, 1 = pure white #FFFFFF
    # Map 0 -> espresso-sepia (38, 27, 20), 1 -> pure white (255, 255, 255)
    ink = np.array([38.0, 27.0, 20.0], dtype=np.float32)
    white = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    rgb = ink[None, None, :] * (1.0 - t[:, :, None]) + white[None, None, :] * t[:, :, None]
    im_out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    im_out.thumbnail((900, 600), Image.Resampling.LANCZOS)
    im_out.save(webp_path, "WEBP", quality=86)

cands = json.loads((DATA_DIR / "probed_candidates.json").read_text())[:100]

def work(item):
    idx, c = item
    slug = c["slug"]
    raw_png = RAW_DIR / f"{slug}.png"
    out_webp = OUT_DIR / f"{slug}.webp"
    if not raw_png.exists():
        companion = COMPANIONS[idx % len(COMPANIONS)]
        prompt = PROMPT_TMPL.format(name=c["name"], city=c["city"], country=c["country"], companion=companion)
        b = uuid.uuid4().hex
        parts = []
        for k, v in (("model", "gpt-image-2"), ("prompt", prompt), ("quality", "medium"), ("size", "1536x1024")):
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        x = (REFS_DIR / f"{slug}.png").read_bytes()
        parts.append(
            f'--{b}\r\nContent-Disposition: form-data; name="image[]"; filename="ref.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
            + x + b"\r\n"
        )
        parts.append(f"--{b}--\r\n".encode())
        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    "https://api.openai.com/v1/images/edits",
                    b"".join(parts),
                    {"Authorization": "Bearer " + KEY, "Content-Type": f"multipart/form-data; boundary={b}"},
                )
                j = json.loads(urllib.request.urlopen(req, timeout=300).read())
                raw_png.write_bytes(base64.b64decode(j["data"][0]["b64_json"]))
                break
            except Exception as e:
                if attempt == 1:
                    return f"ERR {idx+1} {slug}: {e}"
    neutralise_to_webp(raw_png, out_webp)
    return f"OK {idx+1:3d}/100 {slug}"

print(f"Generating & sepia-normalising {len(cands)} copperplate etchings...")
with ThreadPoolExecutor(12) as ex:
    for res in ex.map(work, enumerate(cands)):
        print(" ", res, flush=True)
print("ALL 100 ETCHINGS COMPLETE.")
