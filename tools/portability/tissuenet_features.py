"""Encoder features from the TissueNet open slides (PLAN_TISSUENET.md). Copy into tools/portability/ of the OSCC repository.

  python tools/portability/tissuenet_features.py size     # reads the archive's table of contents only: exact download size; opens no image
  ORALPATH_ENCODERS=uni,phikon python tools/portability/tissuenet_features.py [slides at once, default 3]

Each slide is one compressed member of a 187 GB zip archive. Only the members the plan names are fetched, by byte-range
requests; a member is unpacked to a temporary file, up to 64 tiles are read, and the file is deleted. Safe to stop and
restart: slides already in the store are skipped. Needs no package beyond those the repository already uses.
"""
from __future__ import annotations

import csv
import io
import json
import os
import shutil
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402
from tiff_slide import RangeFile, open_local, tissue_tiles  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
FILES = "https://www.data.gouv.fr/api/1/datasets/r/"                 # the data set's own download links
IMAGES, LABELS, TABLE = "138b4d86-4522-457e-8b83-a44a938ffd75", "31b13b93-506f-4f3b-bfed-92e535c8732f", "06f4c44d-b0ea-4a19-9449-8fd0a193503d"
AGENT = {"User-Agent": "research-reader/1.0"}
SOURCE, SEED, N_PRE = "S11_", 20261222, 60
CLASSES = ("benign", "low_grade", "high_grade", "invasive")
EXPECTED = {"benign": 101, "precancer": 176, "invasive": 44}


def store_path(encoder: str = "uni") -> Path:
    return OUT / ("store_tissuenet" if encoder == "uni" else f"store_tissuenet__{encoder}")


def table(rid: str) -> list[dict]:
    r = requests.get(FILES + rid, headers=AGENT, timeout=120)
    r.raise_for_status()
    text = r.content.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text), dialect=csv.Sniffer().sniff(text[:2000], ",;\t")))


def choose(labels: list[dict], files: list[dict]) -> list[dict]:
    """The plan's slides: every benign and invasive slide of the source, and a fixed random draw of the precancerous ones."""
    def on(v) -> bool:
        return str(v).strip().lower() in ("1", "1.0", "true", "vrai")
    mpp = {f["filename"]: float(str(f["resolution"]).replace(",", ".")) for f in files}
    rows = []
    for r in labels:
        if r["filename"].startswith(SOURCE):
            got = [c for i, c in enumerate(CLASSES) if on(r[str(i)])]
            if len(got) != 1:
                raise ValueError(f"{r['filename']} has {len(got)} classes")
            rows.append({"id": r["filename"], "cls": got[0], "mpp_table": mpp.get(r["filename"])})
    pre = sorted((r for r in rows if r["cls"] in ("low_grade", "high_grade")), key=lambda r: r["id"])
    count = {"benign": sum(r["cls"] == "benign" for r in rows), "precancer": len(pre), "invasive": sum(r["cls"] == "invasive" for r in rows)}
    if count != EXPECTED:
        raise ValueError(f"the label table gives {count}, the plan says {EXPECTED}: stop, and do not change the plan")
    take = np.random.default_rng(SEED).choice(len(pre), size=N_PRE, replace=False)
    keep = {pre[i]["id"] for i in take}
    return sorted((r for r in rows if r["cls"] in ("benign", "invasive") or r["id"] in keep), key=lambda r: r["id"])


def slides() -> list[dict]:
    path = LISTS / "tissuenet_slides.json"
    if not path.exists():
        path.write_text(json.dumps(choose(table(LABELS), table(TABLE)), indent=1))
    return json.loads(path.read_text())


def archive() -> tuple[zipfile.ZipFile, RangeFile]:
    def resolve() -> tuple[str, int]:
        r = requests.get(FILES + IMAGES, headers={**AGENT, "Range": "bytes=0-0"}, timeout=120, allow_redirects=True, stream=True)
        size = r.headers.get("Content-Range", "").split("/")[-1]
        code, url = r.status_code, r.url
        r.close()
        if code != 206 or not size.isdigit():
            raise OSError(f"the server did not answer a range request (HTTP {code}): stop here rather than fetch the whole archive")
        return url, int(size)
    url, size = resolve()
    fh = RangeFile(url, size, headers=AGENT, renew=lambda: resolve()[0], block=1 << 23, max_blocks=4)
    return zipfile.ZipFile(fh), fh


def members(z: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    return {i.filename.rsplit("/", 1)[-1]: i for i in z.infolist() if i.filename.lower().endswith(".tif") and "__MACOSX" not in i.filename}


def read(row: dict) -> dict:
    tmp = None
    try:
        z, fh = archive()
        info = members(z)[row["id"]]
        with tempfile.NamedTemporaryFile(dir=OUT, suffix=".tif", delete=False) as out:
            tmp = out.name
            with z.open(info) as src:
                shutil.copyfileobj(src, out, 1 << 22)                 # zipfile checks the member's checksum at its end
        sl = open_local(tmp)
        source = "file"
        if sl.mpp is None:
            sl.mpp, source = row["mpp_table"], "table"
        if not sl.mpp:
            raise ValueError("no scale in the file or the table")
        std, wide, got = tissue_tiles(sl, row["id"])
        res = {"info": {**row, "mpp": round(float(sl.mpp), 4), "scale_from": source, "width": sl.width, "height": sl.height, "fetched_mb": round(fh.fetched / 1e6), **got}, "std": std, "um57": wide}
        sl.close()
        fh.session.close()
        return res
    except Exception as exc:
        return {"error": f"{row['id']} ({row['cls']}): {type(exc).__name__}: {str(exc)[:160]}"}
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def load_tissuenet(encoder: str = "uni", tiles: int = 16) -> tuple[list[dict], dict[str, list[np.ndarray]]]:
    store = store_path(encoder)
    index = sorted(json.loads((store / "index.json").read_text()), key=lambda r: r["id"])
    feats: dict[str, list[np.ndarray]] = {"nd16": [], "nd11": []}
    for r in index:
        with np.load(store / f"{r['id']}.npz") as f:
            feats["nd16"].append(f["std"].astype(np.float32)[:tiles])
            feats["nd11"].append(f["um57"].astype(np.float32)[:tiles])
    return index, feats


def size() -> int:
    rows, (z, fh) = slides(), archive()
    m = members(z)
    absent = [r["id"] for r in rows if r["id"] not in m]
    sizes = [(m[r["id"]].compress_size, m[r["id"]].file_size) for r in rows if r["id"] in m]
    print(f"{len(rows)} planned slides ({len(absent)} not in the archive); to download {sum(a for a, _ in sizes) / 1e9:.1f} GB in all; "
          f"largest unpacked slide {max(b for _, b in sizes) / 1e9:.1f} GB (one such file per slide read at once); {fh.fetched / 1e6:.0f} MB read to find this out")
    for a in absent[:10]:
        print("   not in the archive:", a)
    return 0


def main() -> int:
    if sys.argv[1:] == ["size"]:
        return size()
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rows = slides()
    stores = {e: store_path(e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["id"] for r in index}
    todo = [r for r in rows if r["id"] not in have]
    print(f"tissuenet ({', '.join(ENCODERS)}): {len(have)} slides in the store, {len(todo)} to read", flush=True)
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
            print(f"  {n}/{len(todo)} {i['id']} {i['n']} tiles, {i['fetched_mb']} MB, {time.time() - t0:.0f}s", flush=True)
    print(f"done: {len(index)} of {len(rows)} planned slides in the store; run again to retry any that were skipped", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
