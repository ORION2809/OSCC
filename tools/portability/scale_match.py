"""Can the right scale for a new collection be found with no labels and no metadata?

  python tools/portability/scale_match.py <reference collection> <new collection>

Idea: resample the new collection at several scales, and keep the scale at which its tile features look most
like the reference collection's tile features. Three label-free measures of "looks like" are compared
(lower = more alike):
  frechet   Frechet distance between the two feature clouds (64 principal components of the reference)
  knn       mean cosine distance from each new tile to its 5th nearest reference tile
  tell      how well a linear classifier can tell reference tiles from new tiles (cross-validated AUROC)

Printed as grids: rows = setting of the reference, columns = setting of the new collection. If scale is what
separates the collections, each row's minimum should sit where the transfer AUROC grid has its maximum.
Writes out/scale_match_<reference>_<new>.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy import linalg
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler, normalize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import SETTINGS, load_cache  # noqa: E402
from image_sets import everything  # noqa: E402
from paths import OUT  # noqa: E402

warnings.filterwarnings("ignore")
SCALES = [s for s in SETTINGS if s != "whole"]


def tile_cloud(cache: dict, setting: str, paths: list[str], cap: int = 1500, seed: int = 0) -> np.ndarray:
    x = np.concatenate([cache[f"{setting}|{p}"].astype(np.float32) for p in paths])
    if len(x) > cap:
        x = x[np.random.default_rng(seed).choice(len(x), cap, replace=False)]
    return x


def frechet(a: np.ndarray, b: np.ndarray) -> float:
    pca = PCA(n_components=min(64, len(a) - 1, len(b) - 1)).fit(a)
    a, b = pca.transform(a), pca.transform(b)
    ma, mb = a.mean(0), b.mean(0)
    ca, cb = np.cov(a, rowvar=False), np.cov(b, rowvar=False)
    covmean = linalg.sqrtm(ca @ cb)
    if np.iscomplexobj(covmean):
        covmean = covmean.real
    return float(((ma - mb) ** 2).sum() + np.trace(ca + cb - 2 * covmean))


def knn(a: np.ndarray, b: np.ndarray, k: int = 5) -> float:
    nn = NearestNeighbors(n_neighbors=min(k, len(a)), metric="cosine").fit(normalize(a))
    return float(nn.kneighbors(normalize(b))[0][:, -1].mean())


def tell(a: np.ndarray, b: np.ndarray) -> float:
    x = StandardScaler().fit_transform(np.concatenate([a, b]))
    y = np.r_[np.zeros(len(a)), np.ones(len(b))]
    p = cross_val_predict(LogisticRegression(C=0.01, max_iter=2000), x, y, cv=5, method="decision_function")
    return float(roc_auc_score(y, p))


def show(title: str, grid: np.ndarray, fmt: str) -> None:
    print(f"\n{title}  (rows: reference setting, columns: new-collection setting; * = lowest in the row)")
    print(" " * 8 + "".join(f"{s:>9s}" for s in SCALES))
    for s, row in zip(SCALES, grid):
        j = int(np.argmin(row))
        print(f"{s:>8s}" + "".join(f"{format(v, fmt):>8s}{'*' if k == j else ' '}" for k, v in enumerate(row)))


def main() -> int:
    ref_name, new_name = sys.argv[1], sys.argv[2]
    cache = load_cache()
    recs = everything()
    have = lambda r: all(f"{s}|{r['path']}" in cache for s in SETTINGS)  # noqa: E731
    ref = [r["path"] for r in recs if r["collection"] == ref_name and have(r)]
    new = [r["path"] for r in recs if r["collection"] == new_name and have(r)]
    print(f"reference {ref_name}: {len(ref)} images; new {new_name}: {len(new)} images (labels are not used)")
    clouds_ref = {s: tile_cloud(cache, s, ref) for s in SCALES}
    clouds_new = {s: tile_cloud(cache, s, new) for s in SCALES}
    print("tiles per setting, reference: " + "  ".join(f"{s} {len(v)}" for s, v in clouds_ref.items()))
    print("tiles per setting, new:       " + "  ".join(f"{s} {len(v)}" for s, v in clouds_new.items()))
    out = {"reference": ref_name, "new": new_name, "settings": SCALES}
    for name, fn, fmt in (("frechet", frechet, ".0f"), ("knn", knn, ".3f"), ("tell", tell, ".3f")):
        grid = np.array([[fn(clouds_ref[a], clouds_new[b]) for b in SCALES] for a in SCALES])
        show(f"{name}", grid, fmt)
        out[name] = grid.round(5).tolist()
    (OUT / f"scale_match_{ref_name}_{new_name}.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
