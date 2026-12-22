"""Panels of the histology figure (rule F1 in PLAN_22DEC.md), from the six images in results/f1_choice.json. Run where the SinaiU-OMP images are, or can be fetched.

  python paper/analysis/f1_crops.py            # writes paper/source/figures/histology/panel_1.jpg ... panel_6.jpg and panels.json

Uses the copy in work/sinai if it is there, otherwise the address in the choice file; either way the SHA-256 must match. Nothing else is read or changed.
SinaiU-OMP: Mendeley Data y9cjhmf8rz, CC BY 4.0. Central field of 400 um at the image's estimated resolution, or the whole width or height if smaller; saved at 900 pixels."""
import hashlib, io, json, sys, urllib.request
from pathlib import Path
from PIL import Image
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; OUT = H.parent / "source/figures/histology"; OUT.mkdir(parents=True, exist_ok=True)
FIELD, SIDE = 400.0, 900
notes = []
for i, r in enumerate(json.loads((H / "results/f1_choice.json").read_text()), 1):
    raw = None
    for base in (ROOT / "work/sinai", ROOT / "work/portability/sinai"):
        if (base / r["name"]).exists():
            raw = (base / r["name"]).read_bytes()
    if raw is None or hashlib.sha256(raw).hexdigest() != r["sha256"]:
        raw = urllib.request.urlopen(r["url"], timeout=120).read()
    if hashlib.sha256(raw).hexdigest() != r["sha256"]:
        sys.exit(f"{r['name']}: checksum differs, stop")
    im = Image.open(io.BytesIO(raw)).convert("RGB"); w, h = im.size
    side = min(int(round(FIELD / r["um"])), w, h); x, y = (w - side) // 2, (h - side) // 2
    im.crop((x, y, x + side, y + side)).resize((SIDE, SIDE), Image.LANCZOS).save(OUT / f"panel_{i}.jpg", quality=90)
    notes.append({"panel": i, "name": r["name"], "class": r["cls"], "rule": r["rule"], "field_um": round(side * r["um"], 1), "crop": [x, y, side], "size_seen": [w, h]}); print(notes[-1])
(OUT / "panels.json").write_text(json.dumps(notes, indent=1))
