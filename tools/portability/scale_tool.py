"""Scale tool, second version: read microns per pixel from the picture by looking up similar tiles of known scale.

  python tools/portability/scale_tool.py check             # how accurate is it, against known answers
  python tools/portability/scale_tool.py measure ndb       # measure a collection on disk (ndb, alexandria, ocdc, sinai, dolchid); 40 pictures
  python tools/portability/scale_tool.py measure ndb all   # every picture, each with its own reading

A bank of reference tiles with known scale is kept as encoder features:
  - Rahman tiles resampled by known factors (0.04 to 4.3 um per pixel), from scale_regressor.py
  - TCGA slide tiles at known scales (0.12 to 3 um per pixel) from 28 hospitals, from tcga_features.py:
    frozen tissue slides and, since OCDC was misread by 47% without them, diagnostic paraffin slides
A new tile takes the median scale of its 15 most similar reference tiles (cosine similarity). A picture is
read at three resamplings (1x, 0.5x, 0.25x), three tiles each, and the median is taken; a collection takes
the median over its pictures. Unlike a fitted regression this does not shrink towards the middle of the
range (see docs/portability/PLAN.md, section 2.7).
"""
from __future__ import annotations

import json
import random
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import normalize

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import ALEXANDRIA, NDB_UFES, OCDC, OUT  # noqa: E402

warnings.filterwarnings("ignore")
RAHMAN_UM = {"rahman400": 0.16, "rahman100": 0.64}
PROBE_FACTORS = (1.0, 0.5, 0.25)
TABLE = OUT / "scale_table_v2.json"


def rahman_bank() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    cache = dict(np.load(OUT / "scale_regressor_uni.npz"))
    meta = json.loads((OUT / "scale_regressor_meta.json").read_text())
    keys = [k for k in cache if k.startswith("train|")]
    x = np.stack([cache[k].astype(np.float32) for k in keys])
    y = np.array([np.log2(RAHMAN_UM[k.split("|")[1]] / meta["factor"][k]) for k in keys])
    return x, y, np.array([k.split("|")[1] for k in keys])


def tcga_bank(diagnostic: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Reference tiles from TCGA: frozen tissue slides, and (if read) diagnostic paraffin slides."""
    from tcga_features import load_tcga
    rec, std, scale = load_tcga()
    xs, ys, gs = [], [], []
    for r, s_std, s_scale in zip(rec, std, scale):
        xs += [s_std, s_scale]
        ys += [np.full(len(s_std), np.log2(0.40)), np.log2(np.array(r["scale_um"]))[:len(s_scale)]]
        gs += [np.full(len(s_std) + len(s_scale), r["hospital"] or "?", dtype=object)]
    dx = OUT / "store_tcgadx" / "index.json"
    if diagnostic and dx.exists():
        parts: dict[int, dict] = {}
        for r in json.loads(dx.read_text()):
            if r["part"] not in parts:
                with np.load(dx.parent / f"part_{r['part']:04d}.npz") as z:
                    parts[r["part"]] = {k: z[k] for k in z.files}
            f = parts[r["part"]][f"scale|{r['file_id']}"].astype(np.float32)
            xs.append(f)
            ys.append(np.log2(np.array(r["scale_um"]))[:len(f)])
            gs.append(np.full(len(f), "dx:" + (r["hospital"] or "?"), dtype=object))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(gs)


class ScaleReader:
    def __init__(self, x: np.ndarray, y: np.ndarray, k: int = 15):
        self.y = y
        self.nn = NearestNeighbors(n_neighbors=k, metric="cosine").fit(normalize(x))

    def tiles(self, feats: np.ndarray) -> np.ndarray:
        """log2(um per pixel) of each tile."""
        return np.median(self.y[self.nn.kneighbors(normalize(feats))[1]], axis=1)

    def picture(self, feats: np.ndarray, factors: np.ndarray) -> float:
        """um per pixel of the picture itself, from tiles cut after resampling by `factors`."""
        return float(2 ** np.median(self.tiles(feats) + np.log2(factors)))


def probes_from_cache() -> dict[tuple[str, str], tuple[np.ndarray, np.ndarray]]:
    cache = dict(np.load(OUT / "scale_regressor_uni.npz"))
    out: dict[tuple[str, str], list] = {}
    for k in cache:
        if k.startswith("probe|"):
            _, g, name, f, _ = k.split("|")
            out.setdefault((g, name), []).append((cache[k].astype(np.float32), float(f)))
    return {key: (np.stack([a for a, _ in v]), np.array([f for _, f in v])) for key, v in out.items()}


def check() -> int:
    rx, ry, rg = rahman_bank()
    have_tcga = (OUT / "store_tcga" / "index.json").exists()
    tx, ty, tg = tcga_bank() if have_tcga else (np.zeros((0, rx.shape[1]), np.float32), np.zeros(0), np.zeros(0, dtype=object))
    print(f"reference tiles: {len(ry)} from Rahman, {len(ty)} from TCGA ({len(set(tg))} hospitals)")
    out: dict = {}
    probes = probes_from_cache()
    truth = {(r["patient"], r["section"]): r for r in json.loads((OUT / "multi_oscc_scale.json").read_text())["rows"]}
    cache = dict(np.load(OUT / "scale_regressor_uni.npz"))
    meta = json.loads((OUT / "scale_regressor_meta.json").read_text())
    keys = [k for k in cache if k.startswith("train|")]
    fac = np.array([meta["factor"][k] for k in keys])
    near = (fac >= 0.5) & (fac <= 2.0)
    for label, bx, by in (("Rahman only", rx, ry), ("TCGA only", tx, ty), ("Rahman + TCGA", np.concatenate([rx, tx]), np.concatenate([ry, ty]))):
        if len(by) < 100:
            continue
        reader = ScaleReader(bx, by)
        row: dict = {}
        print(f"\nreference bank: {label}")
        if label == "TCGA only":                                  # Rahman's own scale, with no Rahman tile in the bank
            for coll, true in RAHMAN_UM.items():
                k = (rg == coll) & near
                est = 2 ** np.median(reader.tiles(rx[k]) + np.log2(fac[k]))
                row[coll] = float(est)
                print(f"   {coll}: read {est:.3f} um per pixel, camera data sheet says {true} (off by a factor of {max(est / true, true / est):.2f})")
        nat = {key: reader.picture(f, fa) for key, (f, fa) in probes.items()}
        tab: dict[tuple[str, str], dict] = {}
        for (g, n), v in nat.items():
            if g.startswith("multioscc"):
                patient, fname = n.split("/")
                tab.setdefault((patient, fname[:2]), {})[fname[3:].replace(".jpg", "")] = v
        for name, a, b, key in (("middle : lowest", "4X", "2X", "4X_in_2X"), ("highest : middle", "10X", "4X", "10X_in_4X"), ("highest : lowest", "10X", "2X", "10X_in_2X")):
            pr, tr = [], []
            for ps, d in tab.items():
                if a in d and b in d and ps in truth and truth[ps][key]["match"] >= 0.6 and truth[ps][key]["ratio"] < 7:
                    pr.append(d[b] / d[a])
                    tr.append(truth[ps][key]["ratio"])
            pr, tr = np.array(pr), np.array(tr)
            rel = np.abs(np.log2(pr / tr))
            row[name] = {"true": float(np.median(tr)), "read": float(np.median(pr)), "within_10": float((rel < np.log2(1.1)).mean()), "within_25": float((rel < np.log2(1.25)).mean())}
            print(f"   Multi-OSCC {name:17s} true {np.median(tr):.2f}, read {np.median(pr):.2f}  ({100 * (rel < np.log2(1.1)).mean():.0f}% of sections within 10%, {100 * (rel < np.log2(1.25)).mean():.0f}% within 25%)")
        lev = {m: float(np.median([d[m] for d in tab.values() if m in d])) for m in ("2X", "4X", "10X")}
        orc = {g: float(np.median([v for (gg, _), v in nat.items() if gg == g])) for g in sorted({g for g, _ in nat if g.startswith("orchid")})}
        row["multi_oscc_um"], row["orchid_um"] = lev, orc
        print("   um per pixel: Multi-OSCC " + ", ".join(f"{k} {v:.3f}" for k, v in lev.items()) + " | ORCHID " + ", ".join(f"{k.split('_')[1]} {v:.3f}" for k, v in orc.items()))
        out[label] = row
    if have_tcga:                                                 # hospitals held out
        hospitals = sorted(set(tg))
        random.Random(0).shuffle(hospitals)
        errs = []
        for fold in range(4):
            held = np.isin(tg, hospitals[fold::4])
            reader = ScaleReader(np.concatenate([rx, tx[~held]]), np.concatenate([ry, ty[~held]]))
            errs.append(reader.tiles(tx[held]) - ty[held])
        e = np.concatenate(errs)
        out["tcga_hospitals_held_out"] = {"typical_error_factor": float(2 ** np.median(np.abs(e))), "within_25": float((np.abs(e) < np.log2(1.25)).mean())}
        print(f"\nTCGA tiles from hospitals not in the bank: typical error a factor of {2 ** np.median(np.abs(e)):.2f}; {100 * (np.abs(e) < np.log2(1.25)).mean():.0f}% of single tiles within 25%")
    (OUT / "scale_tool_check.json").write_text(json.dumps(out, indent=1))
    return 0


def measure(name: str, every: bool = False) -> int:
    from PIL import Image
    from encoder import embed, load_uni
    from paths import UNI_WEIGHTS
    from scale_regressor import crop_at
    from paths import DOLCHID, SINAI
    root = {"ndb": NDB_UFES, "alexandria": ALEXANDRIA, "ocdc": OCDC, "sinai": SINAI, "dolchid": DOLCHID}[name]
    files = sorted(p for p in root.rglob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".tif", ".tiff", ".bmp") and "02-mask" not in p.parts)
    groups: dict[str, list[Path]] = {}
    for p in files:
        with Image.open(p) as im:
            key = f"{name}_{p.parent.name.replace(' ', '_')}_{im.size[0]}x{im.size[1]}" if name == "alexandria" else f"{name}_{im.size[0]}x{im.size[1]}"
        groups.setdefault(key, []).append(p)
    rx, ry, _ = rahman_bank()
    if (OUT / "store_tcga" / "index.json").exists():
        tx, ty, _ = tcga_bank()
        rx, ry = np.concatenate([rx, tx]), np.concatenate([ry, ty])
    reader = ScaleReader(rx, ry)
    model = load_uni(UNI_WEIGHTS)
    rng = random.Random(2)
    table = json.loads(TABLE.read_text()) if TABLE.exists() else {}
    for g, paths in sorted(groups.items()):
        vals, per_image = [], {}
        for p in (paths if every else rng.sample(paths, min(40, len(paths)))):
            img = Image.open(p).convert("RGB")
            tiles, fa = [], []
            for f in PROBE_FACTORS:
                for _ in range(3):
                    t = crop_at(img, f, rng)
                    if t is not None:
                        tiles.append(t)
                        fa.append(f)
            if len(tiles) >= 4:
                vals.append(reader.picture(embed(model, tiles), np.array(fa)))
                per_image[str(p.relative_to(root))] = round(vals[-1], 4)
        v = np.array(vals)
        if not len(v):                                            # too small to cut tiles from: the group gets no scale and is left out
            print(f"{g:44s} no picture could be read ({len(paths)} files)", flush=True)
            continue
        table[g] = {"um_per_pixel": float(np.median(v)), "p25": float(np.percentile(v, 25)), "p75": float(np.percentile(v, 75)), "pictures": int(len(v)), "n_files": len(paths)}
        if every:
            table[g]["per_image"] = per_image
        print(f"{g:44s} {np.median(v):.3f} um per pixel (middle half {np.percentile(v, 25):.3f}-{np.percentile(v, 75):.3f}; {len(v)} of {len(paths)} pictures read)", flush=True)
    TABLE.write_text(json.dumps(table, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(measure(sys.argv[2], every="all" in sys.argv[3:]) if (len(sys.argv) > 2 and sys.argv[1] == "measure") else check())
