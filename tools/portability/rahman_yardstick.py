"""Rahman has no patient numbers. How much of its "trained inside" level comes from pictures of the same slide?

  python tools/portability/rahman_yardstick.py

The files are numbered 1..N within each class and magnification. If the numbers follow the order of capture,
neighbouring numbers are fields of the same slide, and holding out single pictures lets a model meet the test
slide in training. Two checks:
  1. are pictures with neighbouring numbers more alike (cosine of mean tile features) than pictures far apart?
  2. the inside yardstick with single pictures held out (as in the scoreboard) against whole runs of
     consecutive numbers held out (5 runs per class), the closest thing to holding out patients.
Writes work/portability/out/rahman_yardstick.json.
"""
from __future__ import annotations

import json
import re
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import inside_scores  # noqa: E402

warnings.filterwarnings("ignore")


def numbering_blocks(names: np.ndarray, y: np.ndarray, parts: int = 5) -> np.ndarray:
    """Runs of consecutive file numbers within each class: `parts` runs per class, paired across the classes."""
    num = np.array([int(re.search(r"_(\d+)\.jpg$", n).group(1)) for n in names])
    blocks = np.zeros(len(y), int)
    for cls in (0, 1):
        k = np.flatnonzero(y == cls)
        for b, part in enumerate(np.array_split(k[np.argsort(num[k])], parts)):
            blocks[part] = b
    return blocks.astype(str)


def main() -> int:
    cols = L.load_collections("uni")                              # the same pictures and tiles as the scoreboard
    out: dict = {}
    for mag in ("100x", "400x"):
        c = cols[f"rahman{mag[:3]}"]
        names, y, bags = c["group"], c["y"], c["bags"]
        num = np.array([int(re.search(r"_(\d+)\.jpg$", n).group(1)) for n in names])
        x = np.stack([b.mean(0) for b in bags])
        x = x - x.mean(0)
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        near = {}
        for cls in (0, 1):
            k = np.flatnonzero(y == cls)
            order = k[np.argsort(num[k])]
            sim = x[order] @ x[order].T
            n = len(order)
            for lag in (1, 2, 5, 20):
                near.setdefault(str(lag), []).extend(sim[np.arange(n - lag), np.arange(lag, n)].tolist())
            near.setdefault("any", []).extend(sim[np.triu_indices(n, 1)].tolist())
        near = {k: round(float(np.mean(v)), 3) for k, v in near.items()}
        blocks = np.zeros(len(y), int)                              # five runs of consecutive numbers per class, paired across classes
        for cls in (0, 1):
            k = np.flatnonzero(y == cls)
            order = k[np.argsort(num[k])]
            for b, part in enumerate(np.array_split(order, 5)):
                blocks[part] = b
        small = np.zeros(len(y), dtype=object)                      # runs of ten consecutive numbers, folds drawn at random among them
        for cls in (0, 1):
            k = np.flatnonzero(y == cls)
            order = k[np.argsort(num[k])]
            for j, i in enumerate(order):
                small[i] = f"{cls}-{j // 10}"
        res = {}
        for tag, g in (("single pictures held out", names), ("runs of 10 numbers held out", small.astype(str)),
                       ("a fifth of the numbering held out", blocks.astype(str))):
            z = inside_scores({"y": y, "group": g, "bags": bags})
            a, ci = L.auc_ci(y, z, g, n=300)
            res[tag] = [round(a, 3), [round(v, 3) for v in ci]]
        out[mag] = {"n": [int((y == 0).sum()), int((y == 1).sum())], "similarity_by_distance_in_numbering": near, "inside": res}
        print(f"Rahman {mag}: {out[mag]['n'][0]} normal, {out[mag]['n'][1]} OSCC")
        print("   mean similarity of two pictures of one class, by distance in the numbering: " + ", ".join(f"{k}: {v:.2f}" for k, v in near.items()))
        for tag, (a, ci) in res.items():
            print(f"   trained inside, {tag:36s} {a:.2f} [{ci[0]:.2f}-{ci[1]:.2f}]")
    (OUT / "rahman_yardstick.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
