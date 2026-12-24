"""Encoder features of the Addis Ababa photomicrographs (Mendeley Data d48b5zybck, CC BY 4.0), for PLAN_SECOND.md.

  python tools/portability/addis_features.py <folder with the unpacked pictures>

Reads features/portability/lists/addis_patients.json (one row a patient: id, group, diagnosis, pictures), which is made from the file
names alone and committed before a picture is opened. The scale of every picture is read by the scale tool, because a magnification
does not say how many micrometers a pixel covers. Pictures read outside 0.1 to 1.1 um per pixel are left out. Dense tiles at 0.40 and 0.57 um per pixel with both encoders,
as for SinaiU-OMP. A patient's tiles are put together, shuffled by the patient's name, and at most 64 are kept.
Safe to stop and restart.
"""
from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import OUT, REPO  # noqa: E402

LIST = REPO / "features" / "portability" / "lists" / "addis_patients.json"
STORE = OUT / "store_addis"
RANGE_UM = (0.1, 1.1)
MOST = 64
SHORT = {("uni", "nd16"): "u16", ("uni", "nd11"): "u11", ("phikon", "nd16"): "p16", ("phikon", "nd11"): "p11"}


def load_addis() -> tuple[list[dict], dict]:
    rows = json.loads((STORE / "patients.json").read_text())
    with np.load(STORE / "patients.npz") as z:
        return rows, {k: [z[f"{s}|{q['id']}"].astype(np.float32) for q in rows] for k, s in SHORT.items()}


def main() -> int:
    import new_lab as N
    folder = Path(sys.argv[1]).resolve()
    rows = json.loads(LIST.read_text())
    names = [p for q in rows for p in q["pictures"]]
    lost = [n for n in names if not (folder / n).is_file()]
    if lost:
        print(f"{len(lost)} of {len(names)} listed pictures are not in {folder}, such as {lost[0]}")
        return 2
    STORE.mkdir(parents=True, exist_ok=True)
    read = N.measure_scales(folder, names, STORE)
    um = {n: float(v) for n, v in read.items() if v and RANGE_UM[0] <= v <= RANGE_UM[1]}
    print(f"{len(names)} pictures of {len(rows)} patients; {sum(v is None for v in read.values())} without a scale, {sum(bool(v) for v in read.values()) - len(um)} outside {RANGE_UM}", flush=True)
    kept, bags = N.features(folder, [n for n in names if n in um], um, STORE)
    at = {n: i for i, n in enumerate(kept)}
    out, done = {}, []
    for q in rows:
        i = [at[n] for n in q["pictures"] if n in at]
        x = {k: np.concatenate([bags[k][j] for j in i]) for k in SHORT} if i else None
        if x is None or min(len(v) for v in x.values()) < 3:
            print(f"  left out: {q['id']} ({q['group']}), {len(i)} usable pictures", flush=True)
            continue
        for k, v in x.items():                                           # the two encoders see the same tiles, so they keep the same order
            o = np.random.default_rng(zlib.crc32(f"{q['id']}|{k[1]}".encode())).permutation(len(v))[:MOST]
            out[f"{SHORT[k]}|{q['id']}"] = v[o].astype(np.float16)
        done.append({**{k: q[k] for k in ("id", "group", "diagnosis")}, "pictures_used": len(i), "um": [um[kept[j]] for j in i]})
    np.savez(STORE / "patients.npz", **out)
    (STORE / "patients.json").write_text(json.dumps(done, indent=0))
    print(f"done: {len(done)} of {len(rows)} patients in the store")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
