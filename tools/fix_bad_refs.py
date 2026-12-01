import io, json, re, ssl, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path("/Users/jakob/Documents/Python Projects/summacura.com")
REFS = ROOT / "data" / "coffee-roasters" / "refs"
SCRATCH_REFS = Path("/Users/jakob/.gemini/antigravity/brain/01da5f11-b932-4a75-8bbb-82184cdaed93/scratch/refs")

# Copy our 4 pristine studio refs from Step 1
for slug, fn in [
    ("tim-wendelboe", "tim-wendelboe-obj-norm.png"),
    ("sey-coffee", "sey-coffee-obj-clean.png"),
    ("la-cabra", "la-cabra-obj-norm.png"),
    ("coffee-collective", "coffee-collective-obj-norm.png"),
]:
    if (SCRATCH_REFS / fn).exists():
        (REFS / f"{slug}.png").write_bytes((SCRATCH_REFS / fn).read_bytes())

src = (Path.home() / "Documents/Python Projects/ai_sending_tool_v2/env_secrets.py").read_text()
SERPER_KEY = re.search(r'"SERPER_API_KEY":\s*"([^"]+)"', src).group(1)
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

FIX_TARGETS = [
    ("dak-coffee", "site:dakcoffeeroasters.com OR \"DAK Coffee Roasters\" coffee box packaging"),
    ("friedhats", "site:friedhats.com OR \"Friedhats\" coffee bottle packaging"),
    ("leaves-coffee", "site:leavescoffee.jp OR \"Leaves Coffee Roasters\" Tokyo coffee bag"),
    ("weekenders-coffee", "site:weekenderscoffee.com OR \"Weekenders Coffee\" Kyoto coffee bag"),
    ("ilse-coffee", "\"Ilse Coffee\" coffee bag packaging Stamford OR Canaan"),
    ("substance-cafe", "\"Substance Cafe\" Paris coffee bag OR Joachim Morceau"),
    ("coffee-county", "site:coffeecounty.cc OR \"COFFEE COUNTY\" Kurume coffee bag"),
    ("prolog-coffee", "site:prologcoffee.com OR \"Prolog Coffee\" Copenhagen bag"),
    ("rose-coffee", "site:rose-coffee.com OR \"Rose Coffee Roasters\" Zurich coffee bag"),
    ("jb-kaffee", "site:jbkaffee.de coffee bag"),
    ("process-coffee", "site:process.coffee Belfast coffee box OR bag"),
    ("origin-coffee", "site:origincoffee.co.uk coffee bag 250g"),
    ("special-guests", "site:specialguestscoffee.com coffee bag OR box"),
    ("moklair", "site:moklair.com Reims coffee bag"),
    ("right-side-coffee", "site:rightsidecoffee.com coffee bag -cafetto -cleaner"),
    ("hydrangea-coffee", "site:hydrangea.coffee coffee bag OR box"),
]

bad_img_words = ("cafetto", "cleaner", "t-shirt", "mug", "logo", "avatar", "doorcounty", "jjbean", "etsy")

fixed = []
for slug, q in FIX_TARGETS:
    req = urllib.request.Request(
        "https://google.serper.dev/images",
        json.dumps({"q": q, "num": 10}).encode(),
        {"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
    )
    res = json.loads(urllib.request.urlopen(req, timeout=12).read())
    got = False
    for im_meta in res.get("images", []):
        iu = im_meta.get("imageUrl", "")
        title = (im_meta.get("title") or "").lower()
        if any(bw in iu.lower() or bw in title for bw in bad_img_words):
            continue
        if im_meta.get("imageWidth", 0) < 350 or im_meta.get("imageHeight", 0) < 350:
            continue
        try:
            raw = urllib.request.urlopen(urllib.request.Request(iu, headers={"User-Agent": "Mozilla/5.0"}), timeout=10, context=CTX).read()
            if len(raw) < 10000:
                continue
            im = Image.open(io.BytesIO(raw))
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                im_rgba = im.convert("RGBA")
                bg.paste(im_rgba, mask=im_rgba.split()[3])
                im = bg
            else:
                im = im.convert("RGB")
            im.thumbnail((1024, 1024))
            im.save(REFS / f"{slug}.png")
            print(f"Fixed {slug:20s} <- {iu[:75]}")
            fixed.append(slug)
            got = True
            break
        except Exception:
            continue
    if not got:
        print(f"WARN: could not replace {slug}")

# Build verification strip
sheet = Image.new("RGB", (1280, 360), (245, 241, 230))
draw = ImageDraw.Draw(sheet)
for idx, (slug, _) in enumerate(FIX_TARGETS):
    col, row = idx % 8, idx // 8
    im = Image.open(REFS / f"{slug}.png").convert("RGB")
    im.thumbnail((145, 145))
    x, y = col * 160 + 8, row * 180 + 24
    sheet.paste(im, (x, y))
    draw.text((x, row * 180 + 6), slug[:15], fill=(20, 20, 20))
out_sheet = Path("/Users/jakob/.gemini/antigravity/brain/01da5f11-b932-4a75-8bbb-82184cdaed93/scratch/refs_fixed_check.jpg")
sheet.save(out_sheet, quality=88)
print("Saved", out_sheet)
