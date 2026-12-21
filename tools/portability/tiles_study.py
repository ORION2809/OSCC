"""Whole slides: how many tiles, and how a slide's tiles are summed up (development on the Gdańsk slides).

  python tools/portability/gumed_features.py more 4      # first: up to 48 further tiles of every slide
  python tools/portability/tiles_study.py                # refuses to run until every slide has its further tiles
  python tools/portability/tiles_study.py smoke          # runs the pipeline on whatever is there and prints no figure

The frozen method failed on the Gdańsk slides by slide (non-tumour slides against carcinoma 0.898, 0.973 for a model
trained inside). Sixteen tiles drawn at random from a surgical specimen need not show the tumour, and the frozen
summary of a slide, the mean of its highest 30% of tile scores, gives less and less weight to a small tumour as tiles
are added. This script reads, for 16, 32 and 64 tiles a slide (the first sixteen are the ones already used; the rest
continue each slide's random order), four summaries of every expert's tile scores:
  top 30%        the frozen summary
  top 10%
  top 5 tiles    a fixed number, so that a small tumour weighs the same however many tiles are read
  highest tile
For each pair: the experts' combination by agreement, and the frozen self-teaching step after it, by slide and by
case (a case scores as the mean of its slides), on the three questions of confirm_gumed.py. Experts are unchanged.

The rule, written before any figure with more than sixteen tiles was computed: among the twelve pairs take the one
with the highest mean over the three questions of the combination's AUROC by slide, provided that (1) on no question
is it more than 0.01 below the frozen pair (16 tiles, top 30%) by case, and (2) its mean by slide is at least 0.01
above the frozen pair's. If no pair qualifies, the frozen pair stays. The chosen pair is what the further-tile
analysis of HISTAI uses (CONFIRMATION.md, section 16). This is development: the Gdańsk slides were scored before.
Already known when the rule was written: with the sixteen tiles alone, the combination on the non-tumour question
read 0.842 (top 30%), 0.874 (top 10%) and 0.885 (highest tile).
Writes work/portability/out/tiles_study.json.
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
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from gumed_features import load_gumed  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")
TILES = (16, 32, 64)
SUMMARIES = {"top 30%": lambda z: np.sort(z)[-max(1, int(np.ceil(0.3 * len(z)))):].mean(), "top 10%": lambda z: np.sort(z)[-max(1, int(np.ceil(0.1 * len(z)))):].mean(),
             "top 5 tiles": lambda z: np.sort(z)[-5:].mean(), "highest tile": lambda z: z.max()}
QUESTIONS = {"non-tumour slides against carcinoma": ("non_tumour",), "benign tumours against carcinoma": ("benign_tumour",), "all non-cancer slides against carcinoma": ("non_tumour", "benign_tumour")}
FROZEN = (16, "top 30%")


def by_case(y: np.ndarray, z: np.ndarray, g: np.ndarray) -> float:
    cases = np.unique(g)
    return float(roc_auc_score([y[g == c].max() for c in cases], [z[g == c].mean() for c in cases]))


def main() -> int:
    smoke = sys.argv[1:] == ["smoke"]
    stores = {e: load_gumed(e, tiles=max(TILES)) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    idx = [i for i, r in enumerate(rec) if r["cls"] in ("scc", "benign_tumour", "non_tumour")]
    n_tiles = np.array([len(stores["uni"][1]["nd16"][i]) for i in idx])
    if not smoke and (n_tiles <= 16).mean() > 0.02:
        print(f"{int((n_tiles <= 16).sum())} of {len(idx)} slides have no further tiles yet: run gumed_features.py more first")
        return 2
    cls = np.array([rec[i]["cls"] for i in idx])
    y_all = (cls == "scc").astype(int)
    g_all = np.array([rec[i]["case"] for i in idx])
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    # every expert's tile scores on every slide, once
    tile_scores: list[list[np.ndarray]] = []                      # per expert: per slide, the scores of its tiles in the order drawn
    bags_by_view = []
    for v, (e, s) in enumerate(KEYS):
        bags = [stores[e][1][s][i] for i in idx]
        bags_by_view.append(bags)
        for k, x in views[v].items():
            if k in L.TEST_ONLY:
                continue
            model, (m, sd) = B.expert(v, k, {k: x}, "frozen")
            tile_scores.append([model.decision_function((b - m) / sd) for b in bags])
    out: dict = {"slides": int(len(idx)), "tiles_per_slide": {"median": int(np.median(n_tiles)), "with_64": int((n_tiles >= 64).sum()), "with_32_or_more": int((n_tiles >= 32).sum())}, "experts": len(tile_scores), "pairs": {}}
    if smoke:
        print(f"smoke: {len(idx)} slides, {len(tile_scores)} experts, tiles per slide from {n_tiles.min()} to {n_tiles.max()}: the pipeline runs")
        return 0
    for n in TILES:
        for name, f in SUMMARIES.items():
            s_mat_all = np.stack([[f(z[:n]) for z in expert] for expert in tile_scores], axis=1)
            res = {}
            for q, neg in QUESTIONS.items():
                keep = np.isin(cls, neg) | (y_all == 1)
                y, g = y_all[keep], g_all[keep]
                s_mat = np.stack([P.ranks(s_mat_all[keep, j]) for j in range(s_mat_all.shape[1])], axis=1)
                ens = s_mat @ P.agreement_weights(s_mat)
                tests = [{"bags": [b[:n] for b, k in zip(bags, keep) if k], "y": y, "group": g} for bags in bags_by_view]
                final = P.adapt(B.own_features(tests), ens, g)
                res[q] = {"combination": {"by_slide": round(float(roc_auc_score(y, ens)), 4), "by_case": round(by_case(y, ens, g), 4)},
                          "frozen self-teaching": {"by_slide": round(float(roc_auc_score(y, final)), 4), "by_case": round(by_case(y, final, g), 4)}}
            out["pairs"][f"{n} tiles | {name}"] = res
    key = lambda n, name: f"{n} tiles | {name}"
    mean_slide = {k: float(np.mean([r[q]["combination"]["by_slide"] for q in QUESTIONS])) for k, r in out["pairs"].items()}
    frozen = out["pairs"][key(*FROZEN)]
    ok = {k: bool(all(r[q]["combination"]["by_case"] >= frozen[q]["combination"]["by_case"] - 0.01 for q in QUESTIONS) and mean_slide[k] >= mean_slide[key(*FROZEN)] + 0.01) for k, r in out["pairs"].items()}
    chosen = max((k for k in ok if ok[k]), key=lambda k: mean_slide[k], default=key(*FROZEN))
    out["mean_by_slide_combination"] = {k: round(v, 4) for k, v in mean_slide.items()}
    out["qualifies"], out["chosen_by_the_rule"] = ok, chosen
    print(f"{out['slides']} slides; tiles per slide: median {out['tiles_per_slide']['median']}, {out['tiles_per_slide']['with_64']} with 64; {out['experts']} experts")
    for q in QUESTIONS:
        print(f"\n{q}   (combination by slide / by case | after frozen self-teaching by slide / by case)")
        for k, r in out["pairs"].items():
            c, a = r[q]["combination"], r[q]["frozen self-teaching"]
            print(f"   {k:26s} {c['by_slide']:.3f} / {c['by_case']:.3f}   |   {a['by_slide']:.3f} / {a['by_case']:.3f}")
    print("\nmean over the three questions, combination by slide:")
    for k, v in mean_slide.items():
        print(f"   {k:26s} {v:.3f}   {'qualifies' if ok[k] else ''}")
    print("chosen by the rule:", chosen)
    (OUT / "tiles_study.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
