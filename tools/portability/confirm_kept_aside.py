"""The frozen method on the microscope-camera collections kept aside (docs/portability/CONFIRMATION.md).

  python tools/portability/confirm_kept_aside.py sinai
  python tools/portability/confirm_kept_aside.py alexandria

Mendeley Data refuses scripted downloads; both collections have a copy on Kaggle, checked against Mendeley's checksums:
  python tools/portability/fetch_parallel.py sinai                 # fetches (sinai) or checks (alexandria) against the official checksums
  python tools/portability/scale_tool.py measure sinai             # reads the scale of each image size
  ORALPATH_ENCODERS=uni,phikon python tools/portability/stream_features.py sinai dense
  python tools/portability/confirm_kept_aside.py sinai
and the same with "alexandria" in place of "sinai".

Nothing is tuned here: settings, teachers and pass mark are those of confirm_cptac.py.
  sinai        primary: normal mucosa against OSCC. Also reported: normal mucosa and the three benign lesions
               (odontogenic keratocyst, ameloblastoma, pleomorphic adenoma) against OSCC; no teacher has seen such lesions.
  alexandria   primary: its 100x set, normal against OSCC, of which nothing had been seen. Also reported: the 400x
               cancer pictures that had not been seen, against the 480 normal 400x pictures (those were in the
               scoreboard already). The Alexandria teacher is left out, as for any held-out lab.
Writes work/portability/out/confirm_<name>.json.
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
from confirm_cptac import KEYS, MARGIN, VARIANTS  # noqa: E402
from paths import LISTS, OUT  # noqa: E402
from scoreboard import decision, inside  # noqa: E402
from stream_features import load_store  # noqa: E402

warnings.filterwarnings("ignore")


def questions(name: str, rec: list[dict]) -> dict[str, list[tuple[int, int]]]:
    """question -> [(position in the store, label)]; the first question is the primary one."""
    if name.startswith("sinai"):                              # "sinai_each": the extra with a scale read per picture
        return {"normal against OSCC": [(i, r["label"]) for i, r in enumerate(rec) if r["label"] is not None],
                "normal and benign lesions against OSCC": [(i, 1 if r["label"] == 1 else 0) for i, r in enumerate(rec)]}
    seen = set(json.loads((LISTS / "alexandria_seen_before_confirmation.json").read_text()))
    return {"100x, normal against OSCC (nothing of it seen before)": [(i, r["label"]) for i, r in enumerate(rec) if r["split"] == "100x"],
            "400x, unseen cancer pictures against the normal pictures": [(i, r["label"]) for i, r in enumerate(rec) if r["split"] == "400x" and (r["label"] == 0 or r["name"] not in seen)]}


def main() -> int:
    name = sys.argv[1]
    L.LAB["kept_aside"] = name
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    stores = {e: load_store(name, pooled=False, preset="dense", encoder=e) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    out: dict = {"collection": name, "pictures_in_store": len(rec), "teachers": [k for k in views[0] if k not in L.TEST_ONLY and L.LAB[k] != name], "margin": MARGIN}
    for q, picks in questions(name, rec).items():
        idx, y = [i for i, _ in picks], np.array([lab for _, lab in picks])
        if (y == 0).sum() < 5 or (y == 1).sum() < 5:
            print(f"{q}: too few pictures on disk ({int((y == 0).sum())} not cancer, {int((y == 1).sum())} cancer)")
            continue
        tests = []
        for e, s in KEYS:
            r, feats = stores[e]
            pos = {x["name"]: n for n, x in enumerate(r)}
            tests.append({"bags": [feats[s][pos[rec[i]["name"]]] for i in idx], "y": y, "group": np.array([str(rec[i].get("case") or rec[i]["name"]) for i in idx]),
                          "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["name"] for i in idx])})
        res: dict = {"pictures": [int((y == 0).sum()), int((y == 1).sum())], "groups": int(len(np.unique(tests[0]["group"])))}
        print(f"\n{name}, {q}: {res['pictures'][0]} not cancer, {res['pictures'][1]} cancer")
        for label, ids in VARIANTS.items():
            r = P.run(views[ids[0]], "kept_aside", verbose=False, test=tests[ids[0]], more=[views[i] for i in ids[1:]], more_tests=[tests[i] for i in ids[1:]], keep_scores=True)
            sens, spec = decision(r["_scores"], r["_y"])
            res[label] = {"combined": r["agreement"], "adapted": r["adapted"], "experts_alone": r["single"], "weights": r["weights"],
                          "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)]}
            if label == next(iter(VARIANTS)) and len({rec[i]["cls"] for i in idx if rec[i]["label"] != 1}) > 1:
                # Added after the run, not part of the plan: the same scores read by kind of non-cancer picture.
                # AUROC of each kind against the cancer pictures, and the share of that kind above the threshold
                # that ten non-cancer pictures set (drawn from all kinds together, 200 drawings).
                z, yy, kinds = r["_scores"], r["_y"], np.array([rec[i]["cls"] for i in idx])
                rng, neg, over = np.random.default_rng(0), np.flatnonzero(yy == 0), {k: [] for k in sorted(set(kinds[yy == 0]))}
                for _ in range(200):
                    a = rng.choice(neg, size=10, replace=False)
                    thr = z[a].mean() + 1.2816 * z[a].std(ddof=1)
                    rest = np.setdiff1d(np.arange(len(yy)), a)
                    for k in over:
                        over[k].append(float((z[rest][kinds[rest] == k] > thr).mean()))
                res["extra_not_in_the_plan"] = {}
                for k in over:
                    m = (kinds == k) | (yy == 1)
                    a_k, ci_k = L.auc_ci(yy[m], z[m], tests[ids[0]]["group"][m])
                    res["extra_not_in_the_plan"][k] = {"pictures": int((kinds == k).sum()), "auroc_against_cancer": [round(a_k, 3), [round(v, 3) for v in ci_k]],
                                                      "share_called_cancer": round(float(np.mean(over[k])), 3)}
                    print(f"      extra, {k:28s} {int((kinds == k).sum()):3d} pictures: against cancer {a_k:.3f} [{ci_k[0]:.2f}-{ci_k[1]:.2f}], called cancer {np.mean(over[k]):.2f}")
            print(f"   {label:42s} combined {r['agreement']['auroc']:.3f}, adapted {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}], "
                  f"sensitivity {sens:.2f} / specificity {spec:.2f}")
        yard = {}
        for (e, s), t in zip(KEYS[:2], tests[:2]):
            a, ci = inside(t)
            yard[s] = [round(a, 3), [round(v, 3) for v in ci]]
            print(f"   trained inside ({e}, {s}): {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]")
        bar = max(v[0] for v in yard.values())
        got = res[next(iter(VARIANTS))]["adapted"]["auroc"]
        res["inside"], res["passed"] = yard, bool(got >= bar - MARGIN)
        print(f"   within {MARGIN} of {bar:.3f}? primary {got:.3f}: {'yes' if res['passed'] else 'no'}")
        out[q] = res
    (OUT / f"confirm_{name}.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
