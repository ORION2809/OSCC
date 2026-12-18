"""Where the label describes the patient, score the patient: ORCHID by patient instead of by picture.

  python tools/portability/patient_level.py

In ORCHID every picture carries its patient's diagnosis, whatever the field shows (PLAN.md 2.11), so a picture of
bland epithelium from a cancer patient counts as "cancer". The fair question for such a collection is whether the
patient is recognised from all of their pictures. For each ORCHID question (normal, OSMF or both against cancer):
  - the method of portable.py with ORCHID held out (UNI experts at about 0.40 and 0.57 um per pixel side by
    side), scored by picture and by patient (mean of the patient's pictures)
  - the yardstick: the same recipe trained inside ORCHID's clean camera with whole patients held out, both ways,
    at whichever of the two scales does better by picture
on all cameras and on the clean camera alone, for each draw and for both draws together (40 pictures a patient).
Also how many pictures of a patient it takes: the by-patient figure with 1, 2, 5, 10, 20 or 40 pictures drawn at
random per patient (clean camera, mean of 200 drawings).
Writes work/portability/out/patient_level.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import inside_scores  # noqa: E402

warnings.filterwarnings("ignore")


SCALES = ("nd16", "nd11")


def orchid_test(draw: int, negatives: tuple[str, ...], scale: str | None = None) -> dict:
    rec, bags = L.tiles_of(L.orchid_store(draw), "uni", scale)
    idx = [i for i, r in enumerate(rec) if r["cls"] in L.CANCER or r["cls"] in negatives]
    return {"bags": [bags[i] for i in idx], "y": np.array([1 if rec[i]["cls"] in L.CANCER else 0 for i in idx]),
            "group": np.array([rec[i]["case"] for i in idx]), "stratum": np.array([str(rec[i]["width"]) for i in idx]),
            "id": np.array([rec[i]["name"] for i in idx])}


def by_patient(z: np.ndarray, y: np.ndarray, g: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    uniq = np.unique(g)
    return np.array([z[g == u].mean() for u in uniq]), np.array([int(round(y[g == u].mean())) for u in uniq])


def auc_boot(y: np.ndarray, z: np.ndarray, n: int = 1000, seed: int = 0) -> tuple[float, list[float]]:
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        pick = rng.integers(0, len(y), len(y))
        if len(np.unique(y[pick])) == 2:
            vals.append(roc_auc_score(y[pick], z[pick]))
    return float(roc_auc_score(y, z)), [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def report(z: np.ndarray, y: np.ndarray, g: np.ndarray) -> dict:
    k = ~np.isnan(z)
    z, y, g = z[k], y[k], g[k]
    a, ci = L.auc_ci(y, z, g)
    pz, py = by_patient(z, y, g)
    pa, pci = auc_boot(py, pz)
    return {"pictures": [int((y == 0).sum()), int((y == 1).sum())], "by_picture": [round(a, 3), [round(v, 3) for v in ci]],
            "patients": [int((py == 0).sum()), int((py == 1).sum())], "by_patient": [round(pa, 3), [round(v, 3) for v in pci]]}


def pictures_needed(z: np.ndarray, y: np.ndarray, g: np.ndarray, counts=(1, 2, 5, 10, 20, 40), repeats: int = 200, seed: int = 0) -> dict:
    k = ~np.isnan(z)
    z, y, g = z[k], y[k], g[k]
    rng = np.random.default_rng(seed)
    index = [np.flatnonzero(g == u) for u in np.unique(g)]
    py = np.array([int(round(y[i].mean())) for i in index])
    out = {}
    for c in counts:
        vals = [roc_auc_score(py, [z[rng.choice(i, size=min(c, len(i)), replace=False)].mean() for i in index]) for _ in range(repeats)]
        out[str(c)] = round(float(np.mean(vals)), 3)
    return out


def line(tag: str, r: dict) -> str:
    return (f"   {tag:34s} by picture {r['by_picture'][0]:.2f} [{r['by_picture'][1][0]:.2f}-{r['by_picture'][1][1]:.2f}] ({r['pictures'][0]}/{r['pictures'][1]})"
            f"   by patient {r['by_patient'][0]:.2f} [{r['by_patient'][1][0]:.2f}-{r['by_patient'][1][1]:.2f}] ({r['patients'][0]}/{r['patients'][1]})")


def main() -> int:
    out: dict = {}
    questions = {"normal against cancer": ("normal",), "OSMF against cancer": ("osmf",), "normal and OSMF against cancer": ("normal", "osmf")}
    L.LAB["orchid_q"] = "orchid"
    for q, negatives in questions.items():
        print(f"\n=== ORCHID, {q} ===")
        out[q] = {}
        kept = []
        for draw in (1, 2):
            views = L.align([L.load_collections("uni", draw, sc) for sc in SCALES])
            tests = [v["q"] for v in L.align([{"q": orchid_test(draw, negatives, sc)} for sc in SCALES])]
            r = P.run(views[0], "orchid_q", verbose=False, test=tests[0], more=views[1:], more_tests=tests[1:], keep_scores=True)
            z, y, g, st = r["_scores"], r["_y"], r["_groups"], tests[0]["stratum"]
            clean = st == "1280"
            zins = []
            for t in tests:                                        # the yardstick at each scale
                zin = np.full(len(y), np.nan)
                zin[clean] = inside_scores({"y": y[clean], "group": g[clean], "bags": [b for b, k in zip(t["bags"], clean) if k]})
                zins.append(zin)
            kept.append((z, y, g, clean, *zins))
        ok = np.concatenate([k[3] for k in kept])
        y_all = np.concatenate([k[1] for k in kept])
        level = [roc_auc_score(y_all[ok], np.nan_to_num(np.concatenate([k[4 + j] for k in kept]))[ok]) for j in range(len(SCALES))]
        best = int(np.argmax(level))
        out[q]["yardstick_scale"] = SCALES[best]
        kept = [(k[0], k[1], k[2], k[3], k[4 + best]) for k in kept]
        for draw, (z, y, g, clean, zin) in zip((1, 2), kept):
            out[q][f"draw{draw}"] = {"held_out_all_cameras": report(z, y, g), "held_out_clean_camera": report(z[clean], y[clean], g[clean]),
                                     "inside_clean_camera": report(zin[clean], y[clean], g[clean])}
            for tag, key in (("held out, all cameras", "held_out_all_cameras"), ("held out, clean camera", "held_out_clean_camera"), ("trained inside, clean camera", "inside_clean_camera")):
                print(line(f"draw {draw}: {tag}", out[q][f"draw{draw}"][key]))
        z, y, g, clean, zin = (np.concatenate([k[i] for k in kept]) for i in range(5))
        out[q]["both_draws"] = {"held_out_all_cameras": report(z, y, g), "held_out_clean_camera": report(z[clean], y[clean], g[clean]),
                                "inside_clean_camera": report(zin[clean], y[clean], g[clean])}
        for tag, key in (("held out, all cameras", "held_out_all_cameras"), ("held out, clean camera", "held_out_clean_camera"), ("trained inside, clean camera", "inside_clean_camera")):
            print(line(f"both draws: {tag}", out[q]["both_draws"][key]))
        out[q]["pictures_per_patient"] = {"held_out_clean_camera": pictures_needed(z[clean], y[clean], g[clean]), "inside_clean_camera": pictures_needed(zin[clean], y[clean], g[clean])}
        for tag, v in out[q]["pictures_per_patient"].items():
            print(f"   by patient with n pictures each, {tag.replace('_', ' '):24s} " + ", ".join(f"{c}: {a:.2f}" for c, a in v.items()))
    (OUT / "patient_level.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
