"""Does matching physical scale help, tested where the answer cannot come from a camera?

  python tools/portability/scale_effect.py

Rahman's collection was photographed on one microscope at 100x and at 400x, so moving a classifier from one
magnification to the other changes scale and nothing else. About 1,200 images, normal against OSCC.

  1  inside one magnification (5-fold; Rahman gives no patient numbers, so this is the optimistic ceiling)
  2  across magnifications, for each way of preparing the images:
       whole        the whole image squashed to 224 x 224 (nuclei about 1 px at 100x, 3.5 px at 400x)
       nd16, nd32   nuclei brought to 16 or 32 px, 2 or 6 tiles per image
       nd11d, nd16d nuclei brought to 11 or 16 px, up to 16 tiles per image (the "dense" store)
  3  Rahman -> ORCHID's one clean camera with dense tiles on the Rahman side

Needs: stream_features.py rahman, stream_features.py rahman dense, stream_features.py orchid.
Writes work/portability/out/scale_effect.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirm import CANCER, auc, ci, fit, fmt, rahman_keep, train_scores  # noqa: E402
from paths import OUT  # noqa: E402
from stream_features import load_store  # noqa: E402

warnings.filterwarnings("ignore")


def cv_scores(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    score = np.zeros(len(y))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(x, y):
        sc = StandardScaler().fit(x[tr])
        score[te] = fit(sc.transform(x[tr]), y[tr]).decision_function(sc.transform(x[te]))
    return score


def main() -> int:
    rec, std = load_store("rahman")
    rec_d, dense = load_store("rahman", preset="dense")
    names_d = {r["name"]: i for i, r in enumerate(rec_d)}
    keep = rahman_keep(rec) & np.array([r["name"] in names_d for r in rec])
    rec = [r for r, k in zip(rec, keep) if k]
    order = np.array([names_d[r["name"]] for r in rec])
    feats = {"whole": std["whole"][keep], "nd16": std["nd16"][keep], "nd32": std["nd32"][keep],
             "nd11d": dense["nd11"][order], "nd16d": dense["nd16"][order]}
    y = np.array([1 if r["cls"] == "oscc" else 0 for r in rec])
    mag = np.array([r["split"] for r in rec])
    ids = np.array([r["name"] for r in rec])
    a, b = mag == "400x", mag == "100x"
    print(f"Rahman: {len(rec)} images; 400x: {int((y[a] == 0).sum())} normal, {int((y[a] == 1).sum())} OSCC; 100x: {int((y[b] == 0).sum())} normal, {int((y[b] == 1).sum())} OSCC")
    out: dict = {"n": len(rec), "inside": {}, "across": {}, "to_orchid": {}}

    print("\n1. Inside one magnification (5-fold, images not patients)")
    for s, x in feats.items():
        ia, ib = auc(y[a], cv_scores(x[a], y[a])), auc(y[b], cv_scores(x[b], y[b]))
        out["inside"][s] = {"400x": round(ia, 3), "100x": round(ib, 3)}
        print(f"   {s:6s} inside 400x {ia:.3f} | inside 100x {ib:.3f}")

    print("\n2. Across magnifications (same microscope, same preparation on both sides)")
    for s, x in feats.items():
        z1, z2 = train_scores(x[a], y[a], x[b]), train_scores(x[b], y[b], x[a])
        r1, r2 = (auc(y[b], z1), ci(y[b], z1, ids[b])), (auc(y[a], z2), ci(y[a], z2, ids[a]))
        out["across"][s] = {"400x_to_100x": [round(r1[0], 3), r1[1]], "100x_to_400x": [round(r2[0], 3), r2[1]]}
        print(f"   {s:6s} 400x -> 100x {fmt(*r1)} | 100x -> 400x {fmt(*r2)}")

    o_rec, o_x = load_store("orchid")
    if o_rec:
        cls = np.array([r["cls"] for r in o_rec])
        cam = np.array([r["width"] for r in o_rec])
        case = np.array([r["case"] for r in o_rec])
        cancer = np.isin(cls, CANCER).astype(int)
        k1 = (cam == 1280) & (cls != "osmf")
        kall = cls != "osmf"
        print(f"\n3. Rahman -> ORCHID (normal vs cancer); ORCHID 1280 camera: {int((cancer[k1] == 0).sum())} normal images from {len(set(case[k1 & (cancer == 0)]))} patients,"
              f" {int((cancer[k1] == 1).sum())} cancer images from {len(set(case[k1 & (cancer == 1)]))} patients")
        for label, rk, ok in (("whole -> whole", "whole", "whole"), ("nd16 (2 tiles) -> nd16", "nd16", "nd16"), ("nd16 dense -> nd16", "nd16d", "nd16"),
                              ("nd11 dense -> whole", "nd11d", "whole"), ("nd32 (6 tiles) -> nd32", "nd32", "nd32")):
            row = {}
            for name, km in (("400x", a), ("100x", b), ("both", a | b)):
                z = train_scores(feats[rk][km], y[km], o_x[ok])
                row[name] = {"clean_camera": [round(auc(cancer[k1], z[k1]), 3), ci(cancer[k1], z[k1], case[k1])], "all_cameras": round(auc(cancer[kall], z[kall]), 3)}
            out["to_orchid"][label] = row
            print(f"   {label:24s} " + " | ".join(f"Rahman {n}: clean camera {fmt(*v['clean_camera'])}, all cameras {v['all_cameras']:.2f}" for n, v in row.items()))
    (OUT / "scale_effect.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
