"""Development, second part: the two-judge recipe with the anchored self-teaching step (adapt2.py), at each share of cancer.

  python tools/portability/prevalence_dev2.py

For the two collections with benign tumours (each with the other as benign teacher) and, as a guard, the collections without
them (benign teachers SinaiU-OMP and Gdańsk): pools as in prevalence.py, ten known non-cancer pictures drawn in each, AUROC on
the pool's other pictures. Compared: the frozen method; version 2 of the first judge (agreement, then the anchored step); the
two-judge recipe of round 3 as it was; and the two-judge recipe with the anchored step, its first judge being version 2.
Writes work/portability/out/prevalence_dev2.json.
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
from prevalence import SHARES, collections, draw  # noqa: E402

warnings.filterwarnings("ignore")
NAMES = ("frozen method", "first judge, version 2", "two judges, round 3", "two judges, anchored")


def pool_scores(vs: list[dict], tests: list[dict], benign: dict, normal_sets: int, rng: np.random.Generator) -> dict[str, list[float]]:
    y, g = tests[0]["y"], tests[0]["group"]
    fr = B.run_aware(vs, tests, [{}] * len(KEYS), "frozen")
    own = B.own_features(tests)
    m = B.second_judge_v2(vs, benign, tests)
    old = B.two_judges(tests, P.ranks(fr["_scores"]), m)
    out: dict[str, list[float]] = {k: [] for k in NAMES}
    neg = np.flatnonzero(y == 0)
    for _ in range(normal_sets):
        known = rng.choice(neg, size=10, replace=False)
        rest = np.setdiff1d(np.arange(len(y)), known)
        if len(np.unique(y[rest])) < 2:
            continue
        t2 = A.safe_adapt(own, fr["_combined"], g, known, soft=25.0)
        for k, z in zip(NAMES, (fr["_scores"], t2, old, A.judges_adapt(own, t2, m, g, known))):
            out[k].append(float(roc_auc_score(y[rest], z[rest])))
    return out


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    cols = collections()
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    extra = {"sinai, normal and benign against OSCC": (views, labs["sinai"], {"gumed": labs["gumed"]}),
             "gumed, benign tumours against carcinoma": (views, [B.pick(t, (t["cls"] == "benign_tumour") | (t["y"] == 1)) for t in labs["gumed"]], {"sinai": labs["sinai"]}),
             "gumed, all non-cancer against carcinoma": (views, labs["gumed"], {"sinai": labs["sinai"]})}
    result: dict = {}
    for name, (vs, tests, benign) in {**extra, **cols}.items():
        y = tests[0]["y"]
        rng = np.random.default_rng(2)
        cells = {"own": pool_scores(vs, tests, benign, 5, rng)}
        for share in SHARES:
            acc: dict[str, list[float]] = {k: [] for k in NAMES}
            for _ in range(3 if len(y) > 1500 else 5):
                idx = draw(tests[0], share, rng)
                if idx is None:
                    break
                keep = np.zeros(len(y), bool)
                keep[idx] = True
                for k, v in pool_scores(vs, [B.pick(t, keep) for t in tests], benign, 3, rng).items():
                    acc[k] += v
            if acc[NAMES[0]]:
                cells[f"{share:.2f}"] = acc
        result[name] = {"own_share": round(float((y == 1).mean()), 3), "cells": {c: {k: round(float(np.mean(v)), 4) for k, v in d.items()} for c, d in cells.items()}}
        print(f"\n{name} (own share of cancer {result[name]['own_share']:.2f})", flush=True)
        for c, d in result[name]["cells"].items():
            print(f"   {c:5s} " + "  ".join(f"{k} {v:.3f}" for k, v in d.items()), flush=True)
        (OUT / "prevalence_dev2.json").write_text(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
