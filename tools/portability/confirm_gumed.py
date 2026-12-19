"""The frozen method on the Gdańsk slides, a fourth collection kept aside (docs/portability/CONFIRMATION.md, third plan, part A).

  python tools/portability/gumed_features.py list
  ORALPATH_ENCODERS=uni,phikon python tools/portability/gumed_features.py
  python tools/portability/confirm_gumed.py

Nothing is tuned here: settings, teachers and pass mark are those of confirm_cptac.py. The collection has no slide
labelled normal; its non-cancer slides are of two sorts, and the questions keep them apart:
  primary   non-tumour slides (inflamed tonsils and throat, cysts, reactive lesions) against squamous cell carcinoma
  second    benign tumours (salivary gland, jaw, lining, soft tissue) against squamous cell carcinoma; no teacher
            has seen a benign tumour, and on SinaiU-OMP this is where the method fell short
  third     both sorts of non-cancer slide together against squamous cell carcinoma
Planned read-outs of each question's primary scores: by kind of non-cancer slide (against the cancer slides, and the
share called cancer at the threshold ten non-cancer slides set), and by site of the cancer (mouth, throat, larynx).
Descriptive, in no pass mark: a run that also holds the other malignant tumours (salivary carcinomas, lymphomas and
the rest), to see how many of them the detector calls cancer.
Cases, not slides, are resampled for the intervals and held out for the yardstick.
Writes work/portability/out/confirm_gumed.json.
"""
from __future__ import annotations

import collections
import json
import re
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS, MARGIN, VARIANTS  # noqa: E402
from gumed_features import KIND, load_gumed  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import decision, inside  # noqa: E402

warnings.filterwarnings("ignore")
QUESTIONS = {"non-tumour tissue against squamous cell carcinoma": ("non_tumour",),
             "benign tumours against squamous cell carcinoma": ("benign_tumour",),
             "all non-cancer slides against squamous cell carcinoma": ("non_tumour", "benign_tumour")}
MOUTH = ("FLOOR OF MOUTH", "OTHER AND UNSPECIFIED PARTS OF TONGUE", "OTHER AND UNSPECIFIED PARTS OF MOUTH", "GUM", "PALATE", "LIP")
INFLAMED = ("Chronic tonsillitis", "Chronic diseases of tonsils and adenoids", "Chronic disease of tonsils and adenoids, unspecified", "Acute tonsillitis, unspecified",
            "Chronic pharyngitis", "Acute epiglottitis")
CYSTS = ("Radicular cyst", "Developmental odontogenic cysts", "Mucocele of salivary gland", "Sinus, fistula and cyst of branchial cleft")


def kind(r: dict) -> str:
    d = r["diagnosis"]
    if r["cls"] == "scc":
        return "mouth" if r["organ"] in MOUTH else "larynx" if r["organ"] == "LARYNX" else "throat"
    if r["cls"] == "benign_tumour":
        return KIND.get(d, "other benign tumour")
    if r["cls"] == "non_tumour":
        return "inflamed tonsil or throat" if d in INFLAMED else "cyst" if d in CYSTS else "other non-tumour lesion"
    return "salivary carcinoma" if re.search(r"adenoid cystic|adenocystic|mucoepidermoid|ex pleomorphic|myoepithelial carcinoma|duct|acini|acinar|adenocarcinoma", d, re.I) else \
        "lymphoma or plasmacytoma" if re.search(r"lymphoma|leukemia|burkitt|plasmacytoma", d, re.I) else "other malignant tumour"


def test_sets(stores: dict, idx: list[int], y: np.ndarray) -> list[dict]:
    rec = stores["uni"][0]
    out = []
    for e, s in KEYS:
        r, feats = stores[e]
        pos = {x["id"]: n for n, x in enumerate(r)}
        out.append({"bags": [feats[s][pos[rec[i]["id"]]] for i in idx], "y": y, "group": np.array([rec[i]["case"] for i in idx]),
                    "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["id"] for i in idx])})
    return out


def called_cancer(z: np.ndarray, y: np.ndarray, kinds: np.ndarray, which: list[str], repeats: int = 200) -> dict[str, float]:
    """Share of each kind above the threshold that ten non-cancer slides set (drawn from all non-cancer slides together)."""
    rng, neg, over = np.random.default_rng(0), np.flatnonzero(y == 0), {k: [] for k in which}
    for _ in range(repeats):
        a = rng.choice(neg, size=10, replace=False)
        thr = z[a].mean() + 1.2816 * z[a].std(ddof=1)
        rest = np.setdiff1d(np.arange(len(y)), a)
        for k in which:
            m = kinds[rest] == k
            if m.any():
                over[k].append(float((z[rest][m] > thr).mean()))
    return {k: round(float(np.mean(v)), 3) for k, v in over.items() if v}


def main() -> int:
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    stores = {e: load_gumed(e) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    kinds_all = np.array([kind(r) for r in rec])
    out: dict = {"collection": "gumed", "slides_in_store": len(rec), "teachers": [k for k in views[0] if k not in L.TEST_ONLY], "margin": MARGIN,
                 "slides_by_class": {c: [sum(r["cls"] == c for r in rec), len({r["case"] for r in rec if r["cls"] == c})] for c in ("scc", "benign_tumour", "non_tumour", "other_cancer")}}
    first = next(iter(VARIANTS))
    for q, neg in QUESTIONS.items():
        idx = [i for i, r in enumerate(rec) if r["cls"] in neg or r["cls"] == "scc"]
        y = np.array([1 if rec[i]["cls"] == "scc" else 0 for i in idx])
        tests = test_sets(stores, idx, y)
        g, kinds = tests[0]["group"], kinds_all[idx]
        res: dict = {"slides": [int((y == 0).sum()), int((y == 1).sum())], "cases": [int(len(np.unique(g[y == 0]))), int(len(np.unique(g[y == 1])))]}
        print(f"\n{q}: {res['slides'][0]} slides of {res['cases'][0]} cases not cancer, {res['slides'][1]} slides of {res['cases'][1]} cases cancer")
        for label, ids in VARIANTS.items():
            r = P.run(views[ids[0]], "kept_aside", verbose=False, test=tests[ids[0]], more=[views[i] for i in ids[1:]], more_tests=[tests[i] for i in ids[1:]], keep_scores=True)
            sens, spec = decision(r["_scores"], r["_y"])
            res[label] = {"combined": r["agreement"], "adapted": r["adapted"], "experts_alone": r["single"], "weights": r["weights"],
                          "sensitivity_specificity_ten_slides": [round(sens, 3), round(spec, 3)]}
            print(f"   {label:42s} combined {r['agreement']['auroc']:.3f}, adapted {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}], "
                  f"sensitivity {sens:.2f} / specificity {spec:.2f}")
            if label != first:
                continue
            z = r["_scores"]
            res["by_kind_of_non_cancer_slide"], res["by_site_of_the_cancer"] = {}, {}
            share = called_cancer(z, y, kinds, sorted(set(kinds[y == 0])))
            for k in sorted(set(kinds[y == 0])):
                m = (kinds == k) | (y == 1)
                a, ci = L.auc_ci(y[m], z[m], g[m])
                res["by_kind_of_non_cancer_slide"][k] = {"slides": int((kinds == k).sum()), "cases": int(len(np.unique(g[kinds == k]))),
                                                        "auroc_against_cancer": [round(a, 3), [round(v, 3) for v in ci]], "share_called_cancer": share.get(k)}
                print(f"      {k:28s} {int((kinds == k).sum()):3d} slides: against cancer {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}], called cancer {share.get(k, float('nan')):.2f}")
            for k in ("mouth", "throat", "larynx"):
                m = (kinds == k) | (y == 0)
                if (kinds == k).sum() < 3:
                    continue
                a, ci = L.auc_ci(y[m], z[m], g[m])
                res["by_site_of_the_cancer"][k] = {"slides": int((kinds == k).sum()), "cases": int(len(np.unique(g[kinds == k]))), "auroc_against_non_cancer": [round(a, 3), [round(v, 3) for v in ci]]}
                print(f"      cancer of the {k:7s} {int((kinds == k).sum()):3d} slides: against the non-cancer slides {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
            # The scan scale differs from slide to slide and could differ between the classes: the same scores within the most common one.
            mpp = np.array([round(float(rec[i]["mpp"]), 2) for i in idx])
            common = collections.Counter(mpp.tolist()).most_common(1)[0][0]
            res["scan_scale"] = {"slides_by_scale_not_cancer_cancer": {f"{v:.2f}": [int(((mpp == v) & (y == 0)).sum()), int(((mpp == v) & (y == 1)).sum())] for v in sorted(set(mpp.tolist()))}}
            m = mpp == common
            if (y[m] == 0).sum() >= 5 and (y[m] == 1).sum() >= 5:
                a, ci = L.auc_ci(y[m], z[m], g[m])
                res["scan_scale"]["within_the_most_common"] = {"um_per_pixel": common, "slides": [int((y[m] == 0).sum()), int((y[m] == 1).sum())], "auroc": [round(a, 3), [round(v, 3) for v in ci]]}
                print(f"      within the slides scanned at {common:.2f} um per pixel ({int((y[m] == 0).sum())} / {int((y[m] == 1).sum())}): {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
        yard = {}
        for (e, s), t in zip(KEYS[:2], tests[:2]):
            a, ci = inside(t)
            yard[s] = [round(a, 3), [round(v, 3) for v in ci]]
            print(f"   trained inside ({e}, {s}): {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
        bar = max(v[0] for v in yard.values())
        got = res[first]["adapted"]["auroc"]
        res["inside"], res["passed"] = yard, bool(got >= bar - MARGIN)
        print(f"   within {MARGIN} of {bar:.3f}? primary {got:.3f}: {'yes' if res['passed'] else 'no'}")
        out[q] = res
    # Descriptive: the same setting on every slide, the other malignant tumours included. They are carried as "cancer"
    # only so that the run accepts them; no label enters the method, and no figure below is a pass mark.
    idx = list(range(len(rec)))
    y = np.array([0 if r["cls"] in ("non_tumour", "benign_tumour") else 1 for r in rec])
    tests = test_sets(stores, idx, y)
    ids = VARIANTS[first]
    r = P.run(views[ids[0]], "kept_aside", verbose=False, test=tests[ids[0]], more=[views[i] for i in ids[1:]], more_tests=[tests[i] for i in ids[1:]], keep_scores=True)
    z, g = r["_scores"], tests[0]["group"]
    which = ["mouth", "throat", "larynx", "salivary carcinoma", "lymphoma or plasmacytoma", "other malignant tumour"]
    share = called_cancer(z, y, kinds_all, which)
    out["descriptive: every slide, other malignant tumours included"] = {}
    print("\ndescriptive, every slide in one run:")
    for k in which:
        m = (kinds_all == k) | (y == 0)
        if (kinds_all == k).sum() < 3:
            continue
        a, ci = L.auc_ci(y[m], z[m], g[m])
        out["descriptive: every slide, other malignant tumours included"][k] = {"slides": int((kinds_all == k).sum()), "auroc_against_non_cancer": [round(a, 3), [round(v, 3) for v in ci]],
                                                                               "share_called_cancer": share.get(k)}
        print(f"      {k:26s} {int((kinds_all == k).sum()):3d} slides: against the non-cancer slides {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}], called cancer {share.get(k, float('nan')):.2f}")
    (OUT / "confirm_gumed.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
