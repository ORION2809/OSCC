"""Encoder features from HISTAI's slides of mouth, throat, salivary gland and larynx (docs/portability/CONFIRMATION.md, sections 14 and 16).

  python tools/portability/histai_features.py probe            # open three slides and print what the files look like; reads no tile for scoring
  ORALPATH_ENCODERS=uni,phikon python tools/portability/histai_features.py [parallel slides, default 6]

HISTAI (hist.ai; Hugging Face histai/HISTAI-mixed; CC BY-NC 4.0) releases its slides on request; the Hugging Face login saved on
this computer must have been given access. The cases and slides to read are fixed in lists/histai_mixed_cases.json
(histai_cases.py): the H&E slides of the cases classed as squamous cell carcinoma, benign tumour or non-tumour.

The slides are TIFF files of up to several GB and are never downloaded. Per slide (tiff_slide.py, byte-range requests):
  - the pyramid levels and the scale: from the file where it states one, else from the magnification the collection states
    (0.5 um per pixel, or 0.25 where the file name says 40X); which of the two is recorded for every slide
  - an overview from the coarsest level, from which the cells of a grid that are at least half tissue are found; a cell is the
    square that covers 124 um, as for the Gdańsk slides
  - up to 64 of those cells, in a random order seeded by the slide's name, each read as one 256-pixel tile at 0.486 um per
    pixel; a tile that is less than half tissue is passed over; at most 160 reads
From each tile, as for CPTAC and Gdańsk: "std" (the central part resized to 224, 0.40 um per pixel) and "um57" (the whole
tile resized to 224, about 0.56). Tiles are stored in the order drawn, so the first 16 are what a 16-tile read would have given.
Store: work/portability/out/store_histai[__encoder]/, nothing but features.
"""
from __future__ import annotations

import json
import os
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote

import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402
from tiff_slide import RangeFile, TiffSlide  # noqa: E402
from tiles import tissue_fraction  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
REPO = "https://huggingface.co/datasets/histai/HISTAI-mixed/resolve/main/"
AGENT = {"User-Agent": "research-reader/1.0"}
N_TILES, MAX_READS, STD_UM, TILE_UM, TILE_PX = 64, 160, 0.40, 0.486, 256
USED = ("scc", "benign_tumour", "non_tumour")


def store_path(encoder: str = "uni") -> Path:
    return OUT / ("store_histai" if encoder == "uni" else f"store_histai__{encoder}")


def slides() -> list[dict]:
    rows = []
    for c in json.loads((LISTS / "histai_mixed_cases.json").read_text()):
        if c["cls"] in USED:
            rows += [{"id": f"{c['case']}/{s}", "case": c["case"], "slide": s, "cls": c["cls"], "kind": c["kind"], "site": c["site"]} for s in c["he_slides"]]
    return rows


def open_slide(row: dict) -> tuple[TiffSlide, RangeFile]:
    from huggingface_hub import get_token
    address = REPO + row["case"] + "/" + quote(row["slide"])
    auth = {**AGENT, "Authorization": "Bearer " + (get_token() or "")}

    def resolve() -> tuple[str, int]:
        r = requests.get(address, headers={**auth, "Range": "bytes=0-0"}, timeout=120, allow_redirects=True)
        if r.status_code not in (200, 206):
            raise OSError(f"HTTP {r.status_code} for {row['id']}")
        return r.url, int(r.headers["Content-Range"].split("/")[1])

    url, size = resolve()
    fh = RangeFile(url, size, headers=AGENT, renew=lambda: resolve()[0])          # the signed address expires; it is asked for again when refused
    return TiffSlide(fh, name=row["slide"]), fh


def read(row: dict) -> dict:
    try:
        sl, fh = open_slide(row)
        from_file = sl.mpp is not None
        if not from_file:
            sl.mpp = 0.25 if "40X" in row["slide"].upper() else 0.5
        page = sl.level_for(TILE_UM)
        level_um = sl.level_mpp(page)
        side = int(round(TILE_PX * TILE_UM / level_um))
        step = max(side, page.tilewidth) if side <= page.tilewidth else side          # one TIFF tile per read where a cell fits inside one
        ov = sl.overview()
        a = np.asarray(ov.convert("RGB"), dtype=np.float32)
        tissue = (-np.log10((a + 1.0) / 256.0).sum(axis=2) > 0.25) & (a.max(axis=2) > 40)
        fx, fy = ov.width / page.imagewidth, ov.height / page.imagelength
        cells = [(x, y) for y in range(0, page.imagelength - side + 1, step) for x in range(0, page.imagewidth - side + 1, step)
                 if tissue[int(y * fy):max(int((y + side) * fy), int(y * fy) + 1), int(x * fx):max(int((x + side) * fx), int(x * fx) + 1)].mean() >= 0.5]
        order = np.random.default_rng(zlib.crc32(row["id"].encode())).permutation(len(cells))
        tiles, tried = [], 0
        for k in order[:MAX_READS]:
            if len(tiles) >= N_TILES:
                break
            t = sl.square(page, cells[k][0], cells[k][1], side).resize((TILE_PX, TILE_PX), Image.LANCZOS if side > TILE_PX else Image.BICUBIC)
            tried += 1
            if tissue_fraction(t) >= 0.5:
                tiles.append(t)
        tile_um = level_um * side / TILE_PX
        info = {**row, "mpp": round(float(sl.mpp), 4), "scale_from": "file" if from_file else "name", "width": sl.width, "height": sl.height, "levels": len(sl.levels),
                "level_um": round(float(level_um), 4), "cell": side, "tissue_cells": len(cells), "tried": tried, "n": len(tiles), "tile_um": round(float(tile_um), 4),
                "um57_actual": round(float(tile_um * TILE_PX / 224), 4), "compression": sl.levels[0].compression.name, "fetched_mb": round(fh.fetched / 1e6, 2), "size_mb": round(fh.size / 1e6)}
        sl.close()
        cut = int(round(224 * STD_UM / tile_um))
        lo = (TILE_PX - cut) // 2
        std = [t.crop((lo, lo, lo + cut, lo + cut)).resize((224, 224), Image.BICUBIC if cut < 224 else Image.LANCZOS) for t in tiles]
        wide = [t.resize((224, 224), Image.LANCZOS) for t in tiles]
        return {"info": info, "std": std, "um57": wide}
    except Exception as exc:
        return {"error": f"{row['id']}: {type(exc).__name__}: {str(exc)[:120]}"}


def probe() -> int:
    """What the files look like: levels, tile size, compression, stated scale. Three slides; nothing is stored."""
    rows = slides()
    for row in (rows[0], rows[len(rows) // 2], rows[-1]):
        try:
            sl, fh = open_slide(row)
            base = sl.levels[0]
            print(f"{row['id']}: {fh.size / 1e6:.0f} MB; levels {[(p.imagewidth, p.imagelength) for p in sl.levels]}; tiles {base.tilewidth} x {base.tilelength}; "
                  f"compression {base.compression.name}; scale in the file: {sl.mpp}; description starts: {(base.description or '')[:120]!r}; "
                  f"resolution tags: {base.tags['XResolution'].value if 'XResolution' in base.tags else None} unit {base.tags['ResolutionUnit'].value if 'ResolutionUnit' in base.tags else None}; "
                  f"{fh.fetched / 1e6:.1f} MB fetched")
            sl.close()
        except Exception as exc:
            print(f"{row['id']}: {type(exc).__name__}: {str(exc)[:200]}")
    return 0


def load_histai(encoder: str = "uni", tiles: int = 16) -> tuple[list[dict], dict[str, list[np.ndarray]]]:
    """Slide records and, per scale ("nd16", "nd11"), the first `tiles` tile features of every slide."""
    store = store_path(encoder)
    index = json.loads((store / "index.json").read_text()) if (store / "index.json").exists() else []
    parts: dict[int, dict] = {}
    feats: dict[str, list[np.ndarray]] = {"nd16": [], "nd11": []}
    for r in index:
        if r["part"] not in parts:
            with np.load(store / f"part_{r['part']:04d}.npz") as z:
                parts[r["part"]] = {k: z[k] for k in z.files}
        feats["nd16"].append(parts[r["part"]][f"std|{r['id']}"].astype(np.float32)[:tiles])
        feats["nd11"].append(parts[r["part"]][f"um57|{r['id']}"].astype(np.float32)[:tiles])
    return index, feats


def main() -> int:
    if sys.argv[1:] == ["probe"]:
        return probe()
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    rows = slides()
    stores = {e: store_path(e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["id"] for r in index}
    todo = [r for r in rows if r["id"] not in have]
    print(f"histai ({', '.join(ENCODERS)}): {len(have)} slides in the store, {len(todo)} to read", flush=True)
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
                print(f"  skipped: {res['info']['id']}: only {len(res['std'])} tissue tiles found", flush=True)
                continue
            for name, model in models.items():
                e = embed(model, res["std"] + res["um57"])
                buf[name][f"std|{res['info']['id']}"] = e[:len(res["std"])].astype(np.float16)
                buf[name][f"um57|{res['info']['id']}"] = e[len(res["std"]):].astype(np.float16)
            new.append(res["info"])
            if len(new) >= 20:
                flush()
                print(f"  {done}/{len(todo)} slides read, {len(index)} in the store, {time.time() - t0:.0f}s", flush=True)
    flush()
    print(f"done: {len(index)} slides in the store", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
