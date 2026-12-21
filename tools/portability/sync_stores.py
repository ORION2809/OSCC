"""Keep the computed features in git, so the raw pictures never have to be downloaded again to resume.

  python tools/portability/sync_stores.py save       # work/portability/out  ->  features/portability   (then commit and push)
  python tools/portability/sync_stores.py restore    # features/portability  ->  work/portability/out   (after a fresh clone)

Copied: every feature store (store_*), the scale tool's reference tiles, the scale tables, and the small lists
the tools read (ORCHID image sizes, Rahman checksums, the TCGA slide list, Multi-OSCC's measured ratios).
Not copied: the first-day caches whose keys hold file paths of the computer they were made on; they are
superseded by the stores. Raw pictures are never copied: they can be fetched again with the fetch tools.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT, REPO, WORK  # noqa: E402

KEPT = REPO / "features" / "portability"
FILES_OUT = ["scale_regressor_uni.npz", "scale_regressor_meta.json", "scale_table_v2.json", "multi_oscc_scale.json", "scale_table.json"]
FILES_LISTS = ["orchid_sizes.json", "rahman_local_hashes.json", "tcga_hnsc_slides.json", "tcga_hnsc_grades.json", "cptac_hnscc_slides.json",
               "alexandria_seen_before_confirmation.json", "mendeley_7m9zkcx539_files.json", "mendeley_y9cjhmf8rz_files.json", "cptac_hnscc_clinical.json", "gumed_slides.json", "gdc_demographics.json", "benign_aware_choice.json", "benign_aware_choice_v2.json", "histai_mixed_cases.json"]


def copy_if_changed(src: Path, dst: Path) -> int:
    if dst.exists() and dst.stat().st_size == src.stat().st_size and dst.stat().st_mtime >= src.stat().st_mtime:
        return 0
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return src.stat().st_size


def save() -> int:
    total = 0
    for store in sorted(p for p in OUT.glob("store_*") if (p / "index.json").exists()):
        for f in sorted(store.iterdir()):
            if f.suffix in (".npz", ".json") and ".tmp" not in f.name:
                total += copy_if_changed(f, KEPT / "out" / store.name / f.name)
    for name in FILES_OUT:
        src = OUT / name
        if not src.exists():
            continue
        if name == "scale_table.json":                         # its per-picture keys are local paths: keep the group summary only
            groups = json.loads(src.read_text())["groups"]
            (KEPT / "out").mkdir(parents=True, exist_ok=True)
            (KEPT / "out" / name).write_text(json.dumps({"images": {}, "groups": groups}, indent=1))
        else:
            total += copy_if_changed(src, KEPT / "out" / name)
    for name in FILES_LISTS:
        if (LISTS / name).exists():
            total += copy_if_changed(LISTS / name, KEPT / "lists" / name)
    size = sum(f.stat().st_size for f in KEPT.rglob("*") if f.is_file())
    print(f"copied {total / 1e6:.0f} MB; features/portability now holds {size / 1e6:.0f} MB in {sum(1 for f in KEPT.rglob('*') if f.is_file())} files")
    return 0


def restore() -> int:
    n = 0
    for f in (KEPT / "out").rglob("*"):
        if f.is_file():
            dst = OUT / f.relative_to(KEPT / "out")
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
                n += 1
    for f in (KEPT / "lists").glob("*"):
        if not (LISTS / f.name).exists():
            shutil.copy2(f, LISTS / f.name)
            n += 1
    print(f"restored {n} files into {WORK}")
    return 0


if __name__ == "__main__":
    raise SystemExit(restore() if sys.argv[1:] == ["restore"] else save())
