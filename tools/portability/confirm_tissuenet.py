"""The single run of PLAN_TISSUENET.md. Copy into tools/portability/ of the OSCC repository, after tissuenet_features.py.

  python tools/portability/confirm_tissuenet.py [--missing N]      # writes work/portability/out/confirm_tissuenet.json
  python tools/portability/confirm_tissuenet.py --rehearse         # the same code on the Gdańsk slides, already seen; proves nothing

Nothing is tuned here. The marks are those of the plan. The run is refused if a planned slide is missing, unless the number
missing is stated; it is refused too if a result file exists already.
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
import tiles_more as T  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")
DRAWINGS, RESAMPLES, SHARE = 20, 1000, 0.10
OLD, NEW = "16 tiles, top 30%", "64 tiles, highest tile"
METHODS = ("combination", "frozen self-teaching", "anchored step")


def collection(encoder: str, scale: str, tiles: int, rehearse: bool) -> dict:
    if rehearse:
        from gumed_features import load_gumed
        rec, feats = load_gumed(encoder, tiles=tiles)
        idx = [i for i, r in enumerate(rec) if r["cls"] in ("scc", "non_tumour")]
        cls = np.array([{"scc": "invasive", "non_tumour": "benign"}[rec[i]["cls"]] for i in idx])
    else:
        from tissuenet_features import load_tissuenet
        rec, feats = load_tissuenet(encoder, tiles=tiles)
        idx, cls = list(range(len(rec))), np.array([r["cls"] for r in rec])
    ids = np.array([rec[i]["id"] for i in idx])
    return {"bags": [feats[scale][i] for i in idx], "y": (cls == "invasive").astype(int), "group": ids, "stratum": np.array(["one"] * len(idx)), "id": ids, "cls": cls}


def summary(pair: str):
    return T.PAIRS[pair][1]


def scored(views: list[dict], tests: list[dict], pair: str, known: np.ndarray) -> dict[str, np.ndarray]:
    ens = T.combination(views, tests, summary(pair))
    own, g = B.own_features(tests), tests[0]["group"]
    return {"combination": P.ranks(ens), "frozen self-teaching": P.ranks(P.adapt(own, ens, g)), "anchored step": P.ranks(A.safe_adapt(own, ens, g, known, soft=25.0))}


def auc(y: np.ndarray, z: np.ndarray, times: np.ndarray | None = None) -> float:
    if times is not None:
        y, z = np.repeat(y, times), np.repeat(z, times)
    return float(roc_auc_score(y, z)) if len(np.unique(y)) == 2 else float("nan")


def summarise(runs: list[dict], n_slides: int, pairs: list[tuple[str, str]]) -> dict:
    """runs: one per drawing, {"idx": slides scored, "y":..., "z": {method: score}}. Means over drawings; slides resampled."""
    rng = np.random.default_rng(0)
    boots = [None] + [np.bincount(rng.integers(0, n_slides, n_slides), minlength=n_slides) for _ in range(RESAMPLES)]
    tab = {m: np.array([np.nanmean([auc(r["y"], r["z"][m], None if b is None else b[r["idx"]]) for r in runs]) for b in boots]) for m in runs[0]["z"]}

    def three(v: np.ndarray) -> list[float]:
        rest = v[1:][~np.isnan(v[1:])]
        return [round(float(v[0]), 4), round(float(np.percentile(rest, 2.5)), 4), round(float(np.percentile(rest, 97.5)), 4)]
    out = {"auroc": {m: three(v) for m, v in tab.items()}}
    out["differences"] = {f"{a} minus {b}": three(tab[a] - tab[b]) for a, b in pairs}
    return out


def question(views, stores, keep: np.ndarray, share: float | None = None) -> dict:
    """Twenty drawings of ten known benign slides (and, for a rare pool, of the invasive slides); every method on both tile settings."""
    y_all, cls = stores[NEW][0]["y"], stores[NEW][0]["cls"]
    rng = np.random.default_rng(1)
    neg, pos = np.flatnonzero(keep & (y_all == 0)), np.flatnonzero(keep & (y_all == 1))
    want = len(pos) if share is None else int(round(share / (1 - share) * len(neg)))
    fixed = None
    if share is None:                                                 # the pool never changes, so the model trained inside is fitted once
        pool = np.sort(np.concatenate([neg, pos]))
        mask = np.zeros(len(y_all), bool)
        mask[pool] = True
        fixed = {}
        for pair in (OLD, NEW):
            zs = [T.inside(B.pick(t, mask), summary(pair)) for t in stores[pair][:2]]
            yy = y_all[pool]
            fixed[pair] = max(zs, key=lambda z: roc_auc_score(yy[~np.isnan(z)], z[~np.isnan(z)]))
    runs, calls = [], {f"{m}, {p}": [] for p in (OLD, NEW) for m in METHODS}
    for _ in range(DRAWINGS):
        pool = np.sort(np.concatenate([neg, rng.choice(pos, size=want, replace=False)]))
        mask = np.zeros(len(y_all), bool)
        mask[pool] = True
        y = y_all[pool]
        known = rng.choice(np.flatnonzero((y == 0) & (cls[pool] == "benign")), size=10, replace=False)
        rest = np.setdiff1d(np.arange(len(pool)), known)
        z: dict[str, np.ndarray] = {}
        for pair in (OLD, NEW):
            for m, s in scored(views, [B.pick(t, mask) for t in stores[pair]], pair, known).items():
                z[f"{m}, {pair}"] = s[rest]
                pred = s[rest] > s[known].mean() + 1.2816 * s[known].std(ddof=1)
                calls[f"{m}, {pair}"].append((pred[y[rest] == 1].mean(), 1 - pred[y[rest] == 0].mean()))
            if fixed is not None:
                z[f"trained inside, {pair}"] = fixed[pair][rest]
        runs.append({"idx": pool[rest], "y": y[rest], "z": z})
    pairs = [(f"{m}, {NEW}", f"{m}, {OLD}") for m in METHODS]
    pairs += [(f"anchored step, {p}", f"{b}, {p}") for p in (OLD, NEW) for b in ("frozen self-teaching", "combination")]
    if fixed is not None:
        pairs += [(f"anchored step, {p}", f"trained inside, {p}") for p in (OLD, NEW)]
    res = {"slides_not_invasive": int(len(neg)), "slides_invasive": int(want), **summarise(runs, len(y_all), pairs)}
    res["sensitivity_specificity_ten_slides"] = {k: [round(float(v), 3) for v in np.mean(c, axis=0)] for k, c in calls.items()}
    return res


def main() -> int:
    rehearse = "--rehearse" in sys.argv
    target = OUT / ("rehearsal_tissuenet.json" if rehearse else "confirm_tissuenet.json")
    if target.exists() and not rehearse:
        print(f"{target} exists: the plan allows one run")
        return 2
    L.LAB["kept_aside"] = "tissuenet"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    if rehearse:
        views = [{k: x for k, x in v.items() if k != "gumed"} for v in views]
    stores = {p: [collection(e, s, T.PAIRS[p][0], rehearse) for e, s in KEYS] for p in (OLD, NEW)}
    base = stores[NEW][0]
    assert all((t["id"] == base["id"]).all() for p in stores for t in stores[p]), "the stores do not hold the same slides in the same order"
    missing = []
    if not rehearse:
        from tissuenet_features import slides
        missing = [r for r in slides() if r["id"] not in set(base["id"].tolist())]
        stated = int(sys.argv[sys.argv.index("--missing") + 1]) if "--missing" in sys.argv else 0
        if len(missing) != stated:
            print(f"{len(missing)} planned slides are not in the store. Run tissuenet_features.py again; if they cannot be read, run this with --missing {len(missing)}")
            for r in missing[:20]:
                print("   ", r["id"], r["cls"])
            return 2
    cls = base["cls"]
    lengths = np.array([len(b) for b in base["bags"]])
    out: dict = {"slides": {c: int((cls == c).sum()) for c in sorted(set(cls))}, "slides_not_read": missing, "rehearsal_on_gdansk": rehearse,
                 "tiles_lowest_median_highest": {c: [int(f(lengths[cls == c])) for f in (np.min, np.median, np.max)] for c in sorted(set(cls))}}
    main_q = np.isin(cls, ("benign", "invasive"))
    out["benign against invasive"] = question(views, stores, main_q)
    out["benign against invasive, a tenth invasive"] = question(views, stores, main_q, SHARE)
    if not rehearse:
        for name, kinds in (("low grade against invasive", ("low_grade",)), ("high grade against invasive", ("high_grade",)), ("all non-invasive against invasive", ("benign", "low_grade", "high_grade"))):
            # the ten known slides are benign ones, as in the plan, so benign slides stay in the pool; read-outs by class come from the pooled run
            if name.startswith("all"):
                out[name] = question(views, stores, np.isin(cls, kinds + ("invasive",)))
            else:
                y = base["y"]
                k = np.isin(cls, kinds + ("invasive",))
                z = T.combination(views, stores[NEW], summary(NEW))
                out[name] = {"combination, " + NEW: round(auc(y[k], z[k]), 4), "slides_not_invasive": int((k & (y == 0)).sum())}
    a, b = out["benign against invasive"], out["benign against invasive, a tenth invasive"]
    da = a["differences"][f"combination, {NEW} minus combination, {OLD}"]
    room = a["auroc"][f"combination, {OLD}"][0] < 0.97
    b1, b2 = b["differences"][f"anchored step, {NEW} minus frozen self-teaching, {NEW}"], b["differences"][f"anchored step, {NEW} minus combination, {NEW}"]
    dc = a["differences"][f"anchored step, {NEW} minus trained inside, {NEW}"]
    out["marks"] = {"A, whole-slide rule": ("met" if da[1] > 0 else "not met") if room else ("not informative, no harm" if da[0] >= -0.01 else "not informative, harm"),
                    "B, rare carcinoma": "met" if b1[1] > 0 and b2[0] >= -0.01 else "not met",
                    "C, within 0.03 of a model trained inside": "met" if dc[0] >= -0.03 else "not met"}
    target.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
