"""Checks of new_lab.py: does the one-command tool give the method's own figures?

  python tools/portability/new_lab_check.py scores
      The scoring path alone, on the stored features of CPTAC-HNSCC (a collection kept aside until 19 December; no
      picture is needed). The tool's "frozen" score must equal, slide for slide, the score of the frozen method as
      confirm_cptac.py computes it. Ten normal slides drawn at random stand for the pictures a lab hands over.
  python tools/portability/new_lab_check.py evaluate <the tool's output folder> --cancer '<regex>' [--leave-out '<regex>']
                                                    [--kind '<regex with one group>'] [--name <name of this run>]
      After a run of new_lab.py on a folder whose answers are known to us but were not given to the tool: AUROC of
      the three scores and what each would flag at the tool's threshold, on the pictures that were not handed over
      as known non-cancer. --cancer: a regular expression that matches the file paths of the cancer pictures;
      --leave-out: pictures to leave out of the figures (the tool still scored them); --kind: a regular expression
      whose first group names the kind of a picture, for the share flagged by kind.

Neither check tunes anything. Writes work/portability/out/new_lab_check_<mode>.json.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import new_lab as N  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")


def check_scores() -> int:
    import portable as P
    from confirm_cptac import KEYS, cptac
    assert KEYS == N.KEYS
    L.LAB["cptac"] = "cptac"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    tests = [v["cptac"] for v in L.align([{"cptac": cptac(e, s)} for e, s in KEYS])]
    y, g = tests[0]["y"], tests[0]["group"]
    ref = P.run(views[0], "cptac", verbose=False, test=tests[0], more=views[1:], more_tests=tests[1:], keep_scores=True)
    normals = np.sort(np.random.default_rng(0).choice(np.flatnonzero(y == 0), size=10, replace=False))
    s = N.score({k: t["bags"] for k, t in zip(KEYS, tests)}, g, normals)
    gap = float(np.abs(s["frozen"] - ref["_scores"]).max())
    rest = np.setdiff1d(np.arange(len(y)), normals)
    out: dict = {"collection": "CPTAC-HNSCC", "slides": [int((y == 0).sum()), int((y == 1).sum())], "largest_difference_between_the_tool_and_the_frozen_method": gap,
                 "frozen_method_auroc_as_confirmed": ref["adapted"]["auroc"], "known_non_cancer_slides_handed_over": 10}
    print(f"CPTAC-HNSCC, {out['slides'][0]} normal and {out['slides'][1]} tumour slides")
    print(f"   largest difference between the tool's frozen score and the frozen method's, slide for slide: {gap:.2e}")
    for m in N.METHODS:
        thr = N.threshold(s[m], normals)
        flag = s[m][rest] > thr
        row = {"auroc_all_slides": round(float(roc_auc_score(y, s[m])), 3), "auroc_without_the_ten": round(float(roc_auc_score(y[rest], s[m][rest])), 3),
               "sensitivity": round(float(flag[y[rest] == 1].mean()), 3), "specificity": round(float(1 - flag[y[rest] == 0].mean()), 3)}
        out[m] = row
        print(f"   {m:12s} AUROC {row['auroc_all_slides']:.3f} (without the ten slides handed over {row['auroc_without_the_ten']:.3f}); at the tool's threshold: "
              f"sensitivity {row['sensitivity']:.2f}, specificity {row['specificity']:.2f}")
    out["self_teaching_version2"] = s["self_teaching"]
    out["passed"] = bool(gap < 1e-9 and out["frozen"]["auroc_all_slides"] == ref["adapted"]["auroc"])
    print("   " + ("PASSED: the tool computes the frozen method" if out["passed"] else "NOT PASSED"))
    (OUT / "new_lab_check_scores.json").write_text(json.dumps(out, indent=1))
    return 0 if out["passed"] else 1


def evaluate(folder: Path, cancer: str, leave_out: str | None, kind: str | None = None, name: str | None = None) -> int:
    rows = list(csv.DictReader((folder / "scores.csv").open()))
    report = json.loads((folder / "report.json").read_text())
    keep = [r for r in rows if not (leave_out and re.search(leave_out, r["file"]))]
    y = np.array([1 if re.search(cancer, r["file"]) else 0 for r in keep])
    known = np.array([r["known_non_cancer"] == "1" for r in keep])
    g = np.array([r["case"] for r in keep])
    kinds = np.array([(re.search(kind, r["file"]).group(1) if re.search(kind, r["file"]) else "?") for r in keep]) if kind else None
    rest = ~known
    out: dict = {"folder": report["folder"], "run": name or report["folder"], "scale": report["scale"]["from"], "pictures": int(len(keep)), "not_cancer": int((y == 0).sum()), "cancer": int((y == 1).sum()),
                 "handed_over_as_non_cancer": int(known.sum()), "cancer_among_those_handed_over": int((y[known] == 1).sum()), "left_out": leave_out}
    if kinds is not None:
        out["handed_over_by_kind"] = {str(k): int((kinds[known] == k).sum()) for k in sorted(set(kinds[known]))}
    print(f"{out['run']}: {out['not_cancer']} not cancer, {out['cancer']} cancer; {out['handed_over_as_non_cancer']} handed over as known non-cancer" + (f" ({out['handed_over_by_kind']})" if kinds is not None else ""))
    for m in N.METHODS:
        z = np.array([float(r[f"score_{m}"]) for r in keep])
        a, ci = L.auc_ci(y[rest], z[rest], g[rest])
        flag = z > N.threshold(z, np.flatnonzero(known))                 # the tool's own rule, from the pictures handed over
        out[m] = {"auroc": round(a, 3), "ci": [round(v, 3) for v in ci], "auroc_all_pictures": round(float(roc_auc_score(y, z)), 3),
                  "sensitivity": round(float(flag[rest & (y == 1)].mean()), 3), "specificity": round(float(1 - flag[rest & (y == 0)].mean()), 3)}
        line = f"   {m:12s} AUROC {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}] on the {int(rest.sum())} pictures not handed over (all pictures: {out[m]['auroc_all_pictures']:.3f}); at the threshold: sensitivity {out[m]['sensitivity']:.2f}, specificity {out[m]['specificity']:.2f}"
        if kinds is not None:
            out[m]["share_flagged_by_kind"] = {str(k): round(float(flag[rest & (kinds == k)].mean()), 3) for k in sorted(set(kinds[rest]))}
            line += "\n" + " " * 16 + "share flagged by kind: " + ", ".join(f"{k} {v:.2f}" for k, v in out[m]["share_flagged_by_kind"].items())
        print(line)
    out["self_teaching_version2"] = report.get("self_teaching_version2")
    out["flag"] = {"by": report["method_for_the_flag"], "sensitivity": out[report["method_for_the_flag"]]["sensitivity"], "specificity": out[report["method_for_the_flag"]]["specificity"]}
    (OUT / f"new_lab_check_evaluate_{re.sub(r'[^A-Za-z0-9]+', '_', out['run']).strip('_')}.json").write_text(json.dumps(out, indent=1))
    return 0


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["scores"]:
        return check_scores()
    if args[:1] == ["evaluate"] and "--cancer" in args:
        opt = lambda k: args[args.index(k) + 1] if k in args else None
        return evaluate(Path(args[1]), opt("--cancer"), opt("--leave-out"), opt("--kind"), opt("--name"))
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
