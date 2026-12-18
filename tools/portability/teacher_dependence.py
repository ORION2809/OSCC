"""Does a kept-aside result rest on one teacher? The frozen setting again, with one teaching lab taken away at a time.

  python tools/portability/teacher_dependence.py

Added after the confirmation runs, not part of their plan (docs/portability/CONFIRMATION.md). Nothing is tuned:
the same frozen setting (UNI and Phikon-v2 experts at 0.40 and 0.57 um per pixel, second draw), the same pictures,
the primary question of each collection kept aside:
  cptac        normal against tumour slides
  alexandria   its 100x set, normal against OSCC (the Alexandria teacher is left out anyway)
  sinai        normal against OSCC; and, for information, normal and benign lesions against OSCC
A teaching lab is all of a lab's sets together: Rahman is its 100x and 400x sets, NDB-UFES its fine and coarse ones.
The inside bars are read from the saved confirmation files. Writes work/portability/out/teacher_dependence.json.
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
from confirm_cptac import KEYS, MARGIN, cptac  # noqa: E402
from confirm_kept_aside import questions  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import saved  # noqa: E402
from stream_features import load_store  # noqa: E402

warnings.filterwarnings("ignore")
LABS = {"Rahman": ("rahman100", "rahman400"), "ORCHID": ("orchid_teacher",), "TCGA": ("tcga",), "NDB-UFES": ("ndbfine", "ndbcoarse"),
        "Alexandria": ("alexandria400",), "OCDC": ("ocdc",)}


def kept_aside_tests(name: str) -> dict[str, list[dict]]:
    """question -> the test set at each of the four (encoder, scale) keys, as confirm_kept_aside.py builds them."""
    stores = {e: load_store(name, pooled=False, preset="dense", encoder=e) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    out = {}
    for q, picks in questions(name, rec).items():
        idx, y = [i for i, _ in picks], np.array([lab for _, lab in picks])
        tests = []
        for e, s in KEYS:
            r, feats = stores[e]
            pos = {x["name"]: n for n, x in enumerate(r)}
            tests.append({"bags": [feats[s][pos[rec[i]["name"]]] for i in idx], "y": y, "group": np.array([str(rec[i].get("case") or rec[i]["name"]) for i in idx]),
                          "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["name"] for i in idx])})
        out[q] = tests
    return out


def main() -> int:
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    L.LAB["cptac"] = "cptac"
    cases = {"CPTAC-HNSCC, normal against tumour slides": ("cptac", [v["cptac"] for v in L.align([{"cptac": cptac(e, s)} for e, s in KEYS])],
                                                           max(v[0] for v in saved("confirm_cptac.json")["inside"].values()))}
    for name in ("alexandria", "sinai"):
        done = saved(f"confirm_{name}.json")
        for n, (q, tests) in enumerate(kept_aside_tests(name).items()):
            if name == "alexandria" and n > 0:
                continue                                          # its second question scores 1.000 with every expert alone
            cases[f"{'Alexandria' if name == 'alexandria' else 'SinaiU-OMP'}, {q}"] = (name, tests, max(v[0] for v in done[q]["inside"].values()))
    out: dict = {"margin": MARGIN}
    for title, (name, tests, bar) in cases.items():
        L.LAB["kept_aside"] = name
        target = "cptac" if name == "cptac" else "kept_aside"
        rows = {}
        print(f"\n{title} (trained inside: {bar:.3f})")
        for lab, sets in {"none (the planned run)": (), **LABS}.items():
            if name == "alexandria" and lab == "Alexandria":
                continue
            vs = [{k: v for k, v in view.items() if k not in sets} for view in views]
            r = P.run(vs[0], target, verbose=False, test=tests[0], more=vs[1:], more_tests=tests[1:])
            a, ci = r["adapted"]["auroc"], r["adapted"]["ci"]
            rows[lab] = {"combined": r["agreement"]["auroc"], "adapted": [a, ci], "within_margin": bool(a >= bar - MARGIN)}
            print(f"   teacher taken away: {lab:24s} combined {r['agreement']['auroc']:.3f}, adapted {a:.3f} [{ci[0]:.2f}-{ci[1]:.2f}]  {'within' if a >= bar - MARGIN else 'outside'} {MARGIN} of the inside bar")
        out[title] = {"inside": bar, "teacher_taken_away": rows}
    (OUT / "teacher_dependence.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
