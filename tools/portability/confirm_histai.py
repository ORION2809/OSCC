"""HISTAI, the fifth collection kept aside: the single run of docs/portability/CONFIRMATION.md sections 14 and 16.

  python tools/portability/histai_features.py          # first: up to 64 tiles per slide; the planned analyses use the first 16
  python tools/portability/confirm_histai.py

Nothing is tuned here. Teachers: the frozen ones. Benign teachers: SinaiU-OMP and Gdańsk. Three questions: non-tumour slides,
benign tumours, and both, each against squamous cell carcinoma. Five methods on the same tiles:
  frozen method              portable.py as frozen (combination, then its self-teaching step)                      section 14
  two judges, round 3        benign_aware.two_judges on the frozen method, second judge = own-teacher and pooled   section 14
  combination                the experts' agreement-weighted combination, no self-teaching                        section 16
  version 2                  the combination, then the soft anchored step (adapt2.safe_adapt)                      section 16
  two judges, anchored       adapt2.judges_adapt, first judge = version 2, the same second judge                  section 16
The last two use ten known non-cancer slides, drawn at random from the question's non-cancer slides, twenty drawings; every
figure of every method is the mean over those drawings on the slides not drawn, so that all five are scored on the same
slides. By case (the planned reading): a case's score is the mean of its slides not drawn. Intervals: cases resampled, the
drawings kept, both methods of a difference scored on each resample.
Marks, section 14: with round 3's second judge, non-tumour against carcinoma by case no more than 0.01 below the frozen method;
benign tumours against carcinoma by case improved, with an interval of the gain that excludes zero.
Marks, section 16: version 2 no more than 0.01 below the combination on each question (by case); the anchored two-judge recipe
above version 2 on benign tumours against carcinoma with an interval that excludes zero, and no more than 0.01 below it on
non-tumour against carcinoma. Recorded prediction: the frozen method scores below its own combination on the non-tumour and
the all-non-cancer questions.
One further analysis, no mark (section 16, "the further tiles", fixed on 21 December from the Gdańsk slides before any slide here
was opened): the combination and version 2 with every tile read from a slide (up to 64) and a slide scored by an expert's highest
tile. Recorded prediction: both above their sixteen-tile figures by slide on all three questions, and by case on the two
questions that hold benign tumours.
Writes work/portability/out/confirm_histai.json.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapt2 as A  # noqa: E402
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from histai_features import load_histai  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import inside_scores  # noqa: E402

warnings.filterwarnings("ignore")
QUESTIONS = {"non-tumour slides against squamous cell carcinoma": ("non_tumour",), "benign tumours against squamous cell carcinoma": ("benign_tumour",),
             "all non-cancer slides against squamous cell carcinoma": ("non_tumour", "benign_tumour")}
METHODS = ("frozen method", "two judges, round 3", "combination", "version 2", "two judges, anchored")
MORE = ("combination, 64 tiles", "version 2, 64 tiles")              # the further-tile analysis: the pair tiles_study.py's rule returned (64 tiles, highest tile)
DRAWINGS, TILES, MORE_TILES, RESAMPLES = 20, 16, 64, 1000


def highest_tile(views: list[dict], tests: list[dict]) -> np.ndarray:
    """The experts' combination by agreement when every expert scores a slide by its highest tile (as tiles_study.py)."""
    cols = []
    for v, (c, t) in enumerate(zip(views, tests)):
        for k, x in c.items():
            if k in L.TEST_ONLY:
                continue
            model, (m, sd) = B.expert(v, k, {k: x}, "frozen")
            cols.append(P.ranks(np.array([model.decision_function((b - m) / sd).max() for b in t["bags"]])))
    s_mat = np.stack(cols, axis=1)
    return s_mat @ P.agreement_weights(s_mat)


def histai(encoder: str, scale: str, tiles: int = TILES) -> dict:
    rec, feats = load_histai(encoder, tiles=tiles)
    idx = [i for i, r in enumerate(rec) if r["cls"] in ("scc", "benign_tumour", "non_tumour")]
    return {"bags": [feats[scale][i] for i in idx], "y": np.array([1 if rec[i]["cls"] == "scc" else 0 for i in idx]), "group": np.array([rec[i]["case"] for i in idx]),
            "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["id"] for i in idx]), "cls": np.array([rec[i]["cls"] for i in idx]),
            "kind": np.array([rec[i]["kind"] for i in idx]), "scale_from": np.array([rec[i]["scale_from"] for i in idx])}


def by_case(y: np.ndarray, z: np.ndarray, g: np.ndarray, keep: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    cases = np.unique(g[keep])
    return np.array([y[keep & (g == c)].max() for c in cases]), np.array([z[keep & (g == c)].mean() for c in cases]), cases


def figures(y: np.ndarray, g: np.ndarray, scores: dict[str, list[np.ndarray]], kept: list[np.ndarray]) -> dict:
    """Mean over the drawings of AUROC by slide and by case, for every method; intervals and differences with cases resampled."""
    out: dict = {}
    code = np.unique(g, return_inverse=True)[1]                                  # every case as a whole number, so that resampling is quick
    n_cases = int(code.max()) + 1
    case_tables = {m: [by_case(y, scores[m][d], code, kept[d]) for d in range(len(kept))] for m in scores}

    def mean_auc(m: str, times: np.ndarray | None, level: str) -> float:
        """times: how often each case was drawn in a resample (None: every case once)."""
        vals = []
        for d in range(len(kept)):
            if level == "slide":
                if len(np.unique(y[kept[d]])) == 2:
                    vals.append(roc_auc_score(y[kept[d]], scores[m][d][kept[d]]))
            else:
                yc, zc, cs = case_tables[m][d]
                if times is not None:                                              # a case drawn twice in the resample counts twice
                    yc, zc = np.repeat(yc, times[cs]), np.repeat(zc, times[cs])
                if len(np.unique(yc)) == 2:
                    vals.append(roc_auc_score(yc, zc))
        return float(np.mean(vals)) if vals else float("nan")

    rng = np.random.default_rng(0)
    boots = [np.bincount(rng.integers(0, n_cases, n_cases), minlength=n_cases) for _ in range(RESAMPLES)]
    res = {m: np.array([mean_auc(m, b, "case") for b in boots]) for m in scores}
    for m in scores:
        ok = ~np.isnan(res[m])
        out[m] = {"by_slide": round(mean_auc(m, None, "slide"), 3), "by_case": [round(mean_auc(m, None, "case"), 3), round(float(np.percentile(res[m][ok], 2.5)), 3), round(float(np.percentile(res[m][ok], 97.5)), 3)]}
    for a, b in (("two judges, round 3", "frozen method"), ("version 2", "combination"), ("two judges, anchored", "version 2"), ("frozen method", "combination"),
                 ("combination, 64 tiles", "combination"), ("version 2, 64 tiles", "version 2")):
        d = res[a] - res[b]
        d = d[~np.isnan(d)]
        out[f"{a} minus {b}, by case"] = [round(mean_auc(a, None, "case") - mean_auc(b, None, "case"), 3), round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)]
    return out


def main() -> int:
    L.LAB["kept_aside"] = "histai"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    benign = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    full = [histai(e, s) for e, s in KEYS]
    more = [histai(e, s, MORE_TILES) for e, s in KEYS]                # the same slides with every tile read from them
    assert all((f["id"] == full[0]["id"]).all() for f in full + more), "the encoders' stores do not hold the same slides in the same order"
    # Every planned slide must be in the store, or be knowingly left out: a slide the reader skipped (too little tissue, a file it
    # could not read, a request that failed) is missing here. The run is refused until the number missing is stated on the command line.
    from histai_features import slides
    planned = slides()
    missing = [r for r in planned if r["id"] not in set(full[0]["id"].tolist())]
    stated = int(sys.argv[sys.argv.index("--missing") + 1]) if "--missing" in sys.argv else 0
    if len(missing) != stated:
        print(f"{len(missing)} of the {len(planned)} planned slides are not in the store ({', '.join(sorted({r['cls'] for r in missing})) or 'none'}): "
              f"run histai_features.py again (it retries what it skipped); if they cannot be read, run this with --missing {len(missing)}")
        for r in missing[:20]:
            print("   ", r["id"], r["cls"])
        return 2
    out: dict = {"slides": {c: int((full[0]["cls"] == c).sum()) for c in ("scc", "benign_tumour", "non_tumour")}, "cases": {c: int(len(np.unique(full[0]["group"][full[0]["cls"] == c]))) for c in ("scc", "benign_tumour", "non_tumour")},
                 "scale_from": {str(k): int((full[0]["scale_from"] == k).sum()) for k in np.unique(full[0]["scale_from"])}, "tiles_used": TILES, "drawings": DRAWINGS,
                 "tiles_read_lowest_median_highest": {c: [int(f(np.array([len(b) for b, k in zip(more[0]["bags"], more[0]["cls"]) if k == c]))) for f in (np.min, np.median, np.max)]
                                                      for c in ("scc", "benign_tumour", "non_tumour")},
                 "planned_slides": len(planned), "slides_not_read": [{"id": r["id"], "cls": r["cls"]} for r in missing],
                 "teachers": [k for k in views[0] if k not in L.TEST_ONLY], "benign_teachers": list(benign)}
    print("HISTAI:", out["slides"], "slides;", out["cases"], "cases; scale from", out["scale_from"])
    for q, neg in QUESTIONS.items():
        tests = [B.pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in full]
        tests_more = [B.pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in more]
        y, g, kind = tests[0]["y"], tests[0]["group"], tests[0]["kind"]
        fr = B.run_aware(views, tests, [{}] * len(KEYS), "frozen")
        own = B.own_features(tests)
        ens_more, own_more = highest_tile(views, tests_more), B.own_features(tests_more)
        m2 = B.second_judge_v2(views, benign, tests)
        fixed = {"frozen method": P.ranks(fr["_scores"]), "two judges, round 3": P.ranks(B.two_judges(tests, P.ranks(fr["_scores"]), m2)), "combination": P.ranks(fr["_combined"])}
        scores: dict[str, list[np.ndarray]] = {m: [] for m in METHODS + MORE}
        kept: list[np.ndarray] = []
        rng = np.random.default_rng(1)
        neg_idx = np.flatnonzero(y == 0)
        for _ in range(DRAWINGS):
            known = rng.choice(neg_idx, size=10, replace=False)
            keep = np.ones(len(y), bool)
            keep[known] = False
            kept.append(keep)
            t2 = A.safe_adapt(own, fr["_combined"], g, known, soft=25.0)
            for m, z in fixed.items():
                scores[m].append(z)
            scores["version 2"].append(P.ranks(t2))
            scores["two judges, anchored"].append(P.ranks(A.judges_adapt(own, t2, m2, g, known)))
            scores["combination, 64 tiles"].append(P.ranks(ens_more))
            scores["version 2, 64 tiles"].append(P.ranks(A.safe_adapt(own_more, ens_more, g, known, soft=25.0)))
        res = {"slides": [int((y == 0).sum()), int((y == 1).sum())], "cases": [int(len(np.unique(g[y == 0]))), int(len(np.unique(g[y == 1])))], **figures(y, g, scores, kept)}
        # by kind of non-cancer case: each kind against the carcinoma cases, by case, mean over the drawings
        res["by_kind"] = {}
        for k in sorted(set(kind[y == 0])):
            sub = (kind == k) | (y == 1)
            if len(np.unique(g[(kind == k) & (y == 0)])) < 5:
                continue
            row = {"cases": int(len(np.unique(g[(kind == k) & (y == 0)])))}
            for m in METHODS + MORE:
                vals = []
                for d in range(DRAWINGS):
                    yc, zc, _ = by_case(y, scores[m][d], g, kept[d] & sub)
                    if len(np.unique(yc)) == 2:
                        vals.append(roc_auc_score(yc, zc))
                row[m] = round(float(np.mean(vals)), 3)
            res["by_kind"][k] = row
        ins = max((inside_scores(t) for t in tests[:2]), key=lambda z: roc_auc_score(y[~np.isnan(z)], z[~np.isnan(z)]))
        ok = ~np.isnan(ins)
        yc, zc, _ = by_case(y, np.where(ok, ins, np.nanmin(ins)), g, ok)
        res["trained_inside_for_information"] = {"by_slide": round(float(roc_auc_score(y[ok], ins[ok])), 3), "by_case": round(float(roc_auc_score(yc, zc)), 3)}
        out[q] = res
        print(f"\n{q}: {res['slides'][0]} slides of {res['cases'][0]} cases not cancer, {res['slides'][1]} slides of {res['cases'][1]} cases cancer")
        for m in METHODS + MORE:
            print(f"   {m:22s} by slide {res[m]['by_slide']:.3f}   by case {res[m]['by_case'][0]:.3f} [{res[m]['by_case'][1]:.2f}-{res[m]['by_case'][2]:.2f}]")
        for k, v in res.items():
            if " minus " in k:
                print(f"   {k:52s} {v[0]:+.3f} [{v[1]:+.3f} to {v[2]:+.3f}]")
        for k, row in res["by_kind"].items():
            print(f"      {k[:36]:36s} {row['cases']:3d} cases: " + "  ".join(f"{m[:14]} {row[m]:.3f}" for m in METHODS + MORE))
        print(f"   trained inside, for information: by slide {res['trained_inside_for_information']['by_slide']:.3f}, by case {res['trained_inside_for_information']['by_case']:.3f}")
    q1, q2, q3 = list(QUESTIONS)
    d14 = out[q1]["two judges, round 3 minus frozen method, by case"]
    g14 = out[q2]["two judges, round 3 minus frozen method, by case"]
    out["marks"] = {
        "section 14, must not break (round 3 no more than 0.01 below the frozen method on the non-tumour question, by case)": bool(d14[0] >= -0.01),
        "section 14, improved (round 3 above the frozen method on benign tumours, interval excludes zero)": bool(g14[1] > 0),
        "section 16, version 2 does no harm (no more than 0.01 below the combination on each question, by case)": bool(all(out[q]["version 2 minus combination, by case"][0] >= -0.01 for q in QUESTIONS)),
        "section 16, benign tumours improved (anchored two judges above version 2, interval excludes zero)": bool(out[q2]["two judges, anchored minus version 2, by case"][1] > 0),
        "section 16, must not break (anchored two judges no more than 0.01 below version 2 on the non-tumour question, by case)": bool(out[q1]["two judges, anchored minus version 2, by case"][0] >= -0.01),
        "prediction: the frozen method is below its own combination on the non-tumour and the all-non-cancer questions (by case)": bool(out[q1]["frozen method minus combination, by case"][0] < 0 and out[q3]["frozen method minus combination, by case"][0] < 0)}
    out["further_tiles_no_mark"] = {
        "prediction: with 64 tiles and the highest tile, the combination and version 2 are above their sixteen-tile figures by slide on all three questions":
            bool(all(out[q][a]["by_slide"] > out[q][b]["by_slide"] for q in QUESTIONS for a, b in (("combination, 64 tiles", "combination"), ("version 2, 64 tiles", "version 2")))),
        "prediction: and by case on the two questions that hold benign tumours":
            bool(all(out[q][f"{a} minus {b}, by case"][0] > 0 for q in (q2, q3) for a, b in (("combination, 64 tiles", "combination"), ("version 2, 64 tiles", "version 2"))))}
    print("\nmarks:")
    for k, v in out["marks"].items():
        print(f"   {'met    ' if v else 'not met'}  {k}")
    print("\nfurther tiles (no mark):")
    for k, v in out["further_tiles_no_mark"].items():
        print(f"   {'held    ' if v else 'not held'}  {k}")
    (OUT / "confirm_histai.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
