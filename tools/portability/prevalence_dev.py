"""Development: which self-teaching step holds up when cancer is rare? (adapt2.py; all collections here have been seen before)

  python tools/portability/prevalence_dev.py

Pools are drawn as in prevalence.py: every non-cancer picture of a collection, and cancer pictures up to a set share. In each
pool ten non-cancer pictures are drawn as the lab's known non-cancer pictures (three drawings; five for the pool as it is), and
every candidate is scored by AUROC on the pool's other pictures:
  the experts' plain average; their agreement-weighted combination (no self-teaching); the frozen adaptation;
  the anchored adaptation, skipped below 8, 15 or 25 surely-cancer pictures, or with the new classifier's say shrinking with
  their number (soft); smoothing over the lab's nearest-neighbour graph; smoothing followed by the anchored adaptation.
The rule, written before the first run: take the candidate with the highest mean over all (collection, share) cells, provided
(1) at the collections' own shares its mean is no more than 0.005 below the frozen adaptation's, and (2) in no cell is its mean
more than 0.01 below the agreement-weighted combination. If none qualifies, self-teaching is dropped.
Writes work/portability/out/prevalence_dev.json.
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
CANDIDATES = {
    "anchored, at least 8": lambda own, c, g, k: A.safe_adapt(own, c, g, k, least=8),
    "anchored, at least 15": lambda own, c, g, k: A.safe_adapt(own, c, g, k, least=15),
    "anchored, at least 25": lambda own, c, g, k: A.safe_adapt(own, c, g, k, least=25),
    "anchored, soft": lambda own, c, g, k: A.safe_adapt(own, c, g, k, soft=25.0),
    "smoothing": lambda own, c, g, k: A.smooth(own, c),
    "smoothing, then anchored at least 15": lambda own, c, g, k: A.safe_adapt(own, A.smooth(own, c), g, k, least=15),
}
BASE = ("plain average", "agreement", "frozen adaptation")


def pool_scores(vs: list[dict], tests: list[dict], normal_sets: int, rng: np.random.Generator) -> dict[str, list[float]]:
    y, g = tests[0]["y"], tests[0]["group"]
    fr = B.run_aware(vs, tests, [{}] * len(KEYS), "frozen")
    own = B.own_features(tests)
    base = {"plain average": fr["_average"], "agreement": fr["_combined"], "frozen adaptation": fr["_scores"]}
    out: dict[str, list[float]] = {k: [] for k in list(BASE) + list(CANDIDATES)}
    neg = np.flatnonzero(y == 0)
    for _ in range(normal_sets):
        known = rng.choice(neg, size=10, replace=False)
        rest = np.setdiff1d(np.arange(len(y)), known)
        if len(np.unique(y[rest])) < 2:
            continue
        for k, z in base.items():
            out[k].append(float(roc_auc_score(y[rest], z[rest])))
        for k, f in CANDIDATES.items():
            out[k].append(float(roc_auc_score(y[rest], f(own, fr["_combined"], g, known)[rest])))
    return out


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    result: dict = {}
    names = list(BASE) + list(CANDIDATES)
    for name, (vs, tests, _) in collections().items():
        y = tests[0]["y"]
        big = len(y) > 1500
        rng = np.random.default_rng(1)
        cells: dict[str, dict[str, list[float]]] = {"own": pool_scores(vs, tests, 5, rng)}
        for share in SHARES:
            acc: dict[str, list[float]] = {k: [] for k in names}
            for _ in range(3 if big else 6):
                idx = draw(tests[0], share, rng)
                if idx is None:
                    break
                keep = np.zeros(len(y), bool)
                keep[idx] = True
                for k, v in pool_scores(vs, [B.pick(t, keep) for t in tests], 3, rng).items():
                    acc[k] += v
            if acc[names[0]]:
                cells[f"{share:.2f}"] = acc
        result[name] = {"own_share": round(float((y == 1).mean()), 3), "cells": {c: {k: round(float(np.mean(v)), 4) for k, v in d.items()} for c, d in cells.items()}}
        print(f"\n{name} (own share of cancer {result[name]['own_share']:.2f})", flush=True)
        for c, d in result[name]["cells"].items():
            print(f"   {c:5s} " + "  ".join(f"{k[:22]} {v:.3f}" for k, v in d.items()), flush=True)
        (OUT / "prevalence_dev.json").write_text(json.dumps(result, indent=1))
    # the rule
    cells = [(n, c) for n, r in result.items() for c in r["cells"]]
    mean_all = {k: float(np.mean([result[n]["cells"][c][k] for n, c in cells])) for k in names}
    mean_own = {k: float(np.mean([r["cells"]["own"][k] for r in result.values()])) for k in names}
    worst = {k: float(min(result[n]["cells"][c][k] - result[n]["cells"][c]["agreement"] for n, c in cells)) for k in names}
    by_share = {s: {k: float(np.mean([r["cells"][s][k] for r in result.values() if s in r["cells"]])) for k in names} for s in ["own"] + [f"{x:.2f}" for x in SHARES]}
    ok = {k: bool(mean_own[k] >= mean_own["frozen adaptation"] - 0.005 and worst[k] >= -0.01) for k in CANDIDATES}
    best = max((k for k in CANDIDATES if ok[k]), key=lambda k: mean_all[k], default=None)
    summary = {"mean_over_all_cells": mean_all, "mean_at_own_shares": mean_own, "largest_loss_against_agreement_in_one_cell": worst, "mean_by_share": by_share, "passes_the_rule": ok,
               "chosen": best or "none: self-teaching is dropped"}
    result["summary"] = summary
    (OUT / "prevalence_dev.json").write_text(json.dumps(result, indent=1))
    print(f"\n{'':40s}" + "".join(f"{s:>8s}" for s in by_share) + f"{'all':>8s}{'worst':>8s}  rule")
    for k in names:
        print(f"{k:40s}" + "".join(f"{by_share[s][k]:8.3f}" for s in by_share) + f"{mean_all[k]:8.3f}{worst[k]:+8.3f}  {'' if k in BASE else ('yes' if ok[k] else 'no')}")
    print("chosen:", summary["chosen"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
