"""The single run of PLAN_CATCH.md. Copy into tools/portability/ of the OSCC repository, after catch_features.py.

  python tools/portability/confirm_catch.py [--missing N]      # writes work/portability/out/confirm_catch.json
  python tools/portability/confirm_catch.py --rehearse         # the same code on Gdańsk (benign teacher: SinaiU-OMP); proves nothing

Nothing is tuned here. The run is refused if a planned slide is missing, unless the number missing is stated, and if a result
file exists already.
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
from paths import LISTS, OUT  # noqa: E402

warnings.filterwarnings("ignore")
DRAWINGS, RESAMPLES = 20, 1000
NEW = "64 tiles, highest tile"
BASE, FIX = "pre-specified method", "revised benign-aware classifier"
PAIRS = [(FIX, BASE), ("anchored benign-aware classifier", "anchored self-training"), (BASE, "combination"), ("anchored self-training", "combination"),
         ("combination, 64 tiles", "combination"), (FIX, "trained inside"), (BASE, "trained inside")]


def collection(encoder: str, scale: str, tiles: int, rehearse: bool) -> dict:
    if rehearse:
        from gumed_features import load_gumed
        rec, feats = load_gumed(encoder, tiles=tiles)
        names = {"scc": "scc", "benign_tumour": "trichoblastoma", "non_tumour": "histiocytoma"}      # stand-ins, to run the same lines
        idx = [i for i, r in enumerate(rec) if r["cls"] in names]
        cls, group = np.array([names[rec[i]["cls"]] for i in idx]), np.array([str(rec[i]["case"]) for i in idx])
    else:
        from catch_features import load_catch
        rec, feats = load_catch(encoder, tiles=tiles)
        idx = list(range(len(rec)))
        cls, group = np.array([r["cls"] for r in rec]), np.array([r["patient"] for r in rec])
    return {"bags": [feats[scale][i] for i in idx], "y": (cls == "scc").astype(int), "group": group, "stratum": np.array(["one"] * len(idx)),
            "id": np.array([rec[i]["id"] for i in idx]), "cls": cls}


def question(views: list[dict], benign: dict, tests: list[dict], more: list[dict], kinds: tuple[str, ...]) -> dict:
    keep = np.isin(tests[0]["cls"], kinds + ("scc",))
    t16, t64 = [B.pick(t, keep) for t in tests], [B.pick(t, keep) for t in more]
    y, g, cls = t16[0]["y"], t16[0]["group"], t16[0]["cls"]
    fr = B.run_aware(views, t16, [{}] * len(KEYS), "frozen")
    base, own = P.ranks(fr["_scores"]), B.own_features(t16)
    m = B.second_judge_v2(views, benign, t16)
    ins = max((T.inside(t, T.PAIRS["16 tiles, top 30%"][1]) for t in t16[:2]), key=lambda z: roc_auc_score(y[~np.isnan(z)], z[~np.isnan(z)]))
    fixed = {"combination": P.ranks(fr["_combined"]), BASE: base, "second judge alone": m, FIX: P.ranks(B.two_judges(t16, base, m)),
             "combination, 64 tiles": P.ranks(T.combination(views, t64, T.PAIRS[NEW][1])), "trained inside": np.where(np.isnan(ins), np.nanmin(ins), ins)}
    rng = np.random.default_rng(1)
    drawn: dict[str, list[np.ndarray]] = {"anchored self-training": [], "anchored benign-aware classifier": []}
    kept = []
    for _ in range(DRAWINGS):
        known = rng.choice(np.flatnonzero(cls == "trichoblastoma" if "trichoblastoma" in kinds else y == 0), size=10, replace=False)
        k = np.ones(len(y), bool)
        k[known] = False
        kept.append(k)
        t2 = A.safe_adapt(own, fr["_combined"], g, known, soft=25.0)
        drawn["anchored self-training"].append(P.ranks(t2))
        drawn["anchored benign-aware classifier"].append(P.ranks(A.judges_adapt(own, t2, m, g, known)))
    code = np.unique(g, return_inverse=True)[1]
    rng = np.random.default_rng(0)
    boots = [None] + [np.bincount(rng.integers(0, code.max() + 1, code.max() + 1), minlength=code.max() + 1)[code] for _ in range(RESAMPLES)]

    def auc(z: np.ndarray, times: np.ndarray | None, k: np.ndarray | None = None) -> float:
        yy, zz = (y, z) if k is None else (y[k], z[k])
        if times is not None:
            t = times if k is None else times[k]
            yy, zz = np.repeat(yy, t), np.repeat(zz, t)
        return float(roc_auc_score(yy, zz)) if len(np.unique(yy)) == 2 else float("nan")
    # methods that need no known slides are scored on every slide; the two anchored ones, and what they are compared with, on the slides not drawn
    whole = {n: np.array([auc(z, b) for b in boots]) for n, z in fixed.items()}
    part = {n: np.array([np.nanmean([auc(z, b, k) for k in kept]) for b in boots]) for n, z in fixed.items() if n == "combination"}
    part.update({n: np.array([np.nanmean([auc(z, b, k) for z, k in zip(zs, kept)]) for b in boots]) for n, zs in drawn.items()})

    def three(v: np.ndarray) -> list[float]:
        rest = v[1:][~np.isnan(v[1:])]
        return [round(float(v[0]), 4), round(float(np.percentile(rest, 2.5)), 4), round(float(np.percentile(rest, 97.5)), 4)]

    def calls(zs: list[np.ndarray]) -> list[float]:
        got = []
        for z, k in zip(zs, kept):
            p = z > z[~k].mean() + 1.2816 * z[~k].std(ddof=1)
            got.append((p[y == 1].mean(), 1 - p[k & (y == 0)].mean()))
        return [round(float(v), 3) for v in np.mean(got, axis=0)]
    out = {"slides": [int((y == 0).sum()), int((y == 1).sum())], "dogs": [int(len(set(g[y == 0]))), int(len(set(g[y == 1])))],
           "auroc": {n: three(v) for n, v in {**whole, **{n: v for n, v in part.items() if n != "combination"}}.items()},
           "differences": {f"{a} minus {b}": three((part if a in drawn else whole)[a] - (part if a in drawn else whole)[b]) for a, b in PAIRS},
           "sensitivity_specificity_ten_slides": {**{n: calls([z] * DRAWINGS) for n, z in fixed.items() if n != "trained inside"}, **{n: calls(z) for n, z in drawn.items()}}}
    if len(kinds) > 1:
        out["by_kind"] = {k: {n: round(float(roc_auc_score(y[(cls == k) | (y == 1)], z[(cls == k) | (y == 1)])), 4) for n, z in fixed.items()} for k in kinds}
    return out


def main() -> int:
    rehearse = "--rehearse" in sys.argv
    target = OUT / ("rehearsal_catch.json" if rehearse else "confirm_catch.json")
    if target.exists() and not rehearse:
        print(f"{target} exists: the plan allows one run")
        return 2
    L.LAB["kept_aside"] = "catch"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    benign = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in (("sinai",) if rehearse else ("sinai", "gumed"))}
    tests, more = ([collection(e, s, n, rehearse) for e, s in KEYS] for n in (16, 64))
    assert all((t["id"] == tests[0]["id"]).all() for t in tests + more), "the stores do not hold the same slides in the same order"
    missing = []
    if not rehearse:
        missing = [r for r in json.loads((LISTS / "catch_slides.json").read_text()) if r["id"] not in set(tests[0]["id"].tolist())]
        stated = int(sys.argv[sys.argv.index("--missing") + 1]) if "--missing" in sys.argv else 0
        if len(missing) != stated:
            print(f"{len(missing)} planned slides are not in the store; run catch_features.py again, or run this with --missing {len(missing)}")
            return 2
    out: dict = {"rehearsal_on_gdansk": rehearse, "benign_teachers": list(benign), "slides_not_read": missing}
    out["trichoblastoma against carcinoma"] = q = question(views, benign, tests, more, ("trichoblastoma",))
    out["trichoblastoma and histiocytoma against carcinoma"] = question(views, benign, tests, more, ("trichoblastoma", "histiocytoma"))
    a, d = q["auroc"], q["differences"][f"{FIX} minus {BASE}"]
    room, carries = a[BASE][0] < 0.97, a[BASE][0] >= 0.60 and a["trained inside"][0] >= 0.90
    out["marks"] = {"D, benign tumors": ("met" if d[1] > 0 else "not met") if room and carries else
                    f"not informative ({'no room' if not room else 'the detector or the encoders do not carry over'}), {'no harm' if d[0] >= -0.01 else 'harm'}"}
    target.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
