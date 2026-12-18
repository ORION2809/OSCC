"""Does a classifier trained on one image collection work on another, and does matching physical scale fix it?

  python tools/portability/transfer.py <source collection> <target collection> [more targets ...]

Task: normal tissue against carcinoma. A logistic regression is fitted on the source collection's frozen
encoder features (its strength chosen by cross-validation inside the source only) and scored on the target
collection without using one target label. This is repeated for every pair of scale settings, giving a grid
of AUROC: rows = setting used for the source, columns = setting used for the target.

Two ways of applying the classifier are reported:
  as-is     target features are standardised with the source's mean and spread
  centred   each collection is standardised with its own mean and spread (needs unlabelled target images only)

Also reported for reference: cross-validated AUROC inside each collection at each setting.
Writes out/transfer_<source>_to_<target>.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import SETTINGS, image_features, load_cache  # noqa: E402
from image_sets import everything  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")
CS = np.logspace(-4, 1, 6)


def fit(x: np.ndarray, y: np.ndarray) -> LogisticRegressionCV:
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    return LogisticRegressionCV(Cs=CS, cv=cv, scoring="roc_auc", max_iter=4000).fit(x, y)


def bootstrap_ci(y: np.ndarray, score: np.ndarray, groups: np.ndarray, n: int = 1000, seed: int = 0) -> tuple[float, float]:
    """95% interval for AUROC, resampling whole cases (or images when the collection has no case ids)."""
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    index = {g: np.flatnonzero(groups == g) for g in uniq}
    vals = []
    for _ in range(n):
        pick = np.concatenate([index[g] for g in rng.choice(uniq, size=len(uniq), replace=True)])
        if len(np.unique(y[pick])) == 2:
            vals.append(roc_auc_score(y[pick], score[pick]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def within(x: np.ndarray, y: np.ndarray, groups: np.ndarray) -> float:
    """Cross-validated AUROC inside one collection; cases are kept together when the collection has case ids."""
    has_groups = len(np.unique(groups)) < len(groups)
    folds = GroupKFold(n_splits=5).split(x, y, groups) if has_groups else StratifiedKFold(5, shuffle=True, random_state=0).split(x, y)
    score = np.zeros(len(y))
    for tr, te in folds:
        if len(np.unique(y[tr])) < 2:
            return float("nan")
        sc = StandardScaler().fit(x[tr])
        score[te] = fit(sc.transform(x[tr]), y[tr]).decision_function(sc.transform(x[te]))
    return float(roc_auc_score(y, score))


def collection(recs: list[dict], name: str, cache: dict) -> tuple[list[str], np.ndarray, np.ndarray]:
    rows = [r for r in recs if r["collection"] == name and r["label"] is not None and all(f"{s}|{r['path']}" in cache for s in SETTINGS)]
    paths = [r["path"] for r in rows]
    y = np.array([r["label"] for r in rows])
    groups = np.array([r["case"] or r["path"] for r in rows])
    return paths, y, groups


def show(title: str, grid: np.ndarray) -> None:
    print(f"\n{title}\n(rows: source setting, columns: target setting)")
    print(" " * 8 + "".join(f"{s:>7s}" for s in SETTINGS))
    for s, row in zip(SETTINGS, grid):
        print(f"{s:>8s}" + "".join(f"{v:7.2f}" for v in row))


def main() -> int:
    src_name, tgt_names = sys.argv[1], sys.argv[2:]
    cache = load_cache()
    recs = everything()
    sp, sy, sg = collection(recs, src_name, cache)
    print(f"source {src_name}: {len(sy)} images ({int((sy == 0).sum())} normal, {int((sy == 1).sum())} cancer)")
    src = {s: image_features(cache, s, sp) for s in SETTINGS}
    src_scaler = {s: StandardScaler().fit(src[s]) for s in SETTINGS}
    models = {s: fit(src_scaler[s].transform(src[s]), sy) for s in SETTINGS}
    src_within = {s: within(src[s], sy, sg) for s in SETTINGS}
    print("inside source, cross-validated: " + "  ".join(f"{s} {v:.2f}" for s, v in src_within.items()))
    for tgt_name in tgt_names:
        tp, ty, tg = collection(recs, tgt_name, cache)
        print(f"\ntarget {tgt_name}: {len(ty)} images ({int((ty == 0).sum())} normal, {int((ty == 1).sum())} cancer), {len(np.unique(tg))} cases")
        tgt = {s: image_features(cache, s, tp) for s in SETTINGS}
        grids = {"as-is": np.zeros((len(SETTINGS), len(SETTINGS))), "centred": np.zeros((len(SETTINGS), len(SETTINGS)))}
        scores = {}
        for i, a in enumerate(SETTINGS):
            for j, b in enumerate(SETTINGS):
                s1 = models[a].decision_function(src_scaler[a].transform(tgt[b]))
                s2 = models[a].decision_function(StandardScaler().fit_transform(tgt[b]))
                grids["as-is"][i, j] = roc_auc_score(ty, s1)
                grids["centred"][i, j] = roc_auc_score(ty, s2)
                scores[(a, b)] = (s1, s2)
        tgt_within = {s: within(tgt[s], ty, tg) for s in SETTINGS}
        for k, g in grids.items():
            show(f"{src_name} -> {tgt_name}, AUROC, {k}", g)
        print("\ninside target, cross-validated: " + "  ".join(f"{s} {v:.2f}" for s, v in tgt_within.items()))
        base = scores[("whole", "whole")]
        lo, hi = bootstrap_ci(ty, base[0], tg)
        print(f"\nusual pipeline (whole image both sides), as-is: {grids['as-is'][0, 0]:.3f}  [95% {lo:.2f}-{hi:.2f}]")
        best = {}
        for k, idx in (("as-is", 0), ("centred", 1)):
            diag = [(grids[k][i, i], SETTINGS[i]) for i in range(1, len(SETTINGS))]
            v, s = max(diag)
            lo, hi = bootstrap_ci(ty, scores[(s, s)][idx], tg)
            best[k] = {"setting": s, "auroc": v, "ci": [lo, hi]}
            print(f"same physical scale both sides, {k}: best {s} = {v:.3f}  [95% {lo:.2f}-{hi:.2f}]   all: " +
                  "  ".join(f"{SETTINGS[i]} {grids[k][i, i]:.2f}" for i in range(1, len(SETTINGS))))
        out = {"source": src_name, "target": tgt_name, "settings": SETTINGS, "n_source": int(len(sy)), "n_target": int(len(ty)),
               "grids": {k: g.round(4).tolist() for k, g in grids.items()}, "within_source": src_within, "within_target": tgt_within,
               "matched_best": best}
        (OUT / f"transfer_{src_name}_to_{tgt_name}.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
