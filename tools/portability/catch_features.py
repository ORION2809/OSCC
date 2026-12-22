"""Encoder features from the CATCH slides (PLAN_CATCH.md). Copy into tools/portability/ of the OSCC repository.

  python tools/portability/catch_features.py list        # slide list from the Commons' own tables (needs idc-index); opens no image
  python tools/portability/catch_features.py check       # the reader on one CPTAC slide (used before), against its known scale
  ORALPATH_ENCODERS=uni,phikon python tools/portability/catch_features.py [slides at once, default 3]

A slide is a DICOM series: one file per zoom level. The finest level and the coarsest are fetched to a temporary folder, up to 64
tiles are read with the sampling of tiff_slide.tissue_tiles, and the folder is deleted. Safe to stop and restart.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import struct
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from idc_slide import BUCKET, ITEM, series_files  # noqa: E402
from paths import LISTS, OUT  # noqa: E402
from tiff_slide import TiffSlide, tissue_tiles  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
WANTED = {"scc": ("squamous", "scc"), "trichoblastoma": ("trichoblastoma",), "histiocytoma": ("histiocytoma",)}
PER_CLASS = 50


def store_path(encoder: str = "uni") -> Path:
    return OUT / ("store_catch" if encoder == "uni" else f"store_catch__{encoder}")


def kind_of(text: str) -> str | None:
    """The tumor type named in the Commons' table entries of a slide; None for the four types the plan does not use."""
    t = text.lower()
    hits = [k for k, words in WANTED.items() if any(w in t for w in words)]
    if len(hits) > 1:
        raise ValueError(f"two tumor types in one entry: {text[:200]}")
    return hits[0] if hits else None


def choose(rows: list[dict]) -> list[dict]:
    """rows: series, patient, text (every descriptive field of the tables joined). Refuses anything but 50 slides of each type."""
    out = [{"id": r["series"], "cls": kind_of(r["text"]), "patient": r["patient"], "container": r["container"]} for r in rows]
    out = sorted((r for r in out if r["cls"]), key=lambda r: r["id"])
    count = {k: sum(r["cls"] == k for r in out) for k in WANTED}
    if any(n != PER_CLASS for n in count.values()):
        raise ValueError(f"the tables give {count}, the plan says {PER_CLASS} of each: stop, and do not change the plan")
    return out


def write_list() -> int:
    from idc_index import IDCClient
    c = IDCClient()
    c.fetch_index("sm_index")
    m = c.index[(c.index.collection_id == "catch") & (c.index.Modality == "SM")].merge(c.sm_index, on="SeriesInstanceUID", how="left", suffixes=("", "_sm"))
    print("licence:", sorted(set(map(str, m.get("license_short_name", [])))), "| slides:", len(m), "| dogs:", m.PatientID.nunique())
    print("columns:", list(m.columns))
    skip = {"collection_id", "SeriesInstanceUID", "StudyInstanceUID", "crdc_series_uuid", "series_aws_url", "source_DOI"}
    rows = [{"series": r["crdc_series_uuid"], "patient": str(r["PatientID"]), "container": str(r.get("ContainerIdentifier", "")),
             "text": " | ".join(f"{k}={v}" for k, v in r.items() if k not in skip and isinstance(v, str))} for r in m.to_dict("records")]
    print("example entry:", rows[0]["text"][:600])
    got = choose(rows)
    (LISTS / "catch_slides.json").write_text(json.dumps(got, indent=1))
    print({k: sum(r["cls"] == k for r in got) for k in WANTED}, "dogs:", {k: len({r["patient"] for r in got if r["cls"] == k}) for k in WANTED})
    return 0


def frame_offsets(path: str, data_start: int, frames: int) -> list[tuple[int, int]]:
    """(offset, length) of every frame, by walking from item to item. data_start: the first byte after the pixel data element's header.
    One frame must be one item, as in every file of the Commons read so far; anything else is refused."""
    out, size = [], os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(data_start)
        head = f.read(8)                                              # the offset table: an item, often empty
        if head[:4] != ITEM:
            raise ValueError("no item where the pixel data start")
        pos = data_start + 8 + struct.unpack("<I", head[4:])[0]
        while pos + 8 <= size:
            f.seek(pos)
            head = f.read(8)
            if head[:4] != ITEM:
                break                                                 # the sequence delimiter
            n = struct.unpack("<I", head[4:])[0]
            out.append((pos + 8, n))
            pos += 8 + n
    if len(out) != frames:
        raise ValueError(f"{len(out)} items for {frames} frames")
    return out


class Level:
    """One zoom level, with the names TiffSlide uses for a TIFF page."""

    def __init__(self, path: str):
        import pydicom
        with open(path, "rb") as f:
            ds = pydicom.dcmread(f, stop_before_pixels=True)
            pos = f.tell()
            f.seek(pos)
            head = f.read(12)
        if head[:4] != b"\xe0\x7f\x10\x00" or head[8:12] != b"\xff\xff\xff\xff":
            raise ValueError("pixel data not where the header ends, or not stored as separate frames")
        self.path, self.kind = path, [str(x).upper() for x in ds.ImageType]
        self.imagewidth, self.imagelength = int(ds.TotalPixelMatrixColumns), int(ds.TotalPixelMatrixRows)
        self.tilewidth, self.tilelength = int(ds.Columns), int(ds.Rows)
        self.mpp = float(ds.SharedFunctionalGroupsSequence[0].PixelMeasuresSequence[0].PixelSpacing[0]) * 1000.0
        self.photometric, frames = str(ds.PhotometricInterpretation), int(ds.NumberOfFrames)
        across, down = -(-self.imagewidth // self.tilewidth), -(-self.imagelength // self.tilelength)
        if str(ds.get("DimensionOrganizationType", "")) != "TILED_FULL" or frames != across * down:
            raise ValueError(f"not a full grid of tiles: {ds.get('DimensionOrganizationType', '')}, {frames} frames for {across} x {down}")
        self.offsets = frame_offsets(path, pos + 12, frames)

    def tile(self, idx: int) -> np.ndarray:
        at, n = self.offsets[idx]
        with open(self.path, "rb") as f:
            f.seek(at)
            data = f.read(n)
        if self.photometric == "RGB":                                 # the JPEG holds red, green, blue as they are
            import imagecodecs
            return imagecodecs.jpeg8_decode(data, colorspace="RGB", outcolorspace="RGB")
        return np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))


class DicomSlide(TiffSlide):
    """TiffSlide's levels, squares and overview, on the levels of a DICOM slide on disk."""

    def __init__(self, levels: list[Level]):
        self.levels = sorted(levels, key=lambda p: -p.imagewidth)
        self.width, self.height, self.mpp = self.levels[0].imagewidth, self.levels[0].imagelength, self.levels[0].mpp

    def _tile(self, page: Level, idx: int) -> np.ndarray | None:
        return page.tile(idx) if idx < len(page.offsets) else None

    def close(self) -> None:
        pass


def fetch(key: str, size: int, path: str) -> None:
    for attempt in range(5):
        try:
            with requests.get(BUCKET + key, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(path, "wb") as f:
                    shutil.copyfileobj(r.raw, f, 1 << 22)
            if os.path.getsize(path) == size:
                return
        except (requests.RequestException, OSError):
            pass
        time.sleep(2 + 3 * attempt)
    raise OSError(f"{key} could not be fetched whole")


def open_series(series: str, folder: str) -> tuple[DicomSlide, float]:
    """The finest level (the largest file) and the coarsest level of the pyramid. Label, overview and thumbnail pictures are passed over."""
    files = series_files(series)
    got, mb = [], 0.0

    def level(i: int) -> Level | None:
        nonlocal mb
        path = os.path.join(folder, f"{i}.dcm")
        fetch(files[i][0], files[i][1], path)
        mb += files[i][1] / 1e6
        try:
            lv = Level(path)
        except (ValueError, AttributeError):
            if i == 0:
                raise
            return None
        return lv if "VOLUME" in lv.kind and "THUMBNAIL" not in lv.kind else None
    base = level(0)
    if base is None:
        raise ValueError("the largest file is not a zoom level")
    got.append(base)
    for i in range(len(files) - 1, 0, -1):                             # from the smallest file up, until one is a level of the same slide
        lv = level(i)
        if lv is not None and abs(lv.imagewidth / lv.imagelength / (base.imagewidth / base.imagelength) - 1) < 0.03:
            got.append(lv)
            break
    if len(got) < 2:
        raise ValueError("no coarse level found")
    return DicomSlide(got), mb


def read(row: dict) -> dict:
    folder = tempfile.mkdtemp(dir=OUT, prefix="catch_")
    try:
        sl, mb = open_series(row["id"], folder)
        std, wide, got = tissue_tiles(sl, row["id"])
        return {"info": {**row, "mpp": round(float(sl.mpp), 4), "width": sl.width, "height": sl.height, "fetched_mb": round(mb), **got}, "std": std, "um57": wide}
    except Exception as exc:
        return {"error": f"{row['id']} ({row['cls']}): {type(exc).__name__}: {str(exc)[:160]}"}
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def load_catch(encoder: str = "uni", tiles: int = 16) -> tuple[list[dict], dict[str, list[np.ndarray]]]:
    store = store_path(encoder)
    index = sorted(json.loads((store / "index.json").read_text()), key=lambda r: r["id"])
    feats: dict[str, list[np.ndarray]] = {"nd16": [], "nd11": []}
    for r in index:
        with np.load(store / f"{r['id']}.npz") as f:
            feats["nd16"].append(f["std"].astype(np.float32)[:tiles])
            feats["nd11"].append(f["um57"].astype(np.float32)[:tiles])
    return index, feats


def check() -> int:
    row = next(r for r in json.loads((LISTS / "cptac_hnscc_slides.json").read_text()) if r["cls"] == "tumour")
    res = read({"id": row["series"], "cls": "check"})
    if "error" in res:
        print("reader check failed:", res["error"])
        return 2
    print("reader check on one CPTAC slide:", {k: res["info"][k] for k in ("mpp", "width", "height", "n", "tile_um", "level_um", "fetched_mb")})
    res["um57"][0].save(OUT / "catch_reader_check.png")
    return 0


def main() -> int:
    if sys.argv[1:] == ["list"]:
        return write_list()
    if sys.argv[1:] == ["check"]:
        return check()
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rows = json.loads((LISTS / "catch_slides.json").read_text())
    stores = {e: store_path(e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    todo = [r for r in rows if r["id"] not in {x["id"] for x in index}]
    print(f"catch ({', '.join(ENCODERS)}): {len(index)} slides in the store, {len(todo)} to read", flush=True)
    if not todo:
        return 0
    import encoder as enc
    models = {e: enc.load(e) for e in ENCODERS}
    t0 = time.time()
    with ThreadPoolExecutor(workers) as pool:
        for n, fut in enumerate(as_completed([pool.submit(read, r) for r in todo]), 1):
            res = fut.result()
            if "error" in res or len(res["std"]) < 3:
                print("  skipped:", res.get("error") or f"{res['info']['id']} ({res['info']['cls']}): only {len(res['std'])} tissue tiles", flush=True)
                continue
            i = res["info"]
            for e, model in models.items():
                x = enc.embed(model, res["std"] + res["um57"]).astype(np.float16)
                np.savez(stores[e] / f"{i['id']}.tmp.npz", std=x[:i["n"]], um57=x[i["n"]:])
                (stores[e] / f"{i['id']}.tmp.npz").replace(stores[e] / f"{i['id']}.npz")
            index.append(i)
            for s in stores.values():
                (s / "index.json.tmp").write_text(json.dumps(index))
                (s / "index.json.tmp").replace(s / "index.json")
            print(f"  {n}/{len(todo)} {i['cls']} {i['n']} tiles, {i['fetched_mb']} MB, {time.time() - t0:.0f}s", flush=True)
    print(f"done: {len(index)} of {len(rows)} planned slides in the store; run again to retry any that were skipped", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
