"""The grading confirmation: tumour grade carried to a collection that played no part (CPTAC-HNSCC).

  python tools/portability/confirm_grade_cptac.py            # the run that counts; once
  python tools/portability/confirm_grade_cptac.py dry        # mechanics only: CPTAC's grades are shuffled, nothing is written

The plan is the section "Tumour grade: a second plan" of docs/portability/CONFIRMATION.md, committed before any
three-lab grading result existed. This script follows it:

  choice        among UNI experts at 0.40, at 0.57 and at both, the candidate with the highest mean by-patient
                AUROC over ORCHID's clean camera, TCGA and Multi-OSCC held out in turn. Read from
                work/portability/out/grading_scales.json, which `grading.py` writes; CPTAC plays no part in it
  confirmation  poorly against well differentiated, on CPTAC's tumour slides whose patients are graded G1 or G3
                (lists/cptac_hnscc_clinical.json), with the three labs as teachers and no label from CPTAC.
                By patient (mean of the patient's slides). The other two candidates are printed beside it
  yardstick     the same recipe trained inside CPTAC, whole patients held out, at each scale
  mark          support if the chosen candidate's by-patient AUROC is 0.70 or more and its interval excludes 0.5
After the planned figures, an analysis added after the run: in CPTAC grade and tumour site go together (most poorly
differentiated tumours are of the larynx, most well differentiated ones of the mouth), so the chosen candidate's
scores are also read inside each site, and for whether they follow the site among patients of one grade.
Writes work/portability/out/confirm_grade_cptac.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from cptac_features import load_cptac  # noqa: E402
from grading import UM, collections, ends  # noqa: E402
from paths import LISTS, OUT  # noqa: E402
from patient_level import report  # noqa: E402
from scoreboard import inside_scores  # noqa: E402

warnings.filterwarnings("ignore")
CANDIDATES = {"0.40": ["nd16"], "0.57": ["nd11"], "0.40 + 0.57": ["nd16", "nd11"]}
LABS = ("orchid_clean", "tcga", "multioscc")
MARK = 0.70
MOUTH = ("tongue, nos", "floor of mouth", "lip", "gum", "cheek mucosa", "palate", "mouth", "overlapping lesion of lip, oral cavity and pharynx")  # as in confirm_cptac.py


def choice() -> tuple[str, dict[str, float]]:
    """The candidate fixed by the three labs, and every candidate's mean by-patient AUROC there."""
    r = json.loads((OUT / "grading_scales.json").read_text())
    means = {}
    for tag in CANDIDATES:
        if tag not in r or any(lab not in r[tag] for lab in LABS):
            raise SystemExit(f"grading_scales.json has no three-lab result at {tag}: run grading.py first")
        means[tag] = float(np.mean([r[tag][lab]["adapted"]["by_patient"][0] for lab in LABS]))
    return max(means, key=means.get), means


def cptac(scale: str, shuffle: bool = False) -> dict:
    rec, feats = load_cptac("uni")
    grade = {k: v.get("grade") for k, v in json.loads((LISTS / "cptac_hnscc_clinical.json").read_text()).items()}
    if shuffle:  # a dry run: the same patients, their grades dealt out at random
        people = sorted(p for p, g in grade.items() if g in ("G1", "G3"))
        dealt = np.random.default_rng(0).permutation([grade[p] for p in people])
        grade = dict(zip(people, dealt))
    idx = [i for i, r in enumerate(rec) if r["cls"] == "tumour" and grade.get(r["patient"]) in ("G1", "G3")]
    return {"bags": [feats[scale][i] for i in idx], "y": np.array([1 if grade[rec[i]["patient"]] == "G3" else 0 for i in idx]),
            "group": np.array([rec[i]["patient"] for i in idx]), "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["series"] for i in idx])}


def main() -> int:
    dry = sys.argv[1:] == ["dry"]
    chosen, means = choice()
    print("three labs held out in turn, mean by-patient AUROC: " + ", ".join(f"{t} {m:.3f}" for t, m in means.items()) + f"  ->  chosen: {chosen}")
    L.LAB["cptac"] = "cptac"
    out: dict = {"choice": {"chosen": chosen, "mean_by_patient_three_labs": {t: round(m, 3) for t, m in means.items()}}, "mark": MARK, "candidates": {}}
    for tag, scales in CANDIDATES.items():
        views = L.align([{name: ends(c) for name, c in collections(sc).items() if name in LABS} for sc in scales])
        for name in views[0]:
            L.LAB[name] = name
        tests = [v["cptac"] for v in L.align([{"cptac": cptac(sc, dry)} for sc in scales])]
        r = P.run(views[0], "cptac", verbose=False, test=tests[0], more=views[1:], more_tests=tests[1:], keep_scores=True)
        rep = report(r["_scores"], r["_y"], r["_groups"])
        out["candidates"][tag] = {"teachers": list(views[0]), "experts_alone": r["single"], "weights": r["weights"], "combined": r["agreement"], "adapted": rep}
        if tag == chosen:
            kept = (r["_scores"], r["_y"], r["_groups"])
        print(f"   {'CHOSEN ' if tag == chosen else '       '}UNI at {tag:11s} experts alone: " + ", ".join(f"{s} {a:.2f}" for s, a in r["single"].items())
              + f" | combined {r['agreement']['auroc']:.2f} | adapted by slide {rep['by_picture'][0]:.2f} [{rep['by_picture'][1][0]:.2f}-{rep['by_picture'][1][1]:.2f}]"
              f" ({rep['pictures'][0]}/{rep['pictures'][1]}), by patient {rep['by_patient'][0]:.2f} [{rep['by_patient'][1][0]:.2f}-{rep['by_patient'][1][1]:.2f}]"
              f" ({rep['patients'][0]}/{rep['patients'][1]})", flush=True)
    out["inside"] = {}
    for sc in ("nd16", "nd11"):
        c = cptac(sc, dry)
        rep = report(inside_scores(c), c["y"], c["group"])
        out["inside"][UM[sc]] = rep
        print(f"   trained inside CPTAC at {UM[sc]}: by slide {rep['by_picture'][0]:.2f} [{rep['by_picture'][1][0]:.2f}-{rep['by_picture'][1][1]:.2f}],"
              f" by patient {rep['by_patient'][0]:.2f} [{rep['by_patient'][1][0]:.2f}-{rep['by_patient'][1][1]:.2f}]")
    got, ci = out["candidates"][chosen]["adapted"]["by_patient"]
    out["supported"] = bool(got >= MARK and ci[0] > 0.5)
    print(f"   mark: by patient {MARK} or more and interval above 0.5; chosen ({chosen}) {got:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]: {'SUPPORTED' if out['supported'] else 'NOT SUPPORTED'}")
    # Added after the run, not part of the plan. Grade and site are tied in CPTAC, so a score that only told larynx
    # from mouth would also look like a grade score. Patient scores (mean of the patient's slides) of the chosen
    # candidate: poorly against well inside each site, and larynx against mouth among patients of one grade.
    z, y, g = kept
    people = np.unique(g)
    zp, yp = np.array([z[g == p].mean() for p in people]), np.array([y[g == p][0] for p in people])
    site = {k: (v.get("site") or "").lower() for k, v in json.loads((LISTS / "cptac_hnscc_clinical.json").read_text()).items()}
    kind = np.array(["larynx" if site.get(p, "").startswith("larynx") else "mouth" if site.get(p, "").startswith(MOUTH) else "other" for p in people])
    extra: dict = {"patients_by_site_well_poorly": {k: [int(((kind == k) & (yp == 0)).sum()), int(((kind == k) & (yp == 1)).sum())] for k in ("mouth", "larynx", "other")}}
    print("   extra, patients by site (well / poorly): " + ", ".join(f"{k} {v[0]} / {v[1]}" for k, v in extra["patients_by_site_well_poorly"].items()))
    for k in ("mouth", "larynx"):
        m = kind == k
        if min((yp[m] == 0).sum(), (yp[m] == 1).sum()) >= 2:
            a, ci = L.auc_ci(yp[m], zp[m], people[m])
            extra[f"poorly_against_well_inside_{k}"] = [round(a, 3), [round(v, 3) for v in ci]]
            print(f"   extra, poorly against well among patients with a tumour of the {k}: {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
    for name, val in (("well", 0), ("poorly", 1)):
        m = (yp == val) & (kind != "other")
        lar = (kind[m] == "larynx").astype(int)
        if min(lar.sum(), (1 - lar).sum()) >= 2:
            a, ci = L.auc_ci(lar, zp[m], people[m])
            extra[f"larynx_against_mouth_among_{name}"] = [round(a, 3), [round(v, 3) for v in ci]]
            print(f"   extra, does the score follow the site? larynx against mouth among {name} differentiated: {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
    out["extra_not_in_the_plan"] = extra
    if dry:
        print("   dry run: CPTAC's grades were shuffled, so these figures mean nothing; nothing written")
    else:
        (OUT / "confirm_grade_cptac.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
