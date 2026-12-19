"""The Gdańsk scores read by case. Added after the runs, not in the plan (docs/portability/CONFIRMATION.md, result 12).

  python tools/portability/gumed_by_case.py

The catalogue's diagnosis belongs to the case, and a case has four slides on average: a slide of a carcinoma case can be a
margin, a lymph node or a piece of bone, and sixteen tiles drawn at random from it need not show the tumour. A case's score
is the mean of its slides' scores (also shown: its highest slide). For the frozen method, the two second-judge recipes
(benign teacher: SinaiU-OMP) and a model trained inside Gdańsk with whole cases held out. Cases are resampled for the intervals.
Writes work/portability/out/gumed_by_case.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from sklearn.metrics import roc_auc_score
import benign_aware as B
import leave_one_out as L, portable as P
from confirm_cptac import KEYS
from confirm_gumed import QUESTIONS
from paths import OUT
from scoreboard import inside_scores

L.LAB["kept_aside"] = "gumed"
views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
labs = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
def by_case(y, z, g, how):
    cases = np.unique(g)
    yc = np.array([y[g == c].max() for c in cases])
    zc = np.array([(z[g == c].mean() if how == "mean" else z[g == c].max()) for c in cases])
    rng = np.random.default_rng(0); vals = []
    for _ in range(1000):
        k = rng.integers(0, len(cases), len(cases))
        if len(np.unique(yc[k])) == 2: vals.append(roc_auc_score(yc[k], zc[k]))
    return [round(float(roc_auc_score(yc, zc)), 3), round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)], [int((yc == 0).sum()), int((yc == 1).sum())]
out = {}
for q, neg in QUESTIONS.items():
    tests = [B.pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in labs["gumed"]]
    y, g = tests[0]["y"], tests[0]["group"]
    t1 = P.ranks(B.run_aware(views, tests, [{}] * 4, "frozen")["_scores"])
    v2 = B.two_judges(tests, t1, B.second_judge_v2(views, {"sinai": labs["sinai"]}, tests))
    r2 = B.two_judges(tests, t1, B.second_judge({"sinai": labs["sinai"]}, tests))
    ins = [inside_scores(tests[i]) for i in (0, 1)]
    best_in = max(ins, key=lambda z: roc_auc_score(y[~np.isnan(z)], z[~np.isnan(z)]))
    res = {"slides": [int((y == 0).sum()), int((y == 1).sum())]}
    for name, z in (("frozen method", t1), ("two judges teach, round 2", r2), ("two judges teach, round 3", v2), ("trained inside Gdańsk", best_in)):
        k = ~np.isnan(z)
        res[name] = {"by_slide": round(float(roc_auc_score(y[k], z[k])), 3)}
        for how in ("mean", "max"):
            res[name][f"by_case_{how}"], res["cases"] = by_case(y[k], z[k], g[k], how)
    out[q] = res
    print(f"\n{q}: {res['slides']} slides, {res['cases']} cases")
    for name in ("frozen method", "two judges teach, round 2", "two judges teach, round 3", "trained inside Gdańsk"):
        r = res[name]
        print(f"   {name:28s} by slide {r['by_slide']:.3f}   by case, mean of its slides {r['by_case_mean'][0]:.3f} [{r['by_case_mean'][1]:.2f}-{r['by_case_mean'][2]:.2f}]   by case, highest slide {r['by_case_max'][0]:.3f} [{r['by_case_max'][1]:.2f}-{r['by_case_max'][2]:.2f}]")
(OUT / "gumed_by_case.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
