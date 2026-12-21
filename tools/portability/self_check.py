"""Can the method tell, without labels, how well it is doing on a new lab? (Exploratory, 21 December.)

  python tools/portability/self_check.py

A lab that runs new_lab.py gets scores and no accuracy: it has no labels. Three readings can be taken from the experts'
scores on the lab's pictures with no label at all:
  agreement    the mean correlation between two experts' scores
  leading      the share of the experts' common direction: the largest eigenvalue of their correlation matrix over
               the number of experts (the spectral reasoning behind the combination says this grows with the experts'
               accuracy as long as their mistakes are independent)
  two groups   how far apart the two groups of a two-group mixture of the combined score lie (Ashman's D)
This script takes them on every collection the method has been scored on (each held out; its own lab's teachers
left out, as on the scoreboard), next to the AUROC the combination and the frozen method actually reach there, and
asks whether the readings rise and fall with the AUROC.

Fixed before any figure was looked at: Spearman correlation over the collections between each reading and the AUROC
of the combination. A reading is called useful if the correlation is 0.7 or more and every collection below 0.90 is
in the lowest third of the reading. The same once more with cancer thinned to a tenth of each collection (one
drawing), since a reading that moves more with the share of cancer than with accuracy is of no use to a lab.
Nothing is tuned here and nothing new is scored: all these collections were scored before.
Writes work/portability/out/self_check.json.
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
from scipy.stats import spearmanr  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.mixture import GaussianMixture  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402
from prevalence import collections, draw  # noqa: E402

warnings.filterwarnings("ignore")
READINGS = ("agreement", "leading", "two groups")


def readings(experts: np.ndarray, combined: np.ndarray) -> dict[str, float]:
    c = np.corrcoef(experts, rowvar=False)
    k = len(c)
    gm = GaussianMixture(2, random_state=0).fit(combined.reshape(-1, 1))
    m, v = gm.means_.ravel(), gm.covariances_.ravel()
    return {"agreement": float((c.sum() - k) / (k * (k - 1))), "leading": float(np.linalg.eigvalsh(c)[-1] / k), "two groups": float(np.sqrt(2) * abs(m[0] - m[1]) / np.sqrt(v[0] + v[1]))}


def one(vs: list[dict], tests: list[dict]) -> dict[str, float]:
    y = tests[0]["y"]
    r = B.run_aware(vs, tests, [{}] * len(KEYS), "frozen")
    return {**readings(r["_experts"], r["_combined"]), "auroc_combination": float(roc_auc_score(y, r["_combined"])), "auroc_frozen": float(roc_auc_score(y, r["_scores"])),
            "experts": int(r["_experts"].shape[1]), "pictures": int(len(y)), "cancer_share": float((y == 1).mean())}


def table(rows: dict[str, dict], title: str) -> dict:
    print(f"\n{title}")
    print(f"   {'collection':44s} {'AUROC comb.':>11s} {'frozen':>7s} {'agreement':>10s} {'leading':>8s} {'two groups':>10s}")
    for name, r in sorted(rows.items(), key=lambda kv: kv[1]["auroc_combination"]):
        print(f"   {name[:44]:44s} {r['auroc_combination']:11.3f} {r['auroc_frozen']:7.3f} {r['agreement']:10.3f} {r['leading']:8.3f} {r['two groups']:10.2f}")
    a = np.array([r["auroc_combination"] for r in rows.values()])
    out = {}
    for k in READINGS:
        v = np.array([r[k] for r in rows.values()])
        rho = float(spearmanr(v, a)[0])
        third = np.sort(v)[max(0, len(v) // 3 - 1)]
        low_ok = bool(all(v[i] <= third for i in np.flatnonzero(a < 0.90))) if (a < 0.90).any() else None
        out[k] = {"spearman_with_auroc": round(rho, 2), "every_collection_below_0.90_in_the_lowest_third": low_ok, "useful": bool(rho >= 0.7 and low_ok is not False)}
        print(f"   {k:10s} Spearman with the AUROC of the combination {rho:+.2f}; collections below 0.90 all in its lowest third: {low_ok}; useful by the rule: {out[k]['useful']}")
    return out


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    cols = collections()
    labs = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    views = next(iter(cols.values()))[0]
    full_views = cols["cptac"][0]
    cols["sinai, normal and benign lesions against OSCC"] = (full_views, labs["sinai"], {})
    g0 = labs["gumed"]
    cols["gumed, benign tumours against carcinoma"] = (full_views, [B.pick(t, (t["cls"] == "benign_tumour") | (t["y"] == 1)) for t in g0], {})
    cols["gumed, all non-cancer against carcinoma"] = (full_views, g0, {})
    natural, thin = {}, {}
    rng = np.random.default_rng(0)
    for name, (vs, tests, _) in cols.items():
        natural[name] = one(vs, tests)
        idx = draw(tests[0], 0.10, rng)
        if idx is not None:
            keep = np.zeros(len(tests[0]["y"]), bool)
            keep[idx] = True
            thin[name] = one(vs, [B.pick(t, keep) for t in tests])
        print(f"   done: {name}", flush=True)
    out = {"collections": natural, "summary": table(natural, "Every collection as it is"),
           "cancer_a_tenth": thin, "summary_cancer_a_tenth": table(thin, "Cancer thinned to a tenth of each collection (one drawing)")}
    both = [n for n in thin]
    for k in READINGS:
        d = np.array([thin[n][k] - natural[n][k] for n in both])
        out.setdefault("change_when_cancer_is_thinned", {})[k] = {"median": round(float(np.median(d)), 3), "median_as_it_is": round(float(np.median([natural[n][k] for n in both])), 3)}
        print(f"   {k:10s} as it is (median over collections) {np.median([natural[n][k] for n in both]):.3f}; change when cancer is thinned to a tenth {np.median(d):+.3f}")
    (OUT / "self_check.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
