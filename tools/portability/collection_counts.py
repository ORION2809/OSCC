"""Counts behind the manuscript's table of collections, read from the feature stores.

  python tools/portability/collection_counts.py      # writes work/portability/out/collection_counts.json

For every teaching set (frozen setting: second draw, pictures present for both encoders and both scales) and every
collection kept aside: pictures or slides not cancer / cancer, the number of patients, cases or slides they come from
(the unit that is resampled for intervals), tiles per picture at about 0.40 um per pixel, and for TCGA the hospitals.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
from confirm_cptac import KEYS, cptac  # noqa: E402
from paths import OUT  # noqa: E402


def row(c: dict) -> dict:
    n = np.array([len(b) for b in c["bags"]])
    y = c["y"]
    out = {"not_cancer": int((y == 0).sum()), "cancer": int((y == 1).sum()), "units_resampled": int(len(np.unique(c["group"]))),
           "units_not_cancer": int(len(np.unique(c["group"][y == 0]))), "units_cancer": int(len(np.unique(c["group"][y == 1]))),
           "tiles_per_picture_median": int(np.median(n)), "tiles_per_picture_range": [int(n.min()), int(n.max())]}
    if len(np.unique(c["stratum"])) > 1:
        out["strata"] = int(len(np.unique(c["stratum"])))
    return out


def main() -> int:
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    out = {"teaching_and_held_out_in_turn": {k: row(v) for k, v in views[0].items()}}
    osmf = B.scoreboard_tests(views)[0]["orchid_osmf"]
    out["teaching_and_held_out_in_turn"]["orchid_osmf"] = row(osmf)
    kept = {"cptac": L.align([{"cptac": cptac(e, s)} for e, s in KEYS])[0]["cptac"]}
    for name in ("sinai", "gumed"):
        t = B.LOADERS[name]("uni", "nd16")
        kept[name] = t
        field = "kind" if name == "sinai" else "cls"
        out.setdefault("by_kind", {})[name] = {str(k): int((t[field] == k).sum()) for k in sorted(set(t[field]))}
    out["kept_aside"] = {k: row(v) for k, v in kept.items()}
    (OUT / "collection_counts.json").write_text(json.dumps(out, indent=1))
    for block in ("teaching_and_held_out_in_turn", "kept_aside"):
        for k, r in out[block].items():
            print(f"{k:16s} {r['not_cancer']:5d} / {r['cancer']:5d}   units {r['units_resampled']:5d} ({r['units_not_cancer']} / {r['units_cancer']})   tiles {r['tiles_per_picture_median']} {r['tiles_per_picture_range']}" + (f"   strata {r['strata']}" if "strata" in r else ""))
    print(out["by_kind"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
