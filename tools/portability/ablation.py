"""What each part of the method is worth, on every collection scored so far (an ablation; nothing new is scored).

  python tools/portability/ablation.py

For each collection held out (its own lab's teachers left out, as on the scoreboard), at the frozen setting (UNI and
Phikon-v2, tiles at about 0.40 and 0.57 um per pixel), AUROC of:
  one pooled model     the usual way to use several labs: all teaching collections pooled into one classifier per encoder and
                       scale (the same tile-level recipe, every collection and class the same weight), the four ranked scores
                       averaged. Features standardised over the pooled training tiles ("pooled"), or every collection by its
                       own tiles and the new lab by its own unlabelled tiles ("own")
  single experts       the experts taken one at a time: their mean, lowest and highest (the highest cannot be picked without
                       labels; it is a ceiling, not a method)
  plain average        the experts' ranked scores averaged
  combination          the same weighted by the experts' agreement on the new lab's pictures (no label)
  frozen method        the combination followed by the frozen self-teaching step
  version 2            the combination followed by the anchored self-teaching step (adapt2.py)
  pooled, then ...     the pooled model (pooled standardisation) followed by the same two self-teaching steps, so that the
                       comparison with the pooled model is like for like (added 21 December, after the first run)
In every pool ten non-cancer pictures are drawn as the lab's known non-cancer pictures and every method is scored on the pool's
other pictures: five drawings for a collection as it is; with cancer thinned to a tenth (pools drawn as in prevalence.py), five
pools with two drawings each. The collections are those of prevalence.py.
Writes work/portability/out/ablation.json.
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
from prevalence import collections, draw  # noqa: E402

warnings.filterwarnings("ignore")
ROWS = ("one pooled model, pooled standardisation", "one pooled model, own standardisation", "single experts, mean", "single experts, lowest", "single experts, highest",
        "plain average", "combination", "frozen method", "version 2",
        "one pooled model, then frozen self-teaching", "one pooled model, then anchored self-teaching")      # added 21 December: the pooled model given the same last step


def pooled(vs: list[dict], tests: list[dict], own: bool) -> np.ndarray:
    """One classifier per view on all the teaching collections together; the views' ranked scores averaged."""
    scores = []
    for v, (c, t) in enumerate(zip(vs, tests)):
        teachers = {k: x for k, x in c.items() if k not in L.TEST_ONLY}
        model, stats = B.expert(v, "all teachers pooled", teachers, B.RECIPES[2] if own else "frozen")
        if stats is None:
            x = np.concatenate(t["bags"])
            stats = (x.mean(0), x.std(0) + 1e-6)
        scores.append(P.ranks(L.score_bags(model, [(bag - stats[0]) / stats[1] for bag in t["bags"]], "top")))
    return np.mean(scores, axis=0)


def pool(vs: list[dict], tests: list[dict], normal_sets: int, rng: np.random.Generator) -> dict[str, list[float]]:
    y, g = tests[0]["y"], tests[0]["group"]
    fr = B.run_aware(vs, tests, [{}] * len(KEYS), "frozen")
    own = B.own_features(tests)
    fixed = {"one pooled model, pooled standardisation": pooled(vs, tests, False), "one pooled model, own standardisation": pooled(vs, tests, True),
             "plain average": fr["_average"], "combination": fr["_combined"], "frozen method": fr["_scores"]}
    fixed["one pooled model, then frozen self-teaching"] = P.adapt(own, P.ranks(fixed["one pooled model, pooled standardisation"]), g)
    out: dict[str, list[float]] = {k: [] for k in ROWS}
    neg = np.flatnonzero(y == 0)
    for _ in range(normal_sets):
        known = rng.choice(neg, size=10, replace=False)
        rest = np.setdiff1d(np.arange(len(y)), known)
        if len(np.unique(y[rest])) < 2:
            continue
        for k, z in fixed.items():
            out[k].append(float(roc_auc_score(y[rest], z[rest])))
        singles = [float(roc_auc_score(y[rest], fr["_experts"][rest, j])) for j in range(fr["_experts"].shape[1])]
        out["single experts, mean"].append(float(np.mean(singles)))
        out["single experts, lowest"].append(float(np.min(singles)))
        out["single experts, highest"].append(float(np.max(singles)))
        out["version 2"].append(float(roc_auc_score(y[rest], A.safe_adapt(own, fr["_combined"], g, known, soft=25.0)[rest])))
        out["one pooled model, then anchored self-teaching"].append(float(roc_auc_score(y[rest], A.safe_adapt(own, fixed["one pooled model, pooled standardisation"], g, known, soft=25.0)[rest])))
    return out


def show(title: str, cells: dict[str, dict[str, float]]) -> dict[str, float]:
    print(f"\n{title}")
    short = ("pooled", "pooled,own", "1 mean", "1 low", "1 high", "average", "combin.", "frozen", "version2", "pool+froz", "pool+anch")
    print(f"   {'':40s}" + "".join(f"{s:>11s}" for s in short))
    for name, row in cells.items():
        print(f"   {name[:40]:40s}" + "".join(f"{row[k]:11.3f}" for k in ROWS))
    mean = {k: float(np.mean([row[k] for row in cells.values()])) for k in ROWS}
    print(f"   {'mean over the collections':40s}" + "".join(f"{mean[k]:11.3f}" for k in ROWS))
    return {k: round(v, 4) for k, v in mean.items()}


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    natural: dict[str, dict[str, float]] = {}
    tenth: dict[str, dict[str, float]] = {}
    for name, (vs, tests, _) in collections().items():
        y = tests[0]["y"]
        rng = np.random.default_rng(1)
        natural[name] = {k: round(float(np.mean(v)), 4) for k, v in pool(vs, tests, 5, rng).items()}
        acc: dict[str, list[float]] = {k: [] for k in ROWS}
        for _ in range(5):
            idx = draw(tests[0], 0.10, rng)
            if idx is None:
                break
            keep = np.zeros(len(y), bool)
            keep[idx] = True
            for k, v in pool(vs, [B.pick(t, keep) for t in tests], 2, rng).items():
                acc[k] += v
        if acc[ROWS[0]]:
            tenth[name] = {k: round(float(np.mean(v)), 4) for k, v in acc.items()}
        print(f"done: {name}", flush=True)
        (OUT / "ablation.json").write_text(json.dumps({"as_it_is": natural, "cancer_a_tenth": tenth}, indent=1))
    out = {"as_it_is": natural, "mean_as_it_is": show("Every collection as it is", natural),
           "cancer_a_tenth": tenth, "mean_cancer_a_tenth": show("Cancer thinned to a tenth of each collection", tenth)}
    m = out["mean_as_it_is"]
    out["steps_as_it_is"] = {"single expert (mean) to plain average": round(m["plain average"] - m["single experts, mean"], 4),
                             "plain average to combination by agreement": round(m["combination"] - m["plain average"], 4),
                             "combination to frozen method": round(m["frozen method"] - m["combination"], 4),
                             "combination to version 2": round(m["version 2"] - m["combination"], 4),
                             "one pooled model (pooled standardisation) to combination": round(m["combination"] - m["one pooled model, pooled standardisation"], 4),
                             "one pooled model (own standardisation) to combination": round(m["combination"] - m["one pooled model, own standardisation"], 4)}
    print("\nsteps, mean over the collections as they are:")
    for k, v in out["steps_as_it_is"].items():
        print(f"   {k:60s} {v:+.3f}")
    (OUT / "ablation.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
