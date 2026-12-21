"""Whole slides when cancer is rare: does the setting chosen by tiles_study.py keep its gain? (development; no rule, no mark)

  python tools/portability/tiles_rare.py        # writes work/portability/out/tiles_rare.json

Added on 21 December after tiles_study.py and tiles_more.py. HISTAI, where the chosen setting (64 tiles, a slide scored by its
highest tile) is to be applied once, is poor in cancer: about one slide in twelve. On the Gdańsk slides, where the setting was
chosen, about half of the slides of each question are carcinoma. Here carcinoma is thinned to a tenth of each question's pool,
whole cases at a time, exactly as prevalence.py and ablation.py thin a collection (five pools, two drawings of ten known
non-cancer slides in each), and the two settings are compared on the same pools and drawings: the combination, the frozen
self-teaching step and version 2, by slide, on the slides not drawn. The Gdańsk slides had been scored before; this is development.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapt2 as A  # noqa: E402
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402
from prevalence import draw  # noqa: E402
from tiles_more import PAIRS, QUESTIONS, combination, gumed_tests  # noqa: E402

warnings.filterwarnings("ignore")
METHODS = ("combination", "frozen self-teaching", "version 2")
POOLS, DRAWINGS, SHARE = 5, 2, 0.10


def main() -> int:
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    out: dict = {"share_of_carcinoma": SHARE, "pools": POOLS, "drawings_in_each": DRAWINGS}
    for q, neg in QUESTIONS.items():
        tests_by_tiles = gumed_tests(neg)
        first = tests_by_tiles[16][0]
        y_all = first["y"]
        rng = np.random.default_rng(1)
        acc = {pair: {m: [] for m in METHODS} for pair in PAIRS}
        sens = {pair: {m: [] for m in METHODS} for pair in PAIRS}
        spec = {pair: {m: [] for m in METHODS} for pair in PAIRS}
        sizes = []
        for _ in range(POOLS):
            idx = draw(first, SHARE, rng)
            if idx is None:
                break
            keep = np.zeros(len(y_all), bool)
            keep[idx] = True
            y, g = y_all[keep], first["group"][keep]
            sizes.append([int((y == 0).sum()), int((y == 1).sum())])
            known_sets = [rng.choice(np.flatnonzero(y == 0), size=10, replace=False) for _ in range(DRAWINGS)]
            for pair, (n, summary) in PAIRS.items():
                tests = [B.pick(t, keep) for t in tests_by_tiles[n]]
                ens = combination(views, tests, summary)
                own = B.own_features(tests)
                fixed = {"combination": ens, "frozen self-teaching": P.adapt(own, ens, g)}
                for known in known_sets:
                    rest = np.setdiff1d(np.arange(len(y)), known)
                    scores = {**fixed, "version 2": A.safe_adapt(own, ens, g, known, soft=25.0)}
                    for m, z in scores.items():
                        acc[pair][m].append(float(roc_auc_score(y[rest], z[rest])))
                        thr = z[known].mean() + 1.2816 * z[known].std(ddof=1)
                        pred = z[rest] > thr
                        sens[pair][m].append(float(pred[y[rest] == 1].mean()))
                        spec[pair][m].append(float(1 - pred[y[rest] == 0].mean()))
        out[q] = {"pools_not_cancer_cancer": sizes,
                  **{pair: {m: {"by_slide": round(float(np.mean(acc[pair][m])), 3), "lowest_pool_and_drawing": round(float(np.min(acc[pair][m])), 3),
                                "sensitivity_specificity_ten_slides": [round(float(np.mean(sens[pair][m])), 3), round(float(np.mean(spec[pair][m])), 3)]} for m in METHODS} for pair in PAIRS}}
        print(f"\n{q}: carcinoma a tenth, pools {sizes}")
        for pair in PAIRS:
            print(f"   {pair:24s}" + "   ".join(f"{m} {out[q][pair][m]['by_slide']:.3f} (sens / spec {out[q][pair][m]['sensitivity_specificity_ten_slides'][0]:.2f} / {out[q][pair][m]['sensitivity_specificity_ten_slides'][1]:.2f})" for m in METHODS))
        (OUT / "tiles_rare.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
