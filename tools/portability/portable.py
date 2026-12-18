"""The method under test: one model per training lab, combined on a new lab without labels, then adapted to it.

  python tools/portability/portable.py [collection to test ...]      # default: every collection
  python tools/portability/portable.py --draw 2                      # the second, separate draw of ORCHID and TCGA
  python tools/portability/portable.py --draw 2 --encoder phikon     # the same with the second encoder
  python tools/portability/portable.py --draw 2 --encoder uni+phikon # experts from both encoders together

For the lab that is held out (no label of it is used at any step):
  1. experts     one classifier per other collection, each trained on that collection alone
                 (tile-level, with tile selection; see leave_one_out.py)
  2. agreement   the experts' scores on the new lab's pictures are combined with weights read from how the
                 experts agree with each other there (spectral meta-learner: with roughly independent experts,
                 the off-diagonal covariance of their scores is close to rank one and its leading vector grows
                 with each expert's accuracy). A bad teacher gets a weight near zero, an inverted one a negative
                 weight, with no label involved.
  3. adaptation  the pictures the combined model is surest about teach a classifier on the new lab's own
                 features; every picture is scored by a model that did not see it; two rounds. "Surest" comes
                 from a two-group mixture fitted to the combined scores, so nothing is assumed about how common
                 cancer is in the new lab.
ORCHID is also tested with OSMF as the non-cancer class (14 patients on its clean camera instead of 3).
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
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")


def ranks(v: np.ndarray) -> np.ndarray:
    r = rankdata(v)
    return (r - r.mean()) / (r.std() + 1e-9)


def agreement_weights(s: np.ndarray, iters: int = 50) -> np.ndarray:
    if s.shape[1] == 1:                                          # a single expert: nothing to weigh
        return np.ones(1)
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


def sure_ones(score: np.ndarray, conf: float = 0.9) -> np.ndarray:
    """1 / 0 for pictures the model is sure are cancer / not cancer, -1 for the rest."""
    gm = GaussianMixture(2, random_state=0).fit(score.reshape(-1, 1))
    p = gm.predict_proba(score.reshape(-1, 1))[:, int(np.argmax(gm.means_.ravel()))]
    pseudo = np.where(p >= conf, 1, np.where(p <= 1 - conf, 0, -1))
    if (pseudo == 1).sum() < 8 or (pseudo == 0).sum() < 8:        # the mixture found no two groups: take the two tenths at the ends
        lo, hi = np.quantile(score, 0.1), np.quantile(score, 0.9)
        pseudo = np.where(score >= hi, 1, np.where(score <= lo, 0, -1))
    return pseudo


def adapt(bags: list[np.ndarray], score: np.ndarray, groups: np.ndarray, rounds: int = 2, c: float = 0.01) -> np.ndarray:
    x = np.stack([b.mean(0) for b in bags])
    x = (x - x.mean(0)) / (x.std(0) + 1e-6)
    cur = score.copy()
    for _ in range(rounds):
        pseudo = sure_ones(cur)
        new = np.zeros(len(cur))
        for tr, te in GroupKFold(n_splits=min(5, len(np.unique(groups)))).split(x, pseudo, groups):
            k = tr[pseudo[tr] >= 0]
            if len(np.unique(pseudo[k])) < 2:
                new[te] = cur[te]
                continue
            new[te] = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(x[k], pseudo[k]).decision_function(x[te])
        cur = 0.5 * ranks(new) + 0.5 * ranks(cur)
    return cur


def orchid_osmf(encoder: str = "uni", draw: int = 1) -> dict:
    """ORCHID with OSMF, not normal tissue, as the non-cancer class."""
    from stream_features import load_store, store_dir
    name = "orchid" if draw == 1 else f"orchid{draw}"
    preset = "standard" if (store_dir(name, "standard", encoder) / "index.json").exists() else "std"
    rec, feats = load_store(name, pooled=False, preset=preset, encoder=encoder)
    idx = [i for i, r in enumerate(rec) if r["cls"] != "normal"]
    return {"bags": [feats["nd16"][i] for i in idx], "y": np.array([1 if rec[i]["cls"] in L.CANCER else 0 for i in idx]),
            "group": np.array([rec[i]["case"] for i in idx]), "stratum": np.array([str(rec[i]["width"]) for i in idx])}


def run(cols: dict, tgt: str, verbose: bool = True, test: dict | None = None, more: list[dict] | None = None, more_tests: list[dict] | None = None,
        keep_scores: bool = False) -> dict:
    """`more` holds the same collections under other encoders (with `more_tests` when the test set is passed in):
    every encoder contributes its own experts, and the adaptation step sees the encoders' features side by side."""
    views = [(cols, test or cols[tgt])] + [(m, (more_tests[i] if more_tests else m[tgt])) for i, m in enumerate(more or [])]
    test = views[0][1]
    y, g, st = test["y"], test["group"], test["stratum"]
    cols_scores = []
    single, names = {}, []
    for v, (c, t) in enumerate(views):
        assert len(t["y"]) == len(y) and (t["group"] == g).all(), "the encoders' stores do not hold the same pictures in the same order"
        for s in [k for k in c if L.LAB[k] != L.LAB[tgt] and k not in L.TEST_ONLY]:
            tr, te = L.standardise([c[s]], t, own=False)
            model = L.fit_select(tr[0], c[s]["y"], L.bag_weights([c[s]])[0])
            z = L.score_bags(model, te, "top")
            cols_scores.append(ranks(z))
            name = s if v == 0 else f"{s}#{v + 1}"
            names.append(name)
            single[name] = round(float(L.auc_ci(y, z, g, n=1)[0]), 3)
    sources = names
    s_mat = np.stack(cols_scores, axis=1)
    w = agreement_weights(s_mat)
    ens = s_mat @ w
    own = [np.concatenate(parts, axis=1) for parts in zip(*[[b.mean(0, keepdims=True) for b in L.standardise([next(iter(c.values()))], t, own=True)[1]] for c, t in views])]
    final = adapt(own, ens, g)
    out = {"n": [int((y == 0).sum()), int((y == 1).sum())], "single": single, "weights": {s: round(float(v), 2) for s, v in zip(sources, w)}}
    if keep_scores:
        out["_scores"], out["_y"], out["_groups"] = final, y, g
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
    args = sys.argv[1:]
    draw = int(args[args.index("--draw") + 1]) if "--draw" in args else 1
    encoders = (args[args.index("--encoder") + 1] if "--encoder" in args else "uni").split("+")
    named = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--draw", "--encoder"))]
    views = [L.load_collections(e, draw) for e in encoders]
    common = [k for k in views[0] if all(k in v for v in views)]
    views = [{k: v[k] for k in common} for v in views]
    cols, more = views[0], views[1:]
    targets = named or [k for k in cols if k not in L.TRAIN_ONLY]
    print(f"encoder {'+'.join(encoders)}, draw {draw}; collections: " + ", ".join(f"{k} ({int((v['y'] == 0).sum())}/{int((v['y'] == 1).sum())})" for k, v in cols.items()))
    out = {t: run(cols, t, more=more) for t in targets}
    if "orchid" in targets:
        L.LAB["orchid_osmf"] = "orchid"
        tests = [orchid_osmf(e, draw) for e in encoders]
        out["orchid_osmf"] = run(cols, "orchid_osmf", test=tests[0], more=more, more_tests=tests[1:])
    print("\nsummary (adapted):  " + "  ".join(f"{t} {r['adapted']['auroc']:.2f}" for t, r in out.items()))
    tag = ("" if encoders == ["uni"] else "_" + "+".join(encoders)) + ("" if draw == 1 else f"_draw{draw}")
    (OUT / f"portable{tag}.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
