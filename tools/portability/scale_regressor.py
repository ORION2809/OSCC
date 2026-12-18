"""A scale tool learned from the encoder: how many microns does one pixel of this picture cover?

  python tools/portability/scale_regressor.py features     # encoder features (slow part, cached)
  python tools/portability/scale_regressor.py report

Training needs no labels beyond one known scale. Rahman's microscope camera has 3.2 um pixels behind a 0.5x
adapter, so its 400x photos are 0.16 um per pixel and its 100x photos 0.64. Tiles are cut from those photos
after resampling by random factors (0.15x to 4x) and with random blur, so each tile's true scale is known and
sharpness is no clue to it. A ridge regression on the frozen encoder's features then predicts log2(um per
pixel) of any tile.

Checked on what it has never seen:
  - Rahman photos held out, and each magnification predicted from the other one only (true ratio 4.0)
  - Multi-OSCC, another lab: ratios between its three magnifications against the ratios measured by matching
    the photos (multi_oscc_scale.py)
  - ORCHID's four cameras: predicted scale per camera

For a new picture the scale is estimated at three resamplings (1x, 0.5x, 0.25x) and the median is taken.
"""
from __future__ import annotations

import json
import random
import sys
import warnings
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from image_sets import multi_oscc, orchid, rahman  # noqa: E402
from paths import OUT  # noqa: E402
from tiles import TILE, tissue_fraction  # noqa: E402

warnings.filterwarnings("ignore")
CACHE = OUT / "scale_regressor_uni.npz"
META = OUT / "scale_regressor_meta.json"
RAHMAN_UM = {"rahman400": 0.16, "rahman100": 0.64}
PROBE_FACTORS = (1.0, 0.5, 0.25)


def crop_at(img: Image.Image, factor: float, rng: random.Random, tries: int = 6) -> Image.Image | None:
    """One 224-px tile of `img` resampled by `factor`, at a random place with enough tissue."""
    w, h = img.size
    c = int(round(TILE / factor))
    if c > min(w, h):
        return None
    best, best_frac = None, -1.0
    for _ in range(tries):
        x, y = rng.randint(0, w - c), rng.randint(0, h - c)
        tile = img.crop((x, y, x + c, y + c)).resize((TILE, TILE), Image.LANCZOS if c > TILE else Image.BICUBIC)
        frac = tissue_fraction(tile)
        if frac > best_frac:
            best, best_frac = tile, frac
        if frac >= 0.6:
            break
    return best if best_frac >= 0.4 else None


def features() -> int:
    from encoder import embed, load_uni
    from paths import UNI_WEIGHTS
    rng = random.Random(1)
    plan = []                                                      # (key, path, factor, blur)
    for r in rahman():
        for k in range(6):
            f = float(np.exp(rng.uniform(np.log(0.15), np.log(4.0))))
            plan.append((f"train|{r['collection']}|{Path(r['path']).name}|{k}", r["path"], f, rng.choice([0.0, 0.0, 0.7, 1.4, 2.0])))
    probes = [r for r in multi_oscc()]
    by_cam: dict[str, list] = {}
    for r in orchid():
        by_cam.setdefault(r["group"], []).append(r)
    for g, rows in sorted(by_cam.items()):
        rng.shuffle(rows)
        probes += rows[:60]
    for r in probes:
        name = "/".join(Path(r["path"]).parts[-2:])
        for f in PROBE_FACTORS:
            for k in range(3):
                plan.append((f"probe|{r['group']}|{name}|{f}|{k}", r["path"], f, 0.0))
    cache = dict(np.load(CACHE)) if CACHE.exists() else {}
    meta = json.loads(META.read_text()) if META.exists() else {}
    todo = [p for p in plan if p[0] not in cache and p[0] not in meta.get("skipped", [])]
    print(f"{len(plan)} tiles planned, {len(todo)} to do", flush=True)
    if not todo:
        return 0
    model = load_uni(UNI_WEIGHTS)
    meta.setdefault("factor", {})
    meta.setdefault("skipped", [])
    by_path: dict[str, list] = {}
    for p in todo:
        by_path.setdefault(p[1], []).append(p)
    done = 0
    for path, items in by_path.items():
        try:
            img = Image.open(path).convert("RGB")
            img.load()
        except Exception:
            continue
        tiles, keys = [], []
        for key, _, f, blur in items:
            t = crop_at(img, f, rng)
            if t is None:
                meta["skipped"].append(key)
                continue
            if blur:
                t = t.filter(ImageFilter.GaussianBlur(radius=blur))
            tiles.append(t)
            keys.append(key)
            meta["factor"][key] = f
        if tiles:
            for key, e in zip(keys, embed(model, tiles)):
                cache[key] = e.astype(np.float16)
        done += len(items)
        if done % 600 < len(items):
            print(f"  {done}/{len(todo)}", flush=True)
            np.savez(CACHE, **cache)
            META.write_text(json.dumps(meta))
    np.savez(CACHE, **cache)
    META.write_text(json.dumps(meta))
    return 0


def report() -> int:
    from sklearn.linear_model import RidgeCV
    from sklearn.preprocessing import StandardScaler
    cache = dict(np.load(CACHE))
    meta = json.loads(META.read_text())
    train = [k for k in cache if k.startswith("train|")]
    x = np.stack([cache[k].astype(np.float32) for k in train])
    coll = np.array([k.split("|")[1] for k in train])
    img = np.array([k.split("|")[2] for k in train])
    y = np.array([np.log2(RAHMAN_UM[c] / meta["factor"][k]) for k, c in zip(train, coll)])
    print(f"training tiles: {len(train)} from {len(set(img))} Rahman photos; true scale from {2 ** y.min():.3f} to {2 ** y.max():.2f} um per pixel")

    def fit(mask):
        sc = StandardScaler().fit(x[mask])
        return sc, RidgeCV(alphas=np.logspace(0, 4, 9)).fit(sc.transform(x[mask]), y[mask])

    out: dict = {}
    # 1. photos held out
    names = sorted(set(img))
    random.Random(0).shuffle(names)
    held = np.isin(img, names[: len(names) // 5])
    sc, m = fit(~held)
    err = m.predict(sc.transform(x[held])) - y[held]
    out["held_out"] = {"median_abs_error_factor": float(2 ** np.median(np.abs(err))), "within_25_percent": float((np.abs(err) < np.log2(1.25)).mean())}
    print(f"\n1. Rahman photos held out ({int(held.sum())} tiles): typical error a factor of {2 ** np.median(np.abs(err)):.2f}; "
          f"{100 * (np.abs(err) < np.log2(1.25)).mean():.0f}% of tiles within 25%, {100 * (np.abs(err) < 1).mean():.0f}% within a factor of 2")
    # 2. one magnification predicted from the other alone
    print("\n2. Each magnification from the other one only (tiles close to native size; true ratio 400x : 100x = 4.0)")
    out["cross"] = {}
    near = np.array([0.7 <= meta["factor"][k] <= 1.4 for k in train])
    for src, tgt in (("rahman400", "rahman100"), ("rahman100", "rahman400")):
        sc2, m2 = fit(coll == src)
        k = (coll == tgt) & near
        pred = 2 ** (m2.predict(sc2.transform(x[k])) + np.log2(np.array([meta["factor"][kk] for kk in np.array(train)[k]])))
        out["cross"][f"{src}_to_{tgt}"] = {"predicted_native_um": float(np.median(pred)), "true": RAHMAN_UM[tgt]}
        print(f"   trained on {src} only -> {tgt} photos: predicted {np.median(pred):.3f} um per pixel (true {RAHMAN_UM[tgt]}), off by a factor of {max(np.median(pred) / RAHMAN_UM[tgt], RAHMAN_UM[tgt] / np.median(pred)):.2f}")
    # 3 and 4. other collections, with the model trained on all of Rahman
    sc, m = fit(np.ones(len(y), bool))
    probe = [k for k in cache if k.startswith("probe|")]
    px = np.stack([cache[k].astype(np.float32) for k in probe])
    pf = np.array([float(k.split("|")[3]) for k in probe])
    native = m.predict(sc.transform(px)) + np.log2(pf)                    # log2 um per pixel of the photo itself
    grp = np.array([k.split("|")[1] for k in probe])
    name = np.array([k.split("|")[2] for k in probe])
    per_img: dict[tuple[str, str], float] = {}
    for g, n in set(zip(grp, name)):
        per_img[(g, n)] = float(np.median(native[(grp == g) & (name == n)]))
    print("\n3. Multi-OSCC (another lab): ratio between magnifications of the same tissue section")
    truth = {}
    f = OUT / "multi_oscc_scale.json"
    if f.exists():
        for r in json.loads(f.read_text())["rows"]:
            truth[(r["patient"], r["section"])] = r
    rows = []
    for (g, n), v in per_img.items():
        if g.startswith("multioscc"):
            patient, fname = n.split("/")
            rows.append((patient, fname[:2], fname[3:].replace(".jpg", ""), v))
    table: dict[tuple[str, str], dict] = {}
    for patient, sec, mag, v in rows:
        table.setdefault((patient, sec), {})[mag] = v
    out["multi_oscc"] = {}
    for label, a, b, key in (("middle : lowest", "4X", "2X", "4X_in_2X"), ("highest : middle", "10X", "4X", "10X_in_4X"), ("highest : lowest", "10X", "2X", "10X_in_2X")):
        pred, true = [], []
        for ps, d in table.items():
            if a in d and b in d and ps in truth and truth[ps][key]["match"] >= 0.6 and truth[ps][key]["ratio"] < 7:
                pred.append(2 ** (d[b] - d[a]))
                true.append(truth[ps][key]["ratio"])
        if pred:
            pred, true = np.array(pred), np.array(true)
            rel = np.abs(np.log2(pred / true))
            out["multi_oscc"][label] = {"n": len(pred), "true_median": float(np.median(true)), "predicted_median": float(np.median(pred)),
                                        "within_10_percent": float((rel < np.log2(1.1)).mean()), "within_25_percent": float((rel < np.log2(1.25)).mean())}
            print(f"   {label:17s} true {np.median(true):.2f}  predicted {np.median(pred):.2f}  ({len(pred)} sections; {100 * (rel < np.log2(1.1)).mean():.0f}% within 10%, {100 * (rel < np.log2(1.25)).mean():.0f}% within 25%)")
    lev = {mag: float(np.median([2 ** v for (_, _, m2_, v) in rows if m2_ == mag])) for mag in ("2X", "4X", "10X")}
    out["multi_oscc"]["predicted_um_per_pixel"] = lev
    print("   predicted um per pixel: " + ", ".join(f"{k} files {v:.3f}" for k, v in lev.items()))
    print("\n4. ORCHID: predicted um per pixel of each camera's photos (median over photos; spread = middle half)")
    out["orchid"] = {}
    for g in sorted({g for g in grp if g.startswith("orchid")}):
        v = np.array([2 ** val for (gg, _), val in per_img.items() if gg == g])
        w = int(g.split("_")[1].split("x")[0])
        out["orchid"][g] = {"um_per_pixel": float(np.median(v)), "field_width_um": float(np.median(v) * w), "n": int(len(v))}
        print(f"   {g:18s} {np.median(v):.3f} um per pixel ({np.percentile(v, 25):.3f}-{np.percentile(v, 75):.3f}), field about {np.median(v) * w:.0f} um wide, {len(v)} photos")
    (OUT / "scale_regressor.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(features() if (len(sys.argv) > 1 and sys.argv[1] == "features") else report())
