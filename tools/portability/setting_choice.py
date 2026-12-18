"""Which setting? One or two scales, one or two encoders, on every held-out set (second draw).

  python tools/portability/setting_choice.py [draw, default 2]

The second draw is the one that has features from both encoders. For every held-out collection, the method of
portable.py with experts from: UNI at 0.40 um per pixel (the setting until 18 December), UNI at both scales,
UNI and Phikon-v2 at 0.40, both encoders at both scales (the setting frozen in docs/portability/CONFIRMATION.md),
and Phikon-v2 at both scales. Printed as "before adaptation / after adaptation".
Writes work/portability/out/variants_draw2.json.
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
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")
draw = int(sys.argv[1]) if len(sys.argv) > 1 else 2
L.LAB["orchid_osmf"] = "orchid"
keys = [("uni", "nd16"), ("uni", "nd11"), ("phikon", "nd16"), ("phikon", "nd11")]
views = [L.load_collections(e, draw, s) for e, s in keys]
osmf = L.align([{"orchid_osmf": P.orchid_osmf(e, draw, s)} for e, s in keys])
views = L.align(views)
tests = [{t: v[t] for t in v if t not in L.TRAIN_ONLY} for v in views]
for j in range(len(tests)):
    tests[j]["orchid_osmf"] = osmf[j]["orchid_osmf"]
variants = {"uni 0.40": [0], "uni both": [0, 1], "uni+phikon 0.40": [0, 2], "uni+phikon both": [0, 1, 2, 3], "phikon both": [2, 3]}
out = {}
for t in tests[0]:
    row = {}
    for name, ids in variants.items():
        r = P.run(views[ids[0]], t, verbose=False, test=tests[ids[0]][t], more=[views[i] for i in ids[1:]], more_tests=[tests[i][t] for i in ids[1:]])
        row[name] = (r["agreement"]["auroc"], r["adapted"]["auroc"])
    out[t] = row
    print(f"{t:14s} " + " | ".join(f"{n}: {c:.3f}/{a:.3f}" for n, (c, a) in row.items()), flush=True)
print("mean adapted:", {n: round(float(np.mean([out[t][n][1] for t in out])), 4) for n in variants})
print("mean combined:", {n: round(float(np.mean([out[t][n][0] for t in out])), 4) for n in variants})
(OUT / f"variants_draw{draw}.json").write_text(json.dumps(out, indent=1))
