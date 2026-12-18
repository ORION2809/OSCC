"""Can pictures of tissue no teacher has seen be flagged without labels? (Tried once on 19 December: no.)

  python tools/portability/unfamiliar.py

The frozen method calls about three in ten pictures of two benign tumours cancer on SinaiU-OMP (CONFIRMATION.md,
result 3). A flag for "tissue unlike anything the teachers hold" would let it refuse instead. The simplest such
flag, with its design fixed before any figure was looked at: UNI at 0.57 um per pixel, every lab's tiles
standardised by its own statistics, novelty of a tile = 1 - cosine similarity to its 5th nearest tile among the
teachers' tiles (at most 6000 tiles a teacher), novelty of a picture = mean over its tiles. Read on SinaiU-OMP
(scale read per picture) by kind, and on every teacher lab held out in turn, to see what a new lab alone does to
the measure. Exploratory: SinaiU-OMP had been scored before this was tried, and nothing untouched is left to
confirm it on. Writes work/portability/out/unfamiliar_sinai.json.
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
from paths import OUT  # noqa: E402
from stream_features import load_store  # noqa: E402

warnings.filterwarnings("ignore")
SCALE, K, CAP = "nd11", 5, 6000
rng = np.random.default_rng(0)


def unit(bags):
    x = np.concatenate(bags)
    m, s = x.mean(0), x.std(0) + 1e-6
    out = []
    for b in bags:
        z = (b - m) / s
        out.append(z / (np.linalg.norm(z, axis=1, keepdims=True) + 1e-9))
    return out

cols = L.load_collections("uni", 2, SCALE)
teach = {k: v for k, v in cols.items() if k not in L.TEST_ONLY}
ref = {}
for k, c in teach.items():
    t = np.concatenate(unit(c["bags"]))
    if len(t) > CAP:
        t = t[rng.choice(len(t), CAP, replace=False)]
    ref[k] = t.astype(np.float32)
    print(f"teacher {k}: {len(c['bags'])} pictures, {len(ref[k])} reference tiles")

def novelty(bags, reference):
    out = []
    for b in bags:
        sim = b.astype(np.float32) @ reference.T
        kth = np.sort(sim, axis=1)[:, -K]
        out.append(float(np.mean(1 - kth)))
    return np.array(out)

print("\ncontrol: each teacher lab held out in turn (reference: the other labs)")
ctrl = {}
for k, c in teach.items():
    others = np.concatenate([ref[j] for j in ref if L.LAB[j] != L.LAB[k]])
    nv = novelty(unit(c["bags"]), others)
    y = c["y"]
    ctrl[k] = nv
    print(f"   {k:16s} not cancer {np.median(nv[y == 0]):.3f}   cancer {np.median(nv[y == 1]):.3f}   all 10th-90th pct {np.percentile(nv, 10):.3f}-{np.percentile(nv, 90):.3f}")

rec, feats = load_store("sinai_each", pooled=False, preset="dense", encoder="uni")
bags = feats[SCALE]
keep = [i for i, b in enumerate(bags) if len(b)]
rec, bags = [rec[i] for i in keep], [bags[i] for i in keep]
allref = np.concatenate(list(ref.values()))
nv = novelty(unit(bags), allref)
kinds = np.array([r["cls"] for r in rec])
print(f"\nSinaiU-OMP (scale per picture), {len(rec)} pictures, reference: all {len(ref)} teacher sets")
for k in sorted(set(kinds)):
    v = nv[kinds == k]
    print(f"   {k:28s} {len(v):3d} pictures, novelty median {np.median(v):.3f} (25th-75th pct {np.percentile(v, 25):.3f}-{np.percentile(v, 75):.3f})")
cancer = np.array([r["label"] == 1 for r in rec])
print("\nis a kind more unfamiliar than the OSCC pictures? AUROC of novelty, kind against OSCC:")
res = {}
for k in sorted(set(kinds[~cancer])):
    m = (kinds == k) | cancer
    a = roc_auc_score((kinds[m] == k).astype(int), nv[m])
    res[k] = round(float(a), 3)
    print(f"   {k:28s} {a:.3f}")
benign = ~cancer & (kinds != "normal")
m = benign | cancer
print(f"   all benign lesions together    {roc_auc_score(benign[m].astype(int), nv[m]):.3f}")
res["all benign lesions together"] = round(float(roc_auc_score(benign[m].astype(int), nv[m])), 3)
(OUT / "unfamiliar_sinai.json").write_text(json.dumps({
    "scale": SCALE, "neighbour": K, "auroc_of_novelty_kind_against_oscc": res,
    "novelty_median_by_kind": {k: round(float(np.median(nv[kinds == k])), 3) for k in sorted(set(kinds))},
    "control_teacher_lab_held_out_median_not_cancer_cancer": {k: [round(float(np.median(v[teach[k]["y"] == 0])), 3), round(float(np.median(v[teach[k]["y"] == 1])), 3)] for k, v in ctrl.items()}}, indent=1))
