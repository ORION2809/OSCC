"""Leave one lab out: train on the other collections, test on the one held out, with no label from it.

  python tools/portability/leave_one_out.py [collection to test ...]     # default: every collection

Every collection is reduced to "bags": one image (or one slide) = a set of tile features at the standard
scale of about 0.4 um per pixel, a label (0 not cancer, 1 cancer), a patient or image id, and a camera.

  rahman100, rahman400   normal against OSCC, one lab (never used to train for each other)
  orchid                 normal against OSCC; reported on the one clean camera and on all cameras (test only)
  orchid_teacher         ORCHID's clean camera only, normal and OSMF against OSCC (training only): with all
                         cameras, where class and camera coincide, ORCHID teaches badly (0.46 to 0.79 on the
                         other labs); from the clean camera alone it teaches well (0.79 to 0.92)
  tcga                   normal tissue against tumour slides, 28 hospitals
  ndbfine, ndbcoarse     leukoplakia without dysplasia against OSCC, one lab, its two unlabelled magnifications
  ocdc                   patches with tumour against patches without, cut from the same scanned slides
ORALPATH_SCALE picks the physical scale of the tiles: nd16 (about 0.40 um per pixel) or nd11 (about 0.57).

Training recipes compared:
  mean     average the tiles of each bag, logistic regression
  select   tile-level logistic regression; in cancer bags only the most cancer-like 30% of tiles count as
           cancer, the rest are left out (three rounds); a bag scores as the mean of its top 30% of tiles
Each with features standardised over the pooled training tiles ("pooled") or within each collection
("own", which for the test collection needs its unlabelled tiles only).
Writes work/portability/out/leave_one_out.json.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402

warnings.filterwarnings("ignore")
CANCER = ("wdoscc", "mdoscc", "pdoscc")
TEST_ONLY, TRAIN_ONLY = ("orchid",), ("orchid_teacher",)
LAB = {"rahman100": "rahman", "rahman400": "rahman", "orchid": "orchid", "orchid_teacher": "orchid", "tcga": "tcga", "ndbfine": "ndb", "ndbcoarse": "ndb",
       "alexandria100": "alexandria", "alexandria400": "alexandria", "ocdc": "ocdc"}


SCALE = os.environ.get("ORALPATH_SCALE", "nd16")              # "nd16": about 0.40 um per pixel; "nd11": about 0.57
STORES = {"nd16": ("dense", "standard", "std"), "nd11": ("um57", "dense", "grade"), "nd8": ("um80", "grade")}
TCGA_TAG = {"nd16": "", "nd11": "um57", "nd8": "um80"}


def tiles_of(name: str, encoder: str = "uni", scale: str | None = None) -> tuple[list[dict], list[np.ndarray]]:
    """Records of a collection and, per picture, its tile features at one scale ([] if it was not computed)."""
    from stream_features import has_store, load_store
    scale = scale or SCALE
    for preset in STORES[scale]:
        if has_store(name, preset, encoder):
            rec, feats = load_store(name, pooled=False, preset=preset, encoder=encoder)
            return rec, feats[scale]
    return [], []


def orchid_store(draw: int = 1) -> str:
    return "orchid" if draw == 1 else f"orchid{draw}"


def load_collections(encoder: str = "uni", draw: int = 1, scale: str | None = None) -> dict[str, dict]:
    """name -> {"bags": [array (tiles, features)], "y": labels, "group": ids, "stratum": camera}.

    `draw` picks which sample of ORCHID pictures and TCGA slides is used (the other collections are used whole).
    `scale` is the physical scale of the tiles (default: ORALPATH_SCALE, else "nd16")."""
    from confirm import rahman_keep
    scale = scale or SCALE
    out: dict[str, dict] = {}
    rec, bags = tiles_of("rahman", encoder, scale)
    if rec:
        keep = rahman_keep(rec)
        for mag in ("100x", "400x"):
            idx = [i for i, r in enumerate(rec) if keep[i] and r["split"] == mag]
            out[f"rahman{mag[:3]}"] = {"bags": [bags[i] for i in idx], "y": np.array([1 if rec[i]["cls"] == "oscc" else 0 for i in idx]),
                                       "group": np.array([rec[i]["name"] for i in idx]), "stratum": np.array(["one"] * len(idx)),
                                       "id": np.array([rec[i]["name"] for i in idx])}
    rec, bags = tiles_of(orchid_store(draw), encoder, scale)
    if rec:
        idx = [i for i, r in enumerate(rec) if r["cls"] != "osmf"]
        out["orchid"] = {"bags": [bags[i] for i in idx], "y": np.array([1 if rec[i]["cls"] in CANCER else 0 for i in idx]),
                         "group": np.array([rec[i]["case"] for i in idx]), "stratum": np.array([str(rec[i]["width"]) for i in idx]),
                         "id": np.array([rec[i]["name"] for i in idx])}
        idx = [i for i, r in enumerate(rec) if r["width"] == 1280]
        out["orchid_teacher"] = {"bags": [bags[i] for i in idx], "y": np.array([1 if rec[i]["cls"] in CANCER else 0 for i in idx]),
                                 "group": np.array([rec[i]["case"] for i in idx]), "stratum": np.array(["1280"] * len(idx)),
                                 "id": np.array([rec[i]["name"] for i in idx])}
    from tcga_features import load_tcga, store_path
    if (store_path(draw, encoder, TCGA_TAG[scale]) / "index.json").exists():
        rec, std, _ = load_tcga(draw, encoder, TCGA_TAG[scale])
        out["tcga"] = {"bags": std, "y": np.array([1 if r["cls"] == "tumour" else 0 for r in rec]), "group": np.array([r["patient"] for r in rec]),
                       "stratum": np.array([r["hospital"] or "?" for r in rec]), "id": np.array([r["file_id"] for r in rec])}
    for store, parts in (("ndb", {"ndbfine": "fine", "ndbcoarse": "coarse"}), ("alexandria", {"alexandria400": "400x", "alexandria100": "100x"}), ("ocdc", {"ocdc": None})):
        rec, bags = tiles_of(store, encoder, scale)
        # The frozen setting has a quarter of Alexandria as teacher and held-out set: the 542 pictures that were on
        # disk before the confirmation (docs/portability/CONFIRMATION.md). The rest was fetched for the confirmation
        # and sits in the same store; it stays out of here, so that every earlier figure keeps its teachers.
        seen_file = LISTS / "alexandria_seen_before_confirmation.json"
        seen = set(json.loads(seen_file.read_text())) if store == "alexandria" and seen_file.exists() else None
        for name, split in parts.items():
            idx = [i for i, r in enumerate(rec) if r.get("label") is not None and (split is None or r["split"] == split) and (seen is None or r["name"] in seen)]
            out[name] = {"bags": [bags[i] for i in idx], "y": np.array([rec[i]["label"] for i in idx]),
                         "group": np.array([str(rec[i].get("case") or rec[i]["name"]) for i in idx]), "stratum": np.array(["one"] * len(idx)),
                         "id": np.array([rec[i]["name"] for i in idx])}
    if os.environ.get("ORALPATH_WIDE", "0") == "1" and scale == "nd16":
        # Low-magnification pictures: 16 tiles cover about a tenth of the field. With ORALPATH_WIDE=1, tiles from the
        # whole field (stream_features.py <collection> wide, up to 64) replace the 16. It changed little (PLAN.md 2.8).
        from stream_features import has_store, load_store
        for name, store in (("rahman100", "rahman"), ("ndbcoarse", "ndb")):
            if name in out and has_store(store, "wide", encoder):
                rec_w, f_w = load_store(store, pooled=False, preset="wide", encoder=encoder)
                wide = {r["name"]: f_w["nd16"][i] for i, r in enumerate(rec_w)}
                if all(g in wide for g in out[name]["group"]):
                    out[name]["bags"] = [wide[g] for g in out[name]["group"]]
    return {k: v for k, v in out.items() if (v["y"] == 0).sum() >= 5 and (v["y"] == 1).sum() >= 5}       # both classes present


def subset(c: dict, idx: list[int]) -> dict:
    return {k: ([v[i] for i in idx] if isinstance(v, list) else v[idx]) for k, v in c.items()}


def align(views: list[dict]) -> list[dict]:
    """The same collections with the same pictures in the same order in every view (encoders or scales)."""
    keys = [k for k in views[0] if all(k in v for v in views)]
    out: list[dict] = [{} for _ in views]
    for k in keys:
        common = set.intersection(*[set(v[k]["id"].tolist()) for v in views])
        for j, v in enumerate(views):
            pos = {i: n for n, i in enumerate(v[k]["id"].tolist())}
            out[j][k] = subset(v[k], [pos[i] for i in views[0][k]["id"].tolist() if i in common])
    ok = [k for k in keys if (out[0][k]["y"] == 0).sum() >= 5 and (out[0][k]["y"] == 1).sum() >= 5]
    return [{k: v[k] for k in ok} for v in out]


def standardise(train: list[dict], test: dict, own: bool) -> tuple[list[list[np.ndarray]], list[np.ndarray]]:
    def stats(bags):
        x = np.concatenate(bags)
        return x.mean(0), x.std(0) + 1e-6
    if own:
        tr = []
        for c in train:
            m, s = stats(c["bags"])
            tr.append([(b - m) / s for b in c["bags"]])
        m, s = stats(test["bags"])
        return tr, [(b - m) / s for b in test["bags"]]
    m, s = stats([b for c in train for b in c["bags"]])
    return [[(b - m) / s for b in c["bags"]] for c in train], [(b - m) / s for b in test["bags"]]


def bag_weights(train: list[dict]) -> list[np.ndarray]:
    """Every collection, and inside it each class, carries the same total weight."""
    out = []
    for c in train:
        w = np.zeros(len(c["y"]))
        for cls in (0, 1):
            k = c["y"] == cls
            if k.sum():
                w[k] = 1.0 / k.sum()
        out.append(w)
    return out


def fit_mean(bags, y, w, c=0.01):
    x = np.stack([b.mean(0) for b in bags])
    return LogisticRegression(C=c, max_iter=3000).fit(x, y, sample_weight=w * len(y))


def fit_select(bags, y, w, c=0.01, rounds=4, keep=0.3):
    owner = np.concatenate([[i] * len(b) for i, b in enumerate(bags)])
    x = np.concatenate(bags)
    ty = y[owner]
    tw = (w / np.array([len(b) for b in bags]))[owner]
    use = np.ones(len(x), bool)
    model = None
    for r in range(rounds):
        model = LogisticRegression(C=c, max_iter=2000).fit(x[use], ty[use], sample_weight=tw[use] / tw[use].sum() * use.sum())
        if r == rounds - 1:
            break
        z = model.decision_function(x)
        use = ty == 0
        for i in np.flatnonzero(y == 1):
            idx = np.flatnonzero(owner == i)
            k = max(1, int(np.ceil(keep * len(idx))))
            use[idx[np.argsort(z[idx])[-k:]]] = True
    return model


def score_bags(model, bags, how: str) -> np.ndarray:
    if how == "mean":
        return model.decision_function(np.stack([b.mean(0) for b in bags]))
    out = []
    for b in bags:
        z = np.sort(model.decision_function(b))
        out.append(z[-max(1, int(np.ceil(0.3 * len(z)))):].mean())
    return np.array(out)


def auc_ci(y, z, groups, n=400, seed=0):
    a = float(roc_auc_score(y, z))
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    index = {g: np.flatnonzero(groups == g) for g in uniq}
    vals = []
    for _ in range(n):
        pick = np.concatenate([index[g] for g in rng.choice(uniq, size=len(uniq), replace=True)])
        if len(np.unique(y[pick])) == 2:
            vals.append(roc_auc_score(y[pick], z[pick]))
    return a, [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def same_stratum_auc(y, z, stratum) -> float:
    """AUROC over pairs of one cancer and one non-cancer bag that share a camera or hospital."""
    num = den = 0.0
    for s in np.unique(stratum):
        k = stratum == s
        pos, neg = z[k & (y == 1)], z[k & (y == 0)]
        if len(pos) and len(neg):
            d = pos[:, None] - neg[None, :]
            num += (d > 0).sum() + 0.5 * (d == 0).sum()
            den += d.size
    return float(num / den) if den else float("nan")


def main() -> int:
    cols = load_collections()
    targets = sys.argv[1:] or [k for k in cols if k not in TRAIN_ONLY]
    print("collections: " + ", ".join(f"{k} ({int((v['y'] == 0).sum())} not cancer, {int((v['y'] == 1).sum())} cancer)" for k, v in cols.items()))
    out: dict = {}
    for tgt in targets:
        test = cols[tgt]
        sources = [k for k in cols if LAB[k] != LAB[tgt] and k not in TEST_ONLY]
        combos = [[s] for s in sources] + ([sources] if len(sources) > 1 else [])
        print(f"\n=== tested on {tgt} (never seen in training) ===")
        out[tgt] = {}
        for combo in combos:
            train = [cols[s] for s in combo]
            y = np.concatenate([c["y"] for c in train])
            w = np.concatenate(bag_weights(train))
            for own in (False, True):
                tr, te = standardise(train, test, own)
                bags = [b for c in tr for b in c]
                for recipe in ("mean", "select"):
                    model = fit_mean(bags, y, w) if recipe == "mean" else fit_select(bags, y, w)
                    z = score_bags(model, te, "mean" if recipe == "mean" else "top")
                    a, interval = auc_ci(test["y"], z, test["group"])
                    row = {"auroc": round(a, 3), "ci": [round(v, 3) for v in interval]}
                    extra = ""
                    if len(np.unique(test["stratum"])) > 1:
                        row["same_camera"] = round(same_stratum_auc(test["y"], z, test["stratum"]), 3)
                        extra = f"  same camera or hospital {row['same_camera']:.2f}"
                    key = f"{'+'.join(combo)}|{recipe}|{'own' if own else 'pooled'}"
                    out[tgt][key] = row
                    print(f"  train {'+'.join(combo):34s} {recipe:6s} {'own ' if own else 'pool'}  {a:.2f} [{interval[0]:.2f}-{interval[1]:.2f}]{extra}")
    (OUT / "leave_one_out.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
