"""The method under test: one model per training lab, combined on a new lab without labels, then adapted to it.

  python tools/portability/portable.py [collection to test ...]      # default: every collection

For the lab that is held out (no label of it is used at any step):
  1. experts     one classifier per other collection, each trained on that collection alone
                 (tile-level, with tile selection; see leave_one_out.py)
  2. agreement   the experts' scores on the new lab's pictures are combined with weights read from how the
                 experts agree with each other there (spectral meta-learner: with roughly independent experts,
                 the off-diagonal covariance of their scores is close to rank one and its leading vector grows
                 with each expert's accuracy). A bad teacher gets a weight near zero, an inverted one a negative
                 weight, with no label involved.
  3. adaptation  the pictures the combined model is surest about (top and bottom fifth) teach a classifier on
                 the new lab's own features; every picture is scored by a model that did not see it; two rounds.
Reported after each step, with patients resampled for the intervals, and for ORCHID also within one camera.
Writes work/portability/out/portable.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")


def ranks(v: np.ndarray) -> np.ndarray:
    r = rankdata(v)
    return (r - r.mean()) / (r.std() + 1e-9)


def agreement_weights(s: np.ndarray, iters: int = 50) -> np.ndarray:
    c = np.cov(s, rowvar=False)
    v = np.sqrt(np.abs(np.diag(c))) * 0.5
    for _ in range(iters):
        r = c.copy()
        np.fill_diagonal(r, v ** 2)
        w, vec = np.linalg.eigh(r)
        v = vec[:, -1] * np.sqrt(max(w[-1], 1e-9))
        if v.sum() < 0:
            v = -v
    return v


def adapt(bags: list[np.ndarray], score: np.ndarray, groups: np.ndarray, q: float = 0.2, rounds: int = 2, c: float = 0.01) -> np.ndarray:
    x = np.stack([b.mean(0) for b in bags])
    x = (x - x.mean(0)) / (x.std(0) + 1e-6)
    cur = score.copy()
    for _ in range(rounds):
        lo, hi = np.quantile(cur, q), np.quantile(cur, 1 - q)
        pseudo = np.where(cur >= hi, 1, np.where(cur <= lo, 0, -1))
        new = np.zeros(len(cur))
        for tr, te in GroupKFold(n_splits=min(5, len(np.unique(groups)))).split(x, pseudo, groups):
            k = tr[pseudo[tr] >= 0]
            if len(np.unique(pseudo[k])) < 2:
                new[te] = cur[te]
                continue
            new[te] = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(x[k], pseudo[k]).decision_function(x[te])
        cur = 0.5 * ranks(new) + 0.5 * ranks(cur)
    return cur


def run(cols: dict, tgt: str, verbose: bool = True) -> dict:
    test = cols[tgt]
    y, g, st = test["y"], test["group"], test["stratum"]
    sources = [k for k in cols if L.LAB[k] != L.LAB[tgt]]
    cols_scores = []
    single = {}
    for s in sources:
        tr, te = L.standardise([cols[s]], test, own=False)
        model = L.fit_select(tr[0], cols[s]["y"], L.bag_weights([cols[s]])[0])
        z = L.score_bags(model, te, "top")
        cols_scores.append(ranks(z))
        single[s] = round(float(L.auc_ci(y, z, g, n=1)[0]), 3)
    s_mat = np.stack(cols_scores, axis=1)
    w = agreement_weights(s_mat)
    ens = s_mat @ w
    _, own = L.standardise([cols[sources[0]]], test, own=True)
    final = adapt(own, ens, g)
    out = {"n": [int((y == 0).sum()), int((y == 1).sum())], "single": single, "weights": {s: round(float(v), 2) for s, v in zip(sources, w)}}
    for name, sc in (("average", s_mat.mean(1)), ("agreement", ens), ("adapted", final)):
        a, interval = L.auc_ci(y, sc, g)
        out[name] = {"auroc": round(a, 3), "ci": [round(v, 3) for v in interval]}
        if len(np.unique(st)) > 1:
            out[name]["same_camera"] = round(L.same_stratum_auc(y, sc, st), 3)
    if verbose:
        print(f"\n=== {tgt}: {out['n'][0]} not cancer, {out['n'][1]} cancer ===")
        print("   experts alone:  " + ", ".join(f"{s} {a:.2f}" for s, a in single.items()))
        print("   weights:        " + ", ".join(f"{s} {v:+.2f}" for s, v in out["weights"].items()))
        for name in ("average", "agreement", "adapted"):
            r = out[name]
            extra = f"   within one camera or hospital {r['same_camera']:.2f}" if "same_camera" in r else ""
            print(f"   {name:10s} {r['auroc']:.2f} [{r['ci'][0]:.2f}-{r['ci'][1]:.2f}]{extra}")
    return out


def main() -> int:
    cols = L.load_collections()
    targets = sys.argv[1:] or list(cols)
    print("collections: " + ", ".join(f"{k} ({int((v['y'] == 0).sum())}/{int((v['y'] == 1).sum())})" for k, v in cols.items()))
    out = {t: run(cols, t) for t in targets}
    print("\nsummary (adapted):  " + "  ".join(f"{t} {r['adapted']['auroc']:.2f}" for t, r in out.items()))
    (OUT / "portable.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
