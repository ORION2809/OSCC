"""The whole result in one table, generated from the feature stores: docs/portability/SCOREBOARD.md.

  python tools/portability/scoreboard.py

For every collection held out completely (cancer against non-cancer, no label of it used):
  - the method (portable.py) on the first draw of ORCHID pictures and TCGA slides, UNI encoder
  - the same on the second, separate draw, with UNI and with UNI and Phikon-v2 together
  - the yardstick: the same recipe trained inside that collection, whole patients held out
  - the decision: sensitivity and specificity when ten of the new lab's known non-cancer pictures set the threshold
Results of three other scripts are added when their files exist (work folder, else the repo's evidence copies):
  - rahman_yardstick.py  Rahman's yardstick with runs of consecutive pictures held out (it has no patient numbers)
  - patient_level.py     ORCHID scored by patient, the way its labels are defined
  - grading.py           tumour grade between labs (the next problem, not solved)
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from paths import OUT, REPO  # noqa: E402

warnings.filterwarnings("ignore")
NAMES = {"tcga": ("TCGA frozen slides, 25+ hospitals", "USA"), "ocdc": ("OCDC, tumour and tumour-free patches of the same slides", "Brazil (Uberlandia)"),
         "ndbfine": ("NDB-UFES, fine pictures", "Brazil (Vitoria)"), "ndbcoarse": ("NDB-UFES, coarse pictures", "Brazil (Vitoria)"),
         "alexandria400": ("Alexandria 400x (a quarter of it)", "Egypt"), "orchid_osmf": ("ORCHID, OSMF against cancer", "India"),
         "orchid": ("ORCHID, normal against cancer", "India"), "rahman100": ("Rahman 100x", "India (Assam)"), "rahman400": ("Rahman 400x", "India (Assam)")}


def all_runs(encoders: list[str], draw: int, keep_scores: bool = False) -> dict:
    views = [L.load_collections(e, draw) for e in encoders]
    common = [k for k in views[0] if all(k in v for v in views)]
    views = [{k: v[k] for k in common} for v in views]
    cols, more = views[0], views[1:]
    out = {t: P.run(cols, t, verbose=False, more=more, keep_scores=keep_scores) for t in cols if t not in L.TRAIN_ONLY}
    L.LAB["orchid_osmf"] = "orchid"
    tests = [P.orchid_osmf(e, draw) for e in encoders]
    out["orchid_osmf"] = P.run(cols, "orchid_osmf", verbose=False, test=tests[0], more=more, more_tests=tests[1:], keep_scores=keep_scores)
    return out


def inside_scores(c: dict) -> np.ndarray:
    """Score of every picture from a model trained on other patients of the same collection (nan where no fold could be trained)."""
    y, g, bags = c["y"], c["group"], c["bags"]
    x = np.concatenate(bags)
    m, s = x.mean(0), x.std(0) + 1e-6
    bags = [(b - m) / s for b in bags]
    z = np.full(len(y), np.nan)
    n = min(5, len(np.unique(g[y == 0])), len(np.unique(g[y == 1])))
    for tr, te in StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=0).split(np.zeros(len(y)), y, g):
        if len(np.unique(y[tr])) < 2:
            continue
        w = np.zeros(len(tr))
        for cls in (0, 1):
            w[y[tr] == cls] = 1.0 / (y[tr] == cls).sum()
        z[te] = L.score_bags(L.fit_select([bags[i] for i in tr], y[tr], w), [bags[i] for i in te], "top")
    return z


def inside(c: dict) -> tuple[float, list[float]]:
    y, g = c["y"], c["group"]
    z = inside_scores(c)
    k = ~np.isnan(z)
    return L.auc_ci(y[k], z[k], g[k], n=300)


def decision(z: np.ndarray, y: np.ndarray, k: int = 10, repeats: int = 200, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    neg = np.flatnonzero(y == 0)
    res = []
    for _ in range(repeats):
        a = rng.choice(neg, size=min(k, len(neg) // 2), replace=False)
        thr = z[a].mean() + 1.2816 * z[a].std(ddof=1)             # about nine in ten such pictures fall below it
        rest = np.setdiff1d(np.arange(len(y)), a)
        pred = z[rest] > thr
        res.append((pred[y[rest] == 1].mean(), 1 - pred[y[rest] == 0].mean()))
    return tuple(float(v) for v in np.mean(res, axis=0))


def saved(name: str) -> dict | None:
    for f in (OUT / name, REPO / "docs" / "portability" / "evidence" / name):
        if f.exists():
            return json.loads(f.read_text())
    return None


def span(v: list) -> str:
    return f"{v[0]:.2f} [{v[1][0]:.2f}-{v[1][1]:.2f}]"


def cell(r: dict, key: str = "adapted") -> str:
    a = r[key]
    s = f"{a['auroc']:.2f} [{a['ci'][0]:.2f}-{a['ci'][1]:.2f}]"
    return s + (f"; one camera {a['same_camera']:.2f}" if "same_camera" in a and "orchid" in r.get("_name", "") else "")


def main() -> int:
    d1 = all_runs(["uni"], 1)
    d2 = all_runs(["uni"], 2, keep_scores=True)
    d2b = all_runs(["uni", "phikon"], 2)
    cols2 = L.load_collections("uni", 2)
    tests = {t: cols2[t] for t in cols2 if t not in L.TRAIN_ONLY}
    tests["orchid_osmf"] = P.orchid_osmf("uni", 2)
    rows, record = [], {}
    yard, patients, grades = saved("rahman_yardstick.json"), saved("patient_level.json"), saved("grading.json")
    for t in ("tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid_osmf", "orchid", "rahman100", "rahman400"):
        if t not in d2:
            continue
        for d in (d1, d2, d2b):
            if t in d:
                d[t]["_name"] = t
        c = tests[t]
        if t.startswith("orchid"):                               # ORCHID's yardstick is its one clean camera
            k = c["stratum"] == "1280"
            c_in = {"y": c["y"][k], "group": c["group"][k], "bags": [b for b, kk in zip(c["bags"], k) if kk]}
        else:
            c_in = c
        a_in, ci_in = inside(c_in)
        sens, spec = decision(d2[t]["_scores"], d2[t]["_y"])
        note = " (one camera)" if t.startswith("orchid") else " (no patient numbers)" if t.startswith(("rahman", "ndb")) else ""
        blocked = yard[t[6:] + "x"]["inside"]["a fifth of the numbering held out"] if yard and t.startswith("rahman") else None
        if blocked:                                              # single pictures held out lets a model meet the test slide in training
            note = f" with single pictures held out; {span(blocked)} with runs of consecutive pictures held out"
        rows.append(f"| {NAMES[t][0]} | {NAMES[t][1]} | {d2[t]['n'][0]} / {d2[t]['n'][1]} | {cell(d1[t]) if t in d1 else 'n/a'} | {cell(d2[t])} | {cell(d2b[t]) if t in d2b else 'n/a'} | "
                    f"{a_in:.2f} [{ci_in[0]:.2f}-{ci_in[1]:.2f}]{note} | {sens:.2f} / {spec:.2f} |")
        record[t] = {"draw1_uni": d1.get(t, {}).get("adapted"), "draw2_uni": d2[t]["adapted"], "draw2_both": d2b.get(t, {}).get("adapted"),
                     "combined_only_draw2_uni": d2[t]["agreement"], "experts_alone_draw2_uni": d2[t]["single"], "weights_draw2_uni": d2[t]["weights"],
                     "inside": [round(a_in, 3), [round(v, 3) for v in ci_in]], "inside_runs_held_out": blocked, "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)], "n": d2[t]["n"]}
    text = ["# Scoreboard", "",
            "Generated by `tools/portability/scoreboard.py` from the feature stores. Every row is a collection held out",
            "completely: no label of it is used. Cancer against non-cancer, AUROC with 95% intervals (patients resampled).", "",
            "| Held out | Where | Not cancer / cancer | Draw 1, UNI | Draw 2, UNI | Draw 2, UNI + Phikon-v2 | Trained inside that collection | Sensitivity / specificity, threshold from ten of its non-cancer pictures |",
            "|---|---|---|---|---|---|---|---|"] + rows + ["",
            "Draw 1 and draw 2 are separate samples of ORCHID pictures (20 per patient each) and of TCGA tumour slides; the other",
            "collections are used whole. \"Trained inside\" is the same recipe with whole patients held out; it is the level a lab",
            "could reach with its own labelled data. Sensitivity and specificity are for draw 2 with UNI."]
    if yard:
        text += ["", "Rahman's pictures are numbered in the order they were taken: two pictures with neighbouring numbers are far more alike",
                 f"than two taken apart (similarity {yard['100x']['similarity_by_distance_in_numbering']['1']:.2f} against {yard['100x']['similarity_by_distance_in_numbering']['any']:.2f} at 100x, "
                 f"{yard['400x']['similarity_by_distance_in_numbering']['1']:.2f} against {yard['400x']['similarity_by_distance_in_numbering']['any']:.2f} at 400x), so they are fields of the same slides.",
                 "Holding out single pictures therefore lets a model meet the test slide in training; with a fifth of the numbering",
                 "held out at a time, the closest thing to holding out patients, the level a model reaches inside Rahman drops to the second figure."]
    if patients:
        text += ["", "## ORCHID by patient", "",
                 "ORCHID's label is the patient's diagnosis, whatever the single picture shows. The same scores read by patient",
                 "(mean of the patient's pictures; both draws together, 40 pictures a patient), ORCHID still held out completely:", "",
                 "| Question | Held out, all cameras | Held out, clean camera | Trained inside ORCHID, clean camera | Patients on the clean camera, not cancer / cancer |", "|---|---|---|---|---|"]
        for q, r in patients.items():
            b = r["both_draws"]
            text.append(f"| {q[0].upper() + q[1:]} | {span(b['held_out_all_cameras']['by_patient'])} | {span(b['held_out_clean_camera']['by_patient'])} | "
                        f"{span(b['inside_clean_camera']['by_patient'])} | {b['held_out_clean_camera']['patients'][0]} / {b['held_out_clean_camera']['patients'][1]} |")
        need = patients.get("normal and OSMF against cancer", {}).get("pictures_per_patient")
        if need:
            h, i = need["held_out_clean_camera"], need["inside_clean_camera"]
            text += ["", "Pictures needed per patient (normal and OSMF against cancer, clean camera; held out / trained inside): "
                     + ", ".join(f"{c} picture{'s' if c != '1' else ''} {h[c]:.2f} / {i[c]:.2f}" for c in h) + "."]
        record["orchid_by_patient"] = {q: {**r["both_draws"], "pictures_per_patient": r.get("pictures_per_patient")} for q, r in patients.items()}
    if grades:
        label = {"orchid_clean": "ORCHID, clean camera (India)", "tcga": "TCGA frozen slides (USA)", "multioscc": "Multi-OSCC (China)"}
        text += ["", "## Tumour grade between labs (the next problem, not solved)", "",
                 "Poorly against well differentiated carcinoma, by patient. Same method, each lab held out completely.", "",
                 "| Held out | Patients, well / poor | Other labs only | Trained inside that lab |", "|---|---|---|---|"]
        for t, r in grades.items():
            text.append(f"| {label.get(t, t)} | {r['adapted']['patients'][0]} / {r['adapted']['patients'][1]} | {span(r['adapted']['by_patient'])} | {span(r['inside']['by_patient'])} |")
        record["grading_by_patient"] = {t: {"held_out": r["adapted"]["by_patient"], "inside": r["inside"]["by_patient"]} for t, r in grades.items()}
    (REPO / "docs" / "portability" / "SCOREBOARD.md").write_text("\n".join(text) + "\n")
    (OUT / "scoreboard.json").write_text(json.dumps(record, indent=1))
    print("\n".join(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
