"""Encoder features from the CPTAC head-and-neck slides: the collection kept aside to confirm the method.

  python tools/portability/cptac_features.py list              # write the slide list (needs the idc-index package)
  python tools/portability/cptac_features.py [parallel slides, default 10]

CPTAC-HNSCC (Clinical Proteomic Tumor Analysis Consortium): 390 scanned slides of 112 patients, 20x Aperio
scans at about 0.49 um per pixel, CC BY 4.0, held as DICOM in the public bucket of the NCI Imaging Data
Commons. 111 slides are marked as tumour and 70 as normal tissue (of 68 of the same patients); the other 209
carry no such mark and are left out. Hospitals and consortium are different from TCGA's.

No slide is downloaded. From each, 8 tissue tiles are read with a few byte-range requests (idc_slide.py: these
files have no table of tile positions, so tiles are taken from random places in the file; a slide where 60 tries
give fewer than 3 tissue tiles gets 300 more, and is left out if it still has fewer than 3). Each stored tile is
240 pixels; from it:
  std     the central 181 pixels resized to 224: 0.40 um per pixel, the first standard scale
  um57    the whole tile resized to 224: 0.53 um per pixel, the nearest this layout gives to the second (0.57)
Store: work/portability/out/store_cptac[__encoder]/ (index.json and part files), nothing but features.
ORALPATH_ENCODERS=uni,phikon computes a second encoder in the same pass.
"""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402
from tiles import tissue_fraction  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
SLIDES = LISTS / "cptac_hnscc_slides.json"
N_TILES, STD_UM = 8, 0.40


def store_path(encoder: str = "uni") -> Path:
    return OUT / ("store_cptac" if encoder == "uni" else f"store_cptac__{encoder}")


def write_list() -> int:
    from idc_index import IDCClient
    c = IDCClient()
    c.fetch_index("sm_index")
    m = c.index[c.index.Modality == "SM"].merge(c.sm_index, on="SeriesInstanceUID")
    h = m[m.collection_id == "cptac_hnscc"]
    rows = []
    for r in h.itertuples():
        kind = {"Neoplasm, Primary": "tumour", "Normal": "normal"}.get(str(r.primaryAnatomicStructureModifier_CodeMeaning))
        rows.append({"series": r.crdc_series_uuid, "patient": r.PatientID, "container": r.ContainerIdentifier, "cls": kind,
                     "description": str(r.SeriesDescription), "size_mb": round(float(r.series_size_MB), 1), "idc_version": c.get_idc_version()})
    rows.sort(key=lambda r: (r["patient"], r["container"]))
    SLIDES.write_text(json.dumps(rows, indent=0))
    print(f"{len(rows)} slides of {len({r['patient'] for r in rows})} patients: {sum(r['cls'] == 'tumour' for r in rows)} tumour, "
          f"{sum(r['cls'] == 'normal' for r in rows)} normal, {sum(r['cls'] is None for r in rows)} unmarked")
    return 0


def read(row: dict) -> dict:
    from idc_slide import IdcSlide
    rng = np.random.default_rng(int(row["series"][:8], 16))
    try:
        sl = IdcSlide(row["series"])
        keep = lambda f: tissue_fraction(f) >= 0.5  # noqa: E731
        frames = sl.random_frames(N_TILES, rng, keep)
        if len(frames) < 3:                                        # little tissue on the slide: look longer, right where a probe lands
            frames += sl.random_frames(N_TILES - len(frames), rng, keep, probes=300, skip=1)
        info = {**row, "mpp": sl.mpp, "frames": sl.frames, "tile_px": sl.tile[0], "fetched_mb": round(sl.fetched / 1e6, 2), "n": len(frames)}
        sl.close()
        side = int(round(224 * STD_UM / sl.mpp))
        lo = (sl.tile[0] - side) // 2
        std = [f.crop((lo, lo, lo + side, lo + side)).resize((224, 224), Image.BICUBIC if side < 224 else Image.LANCZOS) for f in frames]
        wide = [f.resize((224, 224), Image.LANCZOS) for f in frames]
        info["um57_actual"] = round(sl.mpp * sl.tile[0] / 224, 4)
        return {"info": info, "std": std, "um57": wide}
    except Exception as exc:
        return {"error": f"{row['container']}: {type(exc).__name__}: {str(exc)[:80]}"}


def load_cptac(encoder: str = "uni") -> tuple[list[dict], dict[str, list[np.ndarray]]]:
    """Slide records and, per scale ("nd16", "nd11"), the tile features of every slide."""
    store = store_path(encoder)
    index = json.loads((store / "index.json").read_text()) if (store / "index.json").exists() else []
    parts: dict[int, dict] = {}
    feats: dict[str, list[np.ndarray]] = {"nd16": [], "nd11": []}
    for r in index:
        if r["part"] not in parts:
            with np.load(store / f"part_{r['part']:04d}.npz") as z:
                parts[r["part"]] = {k: z[k] for k in z.files}
        feats["nd16"].append(parts[r["part"]][f"std|{r['series']}"].astype(np.float32))
        feats["nd11"].append(parts[r["part"]][f"um57|{r['series']}"].astype(np.float32))
    return index, feats


def main() -> int:
    if sys.argv[1:] == ["list"]:
        return write_list()
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    rows = [r for r in json.loads(SLIDES.read_text()) if r["cls"]]
    stores = {e: store_path(e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["series"] for r in index}
    todo = [r for r in rows if r["series"] not in have]
    print(f"cptac ({', '.join(ENCODERS)}): {len(have)} slides in the store, {len(todo)} to read", flush=True)
    if not todo:
        return 0
    import encoder as enc
    from encoder import embed
    models = {e: enc.load(e) for e in ENCODERS}
    part = max([r["part"] for r in index], default=-1) + 1
    buf: dict[str, dict[str, np.ndarray]] = {e: {} for e in ENCODERS}
    new, done, t0 = [], 0, time.time()

    def flush() -> None:
        nonlocal part, buf, new, index
        if not new:
            return
        index += [{**r, "part": part} for r in new]
        for e, store in stores.items():
            np.savez(store / f"part_{part:04d}.tmp.npz", **buf[e])
            (store / f"part_{part:04d}.tmp.npz").replace(store / f"part_{part:04d}.npz")
            (store / "index.json.tmp").write_text(json.dumps(index))
            (store / "index.json.tmp").replace(store / "index.json")
        part, buf, new = part + 1, {e: {} for e in ENCODERS}, []

    with ThreadPoolExecutor(workers) as pool:
        for fut in as_completed([pool.submit(read, r) for r in todo]):
            res = fut.result()
            done += 1
            if "error" in res:
                print("  skipped:", res["error"], flush=True)
                continue
            if len(res["std"]) < 3:
                print(f"  skipped: {res['info']['container']}: only {len(res['std'])} tissue tiles found", flush=True)
                continue
            for name, model in models.items():
                e = embed(model, res["std"] + res["um57"])
                buf[name][f"std|{res['info']['series']}"] = e[:len(res["std"])].astype(np.float16)
                buf[name][f"um57|{res['info']['series']}"] = e[len(res["std"]):].astype(np.float16)
            new.append(res["info"])
            if len(new) >= 20:
                flush()
                print(f"  {done}/{len(todo)} slides read, {len(index)} in the store, {time.time() - t0:.0f}s", flush=True)
    flush()
    print(f"done: {len(index)} slides in the store", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
