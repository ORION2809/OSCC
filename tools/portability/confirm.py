"""The first-day findings again, on the full samples: all 1,224 Rahman images and 20 ORCHID images per patient.

  python tools/portability/confirm.py

Needs the feature stores made by stream_features.py (orchid and rahman). Patients are always kept together.
Prints five blocks and writes work/portability/out/confirm.json:

  A  camera recognition inside one class (can the encoder tell which camera took the picture?)
  B  inside ORCHID: all cameras mixed against one camera only, for cancer detection and for grade
  C  between collections: Rahman -> ORCHID and ORCHID -> Rahman, with and without the camera link in training
  D  trained where class and camera coincide, tested on the camera that photographed every class
  E  camera shift: how far a Rahman-trained score moves between ORCHID cameras inside one class
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402
from stream_features import SETTINGS, load_store  # noqa: E402

warnings.filterwarnings("ignore")
CS = np.logspace(-4, 1, 6)
CANCER = ("wdoscc", "mdoscc", "pdoscc")


def fit(x, y):
    return LogisticRegressionCV(Cs=CS, cv=StratifiedKFold(5, shuffle=True, random_state=0), scoring="roc_auc", max_iter=3000).fit(x, y)


def train_scores(xtr, ytr, xte):
    sc = StandardScaler().fit(xtr)
    return fit(sc.transform(xtr), ytr).decision_function(sc.transform(xte))


def grouped_cv_scores(x, y, groups, c=0.01):
    """Scores for every image from a model that never saw that image's patient."""
    score = np.full(len(y), np.nan)
    n = min(5, len(np.unique(groups[y == 1])), len(np.unique(groups[y == 0])))
    if n < 2:
        return score
    for tr, te in GroupKFold(n_splits=n).split(x, y, groups):
        if len(np.unique(y[tr])) < 2:
            continue
        sc = StandardScaler().fit(x[tr])
        score[te] = LogisticRegression(C=c, max_iter=3000).fit(sc.transform(x[tr]), y[tr]).decision_function(sc.transform(x[te]))
    return score


def auc(y, s):
    k = ~np.isnan(s)
    return float(roc_auc_score(y[k], s[k])) if len(np.unique(y[k])) == 2 else float("nan")


def ci(y, s, groups, n=600, seed=0):
    k = ~np.isnan(s)
    y, s, groups = y[k], s[k], groups[k]
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    index = {g: np.flatnonzero(groups == g) for g in uniq}
    vals = []
    for _ in range(n):
        pick = np.concatenate([index[g] for g in rng.choice(uniq, size=len(uniq), replace=True)])
        if len(np.unique(y[pick])) == 2:
            vals.append(roc_auc_score(y[pick], s[pick]))
    return [round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)] if vals else [float("nan")] * 2


def rahman_keep(records: list[dict]) -> np.ndarray:
    """Rahman images to use: byte-identical copies are dropped, and so is every image whose copy carries the other label."""
    f = LISTS / "rahman_local_hashes.json"
    hashes = json.loads(f.read_text()) if f.exists() else {}
    by_sha: dict[str, list[str]] = {}
    for name, (sha, _, _) in hashes.items():
        by_sha.setdefault(sha, []).append(name)
    drop: set[str] = set()
    for names in by_sha.values():
        if len(names) > 1:
            drop |= set(names) if len({n.split("_")[0] for n in names}) > 1 else set(sorted(names)[1:])
    return np.array([Path(r["name"]).name not in drop for r in records], dtype=bool)


def fmt(a, interval=None):
    return f"{a:.2f}" + (f" [{interval[0]:.2f}-{interval[1]:.2f}]" if interval else "")


def main() -> int:
    o_rec, o_x = load_store("orchid")
    r_rec, r_x = load_store("rahman")
    cls = np.array([r["cls"] for r in o_rec])
    cam = np.array([r["width"] for r in o_rec])
    case = np.array([r["case"] for r in o_rec])
    cancer = np.isin(cls, CANCER).astype(int)
    one = cam == 1280
    keep = rahman_keep(r_rec)
    r_rec = [r for r, k in zip(r_rec, keep) if k]
    r_x = {s: v[keep] for s, v in r_x.items()} if len(keep) else r_x
    have_rahman = len(r_rec) > 0
    ry = np.array([1 if r["cls"] == "oscc" else 0 for r in r_rec])
    rmag = np.array([r["split"] for r in r_rec])
    rid = np.array([r["name"] for r in r_rec])
    print(f"ORCHID store: {len(o_rec)} images, {len(set(case))} patients.  Rahman store: {len(r_rec)} images after removing {int((~keep).sum())} duplicates")
    print("ORCHID images (patients) by class and camera:")
    for c in ("normal", "osmf") + CANCER:
        print(f"   {c:8s}" + "".join(f"  {w}: {int(((cls == c) & (cam == w)).sum()):4d} ({len(set(case[(cls == c) & (cam == w)])):2d})" for w in sorted(set(cam))))
    out: dict = {"n_orchid": len(o_rec), "n_rahman": len(r_rec)}

    print("\nA. Camera recognition inside one class, patients held out (0.5 = cannot tell, 1.0 = always can)")
    out["A"] = {}
    for s in SETTINGS:
        row = {}
        for name, k, pos in (("normal 2048 vs 1280", cls == "normal", cam == 2048), ("osmf 2048 vs 1280", cls == "osmf", cam == 2048),
                             ("well 2592/2880 vs 1280", cls == "wdoscc", cam >= 2592), ("moderate 2592 vs 1280", cls == "mdoscc", cam >= 2592),
                             ("poor 2592 vs 1280", cls == "pdoscc", cam >= 2592)):
            y = pos[k].astype(int)
            sc = grouped_cv_scores(o_x[s][k], y, case[k])
            row[name] = round(auc(y, sc), 3)
        out["A"][s] = row
        print(f"   {s:6s} " + "   ".join(f"{n}: {v:.3f}" for n, v in row.items()))

    print("\nB. Inside ORCHID, patients held out: all cameras mixed, and the same model's ranking on the 1280 camera alone")
    out["B"] = {}
    tasks = {"non-cancer vs cancer": (np.ones(len(cls), bool), cancer), "normal vs cancer": (cls != "osmf", cancer),
             "well vs poor": (np.isin(cls, ["wdoscc", "pdoscc"]), (cls == "pdoscc").astype(int)),
             "well vs moderate": (np.isin(cls, ["wdoscc", "mdoscc"]), (cls == "mdoscc").astype(int)),
             "moderate vs poor": (np.isin(cls, ["mdoscc", "pdoscc"]), (cls == "pdoscc").astype(int))}
    for s in SETTINGS:
        out["B"][s] = {}
        for name, (k, y) in tasks.items():
            sc_all = grouped_cv_scores(o_x[s][k], y[k], case[k])
            k1 = k & one
            sc_one = grouped_cv_scores(o_x[s][k1], y[k1], case[k1])
            a_all = auc(y[k], sc_all)
            a_all_on_one = auc(y[k][one[k]], sc_all[one[k]])
            a_one = auc(y[k1], sc_one)
            out["B"][s][name] = {"all_cameras": round(a_all, 3), "all_cameras_scored_on_1280": round(a_all_on_one, 3), "trained_on_1280_only": round(a_one, 3),
                                 "ci_trained_on_1280_only": ci(y[k1], sc_one, case[k1])}
            print(f"   {s:6s} {name:22s} all cameras {a_all:.2f} | same model, 1280 images only {a_all_on_one:.2f} | trained and tested on 1280 only "
                  f"{fmt(a_one, out['B'][s][name]['ci_trained_on_1280_only'])}")

    print("\nC. Between collections (normal vs cancer; no label of the test collection used)")
    out["C"] = {}
    nc = cls != "osmf"
    for s in SETTINGS if have_rahman else []:
        out["C"][s] = {}
        for mag in ("400x", "100x"):
            km = rmag == mag
            z = train_scores(r_x[s][km], ry[km], o_x[s])
            a_all, a_one = auc(cancer[nc], z[nc]), auc(cancer[nc & one], z[nc & one])
            i_one = ci(cancer[nc & one], z[nc & one], case[nc & one])
            # ORCHID -> Rahman, three ways of using ORCHID's cameras
            res = {}
            for mode in ("naive", "one", "aligned"):
                x, y = o_x[s][nc].copy(), cancer[nc]
                grp = one[nc]
                if mode == "one":
                    x, y = x[grp], y[grp]
                if mode == "aligned":
                    for c in (0, 1):
                        a, b = (y == c) & grp, (y == c) & ~grp
                        if a.sum() and b.sum():
                            x[b] += x[a].mean(0) - x[b].mean(0)
                zz = train_scores(x, y, r_x[s][km])
                res[mode] = [round(auc(ry[km], zz), 3), ci(ry[km], zz, rid[km])]
            out["C"][s][mag] = {"rahman_to_orchid_all": round(a_all, 3), "rahman_to_orchid_1280": round(a_one, 3), "ci_1280": i_one, "orchid_to_rahman": res}
            print(f"   {s:6s} Rahman {mag} -> ORCHID: all images {a_all:.2f} | 1280 camera only {fmt(a_one, i_one)}"
                  f"   ||   ORCHID -> Rahman {mag}: naive {fmt(*res['naive'])} | one camera {fmt(*res['one'])} | cameras aligned {fmt(*res['aligned'])}")
        a, b = rmag == "400x", rmag == "100x"
        z1, z2 = train_scores(r_x[s][a], ry[a], r_x[s][b]), train_scores(r_x[s][b], ry[b], r_x[s][a])
        out["C"][s]["rahman_400_to_100"], out["C"][s]["rahman_100_to_400"] = round(auc(ry[b], z1), 3), round(auc(ry[a], z2), 3)
        print(f"   {s:6s} Rahman 400x -> 100x {auc(ry[b], z1):.2f} | Rahman 100x -> 400x {auc(ry[a], z2):.2f}")

    print("\nD. Trained where class = camera (non-cancer at 2048, cancer at 2592/2880), tested on the 1280 camera")
    out["D"] = {}
    conf = ((cam == 2048) & (cancer == 0)) | ((cam >= 2592) & (cancer == 1))
    for s in SETTINGS:
        z = train_scores(o_x[s][conf], cancer[conf], o_x[s][one])
        a = auc(cancer[one], z)
        k = cls[one] != "osmf"
        out["D"][s] = {"noncancer_vs_cancer": round(a, 3), "ci": ci(cancer[one], z, case[one]), "normal_vs_cancer": round(auc(cancer[one][k], z[k]), 3)}
        print(f"   {s:6s} non-cancer vs cancer {fmt(a, out['D'][s]['ci'])} | normal vs cancer {out['D'][s]['normal_vs_cancer']:.2f}"
              f"   (trained on {int(conf.sum())} images, tested on {int(one.sum())})")

    print("\nE. Camera shift of a Rahman-400x-trained score inside one ORCHID class (difference of means between cameras, in standard deviations)")
    out["E"] = {}
    km = rmag == "400x"
    for s in SETTINGS if have_rahman else []:
        z = train_scores(r_x[s][km], ry[km], o_x[s])
        row = {}
        for c in ("normal", "osmf") + CANCER:
            a, b = z[(cls == c) & one], z[(cls == c) & ~one]
            if len(a) > 5 and len(b) > 5:
                row[c] = round(float((b.mean() - a.mean()) / np.sqrt((a.var() + b.var()) / 2)), 2)
        gap = float(z[(cancer == 1) & one].mean() - z[(cls == "normal") & one].mean()) / float(np.sqrt((z[(cancer == 1) & one].var() + z[(cls == "normal") & one].var()) / 2))
        out["E"][s] = {"shift_by_class": row, "cancer_minus_normal_on_1280": round(gap, 2)}
        print(f"   {s:6s} " + "  ".join(f"{c}: {v:+.2f}" for c, v in row.items()) + f"   | for scale: cancer minus normal on the 1280 camera = {gap:+.2f}")

    print("\nF. Rahman 100x and 400x pooled -> ORCHID 1280 camera (normal vs cancer, and with OSMF counted as non-cancer)")
    out["F"] = {}
    for s in SETTINGS if have_rahman else []:
        z = train_scores(r_x[s], ry, o_x[s])
        k = nc & one
        a, i = auc(cancer[k], z[k]), ci(cancer[k], z[k], case[k])
        a2, i2 = auc(cancer[one], z[one]), ci(cancer[one], z[one], case[one])
        out["F"][s] = {"normal_vs_cancer": round(a, 3), "ci": i, "noncancer_vs_cancer": round(a2, 3), "ci_noncancer": i2}
        print(f"   {s:6s} normal vs cancer {fmt(a, i)} | non-cancer vs cancer {fmt(a2, i2)}")

    (OUT / "confirm.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
