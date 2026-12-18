"""The confirmation: the frozen method on a collection that played no part in building it (CPTAC-HNSCC).

  python tools/portability/confirm_cptac.py

What is frozen, and the pass mark, are written in docs/portability/CONFIRMATION.md, committed before this
script was first run. Nothing here is tuned on CPTAC: its labels are used only to score.

Teachers: every other collection (Rahman 100x and 400x, ORCHID's clean camera, TCGA, NDB-UFES fine and coarse,
Alexandria 400x, OCDC), second draw of ORCHID and TCGA (the one that has both encoders).
  primary      UNI and Phikon-v2 experts at 0.40 and 0.57 um per pixel, combined by agreement, then adapted
  secondary    UNI at both scales; UNI at 0.40 alone (the setting before the scale comparison)
  yardstick    the same recipe trained inside CPTAC, whole patients held out, at each scale (the higher counts)
  decision     sensitivity and specificity when ten of CPTAC's normal slides set the threshold
After the planned figures, two analyses added after the run: the same with the TCGA teacher taken away and with
only the microscope-camera collections as teachers; and the planned scores read by tumour site (mouth, larynx).
Writes work/portability/out/confirm_cptac.json.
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
from paths import LISTS, OUT  # noqa: E402
from scoreboard import decision, inside  # noqa: E402

warnings.filterwarnings("ignore")
KEYS = [("uni", "nd16"), ("uni", "nd11"), ("phikon", "nd16"), ("phikon", "nd11")]
VARIANTS = {"primary: UNI + Phikon-v2, 0.40 and 0.57": [0, 1, 2, 3], "UNI, 0.40 and 0.57": [0, 1], "UNI, 0.40 (earlier setting)": [0]}
MARGIN = 0.03


def cptac(encoder: str, scale: str) -> dict:
    rec, feats = load_cptac(encoder)
    return {"bags": feats[scale], "y": np.array([1 if r["cls"] == "tumour" else 0 for r in rec]), "group": np.array([r["patient"] for r in rec]),
            "stratum": np.array(["one"] * len(rec)), "id": np.array([r["series"] for r in rec])}


def main() -> int:
    L.LAB["cptac"] = "cptac"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    tests = [v["cptac"] for v in L.align([{"cptac": cptac(e, s)} for e, s in KEYS])]
    y = tests[0]["y"]
    out: dict = {"slides": [int((y == 0).sum()), int((y == 1).sum())], "patients": int(len(np.unique(tests[0]["group"]))), "teachers": [k for k in views[0] if k not in L.TEST_ONLY]}
    print(f"CPTAC-HNSCC: {out['slides'][0]} normal and {out['slides'][1]} tumour slides of {out['patients']} patients; teachers: {', '.join(out['teachers'])}")
    for name, ids in VARIANTS.items():
        r = P.run(views[ids[0]], "cptac", verbose=False, test=tests[ids[0]], more=[views[i] for i in ids[1:]], more_tests=[tests[i] for i in ids[1:]], keep_scores=True)
        sens, spec = decision(r["_scores"], r["_y"])
        out[name] = {"combined": r["agreement"], "adapted": r["adapted"], "experts_alone": r["single"], "weights": r["weights"],
                     "sensitivity_specificity_ten_slides": [round(sens, 3), round(spec, 3)]}
        print(f"   {name:42s} combined {r['agreement']['auroc']:.3f}, adapted {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}], "
              f"sensitivity {sens:.2f} / specificity {spec:.2f}")
    yard = {}
    for (e, s), t in zip(KEYS[:2], tests[:2]):
        a, ci = inside(t)
        yard[s] = [round(a, 3), [round(v, 3) for v in ci]]
        print(f"   trained inside CPTAC ({e}, {s}): {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
    bar = max(v[0] for v in yard.values())
    got = out[next(iter(VARIANTS))]["adapted"]["auroc"]
    out["inside"], out["margin"], out["passed"] = yard, MARGIN, bool(got >= bar - MARGIN)
    print(f"   pass mark: within {MARGIN} of {bar:.3f}; primary {got:.3f}: {'PASSED' if out['passed'] else 'NOT PASSED'}")
    # Added after the run, not part of the plan: how much rests on TCGA, the one teacher made of scanned slides
    # of the same kind. The frozen setting again, with teachers taken away.
    out["extra_not_in_the_plan"] = {}
    for name, drop in (("without the TCGA teacher", ("tcga",)), ("microscope-camera teachers only (no TCGA, no OCDC)", ("tcga", "ocdc"))):
        vs = [{k: v for k, v in view.items() if k not in drop} for view in views]
        r = P.run(vs[0], "cptac", verbose=False, test=tests[0], more=vs[1:], more_tests=tests[1:], keep_scores=True)
        sens, spec = decision(r["_scores"], r["_y"])
        out["extra_not_in_the_plan"][name] = {"combined": r["agreement"], "adapted": r["adapted"], "sensitivity_specificity_ten_slides": [round(sens, 3), round(spec, 3)]}
        print(f"   extra, {name}: combined {r['agreement']['auroc']:.3f}, adapted {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}], "
              f"sensitivity {sens:.2f} / specificity {spec:.2f}")
    # Also added after the run: the planned scores read by tumour site. About half of CPTAC's head-and-neck
    # patients have a tumour of the larynx; the project is about the mouth. Sites are from the GDC's clinical data
    # (lists/cptac_hnscc_clinical.json); a patient's normal slides are counted with that patient's site.
    clinical = LISTS / "cptac_hnscc_clinical.json"
    if clinical.exists():
        site = {k: (v.get("site") or "") for k, v in json.loads(clinical.read_text()).items()}
        mouth = ("tongue, nos", "floor of mouth", "lip", "gum", "cheek mucosa", "palate", "mouth", "overlapping lesion of lip, oral cavity and pharynx")
        g = tests[0]["group"]
        kind = np.array(["mouth" if site.get(p, "").lower().startswith(mouth) else "larynx" if site.get(p, "").lower().startswith("larynx") else "other" for p in g])
        ids = VARIANTS[next(iter(VARIANTS))]
        r = P.run(views[ids[0]], "cptac", verbose=False, test=tests[ids[0]], more=[views[i] for i in ids[1:]], more_tests=[tests[i] for i in ids[1:]], keep_scores=True)
        for name in ("mouth", "larynx"):
            k = kind == name
            a, ci = L.auc_ci(r["_y"][k], r["_scores"][k], g[k])
            out["extra_not_in_the_plan"][f"patients with a tumour of the {name}"] = {"slides": [int((r["_y"][k] == 0).sum()), int((r["_y"][k] == 1).sum())], "patients": int(len(np.unique(g[k]))),
                                                                                    "adapted": {"auroc": round(a, 3), "ci": [round(v, 3) for v in ci]}}
            print(f"   extra, patients with a tumour of the {name}: {int((r['_y'][k] == 0).sum())} normal and {int((r['_y'][k] == 1).sum())} tumour slides, {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
    (OUT / "confirm_cptac.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
