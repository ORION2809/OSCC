"""The single run of PLAN_COBRA.md, after cobra_features.py.

  python tools/portability/confirm_cobra.py [--missing N]     # writes work/portability/out/confirm_cobra.json and confirm_cobra_scores.npz
  python tools/portability/confirm_cobra.py --rehearse        # the same lines on Gdańsk (benign teacher: SinaiU-OMP); proves nothing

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
HIGHEST = T.PAIRS["64 tiles, highest tile"][1]
ARMS = ("A", "B", "C", "D")
NAMES = {"A": "label-free method", "B": "A with the benign-aware classifier", "C": "64 tiles, highest tile", "D": "C with the benign-aware classifier"}


def collection(encoder: str, scale: str, tiles: int, rehearse: bool) -> dict:
    if rehearse:
        from gumed_features import load_gumed
        rec, feats = load_gumed(encoder, tiles=tiles)
        names = {"scc": "carcinoma", "benign_tumour": "benign", "non_tumour": "non-neoplastic"}
        idx = [i for i, r in enumerate(rec) if r["cls"] in names]
        meta = [{"id": rec[i]["id"], "group": names[rec[i]["cls"]], "family": "adnexal" if i % 2 else "epidermal", "package": "ood" if i % 3 else "bcc",
                 "diagnosis": "x", "patient": str(rec[i]["case"])} for i in idx]
        for m in meta[::9]:                                               # stand-ins for the control, to run the same lines
            m["group"] = "bcc control"
    else:
        from cobra_features import load_cobra
        meta, feats = load_cobra(encoder, tiles=tiles)
        idx = list(range(len(meta)))
    col = {k: np.array([m[k] for m in meta]) for k in ("id", "family", "package", "diagnosis")}
    cls = np.array([m["group"] for m in meta])
    return {"bags": [feats[scale][i] for i in idx], "y": (cls == "carcinoma").astype(int), "group": np.array([m["patient"] for m in meta]),
            "stratum": np.array(["one"] * len(idx)), "cls": cls, **col}


def highest_judge(views: list[dict], benign: dict, tests: list[dict]) -> np.ndarray:
    keep = L.score_bags
    L.score_bags = lambda m, bags, how, *a, **k: np.array([m.decision_function(b).max() for b in bags])
    try:
        return B.second_judge_v2(views, benign, tests)
    finally:
        L.score_bags = keep


def arms(views: list[dict], benign: dict, t16: list[dict], t64: list[dict]) -> tuple[dict, dict]:
    r, g = P.ranks, t16[0]["group"]
    fr = B.run_aware(views, t16, [{}] * len(KEYS), "frozen")
    own16, own64 = B.own_features(t16), B.own_features(t64)
    s = {"combination": r(fr["_combined"]), "A": r(fr["_scores"]), "judge": B.second_judge_v2(views, benign, t16)}
    s["B"] = r(B.two_judges(t16, s["A"], s["judge"]))
    s["combination, 64 tiles"] = r(T.combination(views, t64, HIGHEST))
    s["C"] = r(P.adapt(own64, s["combination, 64 tiles"], g))
    s["judge, 64 tiles"] = highest_judge(views, benign, t64)
    s["D"] = r(B.two_judges(t64, s["C"], s["judge, 64 tiles"]))
    return s, {"own16": own16, "own64": own64}


def inside(t64: list[dict], y: np.ndarray) -> np.ndarray:
    z = max((T.inside(t, HIGHEST) for t in t64[:2]), key=lambda v: roc_auc_score(y[~np.isnan(v)], v[~np.isnan(v)]))
    return np.where(np.isnan(z), np.nanmin(z), z)


def main() -> int:
    rehearse = "--rehearse" in sys.argv
    target = OUT / ("rehearsal_cobra.json" if rehearse else "confirm_cobra.json")
    if target.exists() and not rehearse:
        print(f"{target} exists: the plan allows one run")
        return 2
    draws, resamples = (100, 100) if rehearse else (1000, 2000)
    L.LAB["kept_aside"] = "cobra"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    benign = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in (("sinai",) if rehearse else ("sinai", "gumed"))}
    a16, a64 = ([collection(e, s, n, rehearse) for e, s in KEYS] for n in (16, 64))
    assert all((t["id"] == a16[0]["id"]).all() for t in a16 + a64), "the stores do not hold the same slides in the same order"
    missing = []
    if not rehearse:
        missing = [r for r in json.loads((LISTS / "cobra_slides.json").read_text()) if r["id"] not in set(a16[0]["id"].tolist())]
        stated = int(sys.argv[sys.argv.index("--missing") + 1]) if "--missing" in sys.argv else 0
        if len(missing) != stated:
            print(f"{len(missing)} planned slides are not in the store; run cobra_features.py again, or run this with --missing {len(missing)}")
            return 2
    # control first: basal cell carcinoma of the two packages, scored by the parts that do not adapt to the collection
    ctl = a16[0]["cls"] == "bcc control"
    c16, c64 = [B.pick(t, ctl) for t in a16], [B.pick(t, ctl) for t in a64]
    pk = (c16[0]["package"] == "ood").astype(int)
    parts = {"combination": B.run_aware(views, c16, [{}] * len(KEYS), "frozen")["_combined"], "combination, 64 tiles": T.combination(views, c64, HIGHEST),
             "judge": B.second_judge_v2(views, benign, c16), "judge, 64 tiles": highest_judge(views, benign, c64)}
    control = {"slides": [int(pk.sum()), int((1 - pk).sum())], "auroc of package ood over package bcc": {k: round(float(roc_auc_score(pk, z)), 4) for k, z in parts.items()}}
    # the test
    t16, t64 = [B.pick(t, ~ctl) for t in a16], [B.pick(t, ~ctl) for t in a64]
    y, g, cls, fam, pack = (t16[0][k] for k in ("y", "group", "cls", "family", "package"))
    s, own = arms(views, benign, t16, t64)
    s["trained inside"] = inside(t64, y)
    nn, ben = cls == "non-neoplastic", cls == "benign"
    G = {"carcinoma": y == 1, "benign": ben, "non-neoplastic": nn, "benign, adnexal": ben & (fam == "adnexal"), "benign, epidermal": ben & (fam == "epidermal"),
         "benign, adnexal, same package as carcinoma": ben & (fam == "adnexal") & (pack == "ood"), **{f"diagnosis: {d}": ben & (t16[0]["diagnosis"] == d) for d in np.unique(t16[0]["diagnosis"][ben])}}
    pool, full = np.flatnonzero(nn), [k for k in s if not k.startswith("judge")]
    thr = lambda z, a: z[a].mean() + 1.2816 * z[a].std(ddof=1)
    f = lambda v: round(float(v), 4)
    out: dict = {"rehearsal_on_gdansk": rehearse, "arms": NAMES, "benign_teachers": list(benign), "slides_not_read": missing, "control": control,
                 "slides": {k: int(m.sum()) for k, m in G.items()}}
    rng = np.random.default_rng(0)
    got = {q: {k: [] for k in G} for q in full}
    for _ in range(draws):
        a = rng.choice(pool, 10, replace=False)
        m = np.ones(len(y), bool)
        m[a] = False
        for q in full:
            c = s[q] > thr(s[q], a)
            for k, w in G.items():
                got[q][k].append(c[w & m].mean())
    out["share_called_carcinoma"] = {q: {k: [f(np.mean(v)), f(np.percentile(v, 5)), f(np.percentile(v, 95))] for k, v in x.items()} for q, x in got.items()}
    by = {c: np.flatnonzero(g == c) for c in np.unique(g)}
    cases = np.array(list(by))
    rng = np.random.default_rng(0)
    bs = {q: {k: [] for k in G} for q in full}
    bauc = {q: {k: [] for k in ("benign", "non-neoplastic", "benign, adnexal")} for q in list(s)}
    au = lambda z, i, w: roc_auc_score(y[i[w[i] | (y[i] == 1)]], z[i[w[i] | (y[i] == 1)]]) if w[i].any() and (y[i] == 1).any() else np.nan
    for _ in range(resamples):
        a = rng.choice(pool, 10, replace=False)
        i = np.concatenate([by[c] for c in rng.choice(cases, len(cases))])
        for q in s:
            for k in bauc[q]:
                bauc[q][k].append(au(s[q], i, G[k]))
        i = i[~np.isin(i, a)]
        for q in full:
            c = s[q] > thr(s[q], a)
            for k, w in G.items():
                j = i[w[i]]
                bs[q][k].append(c[j].mean() if len(j) else np.nan)
    iv = lambda v: [f(np.nanmean(v)), *[f(x) for x in np.nanpercentile(v, [2.5, 97.5])]]
    out["difference_in_share"] = {f"{p} minus {q}": {k: iv(np.array(bs[p][k]) - np.array(bs[q][k])) for k in G} for p, q in (("D", "A"), ("C", "A"), ("B", "A"), ("D", "C"), ("D", "B"))}
    every = np.arange(len(y))
    out["auroc"] = {q: {k: [f(au(z, every, G[k])), *iv(bauc[q][k])[1:]] for k in bauc[q]} for q, z in s.items()}
    out["difference_in_auroc"] = {f"{p} minus {q}": {k: [f(au(s[p], every, G[k]) - au(s[q], every, G[k])), *iv(np.array(bauc[p][k]) - np.array(bauc[q][k]))[1:]] for k in bauc[p]}
                                  for p, q in (("D", "A"), ("C", "A"), ("B", "A"), ("D", "C"), ("D", "trained inside"))}
    out["share_at_90_percent_sensitivity"] = {q: {k: f((s[q][w] >= np.quantile(s[q][y == 1], 0.10)).mean()) for k, w in G.items()} for q in full}
    # anchored on the ten references, 20 drawings
    rng = np.random.default_rng(1)
    anch = {n: {k: [] for k in G} for n in ("A anchored", "B anchored", "C anchored", "D anchored")}
    for _ in range(2 if rehearse else 20):
        a = rng.choice(pool, 10, replace=False)
        m = np.ones(len(y), bool)
        m[a] = False
        for x, start, j, n in ((own["own16"], s["combination"], s["judge"], "AB"), (own["own64"], s["combination, 64 tiles"], s["judge, 64 tiles"], "CD")):
            t = A.safe_adapt(x, start, g, a, soft=25.0)
            for z, q in ((P.ranks(t), n[0]), (P.ranks(A.judges_adapt(x, t, j, g, a)), n[1])):
                c = z > thr(z, a)
                for k, w in G.items():
                    anch[f"{q} anchored"][k].append(c[w & m].mean())
    out["share_called_carcinoma_anchored"] = {n: {k: f(np.mean(v)) for k, v in x.items()} for n, x in anch.items()}
    sh, d = out["share_called_carcinoma"], out["difference_in_share"]["D minus A"]
    room, carries = sh["A"]["benign"][0] >= 0.15, out["auroc"]["A"]["non-neoplastic"][0] >= 0.80 and out["auroc"]["trained inside"]["benign"][0] >= 0.90
    three = {"benign share falls, interval excludes zero": d["benign"][2] < 0,
             "sensitivity falls by no more than 5 points": sh["D"]["carcinoma"][0] - sh["A"]["carcinoma"][0] >= -0.05,
             "non-neoplastic share rises by no more than 5 points": sh["D"]["non-neoplastic"][0] - sh["A"]["non-neoplastic"][0] <= 0.05}
    out["mark F"] = {**{k: bool(v) for k, v in three.items()}, "result": ("met" if all(three.values()) else "not met") if room and carries else
                     f"not informative ({'no room' if not room else 'the detector or the encoders do not carry over'})"}
    target.write_text(json.dumps(out, indent=1))
    np.savez(target.with_name(target.stem + "_scores.npz"), id=t16[0]["id"], cls=cls, family=fam, package=pack, diagnosis=t16[0]["diagnosis"], **{k.replace(", ", "_").replace(" ", "_"): v for k, v in s.items()})
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
