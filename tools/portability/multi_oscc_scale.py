"""What are Multi-OSCC's three magnifications really? Measured from the pictures, not from the file names.

  python tools/portability/multi_oscc_scale.py

Each patient has two tissue sections, each photographed three times (files 01_2X, 01_4X, 01_10X and 02_...).
If a higher-magnification picture is a zoom into the lower one, shrinking it by the right factor makes it
match a region of the lower picture. The factor with the best match is the true ratio of the two
magnifications, with no assumption about nuclei. Writes work/portability/out/multi_oscc_scale.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import MULTI_OSCC, OUT  # noqa: E402

BASE_W = 432                                               # every picture is first reduced to this width
RATIOS = np.exp(np.linspace(np.log(1.25), np.log(9.0), 60))


def load_grey(path: Path) -> np.ndarray:
    img = Image.open(path).convert("L")
    w, h = img.size
    return np.asarray(img.resize((BASE_W, round(h * BASE_W / w)), Image.LANCZOS), dtype=np.float32)


def best_match(image: np.ndarray, template: np.ndarray) -> tuple[float, tuple[int, int]]:
    """Highest normalised cross-correlation of `template` anywhere inside `image`, and where."""
    t = template - template.mean()
    tn = float(np.sqrt((t ** 2).sum()))
    if tn < 1e-6:
        return 0.0, (0, 0)
    num = fftconvolve(image, t[::-1, ::-1], mode="valid")
    ones = np.ones_like(template)
    s1 = fftconvolve(image, ones, mode="valid")
    s2 = fftconvolve(image ** 2, ones, mode="valid")
    var = np.clip(s2 - s1 ** 2 / template.size, 1e-6, None)
    ncc = num / (np.sqrt(var) * tn)
    i = int(np.argmax(ncc))
    return float(ncc.flat[i]), tuple(int(v) for v in np.unravel_index(i, ncc.shape))


def ratio(low: np.ndarray, high_path: Path) -> dict:
    high = Image.open(high_path).convert("L")
    w, h = high.size
    curve = []
    for r in RATIOS:
        tw, th = round(BASE_W / r), round(h * BASE_W / w / r)
        if tw < 28 or th < 21:
            break
        template = np.asarray(high.resize((tw, th), Image.LANCZOS), dtype=np.float32)
        score, pos = best_match(low, template)
        curve.append((float(r), score, pos))
    k = int(np.argmax([c[1] for c in curve]))
    others = sorted(c[1] for i, c in enumerate(curve) if abs(i - k) > 4)
    return {"ratio": round(curve[k][0], 2), "match": round(curve[k][1], 3), "next_best_elsewhere": round(others[-1], 3) if others else None,
            "position": curve[k][2]}


def main() -> int:
    rows = []
    for folder in sorted(p for p in (MULTI_OSCC / "Multi-OSCCPI-Images").iterdir() if p.is_dir()):
        for sec in ("01", "02"):
            paths = {m: folder / f"{sec}_{m}.jpg" for m in ("2X", "4X", "10X")}
            if not all(p.exists() for p in paths.values()):
                continue
            low2, low4 = load_grey(paths["2X"]), load_grey(paths["4X"])
            a, b, c = ratio(low2, paths["4X"]), ratio(low4, paths["10X"]), ratio(low2, paths["10X"])
            rows.append({"patient": folder.name, "section": sec, "4X_in_2X": a, "10X_in_4X": b, "10X_in_2X": c})
            print(f"{folder.name} {sec}:  4X inside 2X: x{a['ratio']:.2f} (match {a['match']:.2f}, elsewhere {a['next_best_elsewhere']})   "
                  f"10X inside 4X: x{b['ratio']:.2f} (match {b['match']:.2f}, elsewhere {b['next_best_elsewhere']})   "
                  f"10X inside 2X: x{c['ratio']:.2f} (match {c['match']:.2f})", flush=True)
    good = lambda key: [r[key]["ratio"] for r in rows if r[key]["match"] >= 0.6]  # noqa: E731
    summary = {k: {"sections_with_a_clear_match": len(good(k)), "of": len(rows), "median_ratio": round(float(np.median(good(k))), 2) if good(k) else None,
                   "range": [min(good(k)), max(good(k))] if good(k) else None} for k in ("4X_in_2X", "10X_in_4X", "10X_in_2X")}
    print("\nsummary (only matches of 0.6 or better):")
    for k, v in summary.items():
        print(f"  {k:10s} {v}")
    (OUT / "multi_oscc_scale.json").write_text(json.dumps({"rows": rows, "summary": summary}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
