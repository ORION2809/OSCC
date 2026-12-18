"""Stage 6: does tumour grade carry over between labs, and at which scale?

  python tools/portability/grading.py                      # every scale and pair of scales that has features
  python tools/portability/grading.py nd16                 # one setting: the first pass (0.40 um per pixel alone)
  python tools/portability/grading.py nd16,nd11            # experts at two scales side by side

Poorly against well differentiated carcinoma (the two ends of the scale). Labs with a grade for every tumour:
  orchid_clean  ORCHID, clean camera only (36 well, 32 moderate, 11 poor patients). Its pictures are smaller than
                one tile from 0.57 um per pixel on, so it has no features at 0.80
  tcga          TCGA frozen tumour slides, grade from the GDC clinical data (G1, G2, G3)
  multioscc     Multi-OSCC, tumour differentiation 0 / 1 / 2 (450 well, 692 moderate, 183 poor patients)
Scales: nd16 about 0.40 um per pixel, nd11 about 0.57, nd8 about 0.80. Only labs and pictures present at every scale
of a setting are used. Reported per lab and setting: trained inside it (patients held out, at the setting's first
scale), each other lab's classifier alone, and the method of portable.py (other labs' classifiers combined by
agreement, then adapted); by picture, and by patient (mean of the patient's pictures), since the grade is the
patient's. Writes work/portability/out/grading.json (first pass, nd16) and grading_scales.json (all settings).
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from paths import LISTS, OUT  # noqa: E402
from patient_level import report  # noqa: E402
from scoreboard import inside_scores  # noqa: E402

warnings.filterwarnings("ignore")


def tcga_grades() -> dict[str, str]:
    f = LISTS / "tcga_hnsc_grades.json"
    if not f.exists():
        flt = {"op": "in", "content": {"field": "project.project_id", "value": ["TCGA-HNSC"]}}
        r = requests.post("https://api.gdc.cancer.gov/cases", json={"filters": flt, "fields": "submitter_id,diagnoses.tumor_grade", "size": 1000, "format": "JSON"}, timeout=120)
        f.write_text(json.dumps({h["submitter_id"]: (h.get("diagnoses") or [{}])[0].get("tumor_grade") for h in r.json()["data"]["hits"]}))
    return json.loads(f.read_text())


UM = {"nd16": "0.40", "nd11": "0.57", "nd8": "0.80"}


def collections(scale: str = "nd16") -> dict[str, dict]:
    """name -> bags at one scale, grade (0 well, 1 moderate, 2 poor), patient, picture id."""
    from tcga_features import load_tcga, store_path
    out: dict[str, dict] = {}
    bags, grade, group, ids = [], [], [], []
    for draw in (1, 2):
        rec, f = L.tiles_of(L.orchid_store(draw), "uni", scale)
        for i, r in enumerate(rec):
            if r["width"] == 1280 and r["cls"] in ("wdoscc", "mdoscc", "pdoscc"):
                bags.append(f[i])
                grade.append({"wdoscc": 0, "mdoscc": 1, "pdoscc": 2}[r["cls"]])
                group.append(r["case"])
                ids.append(r["name"])
    if bags and scale != "nd8":
        out["orchid_clean"] = {"bags": bags, "grade": np.array(grade), "group": np.array(group), "id": np.array(ids)}
    g = tcga_grades()
    bags, grade, group, ids = [], [], [], []
    for draw in (1, 2):
        if not (store_path(draw, "uni", L.TCGA_TAG[scale]) / "index.json").exists():
            continue
        rec, std, _ = load_tcga(draw, "uni", L.TCGA_TAG[scale])
        for r, b in zip(rec, std):
            if r["cls"] == "tumour" and g.get(r["patient"]) in ("G1", "G2", "G3"):
                bags.append(b)
                grade.append({"G1": 0, "G2": 1, "G3": 2}[g[r["patient"]]])
                group.append(r["patient"])
                ids.append(r["file_id"])
    if bags:
        out["tcga"] = {"bags": bags, "grade": np.array(grade), "group": np.array(group), "id": np.array(ids)}
    rec, f = L.tiles_of("multioscc", "uni", scale)
    if rec:
        out["multioscc"] = {"bags": list(f), "grade": np.array([r["TD"] for r in rec]), "group": np.array([r["case"] for r in rec]), "id": np.array([r["name"] for r in rec])}
    return out


def ends(c: dict) -> dict:
    k = c["grade"] != 1
    return {"bags": [b for b, kk in zip(c["bags"], k) if kk], "y": (c["grade"][k] == 2).astype(int), "group": c["group"][k], "stratum": np.array(["one"] * int(k.sum())),
            "id": c["id"][k]}


def one_setting(scales: list[str], verbose: bool = True) -> dict:
    """Every lab held out in turn, with experts at each scale of `scales` side by side."""
    views = L.align([{name: ends(c) for name, c in collections(sc).items()} for sc in scales])
    for name in views[0]:
        L.LAB[name] = name
    out: dict = {}
    if len(views[0]) < 2:
        return out
    for tgt in views[0]:
        c = views[0][tgt]
        r_in = report(inside_scores(c), c["y"], c["group"])
        r = P.run(views[0], tgt, verbose=False, more=views[1:], keep_scores=True)
        r_out = report(r["_scores"], r["_y"], r["_groups"])
        out[tgt] = {"inside": r_in, "experts_alone": r["single"], "weights": r["weights"], "combined": r["agreement"], "adapted": r_out}
        if verbose:
            print(f"   {tgt:12s} other labs alone: " + ", ".join(f"{s} {a:.2f}" for s, a in r["single"].items()) + f" | combined {r['agreement']['auroc']:.2f}")
            for tag, v in (("trained inside", r_in), ("held out, adapted", r_out)):
                print(f"      {tag:18s} by picture {v['by_picture'][0]:.2f} [{v['by_picture'][1][0]:.2f}-{v['by_picture'][1][1]:.2f}] ({v['pictures'][0]}/{v['pictures'][1]})"
                      f"   by patient {v['by_patient'][0]:.2f} [{v['by_patient'][1][0]:.2f}-{v['by_patient'][1][1]:.2f}] ({v['patients'][0]}/{v['patients'][1]})", flush=True)
    return out


def main() -> int:
    if len(sys.argv) > 1:
        settings = [sys.argv[1].split(",")]
    else:
        have = [sc for sc in UM if len(collections(sc)) >= 2]
        settings = [[sc] for sc in have] + [[a, b] for i, a in enumerate(have) for b in have[i + 1:]] + ([have] if len(have) > 2 else [])
    for name, c in collections("nd16").items():
        print(f"{name}: " + ", ".join(f"{int((c['grade'] == g).sum())} {label} ({len(set(c['group'][c['grade'] == g]))} patients)" for g, label in ((0, "well"), (1, "moderate"), (2, "poor"))))
    every: dict = {}
    for scales in settings:
        tag = " + ".join(UM[sc] for sc in scales)
        print(f"\npoorly against well differentiated, experts at {tag} um per pixel")
        every[tag] = one_setting(scales)
        if scales == ["nd16"]:
            (OUT / "grading.json").write_text(json.dumps(every[tag], indent=1))
    if len(settings) > 1:
        labs = sorted({t for r in every.values() for t in r})
        print("\nby patient, held out (trained inside):")
        for tag, r in every.items():
            print(f"   {tag:20s} " + "   ".join(f"{t} {r[t]['adapted']['by_patient'][0]:.2f} ({r[t]['inside']['by_patient'][0]:.2f})" if t in r else f"{t} n/a" for t in labs))
        (OUT / "grading_scales.json").write_text(json.dumps(every, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
