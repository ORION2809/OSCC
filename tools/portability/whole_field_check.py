"""Do low-magnification pictures need more than 16 tiles? Every held-out set, 16 tiles against the whole field.

  python tools/portability/fetch_parallel.py rahman "First Set"       # Rahman's 100x pictures
  python tools/portability/fetch_parallel.py ndb coarse               # NDB-UFES's low-magnification pictures
  python tools/portability/stream_features.py rahman wide             # up to 64 tiles a picture
  python tools/portability/stream_features.py ndb wide
  python tools/portability/whole_field_check.py

At 0.40 um per pixel 16 tiles cover about a tenth of a Rahman 100x or NDB coarse picture, and with fewer than 16
tiles the result falls. With the whole field cut (up to 64 tiles) it barely moves: Rahman 100x 0.88 to 0.89 and
its own model 0.93 to 0.94, NDB coarse unchanged, the other sets within 0.01 either way. Not adopted.
Result: docs/portability/evidence/whole_field_tiles.txt.
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402

warnings.filterwarnings("ignore")


def main() -> int:
    L.LAB["orchid_osmf"] = "orchid"
    for draw in (1, 2):
        res: dict = {}
        for wide in ("0", "1"):
            os.environ["ORALPATH_WIDE"] = wide
            cols = L.load_collections("uni", draw, "nd16")
            tests = {t: cols[t] for t in cols if t not in L.TRAIN_ONLY}
            tests["orchid_osmf"] = P.orchid_osmf("uni", draw)
            for t, test in tests.items():
                res.setdefault(t, {})[wide] = P.run(cols, t, verbose=False, test=test)
        print(f"draw {draw}")
        for t, r in res.items():
            a, b = r["0"]["adapted"], r["1"]["adapted"]
            print(f"   {t:14s} 16 tiles {a['auroc']:.3f} [{a['ci'][0]:.2f}-{a['ci'][1]:.2f}]   whole field {b['auroc']:.3f} [{b['ci'][0]:.2f}-{b['ci'][1]:.2f}]", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
