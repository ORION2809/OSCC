"""Encoder features from the COBRA slides (PLAN_COBRA.md).

  ORALPATH_ENCODERS=uni,phikon python tools/portability/cobra_features.py [slides at once, default 3]

The slides are tiled TIFF pyramids in the public bucket cobra-pathology (Radboud University Medical Center, no sign-in). Up to 64
tissue tiles a slide are read by byte ranges with the sampling of tiff_slide.tissue_tiles; no slide is kept. The scale is the one
the collection's own table states (0.48507 um per pixel). Safe to stop and restart.
"""
from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402
from tiff_slide import RangeFile, TiffSlide, tissue_tiles  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
BUCKET = "https://cobra-pathology.s3.amazonaws.com/packages"


def store_path(encoder: str = "uni") -> Path:
    return OUT / ("store_cobra" if encoder == "uni" else f"store_cobra__{encoder}")


def read(row: dict) -> dict:
    try:
        url = f"{BUCKET}/{row['package']}/images/{row['id']}.tif"
        head = requests.head(url, timeout=60)
        head.raise_for_status()
        fh = RangeFile(url, int(head.headers["Content-Length"]))
        sl = TiffSlide(fh, name=row["id"] + ".tif")
        if (sl.width, sl.height) != (row["width"], row["height"]):
            raise ValueError(f"the slide is {sl.width} x {sl.height}, the table says {row['width']} x {row['height']}")
        sl.mpp = row["mpp"]
        std, wide, got = tissue_tiles(sl, row["id"])
        sl.close()
        return {"info": {**row, "fetched_mb": round(fh.fetched / 1e6, 1), **got}, "std": std, "um57": wide}
    except Exception as exc:
        return {"error": f"{row['id']} ({row['group']}): {type(exc).__name__}: {str(exc)[:160]}"}


def load_cobra(encoder: str = "uni", tiles: int = 16) -> tuple[list[dict], dict[str, list[np.ndarray]]]:
    store = store_path(encoder)
    index = sorted(json.loads((store / "index.json").read_text()), key=lambda r: r["id"])
    feats: dict[str, list[np.ndarray]] = {"nd16": [], "nd11": []}
    for r in index:
        with np.load(store / f"{r['id']}.npz") as f:
            feats["nd16"].append(f["std"].astype(np.float32)[:tiles])
            feats["nd11"].append(f["um57"].astype(np.float32)[:tiles])
    return index, feats


def main() -> int:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rows = json.loads((LISTS / "cobra_slides.json").read_text())        # the control slides stand last
    stores = {e: store_path(e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    todo = [r for r in rows if r["id"] not in {x["id"] for x in index}]
    print(f"cobra ({', '.join(ENCODERS)}): {len(index)} slides in the store, {len(todo)} to read", flush=True)
    if not todo:
        return 0
    import encoder as enc
    models = {e: enc.load(e) for e in ENCODERS}
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(workers) as pool:
        for start in range(0, len(todo), 12):                            # in blocks, so that tiles do not pile up in memory
            for fut in as_completed([pool.submit(read, r) for r in todo[start:start + 12]]):
                res, n = fut.result(), n + 1
                if "error" in res or len(res["std"]) < 3:
                    print("  skipped:", res.get("error") or f"{res['info']['id']} ({res['info']['group']}): only {len(res['std'])} tissue tiles", flush=True)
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
                print(f"  {n}/{len(todo)} {i['group']} {i['n']} tiles, {i['fetched_mb']} MB, {time.time() - t0:.0f}s", flush=True)
    print(f"done: {len(index)} of {len(rows)} planned slides in the store; run again to retry any that were skipped", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
