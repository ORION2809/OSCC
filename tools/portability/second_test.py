"""The scoring run of PLAN_SECOND.md: the steadier fix (steady.py) on patients or a laboratory that had no part in choosing it.

  python tools/portability/second_test.py cobra2 [--missing N]     # COBRA patients never used before (after cobra2_features.py)
  python tools/portability/second_test.py addis  [--missing N]     # Addis Ababa photomicrographs (after addis_features.py)
  python tools/portability/second_test.py rehearse-cobra | rehearse-gdansk     # the same lines on development slides; proves nothing

Nothing is tuned here. One run a collection: it is refused if a result file exists, or if planned slides are missing and their number is not stated.
Three arms: A the label-free method as in the paper; D the first fix (64 tiles, highest tile, two judges); N the steadier fix.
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
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
import steady as S  # noqa: E402
import tiles_more as T  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT, REPO  # noqa: E402

warnings.filterwarnings("ignore")
TOP = {16: lambda z: np.sort(z)[-max(1, int(np.ceil(0.3 * len(z)))):].mean(), 64: lambda z: z.max()}
LISTS = REPO / "features" / "portability" / "lists"
MIXES = {"as collected": None, "10% carcinoma": 0.10, "5% carcinoma": 0.05}
NAMES = {"A": "label-free method", "D": "first fix", "N": "steadier fix"}
r = P.ranks


def load(name: str) -> tuple[dict, dict[int, list[dict]], list]:
    """Labels and, for 16 and 64 tiles, one collection a view."""
    planned = []
    if name in ("cobra2", "rehearse-cobra"):
        import cobra_features as C
        if name == "cobra2":
            C.store_path = lambda e="uni": OUT / ("store_cobra2" if e == "uni" else f"store_cobra2__{e}")
            planned = json.loads((LISTS / "cobra2_slides.json").read_text())
        stores = {(e, n): C.load_cobra(e, tiles=n) for e in ("uni", "phikon") for n in (16, 64)}
        meta = stores[("uni", 16)][0]
        assert all([m["id"] for m in v[0]] == [m["id"] for m in meta] for v in stores.values()), "the stores do not hold the same slides in the same order"
        idx = [i for i, m in enumerate(meta) if m["group"] in ("carcinoma", "benign", "non-neoplastic") and m.get("family") != "adnexal"]
        info = {"id": [meta[i]["id"] for i in idx], "cls": [meta[i]["group"] for i in idx], "kind": [meta[i]["diagnosis"] for i in idx], "patient": [meta[i]["patient"] for i in idx]}
        views = {n: [{"bags": [stores[(e, n)][1][s][i] for i in idx]} for e, s in KEYS] for n in (16, 64)}
    elif name == "rehearse-gdansk":
        from gumed_features import load_gumed
        names = {"scc": "carcinoma", "benign_tumour": "benign", "non_tumour": "non-neoplastic"}
        stores = {(e, n): load_gumed(e, tiles=n) for e in ("uni", "phikon") for n in (16, 64)}
        meta = stores[("uni", 16)][0]
        idx = [i for i, m in enumerate(meta) if m["cls"] in names]
        info = {"id": [meta[i]["id"] for i in idx], "cls": [names[meta[i]["cls"]] for i in idx], "kind": [str(meta[i]["diagnosis"]) for i in idx], "patient": [str(meta[i]["case"]) for i in idx]}
        views = {n: [{"bags": [stores[(e, n)][1][s][i][:n] for i in idx]} for e, s in KEYS] for n in (16, 64)}
    else:
        from addis_features import load_addis
        planned = json.loads((LISTS / "addis_patients.json").read_text())
        rows, bags = load_addis()
        info = {"id": [q["id"] for q in rows], "cls": [q["group"] for q in rows], "kind": [q["diagnosis"] for q in rows], "patient": [q["id"] for q in rows]}
        views = {n: [{"bags": [b[:n] for b in bags[k]]} for k in KEYS] for n in (16, 64)}
    have = set(info["id"])
    return {k: np.array(v) for k, v in info.items()}, views, [q for q in planned if q["id"] not in have]


def margins(tests: dict[int, list[dict]], teachers: tuple[str, ...]) -> dict:
    """What every classifier trained elsewhere says of every slide. None of it depends on which other slides are in the collection."""
    L.LAB["kept_aside"] = "second test"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in teachers}
    out: dict = {}
    for n, ts in tests.items():
        say = lambda m, st, v: np.array([TOP[n](m.decision_function((b - st[0]) / st[1])) for b in ts[v]["bags"]])
        out[f"own {n}"] = np.concatenate([np.stack([b.mean(0) for b in t["bags"]]) for t in ts], axis=1).astype(float)
        out[f"experts {n}"] = np.stack([say(*B.expert(v, k, {k: x}, "frozen"), v) for v, c in enumerate(views) for k, x in c.items() if k not in L.TEST_ONLY], axis=1)
        own, pool = [], []
        for v in B.UNI_VIEWS:
            pool.append(say(*B.pooled_judge(v, {k: x for k, x in views[v].items() if k not in L.TEST_ONLY}, {k: labs[k][v] for k in teachers}), v))
            for k in teachers:
                c = labs[k][v]
                x = np.concatenate(c["bags"])
                st = (x.mean(0), x.std(0) + 1e-6)
                own.append(say(L.fit_select([(b - st[0]) / st[1] for b in c["bags"]], c["y"], L.bag_weights([c])[0]), st, v))
        out[f"judge own {n}"], out[f"judge pool {n}"] = np.stack(own, 1), np.stack(pool, 1)
        print(f"{n} tiles: read by every classifier", flush=True)
    return out


def self_taught(x: np.ndarray, g: np.ndarray, cur: np.ndarray, first: np.ndarray | None = None) -> np.ndarray:
    for k in range(2):
        cur = 0.5 * r(B.crossfit(x, first if (k == 0 and first is not None) else P.sure_ones(cur), g, cur)) + 0.5 * r(cur)
    return r(cur)


def scores(m: dict, i: np.ndarray, g: np.ndarray, arms: str = "ADN") -> dict:
    """The arms on the slides i. N is a function of the ten known slides (positions within i)."""
    def parts(n):
        s = np.stack([r(c) for c in m[f"experts {n}"][i].T], axis=1)
        mean = lambda a: r(np.mean([r(c) for c in a[i].T], axis=0))
        return S.compact(m[f"own {n}"][i]), s @ P.agreement_weights(s), r((mean(m[f"judge own {n}"]) + mean(m[f"judge pool {n}"])) / 2)
    out: dict = {}
    if "A" in arms:
        x, e, _ = parts(16)
        out["A"] = self_taught(x, g[i], e)
    x, e, j = parts(64)
    if "D" in arms:
        t = self_taught(x, g[i], r(e))
        out["D"] = self_taught(x, g[i], r(np.minimum(t, j)), B.judges_pseudo(t, j))
    out["N"] = lambda known: S.score(m["own 64"][i], e, j, g[i], known)
    out["combination"], out["judge"] = r(e), j
    return out


def main() -> int:
    name = sys.argv[1]
    rehearse = name.startswith("rehearse")
    target = OUT / f"second_test_{name}.json"
    if target.exists() and not rehearse:
        print(f"{target} exists: the plan allows one run")
        return 2
    info, tests, missing = load(name)
    stated = int(sys.argv[sys.argv.index("--missing") + 1]) if "--missing" in sys.argv else 0
    if len(missing) != stated:
        print(f"{len(missing)} planned slides are not in the store; read them again, or run this with --missing {len(missing)}")
        return 2
    draws, resamples = (60, 500) if rehearse else (400, 5000)
    cls, g = info["cls"], info["patient"]
    y = cls == "carcinoma"
    m = margins(tests, ("sinai",) if name == "rehearse-gdansk" else ("sinai", "gumed"))
    G = {"carcinoma": y, "benign": cls == "benign", "non-neoplastic": cls == "non-neoplastic", **{f"diagnosis: {d}": (cls == "benign") & (info["kind"] == d) for d in np.unique(info["kind"][cls == "benign"])}}
    pool, pos, rest = np.flatnonzero(G["non-neoplastic"]), np.flatnonzero(y), np.flatnonzero(~y)
    f = lambda v: round(float(v), 4)
    if len(np.unique(g[pool])) < 20:                                     # no threshold can be tested: the ranking alone, without a mark
        s = scores(m, np.arange(len(y)), g, "AD")
        w = y | G["benign"]
        few = {"collection": name, "result": "not informative: fewer than 20 non-neoplastic patients", "not_read": missing, "slides": {k: int(v.sum()) for k, v in G.items()},
               "auroc, carcinoma against benign": {q: [f(v) for v in (roc_auc_score(y[w], s[q][w]), *L.auc_ci(y[w].astype(int), s[q][w], g[w])[1])] for q in ("combination", "A", "D")}}
        target.write_text(json.dumps(few, indent=1))
        print(json.dumps(few, indent=1))
        return 0
    people = np.unique(g)
    member = {c: np.flatnonzero(g == c) for c in people}
    out: dict = {"collection": name, "arms": NAMES, "not_read": missing, "slides": {k: int(v.sum()) for k, v in G.items()}, "patients": {k: int(len(np.unique(g[v]))) for k, v in G.items()}, "mixes": {}}
    freq: dict = {}
    for mix, share in MIXES.items():
        rng = np.random.default_rng(0)
        calls = {q: np.full((draws, len(y)), np.nan) for q in NAMES}
        auc = {q: {k: [] for k in ("benign", "non-neoplastic")} for q in NAMES}
        full = None if share else scores(m, np.arange(len(y)), g)
        for d in range(draws):
            i = np.arange(len(y)) if share is None else np.sort(np.r_[rest, rng.choice(pos, max(3, round(share * len(rest) / (1 - share))), replace=False)])
            s = full or scores(m, i, g)
            known = np.flatnonzero(np.isin(i, rng.choice(pool, 10, replace=False)))
            keep = np.ones(len(i), bool)
            keep[known] = False
            for q in NAMES:
                z = s["N"](known) if q == "N" else s[q]
                t = S.threshold(z, known) if q == "N" else S.reference_threshold(z, known)
                calls[q][d, i[keep]] = z[keep] > t
                for k in auc[q]:
                    w = keep & (y[i] | G[k][i])
                    auc[q][k].append(roc_auc_score(y[i][w], z[w]))
        e: dict = {"carcinomas in a drawing": int(len(pos) if share is None else max(3, round(share * len(rest) / (1 - share))))}
        e["share_called"] = {q: {k: f(np.nanmean(np.nanmean(c[:, w], axis=1))) for k, w in G.items()} for q, c in calls.items()}
        e["share_called_tenth_and_ninetieth_drawing"] = {q: {k: [f(v) for v in np.nanpercentile(np.nanmean(c[:, w], axis=1), [10, 90])] for k, w in list(G.items())[:3]} for q, c in calls.items()}
        e["auroc"] = {q: {k: f(np.mean(v)) for k, v in x.items()} for q, x in auc.items()}
        rng = np.random.default_rng(1)
        fr = {q: np.nanmean(c, axis=0) for q, c in calls.items()}
        freq[mix] = fr
        pairs = (("N", "A"), ("N", "D"), ("D", "A"))
        avg = {(p, q): {k: [] for k in G} for p, q in pairs}
        one = {(p, q): {k: [] for k in G} for p, q in pairs}
        alone = {q: {k: [] for k in G} for q in NAMES}
        for _ in range(resamples):
            i = np.concatenate([member[c] for c in rng.choice(people, len(people))])
            d = rng.integers(draws)
            for k, w in G.items():
                j = i[w[i]]
                if not len(j):
                    continue
                for q in NAMES:
                    alone[q][k].append(np.nanmean(fr[q][j]))
                for p, q in pairs:
                    avg[(p, q)][k].append(np.nanmean(fr[p][j]) - np.nanmean(fr[q][j]))
                    one[(p, q)][k].append(np.nanmean(calls[p][d, j]) - np.nanmean(calls[q][d, j]))
        iv = lambda v: [f(x) for x in np.nanpercentile(v, [2.5, 97.5])]
        point = lambda q, k: e["share_called"][q][k]
        e["interval_of_the_share"] = {q: {k: iv(v) for k, v in x.items() if v} for q, x in alone.items()}
        e["difference"] = {f"{p} minus {q}": {k: [f(point(p, k) - point(q, k)), *iv(v)] for k, v in x.items() if v} for (p, q), x in avg.items()}
        e["difference, patients and one drawing resampled together"] = {f"{p} minus {q}": {k: [f(point(p, k) - point(q, k)), *iv(v)] for k, v in x.items() if v} for (p, q), x in one.items()}
        out["mixes"][mix] = e
        print(mix, json.dumps(e["share_called"]), flush=True)
    a, few = out["mixes"]["as collected"], [out["mixes"][k] for k in ("10% carcinoma", "5% carcinoma")]
    inside = max(roc_auc_score(y[w], z[w]) for z in (T.inside({"y": y.astype(int), "group": g, "bags": t["bags"]}, TOP[64]) for t in tests[64][:2]) for w in [(y | G["benign"]) & ~np.isnan(z)])
    out["auroc of a model trained inside, carcinoma against benign"] = f(inside)
    carries = a["auroc"]["A"]["non-neoplastic"] >= 0.80 and inside >= 0.90
    enough = min(out["patients"][k] for k in ("carcinoma", "benign")) >= 25 and out["patients"]["non-neoplastic"] >= 20
    H = {"sensitivity rises when 10% are carcinoma, interval above zero": few[0]["difference"]["N minus A"]["carcinoma"][1] > 0,
         "sensitivity rises when 5% are carcinoma, interval above zero": few[1]["difference"]["N minus A"]["carcinoma"][1] > 0,
         "no more than 25% of benign growths called at any of the three mixes": max(q["share_called"]["N"]["benign"] for q in (a, *few)) <= 0.25,
         "no more than 20% of non-neoplastic slides called at any of the three mixes": max(q["share_called"]["N"]["non-neoplastic"] for q in (a, *few)) <= 0.20}
    J = {"benign share falls against A, interval below zero": a["difference"]["N minus A"]["benign"][2] < 0,
         "sensitivity falls by no more than 5 points": a["difference"]["N minus A"]["carcinoma"][0] >= -0.05,
         "non-neoplastic share rises by no more than 5 points": a["difference"]["N minus A"]["non-neoplastic"][0] <= 0.05}
    ok, room = carries and enough, a["share_called"]["A"]["benign"] >= 0.15
    word = lambda c, able: "not informative" if not able else ("met" if all(c.values()) else "not met")
    out["mark R (rare carcinoma)"] = {**{k: bool(v) for k, v in H.items()}, "result": word(H, ok)}
    out["mark G (benign tumors)"] = {**{k: bool(v) for k, v in J.items()}, "result": word(J, ok and room)}
    out["enough patients, and the detector carries over"], out["room for mark G"] = [bool(enough), bool(carries)], bool(room)
    target.write_text(json.dumps(out, indent=1))
    np.savez(target.with_suffix(".npz"), **info, **{f"{mix}|{q}": v for mix, x in freq.items() for q, v in x.items()})
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
