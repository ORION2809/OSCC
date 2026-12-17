"""
Build the case-disjoint ORCHID split on a Lightning AI Studio (or any machine
with the extracted ORCHID train/val/test trees).

The Lightning launcher downloads ORCHID via Kaggle into:
    $ORALPATH_ORCHID_ROOT/ORCHID_train
    $ORALPATH_ORCHID_ROOT/ORCHID_val
    $ORALPATH_ORCHID_ROOT/ORCHID_test

This script rebuilds the sample table from those directories, quarantines
conflicting-label duplicates, creates a case-disjoint split, and writes a
manifest that the trainer can use directly.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.data.qa.integrity import run_integrity_checks, write_integrity_report
from model.data.qa.sample_table import build_sample_table
from model.data.qa.split_builder import build_case_disjoint_splits


def main():
    orchid_root = Path(os.environ.get("ORALPATH_ORCHID_ROOT", "/home/zeus/oralpath_data/orchid"))
    artifact_dir = ROOT / "model" / "data" / "qa" / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)

    dir_splits = {
        "train": orchid_root / "ORCHID_train" / "train",
        "val": orchid_root / "ORCHID_val" / "val",
        "test": orchid_root / "ORCHID_test" / "test",
    }

    for split, directory in dir_splits.items():
        if not directory.exists():
            raise FileNotFoundError(f"Missing ORCHID split directory: {directory}")

    print("[LIGHTNING QA] Building sample table from extracted ORCHID directories...")
    csv_path = build_sample_table(
        dir_splits=dir_splits,
        class_names=["normal", "osmf", "wd", "md", "pd"],
        artifact_dir=artifact_dir,
        hash_mode="raw_bytes",
    )

    print("[LIGHTNING QA] Running integrity checks...")
    from model.data.qa.sample_table import load_sample_table

    rows = load_sample_table(csv_path)
    report = run_integrity_checks(rows)
    write_integrity_report(report, artifact_dir / "integrity_report.json")
    print(f"[LIGHTNING QA] Integrity passes: {report['passes']}")
    print(
        f"[LIGHTNING QA] Conflicting duplicates: "
        f"{report['checks']['conflicting_label_duplicates']['count']} groups, "
        f"{report['checks']['conflicting_label_duplicates']['files_affected']} files"
    )
    print(
        f"[LIGHTNING QA] Case overlaps: "
        f"{report['checks']['case_overlaps_across_splits']['count']} cases"
    )

    exclude = {
        detail["sha256"]
        for detail in report["checks"]["conflicting_label_duplicates"]["details"]
    }
    print(f"[LIGHTNING QA] Excluding {len(exclude)} conflicting hashes from rebuilt split.")

    print("[LIGHTNING QA] Building case-disjoint split...")
    split_csv = build_case_disjoint_splits(
        rows=rows,
        ratios=(0.70, 0.15, 0.15),
        seed=42,
        artifact_dir=artifact_dir,
        exclude_hashes=exclude,
    )

    manifest = {
        "name": "ORCHID_case_disjoint",
        "source": "https://zenodo.org/records/12636426 and https://zenodo.org/records/12646943",
        "license": "CC BY 4.0",
        "citation": "NishaChaudhary23 et al. (2024)",
        "local_path": str(orchid_root),
        "csv_split": str(split_csv),
        "expected_structure": {
            "normal": "*.png",
            "osmf": "*.png",
            "wd": "*.png",
            "md": "*.png",
            "pd": "*.png",
        },
        "classes": {"normal": 0, "osmf": 1, "wd": 2, "md": 3, "pd": 4},
        "class_aliases": {"wd": ["wdoscc"], "md": ["mdoscc"], "pd": ["pdoscc"]},
        "split": {"train": 0.7, "val": 0.15, "test": 0.15},
        "seed": 42,
        "preprocessing": {
            "target_size": [224, 224],
            "normalize": True,
            "stain_norm": None,
            "augmentation": ["flip", "rotation", "color_jitter"],
        },
    }
    manifest_path = ROOT / "model" / "data" / "manifests" / "orchid_case_disjoint_lightning.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[LIGHTNING QA] Wrote manifest: {manifest_path}")
    print(f"[LIGHTNING QA] Split CSV: {split_csv}")


if __name__ == "__main__":
    main()
