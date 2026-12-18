"""Encoder features for a whole collection on a small disk: fetch a batch of images, embed them, delete them.

  python tools/portability/stream_features.py orchid [images per case folder, default 20]
  python tools/portability/stream_features.py rahman        # uses the files on disk, deletes nothing
  python tools/portability/stream_features.py rahman dense  # many tiles per image at two matched scales
  python tools/portability/stream_features.py ndb dense     # NDB-UFES, each picture at the scale read by scale_tool.py
  python tools/portability/stream_features.py alexandria dense

ORCHID is 57 GB and this disk has little room, so its images are fetched 200 at a time straight out of the
Kaggle archive, turned into features, and removed again (images that were already on disk are left alone).
Stopping and starting again continues where it left off.

Per image, features are kept for three settings (one row per tile, half precision):
  whole   the whole image squashed to 224 x 224
  nd16    resampled so the group's nuclei are 16 px across, up to 2 tiles
  nd32    resampled so the group's nuclei are 32 px across, up to 6 tiles
plus two cheap acquisition measurements (mean colour and sharpness). The "dense" preset instead keeps up to
16 tiles per image at nd11 and nd16, for collections whose images cover far more tissue than one tile.

Store: work/portability/out/store_<collection>[_<preset>]/part_NNNN.npz and index.json. Read it with load_store().
"""
from __future__ import annotations

import json
import random
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import ALEXANDRIA, LISTS, NDB_UFES, ORCHID, ORCHID_KAGGLE, OUT, RAHMAN, UNI_WEIGHTS, WORK  # noqa: E402
from tiles import tiles_at_factor, whole_image  # noqa: E402

SETTINGS = {"whole": None, "nd16": (16.0, 2), "nd32": (32.0, 6)}
PRESETS = {"standard": SETTINGS, "dense": {"nd11": (11.3, 16), "nd16": (16.0, 16)}}
CLASSES = ("normal", "osmf", "wdoscc", "mdoscc", "pdoscc")
STANDARD_UM = 0.40            # "nuclei at 16 px" corresponds to about this many microns per pixel
CHUNK = 200
MIN_FREE_GB = 3.0


def store_dir(collection: str, preset: str = "standard") -> Path:
    d = OUT / (f"store_{collection}" if preset == "standard" else f"store_{collection}_{preset}")
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_index(collection: str, preset: str = "standard") -> list[dict]:
    p = store_dir(collection, preset) / "index.json"
    return json.loads(p.read_text()) if p.exists() else []


def load_store(collection: str, pooled: bool = True, preset: str = "standard") -> tuple[list[dict], dict]:
    """Records and features of a collection. pooled=True gives one vector per image (the mean over its tiles)."""
    index = load_index(collection, preset)
    settings = PRESETS[preset]
    parts: dict[int, dict] = {}
    feats: dict[str, list] = {s: [] for s in settings}
    for rec in index:
        if rec["part"] not in parts:
            with np.load(store_dir(collection, preset) / f"part_{rec['part']:04d}.npz") as z:
                parts[rec["part"]] = {k: z[k] for k in z.files}
        for s in settings:
            a = parts[rec["part"]][f"{s}|{rec['name']}"].astype(np.float32)
            feats[s].append(a.mean(axis=0) if pooled else a)
    return index, ({s: np.stack(v) for s, v in feats.items()} if pooled and index else feats)


def acquisition_stats(img: Image.Image) -> dict:
    small = np.asarray(img.convert("RGB").resize((512, 512), Image.BILINEAR), dtype=np.float32)
    grey = small @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    return {"mean_rgb": [round(float(v), 1) for v in small.reshape(-1, 3).mean(axis=0)],
            "sharp": round(float(ndi.laplace(grey).var()), 1)}


def embed_images(model, items: list[tuple[dict, Path]], group_d: dict[str, float], settings: dict = SETTINGS) -> tuple[dict, list[dict]]:
    from encoder import embed
    out, recs = {}, []
    for rec, path in items:
        try:
            img = Image.open(path).convert("RGB")
            img.load()
        except Exception as exc:
            print("  unreadable:", path.name, exc, flush=True)
            continue
        d = group_d.get(rec["group"])
        if d is None and not rec.get("um"):
            continue
        batch, spans = [], []
        for s, spec in settings.items():
            # a picture whose own scale is known (um per pixel) is resampled by that; otherwise by its group's nucleus size
            factor = None if spec is None else (rec["um"] / STANDARD_UM * spec[0] / 16.0 if rec.get("um") else spec[0] / d)
            tiles = [whole_image(img)] if spec is None else tiles_at_factor(img, factor, max_tiles=spec[1])[0]
            spans.append((s, len(batch), len(batch) + len(tiles)))
            batch += tiles
        emb = embed(model, batch)
        for s, a, b in spans:
            out[f"{s}|{rec['name']}"] = emb[a:b].astype(np.float16)
        recs.append({**rec, **acquisition_stats(img)})
    return out, recs


def orchid_plan(per_case: int) -> tuple[list[dict], object]:
    from fetch_parallel import RemoteArchive, kaggle_url
    sizes = json.loads((LISTS / "orchid_sizes.json").read_text())
    arc = RemoteArchive(lambda: kaggle_url(ORCHID_KAGGLE))
    by_case: dict[str, list[dict]] = {}
    seen_crc = set()
    for name in sorted(arc.infos):
        parts = name.split("/")
        cls = next((p.lower() for p in parts if p.lower() in CLASSES), None)
        if cls is None or not name.lower().endswith(".png") or not sizes.get(name):
            continue
        crc = arc.infos[name].CRC
        if (crc, arc.infos[name].file_size) in seen_crc:       # a byte-identical copy of an image already listed
            continue
        seen_crc.add((crc, arc.infos[name].file_size))
        w, h = sizes[name]
        by_case.setdefault(parts[-2], []).append({"name": name, "cls": cls, "case": parts[-2], "split": parts[0], "width": w, "height": h,
                                                  "group": f"orchid_{w}x{h}", "crc": crc})
    rng = random.Random(7)
    plan = []
    for case in sorted(by_case):
        items = by_case[case]
        rng.shuffle(items)
        plan += items[:per_case]
    rng.shuffle(plan)                                           # every chunk then holds a mix of cases and classes
    return plan, arc


def rahman_plan() -> list[dict]:
    plan = []
    for p in sorted(RAHMAN.rglob("*.jpg")):
        m = re.match(r"(Normal|OSCC)_(100|400)x_", p.name)
        if not m:
            continue
        try:
            with Image.open(p) as im:
                w, h = im.size
        except Exception:
            continue
        plan.append({"name": str(p.relative_to(RAHMAN)), "cls": m.group(1).lower(), "case": None, "split": f"{m.group(2)}x",
                     "width": w, "height": h, "group": f"rahman{m.group(2)}_{w}x{h}"})
    return plan


def ndb_plan() -> list[dict]:
    """NDB-UFES: two magnifications are mixed without labels; each picture gets the median scale of its own cluster."""
    import csv
    table = json.loads((OUT / "scale_table_v2.json").read_text())["ndb_2048x1536"]["per_image"]
    fine = float(np.median([v for v in table.values() if v < 0.4]))
    coarse = float(np.median([v for v in table.values() if v >= 0.4]))
    label = {"OSCC": 1, "Leukoplakia without dysplasia": 0, "Leukoplakia with dysplasia": None}
    plan = []
    for row in csv.DictReader((NDB_UFES / "NDB-UFES" / "metadata.csv").open(encoding="utf-8-sig")):
        name = f"NDB-UFES/images/{row['path']}"
        if name not in table:
            continue
        is_fine = table[name] < 0.4
        plan.append({"name": name, "cls": row["diagnosis"], "label": label[row["diagnosis"]], "case": None, "split": "fine" if is_fine else "coarse",
                     "width": 2048, "height": 1536, "group": "ndb_2048x1536", "um": fine if is_fine else coarse, "um_read": table[name],
                     "site": row["localization"]})
    return plan


def alexandria_plan() -> list[dict]:
    """Alexandria: "First set" is 400x, "Second set" 100x; files are named "Case <n>. <k>.jpg". One scale per set (the
    median reading over its folders), so that the scale itself cannot differ between the classes."""
    table = json.loads((OUT / "scale_table_v2.json").read_text())
    plan = []
    for set_name, split in (("First set", "400x"), ("Second set", "100x")):
        files = sorted((ALEXANDRIA / set_name).rglob("*.jpg")) if (ALEXANDRIA / set_name).exists() else []
        reads = [v["um_per_pixel"] for k, v in table.items() if k.startswith("alexandria_") and split.lower()[:3] in k.lower()]
        if not files or not reads:
            continue
        um = float(np.median(reads))
        for p in files:
            m = re.match(r"Case\s*(\d+)", p.name)
            cls = "oscc" if "oscc" in p.parent.name.lower() else "normal"
            plan.append({"name": str(p.relative_to(ALEXANDRIA)), "cls": cls, "label": 1 if cls == "oscc" else 0, "case": f"{cls}-{split}-{m.group(1) if m else p.stem}",
                         "split": split, "width": 1600, "height": 1200, "group": f"alexandria{split}", "um": um})
    return plan


def main() -> int:
    collection = sys.argv[1]
    preset = "standard"
    table = json.loads((OUT / "scale_table.json").read_text())
    group_d = {g: v["median_px"] for g, v in table["groups"].items()}
    if collection == "orchid":
        plan, arc = orchid_plan(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
        root = ORCHID
    elif collection == "rahman":
        preset = sys.argv[2] if len(sys.argv) > 2 else "standard"
        plan, arc, root = rahman_plan(), None, RAHMAN
        for g in {r["group"] for r in plan} - set(group_d):     # an image size not measured yet: use the same magnification's value
            same = [v for k, v in group_d.items() if k.split("_")[0] == g.split("_")[0]]
            if same:
                group_d[g] = float(np.median(same))
    elif collection == "ndb":
        preset = sys.argv[2] if len(sys.argv) > 2 else "dense"
        plan, arc, root = ndb_plan(), None, NDB_UFES
    elif collection == "alexandria":
        preset = sys.argv[2] if len(sys.argv) > 2 else "dense"
        plan, arc, root = alexandria_plan(), None, ALEXANDRIA
    else:
        print(__doc__)
        return 2
    index = load_index(collection, preset)
    have = {r["name"] for r in index}
    todo = [r for r in plan if r["name"] not in have]
    print(f"{collection}: {len(plan)} images planned, {len(have)} already in the store, {len(todo)} to do", flush=True)
    if not todo:
        return 0
    from encoder import load_uni
    model = load_uni(UNI_WEIGHTS)
    sd = store_dir(collection, preset)
    part = max([r["part"] for r in index], default=-1) + 1
    t0 = time.time()
    for i in range(0, len(todo), CHUNK):
        chunk = todo[i:i + CHUNK]
        if shutil.disk_usage(WORK).free / 1e9 < MIN_FREE_GB:
            print("stopping: less than", MIN_FREE_GB, "GB free on disk", flush=True)
            return 1
        fetched: list[Path] = []
        if arc is not None:
            missing = [r["name"] for r in chunk if not (root / r["name"]).exists()]
            failed = set(arc.fetch_many(missing, root, threads=16, label=f"part {part}"))
            fetched = [root / n for n in missing if n not in failed]
            chunk = [r for r in chunk if r["name"] not in failed]
        feats, recs = embed_images(model, [(r, root / r["name"]) for r in chunk], group_d, PRESETS[preset])
        tmp = sd / f"part_{part:04d}.tmp.npz"
        np.savez(tmp, **feats)
        tmp.replace(sd / f"part_{part:04d}.npz")
        index += [{**r, "part": part} for r in recs]
        (sd / "index.json.tmp").write_text(json.dumps(index))
        (sd / "index.json.tmp").replace(sd / "index.json")
        for p in fetched:                                        # only what this run downloaded
            p.unlink(missing_ok=True)
        part += 1
        print(f"{collection} ({preset}): {len(index)} images in the store, {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
