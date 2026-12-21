"""Whole slides after the tile study: a like-for-like yardstick, version 2, the threshold, and a second kind of slide.

  python tools/portability/tiles_more.py        # writes work/portability/out/tiles_more.json

Added on 21 December, after tiles_study.py had been run and its rule had chosen 64 tiles and the highest tile. Development
throughout: the Gdańsk slides were scored before and the pair was chosen on them. No rule and no mark; nothing here changes what
is applied to HISTAI (CONFIRMATION.md, section 16).

1. The Gdańsk slides, for the frozen pair (16 tiles, top 30%) and the chosen pair (64 tiles, highest tile), three questions:
     combination, frozen self-teaching   as tiles_study.py
     version 2                           the anchored step on the combination (adapt2.safe_adapt, soft 25)
     trained inside                      the yardstick: the same recipe trained inside Gdańsk with whole cases held out
                                         (as scoreboard.inside_scores), on the same number of tiles, a slide scored by the same
                                         summary; UNI, the better of the two scales by slide
   Twenty drawings of ten known non-cancer slides; every figure is the mean over the drawings on the slides not drawn (as
   confirm_histai.py), by slide and by case (a case scores as the mean of its slides not drawn); intervals with cases
   resampled. Also each method minus the yardstick, and sensitivity and specificity when the ten known slides set the threshold
   (mean + 1.2816 standard deviations of their scores). For the methods that need no known slide the figure on all slides is
   given too: for the combination and the frozen step it has to equal tiles_study.json.
2. A second kind of slide: the 48 TCGA frozen-section slide files of the tool's own check (24 normal, 24 tumour, 64 tiles each;
   store_newlab_tcga_slides, made by new_lab.py), teachers without TCGA. The same two pairs; combination, frozen self-teaching
   and version 2, by slide. Frozen sections are mostly tumour or mostly normal: this shows whether the chosen pair costs
   anything where the frozen pair already worked.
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
from sklearn.model_selection import StratifiedGroupKFold  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapt2 as A  # noqa: E402
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from gumed_features import load_gumed  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")
PAIRS = {"16 tiles, top 30%": (16, lambda z: np.sort(z)[-max(1, int(np.ceil(0.3 * len(z)))):].mean()), "64 tiles, highest tile": (64, lambda z: z.max())}
QUESTIONS = {"non-tumour slides against carcinoma": ("non_tumour",), "benign tumours against carcinoma": ("benign_tumour",), "all non-cancer slides against carcinoma": ("non_tumour", "benign_tumour")}
METHODS = ("combination", "frozen self-teaching", "version 2", "trained inside")
DRAWINGS, RESAMPLES = 20, 1000


def combination(views: list[dict], tests: list[dict], summary) -> np.ndarray:
    """The experts' combination by agreement, every expert scoring a slide by `summary` of its tile scores (as tiles_study.py)."""
    cols = []
    for v, (c, t) in enumerate(zip(views, tests)):
        for k, x in c.items():
            if k in L.TEST_ONLY:
                continue
            model, (m, sd) = B.expert(v, k, {k: x}, "frozen")
            cols.append(P.ranks(np.array([summary(model.decision_function((b - m) / sd)) for b in t["bags"]])))
    s_mat = np.stack(cols, axis=1)
    return s_mat @ P.agreement_weights(s_mat)


def inside(c: dict, summary) -> np.ndarray:
    """scoreboard.inside_scores with the slide's score taken by `summary` (the recipe's own training is unchanged)."""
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
        model = L.fit_select([bags[i] for i in tr], y[tr], w)
        z[te] = [summary(model.decision_function(bags[i])) for i in te]
    return z


def by_case(y: np.ndarray, z: np.ndarray, code: np.ndarray, keep: np.ndarray):
    cases = np.unique(code[keep])
    return np.array([y[keep & (code == c)].max() for c in cases]), np.array([z[keep & (code == c)].mean() for c in cases]), cases


def figures(y: np.ndarray, g: np.ndarray, scores: dict[str, list[np.ndarray]], kept: list[np.ndarray], known: list[np.ndarray]) -> dict:
    """Mean over the drawings of AUROC by slide and by case; intervals and differences from the yardstick with cases resampled."""
    code = np.unique(g, return_inverse=True)[1]
    n_cases = int(code.max()) + 1
    tables = {m: [by_case(y, scores[m][d], code, kept[d]) for d in range(len(kept))] for m in scores}

    def mean_auc(m: str, times: np.ndarray | None, level: str) -> float:
        vals = []
        for d in range(len(kept)):
            if level == "slide":
                yy, zz = y[kept[d]], scores[m][d][kept[d]]
                if times is not None:
                    reps = times[code[kept[d]]]
                    yy, zz = np.repeat(yy, reps), np.repeat(zz, reps)
            else:
                yy, zz, cs = tables[m][d]
                if times is not None:
                    yy, zz = np.repeat(yy, times[cs]), np.repeat(zz, times[cs])
            if len(np.unique(yy)) == 2:
                vals.append(roc_auc_score(yy, zz))
        return float(np.mean(vals)) if vals else float("nan")

    rng = np.random.default_rng(0)
    boots = [np.bincount(rng.integers(0, n_cases, n_cases), minlength=n_cases) for _ in range(RESAMPLES)]
    out: dict = {}
    res = {(m, level): np.array([mean_auc(m, b, level) for b in boots]) for m in scores for level in ("slide", "case")}
    for m in scores:
        row = {}
        for level in ("slide", "case"):
            r = res[(m, level)]
            r = r[~np.isnan(r)]
            row[f"by_{level}"] = [round(mean_auc(m, None, level), 3), round(float(np.percentile(r, 2.5)), 3), round(float(np.percentile(r, 97.5)), 3)]
            if m != "trained inside":
                d = res[(m, level)] - res[("trained inside", level)]
                d = d[~np.isnan(d)]
                row[f"minus_trained_inside_by_{level}"] = [round(mean_auc(m, None, level) - mean_auc("trained inside", None, level), 3), round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)]
        sens, spec = [], []
        for d in range(len(kept)):                                   # the ten known slides set the threshold; the other slides are called
            z = scores[m][d]
            thr = z[known[d]].mean() + 1.2816 * z[known[d]].std(ddof=1)
            pred = z[kept[d]] > thr
            sens.append(pred[y[kept[d]] == 1].mean())
            spec.append(1 - pred[y[kept[d]] == 0].mean())
        row["sensitivity_specificity_ten_slides"] = [round(float(np.mean(sens)), 3), round(float(np.mean(spec)), 3)]
        out[m] = row
    return out


def study(views: list[dict], tests_by_tiles: dict[int, list[dict]], with_inside: bool) -> dict:
    """Both pairs on one set of slides. tests_by_tiles: per number of tiles, the slides per (encoder, scale)."""
    out: dict = {}
    for pair, (n, summary) in PAIRS.items():
        tests = tests_by_tiles[n]
        y, g = tests[0]["y"], tests[0]["group"]
        ens = combination(views, tests, summary)
        own = B.own_features(tests)
        fixed = {"combination": ens, "frozen self-teaching": P.adapt(own, ens, g)}
        if with_inside:
            ins = max((inside(t, summary) for t in tests[:2]), key=lambda z: roc_auc_score(y[~np.isnan(z)], z[~np.isnan(z)]))
            fixed["trained inside"] = np.where(np.isnan(ins), np.nanmin(ins), ins)
        scores: dict[str, list[np.ndarray]] = {m: [] for m in METHODS if m in fixed or m == "version 2"}
        kept, known_sets = [], []
        rng = np.random.default_rng(1)
        neg = np.flatnonzero(y == 0)
        for _ in range(DRAWINGS):
            known = rng.choice(neg, size=10, replace=False)
            keep = np.ones(len(y), bool)
            keep[known] = False
            kept.append(keep)
            known_sets.append(known)
            for m, z in fixed.items():
                scores[m].append(z)
            scores["version 2"].append(A.safe_adapt(own, ens, g, known, soft=25.0))
        if with_inside:
            res = figures(y, g, scores, kept, known_sets)
        else:                                                        # no yardstick: plain means over the drawings, by slide
            res = {}
            for m in scores:
                vals, sens, spec = [], [], []
                for d in range(DRAWINGS):
                    z = scores[m][d]
                    vals.append(roc_auc_score(y[kept[d]], z[kept[d]]))
                    thr = z[known_sets[d]].mean() + 1.2816 * z[known_sets[d]].std(ddof=1)
                    pred = z[kept[d]] > thr
                    sens.append(pred[y[kept[d]] == 1].mean())
                    spec.append(1 - pred[y[kept[d]] == 0].mean())
                res[m] = {"by_slide": round(float(np.mean(vals)), 3), "sensitivity_specificity_ten_slides": [round(float(np.mean(sens)), 3), round(float(np.mean(spec)), 3)]}
        res["on_all_slides_by_slide"] = {m: round(float(roc_auc_score(y, z)), 4) for m, z in fixed.items()}
        res["slides"] = [int((y == 0).sum()), int((y == 1).sum())]
        res["cases"] = [int(len(np.unique(g[y == 0]))), int(len(np.unique(g[y == 1])))]
        out[pair] = res
    return out


def gumed_tests(neg: tuple[str, ...]) -> dict[int, list[dict]]:
    out = {}
    for n in sorted({n for n, _ in PAIRS.values()}):
        stores = {e: load_gumed(e, tiles=n) for e in ("uni", "phikon")}
        rec = stores["uni"][0]
        idx = [i for i, r in enumerate(rec) if r["cls"] in neg or r["cls"] == "scc"]
        y = np.array([1 if rec[i]["cls"] == "scc" else 0 for i in idx])
        g = np.array([rec[i]["case"] for i in idx])
        out[n] = [{"bags": [stores[e][1][s][i][:n] for i in idx], "y": y, "group": g} for e, s in KEYS]
    return out


def tcga_file_tests() -> dict[int, list[dict]]:
    store = OUT / "store_newlab_tcga_slides"
    index = json.loads((store / "index.json").read_text())
    arrays: dict[str, np.ndarray] = {}
    for part in sorted({r["part"] for r in index}):
        with np.load(store / f"part_{part:04d}.npz") as z:
            arrays.update({k: z[k].astype(np.float32) for k in z.files})
    names = [r["name"] for r in index]
    y = np.array([0 if n.split("-")[3][:2] == "11" else 1 for n in names])          # TCGA sample code: 11 is normal tissue, 01 the tumour
    g = np.array([n[:12] for n in names])
    return {n: [{"bags": [arrays[f"{e}|{s}|{name}"][:n] for name in names], "y": y, "group": g} for e, s in KEYS] for n in sorted({n for n, _ in PAIRS.values()})}


def main() -> int:
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    out: dict = {"drawings": DRAWINGS, "gumed": {}}
    for q, neg in QUESTIONS.items():
        out["gumed"][q] = study(views, gumed_tests(neg), with_inside=True)
        print(f"\nGdańsk, {q}")
        for pair, res in out["gumed"][q].items():
            print(f"   {pair}: {res['slides']} slides, {res['cases']} cases; on all slides, by slide: {res['on_all_slides_by_slide']}")
            for m in METHODS:
                r = res[m]
                gap = "" if m == "trained inside" else f"   minus trained inside, by case {r['minus_trained_inside_by_case'][0]:+.3f} [{r['minus_trained_inside_by_case'][1]:+.3f} to {r['minus_trained_inside_by_case'][2]:+.3f}]"
                print(f"      {m:22s} by slide {r['by_slide'][0]:.3f} [{r['by_slide'][1]:.3f}-{r['by_slide'][2]:.3f}]   by case {r['by_case'][0]:.3f} [{r['by_case'][1]:.3f}-{r['by_case'][2]:.3f}]"
                      f"   sens / spec {r['sensitivity_specificity_ten_slides'][0]:.2f} / {r['sensitivity_specificity_ten_slides'][1]:.2f}{gap}")
        (OUT / "tiles_more.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    if (OUT / "store_newlab_tcga_slides" / "index.json").exists():
        no_tcga = [{k: v for k, v in view.items() if L.LAB[k] != "tcga"} for view in views]
        out["tcga_slide_files"] = study(no_tcga, tcga_file_tests(), with_inside=False)
        print("\nTCGA frozen-section slide files (teachers without TCGA)")
        for pair, res in out["tcga_slide_files"].items():
            print(f"   {pair}: {res['slides']} slides; on all slides, by slide: {res['on_all_slides_by_slide']}")
            for m in ("combination", "frozen self-teaching", "version 2"):
                print(f"      {m:22s} by slide {res[m]['by_slide']:.3f}   sens / spec {res[m]['sensitivity_specificity_ten_slides'][0]:.2f} / {res[m]['sensitivity_specificity_ten_slides'][1]:.2f}")
    (OUT / "tiles_more.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
