"""Measure nuclear diameter (pixels) for every image on disk and summarise it per acquisition group.

  python tools/portability/measure_scale.py
Writes work/portability/out/scale_table.json: per-image diameters and the median per group. Images already
measured are not measured again.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from image_sets import everything  # noqa: E402
from paths import OUT  # noqa: E402
from scale import load_rgb, nuclear_diameter  # noqa: E402

TABLE = OUT / "scale_table.json"


def main() -> int:
    table = json.loads(TABLE.read_text()) if TABLE.exists() else {"images": {}}
    recs = everything()
    todo = [r for r in recs if r["path"] not in table["images"]]
    print(f"{len(recs)} images on disk, {len(todo)} to measure", flush=True)
    for i, r in enumerate(todo, 1):
        try:
            d = nuclear_diameter(load_rgb(r["path"]))["diameter_px"]
        except Exception as e:  # a truncated download, for instance
            print("skip", r["path"], e)
            continue
        table["images"][r["path"]] = {"group": r["group"], "cls": r["cls"], "diameter_px": round(float(d), 2), "width": r["width"]}
        if i % 25 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
            TABLE.write_text(json.dumps(table))
    groups: dict[str, list[float]] = {}
    for v in table["images"].values():
        groups.setdefault(v["group"], []).append(v["diameter_px"])
    table["groups"] = {g: {"n": len(v), "median_px": round(float(np.median(v)), 2), "p25": round(float(np.percentile(v, 25)), 2),
                           "p75": round(float(np.percentile(v, 75)), 2)} for g, v in sorted(groups.items())}
    TABLE.write_text(json.dumps(table, indent=1))
    for g, v in table["groups"].items():
        print(f"{g:28s} n={v['n']:4d}  median {v['median_px']:7.1f} px  (25-75%: {v['p25']:.1f}-{v['p75']:.1f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
