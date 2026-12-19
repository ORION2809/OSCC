"""Where the second judge helps and harms on the Gdańsk slides: the carcinoma slides read by site and by diagnosis.
Added after the runs, not in the plan (docs/portability/CONFIRMATION.md, result 13).

  python tools/portability/gumed_by_cancer.py

For each of the three questions and each group of carcinoma slides: AUROC of that group against the question's non-cancer
slides, under the frozen method, the round 2 recipe (the one of the confirmation) and the round 3 recipe; and the share of
the group that taught "not cancer" in round 2's teaching step. Benign teacher: SinaiU-OMP.
Writes work/portability/out/gumed_by_cancer.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from confirm_gumed import QUESTIONS  # noqa: E402
from paths import OUT  # noqa: E402


def main() -> int:
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    out: dict = {}
    for q, neg in QUESTIONS.items():
        tests = [B.pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in labs["gumed"]]
        y, g, kind, dg = tests[0]["y"], tests[0]["group"], tests[0]["kind"], tests[0]["diagnosis"]
        t1 = P.ranks(B.run_aware(views, tests, [{}] * len(KEYS), "frozen")["_scores"])
        m2 = B.second_judge({"sinai": labs["sinai"]}, tests)
        r2 = B.two_judges(tests, t1, m2)
        r3 = B.two_judges(tests, t1, B.second_judge_v2(views, {"sinai": labs["sinai"]}, tests))
        pseudo = B.judges_pseudo(t1, m2)
        res = {}
        print(f"\n{q}")
        groups = [("site: " + s, kind == s) for s in ("mouth", "throat", "larynx")] + [("diagnosis: " + d, (dg == d) & (y == 1)) for d in sorted(set(dg[y == 1]))]
        for name, sel in groups:
            if sel.sum() < 3:
                continue
            m = sel | (y == 0)
            res[name] = {"slides": int(sel.sum()), "cases": int(len(np.unique(g[sel]))), "frozen": round(float(roc_auc_score(y[m], t1[m])), 3),
                         "second_judge_alone": round(float(roc_auc_score(y[m], m2[m])), 3), "round_2": round(float(roc_auc_score(y[m], r2[m])), 3),
                         "round_3": round(float(roc_auc_score(y[m], r3[m])), 3), "share_that_taught_not_cancer_in_round_2": round(float((pseudo[sel] == 0).mean()), 2)}
            r = res[name]
            print(f"   {name[:58]:58s} {r['slides']:3d} slides, {r['cases']:2d} cases: frozen {r['frozen']:.3f}  judge alone {r['second_judge_alone']:.3f}  round 2 {r['round_2']:.3f}  round 3 {r['round_3']:.3f}"
                  f"  taught 'not cancer' {r['share_that_taught_not_cancer_in_round_2']:.2f}")
        out[q] = res
    (OUT / "gumed_by_cancer.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
