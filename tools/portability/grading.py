"""Stage 6, first pass: does tumour grade carry over between labs?

  python tools/portability/grading.py

Poorly against well differentiated carcinoma (the two ends of the scale). Labs with a grade for every tumour:
  orchid_clean  ORCHID, clean camera only (36 well, 32 moderate, 11 poor patients)
  tcga       TCGA frozen tumour slides, grade from the GDC clinical data (G1, G2, G3)
  multioscc  Multi-OSCC, tumour differentiation 0 / 1 / 2 (450 well, 692 moderate, 183 poor patients), once streamed
Reported per lab: trained inside it (patients held out), each other lab's classifier alone, and the method of
portable.py (other labs' classifiers combined by agreement, then adapted); by picture, and by patient (mean of the
patient's pictures), since the grade is the patient's. Writes work/portability/out/grading.json.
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


def collections() -> dict[str, dict]:
    """name -> bags, grade (0 well, 1 moderate, 2 poor), patient."""
    from stream_features import load_store, store_dir
    from tcga_features import load_tcga
    out: dict[str, dict] = {}
    bags, grade, group = [], [], []
    for store in ("orchid", "orchid2"):
        preset = "standard" if (store_dir(store, "standard") / "index.json").exists() else "std"
        if not (store_dir(store, preset) / "index.json").exists():
            continue
        rec, f = load_store(store, pooled=False, preset=preset)
        for i, r in enumerate(rec):
            if r["width"] == 1280 and r["cls"] in ("wdoscc", "mdoscc", "pdoscc"):
                bags.append(f["nd16"][i])
                grade.append({"wdoscc": 0, "mdoscc": 1, "pdoscc": 2}[r["cls"]])
                group.append(r["case"])
    out["orchid_clean"] = {"bags": bags, "grade": np.array(grade), "group": np.array(group)}
    g = tcga_grades()
    bags, grade, group = [], [], []
    for draw in (1, 2):
        rec, std, _ = load_tcga(draw)
        for r, b in zip(rec, std):
            if r["cls"] == "tumour" and g.get(r["patient"]) in ("G1", "G2", "G3"):
                bags.append(b)
                grade.append({"G1": 0, "G2": 1, "G3": 2}[g[r["patient"]]])
                group.append(r["patient"])
    out["tcga"] = {"bags": bags, "grade": np.array(grade), "group": np.array(group)}
    if (store_dir("multioscc", "std") / "index.json").exists():
        rec, f = load_store("multioscc", pooled=False, preset="std")
        out["multioscc"] = {"bags": [f["nd16"][i] for i in range(len(rec))], "grade": np.array([r["TD"] for r in rec]), "group": np.array([r["case"] for r in rec])}
    return out


def ends(c: dict) -> dict:
    k = c["grade"] != 1
    return {"bags": [b for b, kk in zip(c["bags"], k) if kk], "y": (c["grade"][k] == 2).astype(int), "group": c["group"][k], "stratum": np.array(["one"] * int(k.sum()))}


def main() -> int:
    cols = collections()
    for name, c in cols.items():
        print(f"{name}: " + ", ".join(f"{int((c['grade'] == g).sum())} {label} ({len(set(c['group'][c['grade'] == g]))} patients)" for g, label in ((0, "well"), (1, "moderate"), (2, "poor"))))
    binary = {name: ends(c) for name, c in cols.items()}
    for name in binary:
        L.LAB[name] = name
    out: dict = {}
    print("\npoorly against well differentiated")
    for tgt in binary:
        c = binary[tgt]
        r_in = report(inside_scores(c), c["y"], c["group"])
        r = P.run(binary, tgt, verbose=False, keep_scores=True)
        r_out = report(r["_scores"], r["_y"], r["_groups"])
        out[tgt] = {"inside": r_in, "experts_alone": r["single"], "weights": r["weights"], "combined": r["agreement"], "adapted": r_out}
        print(f"   {tgt:12s} other labs alone: " + ", ".join(f"{s} {a:.2f}" for s, a in r["single"].items()) + f" | combined {r['agreement']['auroc']:.2f}")
        for tag, v in (("trained inside", r_in), ("held out, adapted", r_out)):
            print(f"      {tag:18s} by picture {v['by_picture'][0]:.2f} [{v['by_picture'][1][0]:.2f}-{v['by_picture'][1][1]:.2f}] ({v['pictures'][0]}/{v['pictures'][1]})"
                  f"   by patient {v['by_patient'][0]:.2f} [{v['by_patient'][1][0]:.2f}-{v['by_patient'][1][1]:.2f}] ({v['patients'][0]}/{v['patients'][1]})")
    (OUT / "grading.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
