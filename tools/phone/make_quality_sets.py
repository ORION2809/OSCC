"""Build the image sets for the on-phone quality check.

  eval_*   70 ORCHID test patches, unchanged (14 per class, spread over patients)
  var_*    15 of them (3 per class) altered the way a phone-through-eyepiece photo differs from a scan
  junk_*   images that are not tissue at all
Output: work/quality_sets/ (flat folder, pushed to the phone's app files folder).
The four junk_photo images are macOS wallpapers, so on another system that part of the set differs.
"""
import random
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import QUALITY_SETS as OUT, TEST_IMAGES  # noqa: E402

SRC = TEST_IMAGES / "ORCHID_test" / "test"     # fetch_test_images.py puts the 70 clean test images here
if not SRC.exists():
    raise SystemExit(f"No test images in {SRC}. Run: python tools/phone/fetch_test_images.py")
OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.iterdir():
    old.unlink()

files = sorted(SRC.rglob("*.png"))
by_class = {}
for f in files:
    by_class.setdefault(f.parent.parent.name, []).append(f)
sizes = {}
for cls, fs in sorted(by_class.items()):
    for f in fs:
        with Image.open(f) as im:
            sizes[im.size] = sizes.get(im.size, 0) + 1
        (OUT / f"eval_{cls}_{f.name}").write_bytes(f.read_bytes())
print("originals:", {c: len(v) for c, v in by_class.items()}, "| image sizes:", sizes)


def circle_mask(size, diameter):
    m = Image.new("L", size, 0)
    cx, cy = size[0] / 2, size[1] / 2
    ImageDraw.Draw(m).ellipse([cx - diameter / 2, cy - diameter / 2, cx + diameter / 2, cy + diameter / 2], fill=255)
    return m


def scale(img, factors):
    a = np.asarray(img, dtype=np.float32) * np.array(factors, dtype=np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def variants(img):
    w, h = img.size
    black = Image.new("RGB", (w, h), (0, 0, 0))
    small = img.resize((int(w * 0.6), int(h * 0.6)), Image.LANCZOS)
    small_canvas = black.copy()
    small_canvas.paste(small, ((w - small.width) // 2, (h - small.height) // 2))
    yield "portrait", img.rotate(90, expand=True), "png"            # phone held upright; app should turn it back
    yield "rot180", img.rotate(180), "png"                          # slide the other way up
    yield "mirror", img.transpose(Image.FLIP_LEFT_RIGHT), "png"
    yield "eyepiece", Image.composite(img, black, circle_mask((w, h), 0.95 * h)), "png"          # round field, dark corners
    yield "eyepiecesmall", Image.composite(small_canvas, black, circle_mask((w, h), 0.6 * h)), "png"  # not zoomed in
    yield "blurmild", img.filter(ImageFilter.GaussianBlur(3)), "png"
    yield "blurstrong", img.filter(ImageFilter.GaussianBlur(8)), "png"
    yield "warm", scale(img, (1.12, 1.0, 0.82)), "png"              # yellow lamp / white balance off
    yield "dark", scale(img, (0.55, 0.55, 0.55)), "png"
    yield "washedout", scale(img, (1.35, 1.35, 1.35)), "png"
    yield "lowres", img.resize((640, 480), Image.BILINEAR), "jpg"   # small, heavily compressed photo
    yield "zoom2x", img.crop((w // 4, h // 4, 3 * w // 4, 3 * h // 4)), "png"


n_var = 0
for cls, fs in sorted(by_class.items()):
    seen, base = set(), []
    for f in fs:                                     # 3 per class, from different patients
        if f.parent.name not in seen and len(base) < 3:
            seen.add(f.parent.name)
            base.append(f)
    for f in base:
        img = Image.open(f).convert("RGB")
        for name, v, ext in variants(img):
            p = OUT / f"var_{name}_{cls}_{f.stem}.{ext}"
            v.save(p, quality=40) if ext == "jpg" else v.save(p, compress_level=1)
            n_var += 1
print("variants:", n_var)

rng = np.random.default_rng(0)
W, H = 1280, 960
junk = {
    "white": Image.new("RGB", (W, H), (255, 255, 255)),              # empty field of view
    "black": Image.new("RGB", (W, H), (0, 0, 0)),                    # lens covered
    "pink": Image.new("RGB", (W, H), (232, 180, 212)),               # out-of-focus stain colour only
    "noise": Image.fromarray(rng.integers(0, 256, (H, W, 3), dtype=np.uint8)),
    "gradient": Image.fromarray(np.tile(np.linspace(0, 255, W, dtype=np.uint8)[None, :, None], (H, 1, 3))),
}
checker = np.indices((H, W)).sum(axis=0) // 80 % 2 * 255
junk["checker"] = Image.fromarray(np.stack([checker] * 3, axis=-1).astype(np.uint8))
text = Image.new("RGB", (W, H), (250, 250, 245))
d = ImageDraw.Draw(text)
for i in range(60):
    d.text((40, 20 + i * 15), "Histopathology request form - patient name, date, specimen, clinical notes " * 2, fill=(20, 20, 20))
junk["textpage"] = text
shapes = Image.new("RGB", (W, H), (200, 220, 240))
d = ImageDraw.Draw(shapes)
r = random.Random(1)
for _ in range(60):
    x, y, s = r.randrange(W), r.randrange(H), r.randrange(40, 200)
    d.ellipse([x, y, x + s, y + s], fill=(r.randrange(256), r.randrange(256), r.randrange(256)))
junk["shapes"] = shapes
for name, img in junk.items():
    img.save(OUT / f"junk_{name}.png", compress_level=1)
# A few real photographs (macOS wallpapers), converted with sips.
walls = sorted(Path("/System/Library/Desktop Pictures").glob("*.heic"))[:4]
for i, wpath in enumerate(walls):
    out = OUT / f"junk_photo{i + 1}.jpg"
    subprocess.run(["sips", "-s", "format", "jpeg", "-Z", "1280", str(wpath), "--out", str(out)], capture_output=True)
print("junk:", len(list(OUT.glob("junk_*"))), "| total files:", len(list(OUT.iterdir())),
      "| MB:", round(sum(p.stat().st_size for p in OUT.iterdir()) / 1e6))
