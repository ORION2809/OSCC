"""Which physical scale? Every held-out set at about 0.40 and 0.57 um per pixel, and with both together.

  python tools/portability/scale_choice.py [encoder, default uni] [scales, default nd16,nd11] [draws, default 1,2]

The first standard scale, 0.40 um per pixel ("nuclei at 16 px"), was chosen for convenience. The encoders were
trained at about 0.5. For each draw and each held-out collection:
  - the method (portable.py) with every tile at 0.40, with every tile at 0.57, and with experts at both scales
    side by side (the agreement step weighs them)
  - the yardstick at each scale: the same recipe trained inside the collection, whole patients held out
    (Rahman: a fifth of its numbering at a time; ORCHID: its clean camera)
Only collections and pictures present at every scale asked for are used, so the columns are comparable
(with nd8, about 0.80, that leaves the microscope-camera collections: TCGA and ORCHID were not computed there).
Writes work/portability/out/scale_choice[_encoder][_scales].json and .txt.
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
from rahman_yardstick import numbering_blocks  # noqa: E402
from scoreboard import inside  # noqa: E402

warnings.filterwarnings("ignore")
UM = {"nd16": "0.40", "nd11": "0.57", "nd8": "0.80"}


def yardstick(t: str, c: dict) -> list:
    if t.startswith("rahman"):
        c = dict(c, group=numbering_blocks(c["id"], c["y"]))
    elif t.startswith("orchid"):
        c = L.subset(c, list(np.flatnonzero(c["stratum"] == "1280")))
    a, ci = inside(c)
    return [round(a, 3), [round(v, 3) for v in ci]]


def main() -> int:
    encoder = sys.argv[1] if len(sys.argv) > 1 else "uni"
    SCALES = {s: UM[s] for s in (sys.argv[2].split(",") if len(sys.argv) > 2 else ("nd16", "nd11"))}
    L.LAB["orchid_osmf"] = "orchid"
    out: dict = {}
    lines = []
    draws = [int(d) for d in sys.argv[3].split(",")] if len(sys.argv) > 3 else [1, 2]
    for draw in draws:
        views = [L.load_collections(encoder, draw, s) for s in SCALES]
        osmf = [{"orchid_osmf": P.orchid_osmf(encoder, draw, s)} for s in SCALES] if all("orchid" in v for v in views) else None
        views = L.align(views)
        tests = [{t: v[t] for t in v if t not in L.TRAIN_ONLY} for v in views]
        if osmf:
            osmf = L.align(osmf)
            for j in range(len(tests)):
                tests[j]["orchid_osmf"] = osmf[j]["orchid_osmf"]
        lines.append(f"draw {draw}, encoder {encoder}; collections at both scales: " + ", ".join(views[0]))
        for t in tests[0]:
            row = {}
            for j, s in enumerate(SCALES):
                r = P.run(views[j], t, verbose=False, test=tests[j][t])
                row[s] = {"combined": r["agreement"], "adapted": r["adapted"], "experts_alone": r["single"], "inside": yardstick(t, tests[j][t])}
            r = P.run(views[0], t, verbose=False, test=tests[0][t], more=views[1:], more_tests=[x[t] for x in tests[1:]])
            row["both"] = {"combined": r["agreement"], "adapted": r["adapted"], "weights": r["weights"]}
            out.setdefault(f"draw{draw}", {})[t] = row
            lines.append(f"   {t:14s} " + " | ".join(f"{SCALES[s]}: {row[s]['adapted']['auroc']:.3f} [{row[s]['adapted']['ci'][0]:.2f}-{row[s]['adapted']['ci'][1]:.2f}], inside {row[s]['inside'][0]:.3f}"
                                                 for s in SCALES) + f" | both: {row['both']['adapted']['auroc']:.3f} [{row['both']['adapted']['ci'][0]:.2f}-{row['both']['adapted']['ci'][1]:.2f}]")
            print(lines[-1], flush=True)
    tag = ("" if encoder == "uni" else f"_{encoder}") + ("" if list(SCALES) == ["nd16", "nd11"] else "_" + "_".join(SCALES)) + ("" if draws == [1, 2] else "_draw" + "".join(map(str, draws)))
    (OUT / f"scale_choice{tag}.json").write_text(json.dumps(out, indent=1))
    (OUT / f"scale_choice{tag}.txt").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
