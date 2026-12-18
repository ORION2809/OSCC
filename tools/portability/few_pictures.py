"""How many unlabelled pictures of a new lab does the frozen setting need to combine its experts?

  python tools/portability/few_pictures.py

For every held-out collection (second draw) and for CPTAC: the experts of the frozen setting (UNI and Phikon-v2
at 0.40 and 0.57 um per pixel) score all of its pictures. Then, 200 times for each n in 10, 20, 50, 100:
  - n pictures are drawn at random, without looking at their class
  - the experts' weights come from their agreement on those n pictures alone
  - every picture is scored as the weighted sum of the experts' scores, each expert's score first centred and
    scaled by its mean and spread on the n pictures (so nothing else of the collection is used)
Reported: mean AUROC over the drawings and the level 19 of 20 drawings reach, against the figure with all
pictures. This is the combination step only; the adaptation step is left out because it needs more pictures.
Writes work/portability/out/few_pictures.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import BOTH2, NAMES  # noqa: E402

warnings.filterwarnings("ignore")
COUNTS, REPEATS = (10, 20, 50, 100), 200


def expert_scores(views: list[dict], tests: list[dict], tgt: str) -> np.ndarray:
    """pictures x experts: the raw score of every expert of every view on the target's pictures."""
    cols = []
    for c, t in zip(views, tests):
        for s in [k for k in c if L.LAB[k] != L.LAB[tgt] and k not in L.TEST_ONLY]:
            tr, te = L.standardise([c[s]], t, own=False)
            cols.append(L.score_bags(L.fit_select(tr[0], c[s]["y"], L.bag_weights([c[s]])[0]), te, "top"))
    return np.stack(cols, axis=1)


def with_n(z: np.ndarray, y: np.ndarray, n: int, rng: np.random.Generator) -> float:
    pick = rng.choice(len(y), size=n, replace=False)
    sub = z[pick]
    w = P.agreement_weights(np.stack([P.ranks(sub[:, j]) for j in range(sub.shape[1])], axis=1))
    score = ((z - sub.mean(0)) / (sub.std(0) + 1e-9)) @ w
    return float(roc_auc_score(y, score))


def main() -> int:
    L.LAB["orchid_osmf"], L.LAB["cptac"] = "orchid", "cptac"
    views = L.align([L.load_collections(e, 2, s) for e, s in BOTH2])
    osmf = L.align([{"orchid_osmf": P.orchid_osmf(e, 2, s)} for e, s in BOTH2])
    tests = [{**{t: v[t] for t in v if t not in L.TRAIN_ONLY}, "orchid_osmf": o["orchid_osmf"]} for v, o in zip(views, osmf)]
    try:
        from confirm_cptac import cptac
        for j, c in enumerate(L.align([{"cptac": cptac(e, s)} for e, s in BOTH2])):
            tests[j]["cptac"] = c["cptac"]
    except Exception as exc:                                     # the CPTAC store is not there
        print("CPTAC left out:", exc)
    out: dict = {}
    rng = np.random.default_rng(0)
    for t in tests[0]:
        y = tests[0][t]["y"]
        z = expert_scores(views, [x[t] for x in tests], t)
        full = float(roc_auc_score(y, np.stack([P.ranks(z[:, j]) for j in range(z.shape[1])], axis=1) @ P.agreement_weights(np.stack([P.ranks(z[:, j]) for j in range(z.shape[1])], axis=1))))
        row = {"pictures": int(len(y)), "experts": int(z.shape[1]), "all": round(full, 3)}
        for n in COUNTS:
            if n >= len(y):
                continue
            vals = [with_n(z, y, n, rng) for _ in range(REPEATS)]
            row[str(n)] = {"mean": round(float(np.mean(vals)), 3), "19_of_20": round(float(np.percentile(vals, 5)), 3)}
        out[t] = row
        print(f"{NAMES.get(t, ('CPTAC-HNSCC slides (kept aside)',))[0][:40]:40s} all {row['pictures']:5d} pictures {full:.3f} | " +
              " | ".join(f"{n}: {row[str(n)]['mean']:.3f} (19 of 20 at least {row[str(n)]['19_of_20']:.3f})" for n in COUNTS if str(n) in row), flush=True)
    (OUT / "few_pictures.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
