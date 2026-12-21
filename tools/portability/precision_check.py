"""How much does numerical precision alone move a fitted classifier? (A robustness note; nothing new is scored.)

  python tools/portability/precision_check.py        # writes work/portability/out/precision_check.json

The tile-level recipe keeps the top 30% of tiles of a cancer picture between rounds (leave_one_out.fit_select). That choice is
discrete, so a difference in the last decimals (another processor, another linear-algebra library) can move a tile in or out and
with it the fitted weights. Results in this repository are identical when re-run on the same software (the clean-clone check);
this script measures what to expect elsewhere. For five collections already scored, in each of the four views, the pooled
classifier of ablation.py is fitted twice on the same teaching tiles, held as 32-bit numbers (as everywhere in the study) and as
64-bit numbers, and the two score the collection's pictures. Reported per view: the rank correlation of the two sets of picture
scores, the AUROC of each, and the largest change of a weight beside the largest weight.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402
from prevalence import collections  # noqa: E402

warnings.filterwarnings("ignore")
NAMES = ("cptac", "sinai, normal against OSCC", "gumed, non-tumour against carcinoma", "orchid", "ndbfine")


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    cols = collections()
    out: dict = {}
    for name in NAMES:
        vs, tests, _ = cols[name]
        rows = []
        for v, (c, t) in enumerate(zip(vs, tests)):
            teachers = {k: x for k, x in c.items() if k not in L.TEST_ONLY}
            model, stats = B.expert(v, "all teachers pooled", teachers, "frozen")
            parts = list(teachers.values())
            bags = [((b - stats[0]) / stats[1]).astype(np.float64) for x in parts for b in x["bags"]]
            wide = L.fit_select(bags, np.concatenate([x["y"] for x in parts]), np.concatenate(L.bag_weights(parts)))
            new_lab = [(bag - stats[0]) / stats[1] for bag in t["bags"]]
            z32, z64 = L.score_bags(model, new_lab, "top"), L.score_bags(wide, new_lab, "top")
            rows.append({"view": " ".join(KEYS[v]), "rank_correlation_of_picture_scores": round(float(spearmanr(z32, z64)[0]), 4),
                         "auroc_32_bit": round(float(roc_auc_score(t["y"], z32)), 4), "auroc_64_bit": round(float(roc_auc_score(t["y"], z64)), 4),
                         "largest_change_of_a_weight": round(float(np.abs(model.coef_ - wide.coef_).max()), 4), "largest_weight": round(float(np.abs(model.coef_).max()), 4)})
        out[name] = rows
        print(name, [(r["rank_correlation_of_picture_scores"], r["auroc_32_bit"], r["auroc_64_bit"]) for r in rows], flush=True)
    flat = [r for rows in out.values() for r in rows]
    out["summary"] = {"lowest_rank_correlation": min(r["rank_correlation_of_picture_scores"] for r in flat),
                      "largest_change_of_auroc_in_a_view": round(max(abs(r["auroc_32_bit"] - r["auroc_64_bit"]) for r in flat), 4),
                      "mean_change_of_auroc_in_a_view": round(float(np.mean([abs(r["auroc_32_bit"] - r["auroc_64_bit"]) for r in flat])), 4)}
    print(out["summary"])
    (OUT / "precision_check.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
