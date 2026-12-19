"""Encoder features for a whole collection on a small disk: fetch a batch of images, embed them, delete them.

  python tools/portability/stream_features.py orchid [images per case folder, default 20]
  python tools/portability/stream_features.py rahman        # uses the files on disk, deletes nothing
  python tools/portability/stream_features.py rahman dense  # many tiles per image at two matched scales
  python tools/portability/stream_features.py ndb dense     # NDB-UFES, each picture at the scale read by scale_tool.py
  python tools/portability/stream_features.py alexandria dense
  python tools/portability/stream_features.py ocdc std
  python tools/portability/stream_features.py sinai dense   # SinaiU-OMP (kept aside), after scale_tool.py measure sinai
  python tools/portability/stream_features.py multioscc std # Multi-OSCC, the middle magnification of every patient, streamed from Zenodo
  python tools/portability/stream_features.py orchid 20 2   # a second, separate draw of ORCHID pictures (store "orchid2")

Set ORALPATH_ENCODERS=uni,phikon to compute a second encoder in the same pass; its stores end in "__phikon".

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
import os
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
from paths import ALEXANDRIA, DOLCHID, LISTS, MULTI_OSCC, NDB_UFES, OCDC, ORCHID, ORCHID_KAGGLE, OUT, RAHMAN, SINAI, UNI_WEIGHTS, WORK  # noqa: E402
from tiles import tiles_at_factor, whole_image  # noqa: E402

SETTINGS = {"whole": None, "nd16": (16.0, 2), "nd32": (32.0, 6)}
PRESETS = {"standard": SETTINGS, "dense": {"nd11": (11.3, 16), "nd16": (16.0, 16)}, "std": {"nd16": (16.0, 16)},
           "fine": {"nd32": (32.0, 16)},                        # about 0.2 um per pixel, for collections photographed finely enough
           "wide": {"nd16": (16.0, 64)},                        # for low-magnification pictures, where 16 tiles cover a tenth of the field
           "um57": {"nd11": (11.3, 16)},                        # about 0.57 um per pixel, close to the 0.5 the encoders were trained at
           "um80": {"nd8": (8.0, 16)},                          # about 0.80 um per pixel
           "grade": {"nd11": (11.3, 16), "nd8": (8.0, 8)}}      # the coarser scales, where tumour grade carries between labs
ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
CLASSES = ("normal", "osmf", "wdoscc", "mdoscc", "pdoscc")
STANDARD_UM = 0.40            # "nuclei at 16 px" corresponds to about this many microns per pixel
CHUNK = 200
MIN_FREE_GB = 3.0


def store_name(collection: str, preset: str = "standard", encoder: str = "uni") -> Path:
    name = f"store_{collection}" if preset == "standard" else f"store_{collection}_{preset}"
    return OUT / (name if encoder == "uni" else f"{name}__{encoder}")


def has_store(collection: str, preset: str = "standard", encoder: str = "uni") -> bool:
    return (store_name(collection, preset, encoder) / "index.json").exists()


def store_dir(collection: str, preset: str = "standard", encoder: str = "uni") -> Path:
    d = store_name(collection, preset, encoder)
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_index(collection: str, preset: str = "standard", encoder: str = "uni") -> list[dict]:
    p = store_dir(collection, preset, encoder) / "index.json"
    return json.loads(p.read_text()) if p.exists() else []


def load_store(collection: str, pooled: bool = True, preset: str = "standard", encoder: str = "uni") -> tuple[list[dict], dict]:
    """Records and features of a collection. pooled=True gives one vector per image (the mean over its tiles)."""
    index = load_index(collection, preset, encoder)
    settings = PRESETS[preset]
    parts: dict[int, dict] = {}
    feats: dict[str, list] = {s: [] for s in settings}
    for rec in index:
        if rec["part"] not in parts:
            with np.load(store_dir(collection, preset, encoder) / f"part_{rec['part']:04d}.npz") as z:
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


def embed_images(models: dict, items: list[tuple[dict, Path]], group_d: dict[str, float], settings: dict = SETTINGS) -> tuple[dict, list[dict]]:
    """Features of every image for every encoder in `models` (name -> model): {encoder: {key: tiles x features}}, records."""
    from encoder import embed
    out: dict[str, dict] = {e: {} for e in models}
    recs = []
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
        for e, model in models.items():
            emb = embed(model, batch)
            for s, a, b in spans:
                out[e][f"{s}|{rec['name']}"] = emb[a:b].astype(np.float16)
        recs.append({**rec, **acquisition_stats(img)})
    return out, recs


def orchid_plan(per_case: int, draw: int = 1) -> tuple[list[dict], object]:
    """`per_case` pictures per patient folder. A later draw takes pictures that no earlier draw took."""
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
        plan += items[(draw - 1) * per_case:draw * per_case]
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


def sinai_plan(each: bool = False) -> list[dict]:
    """SinaiU-OMP: one folder per diagnosis ("Class_0 Normal", "Class_1 Oral Squamous Cell Carcinoma", three benign
    lesions). No patient numbers. Each image size gets the scale the scale tool read for it (scale_tool.py measure sinai).
    each=True (collection "sinai_each", an extra after the planned run): every picture gets its own reading instead
    (scale_tool.py measure sinai all), since one image size holds several magnifications here."""
    table = json.loads((OUT / "scale_table_v2.json").read_text())
    plan = []
    for p in sorted(q for q in SINAI.rglob("*") if q.suffix.lower() in (".gif", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")):
        folder = p.parent.name
        m = re.match(r"Class_(\d+)\s*(.*)", folder)
        if not m:
            continue
        try:
            with Image.open(p) as im:
                w, h = im.size
        except Exception:
            continue
        group = f"sinai_{w}x{h}"
        if group not in table:
            continue
        n = int(m.group(1))
        name = str(p.relative_to(SINAI))
        um = table[group].get("per_image", {}).get(name, table[group]["um_per_pixel"]) if each else table[group]["um_per_pixel"]
        plan.append({"name": name, "cls": m.group(2).strip().lower(), "label": 0 if n == 0 else 1 if n == 1 else None, "benign": n >= 2,
                     "case": None, "split": "all", "width": w, "height": h, "group": group, "um": float(um)})
    return plan


def dolchid_plan() -> list[dict]:
    """DOLCHID (Wuhan University): one H&E picture per patient of four jaw lesions, none of them cancer. The class is
    in the file name (AME ameloblastoma, KCOT odontogenic keratocyst, RC radicular cyst, DC dentigerous cyst). All
    pictures have one size but two magnifications, so each gets its own scale reading (scale_tool.py measure dolchid all)."""
    table = json.loads((OUT / "scale_table_v2.json").read_text())
    kinds = {"AME": "ameloblastoma", "KCOT": "odontogenic keratocyst", "RC": "radicular cyst", "DC": "dentigerous cyst"}
    plan = []
    for p in sorted(DOLCHID.rglob("*.png")):
        m = re.match(r"([A-Za-z]+)_(\d+)_HIST", p.name)
        if not m or m.group(1).upper() not in kinds or "label" in p.parent.name.lower():
            continue
        with Image.open(p) as im:
            w, h = im.size
        name = str(p.relative_to(DOLCHID))
        group = table.get(f"dolchid_{w}x{h}")
        if not group:
            continue
        um = group.get("per_image", {}).get(name, group["um_per_pixel"])      # a picture too empty to read (a thin cyst wall) gets its size's median
        plan.append({"name": name, "cls": kinds[m.group(1).upper()], "label": 0, "benign": True, "case": f"{m.group(1).upper()}-{m.group(2)}", "split": "all",
                     "width": w, "height": h, "group": f"dolchid_{w}x{h}", "um": float(um)})
    return plan


def ocdc_plan() -> list[dict]:
    """OCDC: 640-pixel patches cut from scanned OSCC slides, some holding tumour (with a mask), some holding none.
    Cancer = a patch at least a quarter tumour by its mask; not cancer = a patch from the tumour-free set of the same slides."""
    um = 0.5025        # stated by the dataset (Aperio AT2 scanner at 20x). The scale tool read 0.741 here, its worst miss.
    plan = []
    for p in sorted(OCDC.rglob("01-original/*.png")):
        parts = p.relative_to(OCDC).parts
        slide, region = parts[parts.index("640x640") + 1], parts[parts.index("640x640") + 2]
        frac = 0.0
        if region == "01-roi":
            mask = p.parent.parent / "02-mask" / p.name
            if not mask.exists():
                continue
            frac = float((np.asarray(Image.open(mask).convert("L")) > 0).mean())
        label = 0 if region == "02-non_roi" else (1 if frac >= 0.25 else None)
        plan.append({"name": str(p.relative_to(OCDC)), "cls": "tumour" if region == "01-roi" else "no tumour", "label": label, "case": slide, "split": parts[1],
                     "width": 640, "height": 640, "group": "ocdc_640x640", "um": um, "tumour_fraction": round(frac, 3)})
    return plan


def multioscc_plan() -> tuple[list[dict], object]:
    """Multi-OSCC: the two middle-magnification photos ("4X" files) of each of the 1,325 patients, with all six labels.
    Their scale was read by the scale tool as about 0.47 um per pixel, close to the standard, so they need little resampling."""
    from fetch_parallel import MULTI_OSCC_URL, RemoteArchive
    meta = json.loads((MULTI_OSCC / "all_metadata.json").read_text())["datainfo"]
    split = {str(pid): k for k, v in json.loads((MULTI_OSCC / "split_seed=2024.json").read_text()).items() for pid in v}
    arc = RemoteArchive(lambda: MULTI_OSCC_URL)
    plan = []
    for it in meta:
        for sec in ("01", "02"):
            name = f"Multi-OSCCPI-Dataset/Multi-OSCCPI-Images/{it['pid']}/{sec}_4X.jpg"
            if name in arc.infos:
                plan.append({"name": name, "cls": f"td{it['TD']}", "case": str(it["pid"]), "split": split.get(str(it["pid"]), "?"), "width": 2592, "height": 1944,
                             "group": "multioscc4X_2592x1944", "um": 0.47, **{k: int(it[k]) for k in ("TD", "REC", "LNM", "TI", "CE", "PI")}})
    random.Random(3).shuffle(plan)
    return plan, arc


def main() -> int:
    collection = sys.argv[1]
    preset = "standard"
    table = json.loads((OUT / "scale_table.json").read_text())
    group_d = {g: v["median_px"] for g, v in table["groups"].items()}
    if collection == "orchid":
        draw = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        plan, arc = orchid_plan(int(sys.argv[2]) if len(sys.argv) > 2 else 20, draw)
        root = ORCHID
        collection = "orchid" if draw == 1 else f"orchid{draw}"
        preset = sys.argv[4] if len(sys.argv) > 4 else "standard"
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
    elif collection == "ocdc":
        preset = sys.argv[2] if len(sys.argv) > 2 else "std"
        plan, arc, root = ocdc_plan(), None, OCDC
    elif collection in ("sinai", "sinai_each"):
        preset = sys.argv[2] if len(sys.argv) > 2 else "dense"
        plan, arc, root = sinai_plan(each=collection == "sinai_each"), None, SINAI
    elif collection == "dolchid":
        preset = sys.argv[2] if len(sys.argv) > 2 else "dense"
        plan, arc, root = dolchid_plan(), None, DOLCHID
    elif collection == "multioscc":
        preset = sys.argv[2] if len(sys.argv) > 2 else "std"
        plan, arc = multioscc_plan()
        root = MULTI_OSCC / "_stream"
    else:
        print(__doc__)
        return 2
    if arc is None:                                             # local collections: only what is on disk (a partial re-download is fine)
        plan = [r for r in plan if (root / r["name"]).exists()]
    indexes = {e: load_index(collection, preset, e) for e in ENCODERS}
    have = {e: {r["name"] for r in indexes[e]} for e in ENCODERS}
    todo = [r for r in plan if any(r["name"] not in have[e] for e in ENCODERS)]
    print(f"{collection} ({', '.join(ENCODERS)}): {len(plan)} images planned, {len(todo)} to do", flush=True)
    if not todo:
        return 0
    import encoder as enc
    models = {e: enc.load(e) for e in ENCODERS}
    parts = {e: max([r["part"] for r in indexes[e]], default=-1) + 1 for e in ENCODERS}
    part = max(parts.values())
    t0 = time.time()
    for i in range(0, len(todo), CHUNK):
        chunk = todo[i:i + CHUNK]
        if shutil.disk_usage(WORK).free / 1e9 < MIN_FREE_GB:
            print("stopping: less than", MIN_FREE_GB, "GB free on disk", flush=True)
            return 1
        fetched: list[Path] = []
        if arc is not None:
            missing = [r["name"] for r in chunk if not (root / r["name"]).exists()]
            failed = set(arc.fetch_many(missing, root, threads=14 if collection == "multioscc" else 16, label=f"part {part}"))
            fetched = [root / n for n in missing if n not in failed]
            chunk = [r for r in chunk if r["name"] not in failed]
        feats, recs = embed_images(models, [(r, root / r["name"]) for r in chunk], group_d, PRESETS[preset])
        for e in ENCODERS:
            sd = store_dir(collection, preset, e)
            new = [r for r in recs if r["name"] not in have[e]]
            if not new:
                continue
            keep = {r["name"] for r in new}
            tmp = sd / f"part_{parts[e]:04d}.tmp.npz"
            np.savez(tmp, **{k: v for k, v in feats[e].items() if k.split("|", 1)[1] in keep})
            tmp.replace(sd / f"part_{parts[e]:04d}.npz")
            indexes[e] += [{**r, "part": parts[e]} for r in new]
            have[e] |= keep
            (sd / "index.json.tmp").write_text(json.dumps(indexes[e]))
            (sd / "index.json.tmp").replace(sd / "index.json")
            parts[e] += 1
        for p in fetched:                                        # only what this run downloaded
            p.unlink(missing_ok=True)
        part += 1
        print(f"{collection} ({preset}): {min(len(indexes[e]) for e in ENCODERS)} images in the store, {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
