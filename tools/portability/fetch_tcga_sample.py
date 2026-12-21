"""A small sample of TCGA head-and-neck frozen-section slide files on disk, for the slide-file check of new_lab.py.

  python tools/portability/fetch_tcga_sample.py [slides per class, default 25]

Takes, with a fixed seed, that many "Solid Tissue Normal" and "Primary Tumor" frozen tissue slides of 20 to 150 MB from the
list in features/portability/lists/tcga_hnsc_slides.json and downloads them whole from the Genomic Data Commons (open
access) into work/portability/tcga_slides/, eight at a time; a file already there with the right size is kept. About 3 GB
for 25 per class. Also writes ten_normal.txt beside them: ten of the normal slides, drawn with the same seed, to hand to
new_lab.py as the known non-cancer pictures. In a TCGA file name "-11A-" marks normal tissue and "-01A-" a primary tumour;
new_lab.py never reads that, new_lab_check.py evaluate does.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, WORK  # noqa: E402

DEST = WORK / "tcga_slides"


def fetch(row: dict) -> str:
    dst = DEST / row["name"]
    if dst.exists() and dst.stat().st_size == row["size"]:
        return "kept"
    tmp = dst.with_suffix(".part")
    for _ in range(4):
        try:
            with requests.get("https://api.gdc.cancer.gov/data/" + row["file_id"], stream=True, timeout=120) as r:
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            if tmp.stat().st_size == row["size"]:
                tmp.replace(dst)
                return "fetched"
        except requests.RequestException:
            pass
    tmp.unlink(missing_ok=True)
    return "FAILED"


def main() -> int:
    per_class = int(sys.argv[1]) if len(sys.argv) > 1 else 25
    DEST.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in json.loads((LISTS / "tcga_hnsc_slides.json").read_text()):
        if r.get("experimental_strategy") == "Tissue Slide" and 20e6 <= r["file_size"] <= 150e6:
            rows.append({"file_id": r["file_id"], "name": r["file_name"], "size": r["file_size"], "type": r["cases"][0]["samples"][0]["sample_type"]})
    rng = np.random.default_rng(0)
    pick = []
    for t in ("Solid Tissue Normal", "Primary Tumor"):
        sub = sorted((r for r in rows if r["type"] == t), key=lambda r: r["name"])
        pick += [sub[i] for i in sorted(rng.choice(len(sub), size=min(per_class, len(sub)), replace=False))]
    print(f"{len(pick)} slides, {sum(r['size'] for r in pick) / 1e9:.1f} GB", flush=True)
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(fetch, pick))
    print({k: results.count(k) for k in sorted(set(results))})
    normal = sorted(r["name"] for r, res in zip(pick, results) if r["type"] == "Solid Tissue Normal" and res != "FAILED")
    ten = sorted(np.random.default_rng(0).choice(normal, size=10, replace=False).tolist())
    (DEST / "ten_normal.txt").write_text("\n".join(ten) + "\n")
    print("ten known normal slides written to", DEST / "ten_normal.txt")
    return 0 if "FAILED" not in results else 1


if __name__ == "__main__":
    raise SystemExit(main())
