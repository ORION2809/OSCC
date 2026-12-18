"""Turn every image on disk into encoder features, at several physical scales.

  python tools/portability/features.py [collection ...]

Settings computed per image:
  whole   the whole image squashed to 224 x 224 (the usual pipeline)
  nd<N>   resampled so that the acquisition group's nuclei are N pixels across, then cut into 224 tiles
          (N = 8, 11, 16, 23, 32, 45, 64)

The group's nuclear diameter comes from out/scale_table.json (measure_scale.py). Results are cached per
image and setting in out/features_<encoder>.npz (one row per tile, half precision), so a second run only
does new images. Use image_features() to get one averaged vector per image.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from encoder import embed, load_uni  # noqa: E402
from image_sets import everything  # noqa: E402
from paths import OUT, UNI_WEIGHTS  # noqa: E402
from tiles import tiles_at_factor, whole_image  # noqa: E402

TARGET_DIAMETERS = [8.0, 11.3, 16.0, 22.6, 32.0, 45.3, 64.0]
SETTINGS = ["whole"] + [f"nd{round(t)}" for t in TARGET_DIAMETERS]
CACHE = OUT / "features_uni.npz"
NOTES = OUT / "features_uni_notes.json"


def load_cache() -> dict[str, np.ndarray]:
    if not CACHE.exists():
        return {}
    with np.load(CACHE, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def image_features(cache: dict[str, np.ndarray], setting: str, paths: list[str]) -> np.ndarray:
    """One vector per image: the mean of its tile features at `setting`."""
    return np.stack([cache[f"{setting}|{p}"].astype(np.float32).mean(axis=0) for p in paths])


def main() -> int:
    wanted = set(sys.argv[1:])
    table = json.loads((OUT / "scale_table.json").read_text())
    group_d = {g: v["median_px"] for g, v in table["groups"].items()}
    recs = [r for r in everything() if not wanted or r["collection"] in wanted]
    cache = load_cache()
    notes = json.loads(NOTES.read_text()) if NOTES.exists() else {}
    todo = [r for r in recs if any(f"{s}|{r['path']}" not in cache for s in SETTINGS) and r["group"] in group_d]
    print(f"{len(recs)} images, {len(todo)} need features", flush=True)
    if not todo:
        return 0
    model = load_uni(UNI_WEIGHTS)
    t0 = time.time()
    n_tiles = 0
    for i, r in enumerate(todo, 1):
        try:
            img = Image.open(r["path"]).convert("RGB")
            img.load()
        except Exception as e:
            print("skip", r["path"], e)
            continue
        batch, spans = [whole_image(img)], [("whole", 0, 1)]
        for t in TARGET_DIAMETERS:
            tiles, note = tiles_at_factor(img, t / group_d[r["group"]])
            spans.append((f"nd{round(t)}", len(batch), len(batch) + len(tiles)))
            batch += tiles
            notes[f"nd{round(t)}|{r['group']}"] = note
        emb = embed(model, batch)
        n_tiles += len(batch)
        for name, a, b in spans:
            cache[f"{name}|{r['path']}"] = emb[a:b].astype(np.float16)
        if i % 20 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)} images, {n_tiles} tiles, {time.time() - t0:.0f}s", flush=True)
            np.savez(CACHE, **cache)
            NOTES.write_text(json.dumps(notes, indent=1))
    np.savez(CACHE, **cache)
    NOTES.write_text(json.dumps(notes, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
