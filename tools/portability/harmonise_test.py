"""Can the camera signature be taken out of the picture itself, before the encoder sees it?

  python tools/portability/harmonise_test.py features      # compute (slow part, cached)
  python tools/portability/harmonise_test.py report        # print the comparison

Every image is cut into tiles at one physical scale (group nuclei = 32 px) and each tile is passed through one
of these treatments before the frozen encoder:
  raw             nothing
  colour          colour statistics of every image moved to one common reference (Reinhard, in l-alpha-beta space)
  grey            colour removed altogether (brightness only, contrast equalised per image)
  blur            every tile low-pass filtered to the same modest sharpness
  colour+blur+jpeg, grey+blur+jpeg   the above combined, plus identical JPEG re-compression

Then four questions are asked of each treatment:
  camera      can the encoder still tell ORCHID's two non-cancer cameras apart (normal images only)?   lower is better
  confounded  train on ORCHID images where class and camera coincide (non-cancer at 2048 px, cancer at 2592/2880 px),
              test on the one camera that photographed every class (1280 px)                             higher is better
  rahman-all  train on Rahman 400x, test on all ORCHID images
  rahman-one  train on Rahman 400x, test on ORCHID's 1280 px camera only                                 higher is better
"""
from __future__ import annotations

import io
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from image_sets import everything  # noqa: E402
from paths import OUT  # noqa: E402
from tiles import tiles_at_factor  # noqa: E402

warnings.filterwarnings("ignore")
TARGET_D = 32.0
CACHE = OUT / "harmonise_uni.npz"
TREATMENTS = ["raw", "colour", "grey", "blur", "colour+blur+jpeg", "grey+blur+jpeg"]

_RGB2LMS = np.array([[0.3811, 0.5783, 0.0402], [0.1967, 0.7244, 0.0782], [0.0241, 0.1288, 0.8444]])
_LMS2LAB = np.diag([1 / np.sqrt(3), 1 / np.sqrt(6), 1 / np.sqrt(2)]) @ np.array([[1, 1, 1], [1, 1, -2], [1, -1, 0]])
_LAB2LMS = np.linalg.inv(_LMS2LAB)
_LMS2RGB = np.linalg.inv(_RGB2LMS)
REF_MEAN = np.array([3.7066, -0.1040, 0.0116])       # average over 70 ORCHID and Rahman images
REF_STD = np.array([0.2361, 0.0498, 0.0102])


def to_lab(rgb: np.ndarray) -> np.ndarray:
    lms = np.log10(np.clip(rgb.reshape(-1, 3).astype(np.float64), 1, 255) @ _RGB2LMS.T)
    return lms @ _LMS2LAB.T


def from_lab(lab: np.ndarray, shape) -> np.ndarray:
    rgb = (10 ** (lab @ _LAB2LMS.T)) @ _LMS2RGB.T
    return np.clip(rgb, 0, 255).reshape(shape).astype(np.uint8)


def tissue_mask(rgb: np.ndarray) -> np.ndarray:
    od = -np.log10((rgb.astype(np.float64) + 1.0) / 256.0).sum(axis=2)
    return (od > 0.25).reshape(-1)


def image_stats(img: Image.Image) -> dict:
    """Colour and brightness statistics of the tissue in one image, from a small copy."""
    small = np.asarray(img.convert("RGB").resize((256, 256), Image.BILINEAR))
    m = tissue_mask(small)
    if m.sum() < 500:
        m[:] = True
    lab = to_lab(small)[m]
    grey = (small.reshape(-1, 3).astype(np.float64) @ np.array([0.299, 0.587, 0.114]))[m]
    return {"lab_mean": lab.mean(0), "lab_std": lab.std(0) + 1e-6, "grey_mean": grey.mean(), "grey_std": grey.std() + 1e-6}


def treat(tile: Image.Image, how: str, st: dict) -> Image.Image:
    for step in how.split("+"):
        if step == "raw":
            continue
        if step == "colour":
            a = np.asarray(tile)
            lab = (to_lab(a) - st["lab_mean"]) / st["lab_std"] * REF_STD + REF_MEAN
            tile = Image.fromarray(from_lab(lab, a.shape))
        elif step == "grey":
            a = np.asarray(tile).astype(np.float64) @ np.array([0.299, 0.587, 0.114])
            g = np.clip((a - st["grey_mean"]) / st["grey_std"] * 40.0 + 150.0, 0, 255).astype(np.uint8)
            tile = Image.fromarray(np.stack([g, g, g], axis=2))
        elif step == "blur":
            tile = tile.filter(ImageFilter.GaussianBlur(radius=1.5))
        elif step == "jpeg":
            buf = io.BytesIO()
            tile.save(buf, format="JPEG", quality=75)
            tile = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return tile


def wanted(recs: list[dict]) -> list[dict]:
    return [r for r in recs if r["collection"] in ("orchid", "rahman400")]


def features() -> int:
    from encoder import embed, load_uni
    from paths import UNI_WEIGHTS
    table = json.loads((OUT / "scale_table.json").read_text())
    group_d = {g: v["median_px"] for g, v in table["groups"].items()}
    cache = dict(np.load(CACHE)) if CACHE.exists() else {}
    recs = [r for r in wanted(everything()) if r["group"] in group_d]
    todo = [r for r in recs if any(f"{t}|{r['path']}" not in cache for t in TREATMENTS)]
    print(f"{len(recs)} images, {len(todo)} to do", flush=True)
    if not todo:
        return 0
    model = load_uni(UNI_WEIGHTS)
    t0 = time.time()
    for i, r in enumerate(todo, 1):
        try:
            img = Image.open(r["path"]).convert("RGB")
            img.load()
        except Exception as e:
            print("skip", r["path"], e)
            continue
        st = image_stats(img)
        tiles, _ = tiles_at_factor(img, TARGET_D / group_d[r["group"]], max_tiles=6)
        batch = [treat(t, how, st) for how in TREATMENTS for t in tiles]
        emb = embed(model, batch).reshape(len(TREATMENTS), len(tiles), -1).mean(axis=1)
        for how, e in zip(TREATMENTS, emb):
            cache[f"{how}|{r['path']}"] = e.astype(np.float32)
        if i % 25 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
            np.savez(CACHE, **cache)
    np.savez(CACHE, **cache)
    return 0


def report() -> int:
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.preprocessing import StandardScaler
    from transfer import bootstrap_ci, fit

    cache = dict(np.load(CACHE))
    recs = [r for r in wanted(everything()) if all(f"{t}|{r['path']}" in cache for t in TREATMENTS)]
    O = [r for r in recs if r["collection"] == "orchid"]
    R = [r for r in recs if r["collection"] == "rahman400"]
    cancer = np.array([1 if r["label"] == 1 else 0 for r in O])            # OSMF counts as non-cancer here
    is_normal = np.array([r["cls"] == "normal" for r in O])
    is_osmf = np.array([r["cls"] == "osmf" for r in O])
    cam = np.array([r["width"] for r in O])
    case = np.array([r["case"] for r in O])
    ry = np.array([r["label"] for r in R])
    one = cam == 1280
    conf_train = ((cam == 2048) & (cancer == 0)) | ((cam >= 2592) & (cancer == 1))
    print(f"ORCHID on disk: {len(O)} images; by camera and class:")
    for c in sorted(set(cam)):
        k = cam == c
        print(f"   {c:4d} px wide: normal {int((is_normal & k).sum()):3d} ({len(set(case[is_normal & k]))} cases)   OSMF {int((is_osmf & k).sum()):3d} ({len(set(case[is_osmf & k]))} cases)"
              f"   cancer {int(((cancer == 1) & k).sum()):3d} ({len(set(case[(cancer == 1) & k]))} cases)")
    print(f"Rahman 400x: {len(R)} images\n")
    head = f"{'treatment':18s} {'camera':>8s} {'confounded':>20s} {'confounded, normal only':>24s} {'rahman-all':>11s} {'rahman-one':>18s}"
    print(head)
    out = {}
    for how in TREATMENTS:
        xo = np.stack([cache[f"{how}|{r['path']}"] for r in O])
        xr = np.stack([cache[f"{how}|{r['path']}"] for r in R])
        # camera: among normal images only
        xn = StandardScaler().fit_transform(xo[is_normal])
        yc = (cam[is_normal] == 2048).astype(int)
        p = cross_val_predict(LogisticRegression(C=0.01, max_iter=3000), xn, yc, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="decision_function")
        a_cam = roc_auc_score(yc, p)
        # confounded training inside ORCHID, clean test on the 1280 camera
        sc = StandardScaler().fit(xo[conf_train])
        m = fit(sc.transform(xo[conf_train]), cancer[conf_train])
        z = m.decision_function(sc.transform(xo[one]))
        a_conf = roc_auc_score(cancer[one], z)
        lo, hi = bootstrap_ci(cancer[one], z, case[one])
        k = one & ~is_osmf
        a_conf_n = roc_auc_score(cancer[k], m.decision_function(sc.transform(xo[k])))
        # Rahman-trained
        sc = StandardScaler().fit(xr)
        m = fit(sc.transform(xr), ry)
        keep = ~is_osmf
        z = m.decision_function(sc.transform(xo))
        a_all = roc_auc_score(cancer[keep], z[keep])
        kk = keep & one
        a_one = roc_auc_score(cancer[kk], z[kk])
        lo2, hi2 = bootstrap_ci(cancer[kk], z[kk], case[kk])
        print(f"{how:18s} {a_cam:8.3f} {a_conf:8.2f} [{lo:.2f}-{hi:.2f}] {a_conf_n:24.2f} {a_all:11.2f} {a_one:6.2f} [{lo2:.2f}-{hi2:.2f}]")
        out[how] = {"camera": a_cam, "confounded": a_conf, "confounded_ci": [lo, hi], "confounded_normal_only": a_conf_n,
                    "rahman_all": a_all, "rahman_one": a_one, "rahman_one_ci": [lo2, hi2]}
    print(f"\nconfounded training set: {int((conf_train & (cancer == 0)).sum())} non-cancer images at 2048 px, {int((conf_train & (cancer == 1)).sum())} cancer images at 2592/2880 px;"
          f" clean test set (1280 px): {int((one & (cancer == 0)).sum())} non-cancer, {int((one & (cancer == 1)).sum())} cancer")
    (OUT / "harmonise_report.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(features() if (len(sys.argv) > 1 and sys.argv[1] == "features") else report())
