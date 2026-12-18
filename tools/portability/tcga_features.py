"""Encoder features from TCGA head-and-neck slides, read over the network a few tiles at a time.

  python tools/portability/tcga_features.py [tumour slides, default 200] [parallel slides, default 10] [draw, default 1]

  python tools/portability/tcga_features.py dx [slides, default 100] [parallel slides, default 10]
  python tools/portability/tcga_features.py at um57 0.566 [draw, default 1] [parallel slides, default 10]

"at" reads tiles of the slides a draw already holds at another scale (here 0.566 um per pixel) into the store
"tcga_um57" (or "tcga2_um57").

"dx" reads the diagnostic (paraffin) slides instead and keeps only reference tiles at known random scales, for
the scale tool (store "tcgadx"): the frozen slides alone left the tool without routine scanner material.

Draw 2 takes tumour slides that draw 1 did not take (other patients where possible) and other tiles of the
normal slides, into store "tcga2". ORALPATH_ENCODERS=uni,phikon computes a second encoder in the same pass.

Uses the frozen "tissue slides" of TCGA-HNSC: tumour and normal tissue from the same hospitals and often the
same patients, 28 hospitals, with the scale (microns per pixel) written in every file. From each slide:
  std     8 tiles at 0.40 um per pixel (close to "nuclei at 16 px" in the other collections)
  scale   6 tiles at random scales between the slide's own and 3 um per pixel, half of them blurred,
          each with its true scale: reference material for the scale tool
Nothing is stored but the features. Store: work/portability/out/store_tcga/ (index.json and part files).
The slide list comes from the GDC API and is saved in work/portability/lists/tcga_hnsc_slides.json.
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests
from PIL import ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT, UNI_WEIGHTS  # noqa: E402
from remote_slide import RemoteSlide, tissue_points  # noqa: E402
from tiles import tissue_fraction  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]


def store_path(draw: int = 1, encoder: str = "uni", tag: str = "") -> Path:
    name = ("store_tcga" if draw == 1 else f"store_tcga{draw}") + (f"_{tag}" if tag else "")
    return OUT / (name if encoder == "uni" else f"{name}__{encoder}")


STORE = store_path()
SLIDES = LISTS / "tcga_hnsc_slides.json"
STD_UM, N_STD, N_SCALE = 0.40, 8, 6
ORAL = ("tongue, nos", "floor of mouth", "mouth, nos", "cheek mucosa", "lip, nos", "gum", "hard palate", "border of tongue", "ventral surface of tongue",
        "anterior 2/3 of tongue", "retromolar area", "palate, nos", "overlapping lesion of lip, oral cavity and pharynx")


def slide_list() -> list[dict]:
    if SLIDES.exists():
        return json.loads(SLIDES.read_text())
    filters = {"op": "and", "content": [{"op": "in", "content": {"field": "cases.project.project_id", "value": ["TCGA-HNSC"]}},
                                        {"op": "in", "content": {"field": "data_type", "value": ["Slide Image"]}},
                                        {"op": "in", "content": {"field": "data_format", "value": ["SVS"]}}]}
    fields = ["file_id", "file_name", "file_size", "experimental_strategy", "cases.submitter_id", "cases.diagnoses.tissue_or_organ_of_origin",
              "cases.tissue_source_site.name", "cases.samples.sample_type", "cases.samples.portions.slides.percent_tumor_nuclei"]
    r = requests.post("https://api.gdc.cancer.gov/files", json={"filters": filters, "fields": ",".join(fields), "size": 3000, "format": "JSON"}, timeout=180)
    hits = r.json()["data"]["hits"]
    SLIDES.write_text(json.dumps(hits))
    return hits


def describe(h: dict) -> dict:
    case = h["cases"][0]
    sample = case["samples"][0]
    site = (case.get("diagnoses") or [{}])[0].get("tissue_or_organ_of_origin") or ""
    slides = (sample.get("portions") or [{}])[0].get("slides") or [{}]
    return {"file_id": h["file_id"], "name": h["file_name"].split(".")[0], "size": h["file_size"], "patient": case["submitter_id"],
            "hospital": (case.get("tissue_source_site") or {}).get("name"), "cls": "normal" if sample["sample_type"] == "Solid Tissue Normal" else "tumour",
            "site": site, "oral": site.lower().startswith(ORAL), "tumour_nuclei": slides[0].get("percent_tumor_nuclei")}


def choose(n_tumour: int, exclude_patients: frozenset = frozenset()) -> list[dict]:
    rows = [describe(h) for h in slide_list() if h.get("experimental_strategy") == "Tissue Slide" and h["file_size"] >= 20e6
            and h["cases"][0]["samples"][0]["sample_type"] in ("Solid Tissue Normal", "Primary Tumor")]
    rng = random.Random(4)
    rng.shuffle(rows)
    normal = [r for r in rows if r["cls"] == "normal"]
    tumour = sorted((r for r in rows if r["cls"] == "tumour"), key=lambda r: (not r["oral"], -(r["tumour_nuclei"] or 0)))
    seen: dict[str, int] = {}
    picked, patients = [], set(exclude_patients)
    for r in tumour:                                               # one slide per patient, at most 25 per hospital
        if len(picked) >= n_tumour:
            break
        if r["patient"] in patients or seen.get(r["hospital"], 0) >= 25:
            continue
        picked.append(r)
        patients.add(r["patient"])
        seen[r["hospital"]] = seen.get(r["hospital"], 0) + 1
    out = normal + picked
    rng.shuffle(out)
    return out


def read_slide(row: dict, seed: int) -> dict | None:
    rng = np.random.default_rng(seed)
    try:
        sl = RemoteSlide(row["file_id"], row["size"])
        if not sl.mpp:
            sl.close()
            return None
        pts = tissue_points(sl.thumbnail(), N_STD + N_SCALE + 6, rng)
        std, scale, scale_um = [], [], []
        for cx, cy in pts:
            if len(std) < N_STD:
                t = sl.region(cx, cy, STD_UM)
                if t is not None and tissue_fraction(t) >= 0.5:
                    std.append(t)
            elif len(scale) < N_SCALE:
                um = float(np.exp(rng.uniform(np.log(max(sl.mpp, 0.12)), np.log(3.0))))
                t = sl.region(cx, cy, um)
                if t is not None and tissue_fraction(t) >= 0.4:
                    if rng.random() < 0.5:
                        t = t.filter(ImageFilter.GaussianBlur(radius=float(rng.choice([0.7, 1.4, 2.0]))))
                    scale.append(t)
                    scale_um.append(um)
        info = {**row, "mpp": sl.mpp, "app_mag": sl.app_mag, "scale_um": scale_um, "n_std": len(std), "fetched_mb": round(sl.fh.fetched / 1e6, 2)}
        sl.close()
        return {"info": info, "std": std, "scale": scale}
    except Exception as exc:
        return {"error": f"{row['name']}: {type(exc).__name__}: {str(exc)[:80]}"}


def read_at(row: dict, um: float, n: int = 8) -> dict:
    """`n` tissue tiles of one slide at `um` microns per pixel."""
    rng = np.random.default_rng(int(row["file_id"][:8], 16))
    try:
        sl = RemoteSlide(row["file_id"], row["size"])
        tiles = []
        for cx, cy in tissue_points(sl.thumbnail(), n + 8, rng):
            if len(tiles) >= n:
                break
            t = sl.region(cx, cy, um)
            if t is not None and tissue_fraction(t) >= 0.5:
                tiles.append(t)
        sl.close()
        return {"row": row, "tiles": tiles}
    except Exception as exc:
        return {"error": f"{row['name']}: {type(exc).__name__}: {str(exc)[:80]}"}


def at_scale(tag: str, um: float, draw: int, workers: int) -> int:
    base = json.loads((store_path(draw) / "index.json").read_text())
    stores = {e: store_path(draw, e, tag) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["file_id"] for r in index}
    todo = [{k: v for k, v in r.items() if k != "part"} for r in base if r["file_id"] not in have]
    print(f"draw {draw} at {um} um per pixel ({', '.join(ENCODERS)}): {len(have)} slides in the store, {len(todo)} to read", flush=True)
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
        for fut in as_completed([pool.submit(read_at, r, um) for r in todo]):
            res = fut.result()
            done += 1
            if "error" in res:
                print("  skipped:", res["error"], flush=True)
                continue
            if len(res["tiles"]) < 3:
                continue
            for name, model in models.items():
                buf[name][f"std|{res['row']['file_id']}"] = embed(model, res["tiles"]).astype(np.float16)
                buf[name][f"scale|{res['row']['file_id']}"] = np.zeros((0, 8), np.float16)
            new.append({**res["row"], "um": um})
            if len(new) >= 20:
                flush()
                print(f"  {done}/{len(todo)} slides read, {len(index)} in the store, {time.time() - t0:.0f}s", flush=True)
    flush()
    print(f"done: {len(index)} slides in the store", flush=True)
    return 0


def load_tcga(draw: int = 1, encoder: str = "uni", tag: str = "") -> tuple[list[dict], list[np.ndarray], list[np.ndarray]]:
    """Slide records, and per slide the features of its standard tiles and of its scale tiles."""
    store = store_path(draw, encoder, tag)
    index = json.loads((store / "index.json").read_text()) if (store / "index.json").exists() else []
    parts: dict[int, dict] = {}
    std, scale = [], []
    for r in index:
        if r["part"] not in parts:
            with np.load(store / f"part_{r['part']:04d}.npz") as z:
                parts[r["part"]] = {k: z[k] for k in z.files}
        std.append(parts[r["part"]][f"std|{r['file_id']}"].astype(np.float32))
        scale.append(parts[r["part"]][f"scale|{r['file_id']}"].astype(np.float32))
    return index, std, scale


def diagnostic(n: int, workers: int) -> int:
    """Reference tiles of known scale from diagnostic (paraffin) slides: one slide per patient, spread over hospitals."""
    global N_STD, N_SCALE
    N_STD, N_SCALE = 0, 10
    store = OUT / "store_tcgadx"
    store.mkdir(parents=True, exist_ok=True)
    index = json.loads((store / "index.json").read_text()) if (store / "index.json").exists() else []
    have = {r["file_id"] for r in index}
    rows = [describe(h) for h in slide_list() if h.get("experimental_strategy") == "Diagnostic Slide"]
    random.Random(9).shuffle(rows)
    seen: dict[str, int] = {}
    picked, patients = [], set()
    for r in rows:
        if len(picked) >= n:
            break
        if r["patient"] in patients or seen.get(r["hospital"], 0) >= 12:
            continue
        picked.append(r)
        patients.add(r["patient"])
        seen[r["hospital"]] = seen.get(r["hospital"], 0) + 1
    todo = [r for r in picked if r["file_id"] not in have]
    print(f"diagnostic slides: {len(have)} in the store, {len(todo)} to read", flush=True)
    if not todo:
        return 0
    import encoder as enc
    from encoder import embed
    model = enc.load("uni")
    part = max([r["part"] for r in index], default=-1) + 1
    buf, new, done, t0 = {}, [], 0, time.time()
    with ThreadPoolExecutor(workers) as pool:
        for fut in as_completed([pool.submit(read_slide, r, 500000 + i) for i, r in enumerate(todo)]):
            res = fut.result()
            done += 1
            if res is None or "error" in res or len(res["scale"]) < 3:
                continue
            buf[f"scale|{res['info']['file_id']}"] = embed(model, res["scale"]).astype(np.float16)
            buf[f"std|{res['info']['file_id']}"] = np.zeros((0, 1024), np.float16)
            new.append(res["info"])
            if len(new) >= 20 or done == len(todo):
                np.savez(store / f"part_{part:04d}.npz", **buf)
                index += [{**r, "part": part} for r in new]
                (store / "index.json").write_text(json.dumps(index))
                part, buf, new = part + 1, {}, []
                print(f"  {done}/{len(todo)} slides read, {len(index)} in the store, {time.time() - t0:.0f}s", flush=True)
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "at":
        return at_scale(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1, int(sys.argv[5]) if len(sys.argv) > 5 else 10)
    if len(sys.argv) > 1 and sys.argv[1] == "dx":
        return diagnostic(int(sys.argv[2]) if len(sys.argv) > 2 else 100, int(sys.argv[3]) if len(sys.argv) > 3 else 10)
    n_tumour = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    draw = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    stores = {e: store_path(draw, e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["file_id"] for r in index}
    earlier: set[str] = set()
    for d in range(1, draw):                                      # patients whose tumour slide an earlier draw used
        p = store_path(d) / "index.json"
        if p.exists():
            earlier |= {r["patient"] for r in json.loads(p.read_text()) if r["cls"] == "tumour"}
    todo = [r for r in choose(n_tumour, frozenset(earlier)) if r["file_id"] not in have]
    print(f"draw {draw} ({', '.join(ENCODERS)}): {len(have)} slides in the store, {len(todo)} to read ({sum(r['cls'] == 'normal' for r in todo)} normal)", flush=True)
    if not todo:
        return 0
    import encoder as enc
    from encoder import embed
    models = {e: enc.load(e) for e in ENCODERS}
    part = max([r["part"] for r in index], default=-1) + 1
    buf: dict[str, dict[str, np.ndarray]] = {e: {} for e in ENCODERS}
    new: list[dict] = []
    t0 = time.time()
    done = 0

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
        futures = [pool.submit(read_slide, r, i + 100000 * (draw - 1)) for i, r in enumerate(todo)]
        for fut in as_completed(futures):
            res = fut.result()
            done += 1
            if res is None or "error" in res:
                print("  skipped:", (res or {}).get("error", "no scale in the file"), flush=True)
                continue
            if len(res["std"]) < 3:
                continue
            for name, model in models.items():
                e = embed(model, res["std"] + res["scale"])
                buf[name][f"std|{res['info']['file_id']}"] = e[:len(res["std"])].astype(np.float16)
                buf[name][f"scale|{res['info']['file_id']}"] = e[len(res["std"]):].astype(np.float16)
            new.append(res["info"])
            if len(new) >= 20:
                flush()
                print(f"  {done}/{len(todo)} slides read, {len(index)} in the store, {time.time() - t0:.0f}s", flush=True)
    flush()
    print(f"done: {len(index)} slides in the store", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
