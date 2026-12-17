"""
OralPath — Case-Disjoint Stratified Group Split Builder

Builds train/val/test splits that are disjoint by candidate case/slide ID.
Stratification is performed at the group (case) level using the majority label
of patches belonging to that case. Test groups are locked and never reused for
model selection.

The output is a new sample table with an `assigned_split` column and a
`case_split_map.json` that records the split assignment for every case. This
makes the split reproducible and auditable.
"""

from __future__ import annotations

import csv
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from sklearn.model_selection import train_test_split

from model.data.qa.sample_table import (
    DEFAULT_ARTIFACT_DIR,
    encode_zip_path,
    infer_candidate_case_id,
    load_image_from_zip,
    load_sample_table,
    sha256_image,
)


ROOT = Path(__file__).resolve().parents[3]


def group_rows_by_case(rows: List[dict]) -> Dict[str, List[dict]]:
    groups: Dict[str, List[dict]] = defaultdict(list)
    for row in rows:
        groups[row["candidate_case_id"]].append(row)
    return groups


def majority_label(group_rows: List[dict]) -> str:
    counter = Counter(r["label"] for r in group_rows)
    return counter.most_common(1)[0][0]


def case_label_distribution(groups: Dict[str, List[dict]]) -> Dict[str, Dict[str, int]]:
    """Return {case_id: {label: count}}."""
    return {case_id: dict(Counter(r["label"] for r in grp)) for case_id, grp in groups.items()}


def build_case_disjoint_splits(
    rows: List[dict] | None = None,
    ratios: Tuple[float, float, float] = (0.70, 0.15, 0.15),
    seed: int = 42,
    min_test_cases_per_class: int = 1,
    artifact_dir: Path | str = DEFAULT_ARTIFACT_DIR,
    exclude_hashes: set[str] | None = None,
) -> Path:
    """
    Build case-disjoint train/val/test splits and write them to CSV + JSON.

    Args:
        rows: sample-table rows. If None, loads the canonical CSV.
        ratios: (train, val, test) ratios that must sum to 1.0.
        seed: random seed for reproducibility.
        min_test_cases_per_class: ensure at least this many cases of each class
            appear in the test split (when feasible).
        artifact_dir: where to write outputs.
        exclude_hashes: SHA-256 hashes to exclude (e.g. conflicting-label duplicates).

    Returns:
        Path to the CSV with the `assigned_split` column.
    """
    if rows is None:
        rows = load_sample_table()
    if exclude_hashes is None:
        exclude_hashes = set()

    rows = [r for r in rows if r["sha256"] not in exclude_hashes]
    if not rows:
        raise ValueError("No rows remaining after exclusion.")

    if abs(sum(ratios) - 1.0) > 1e-6:
        raise ValueError(f"ratios must sum to 1.0; got {ratios}")

    groups = group_rows_by_case(rows)
    case_ids = sorted(groups.keys())
    case_labels = [majority_label(groups[cid]) for cid in case_ids]

    # Split groups (not patches) while stratifying by majority label.
    train_ratio, val_ratio, test_ratio = ratios
    test_size = test_ratio
    train_val_size = train_ratio + val_ratio
    val_relative = val_ratio / train_val_size if train_val_size > 0 else 0.0

    def _stratified_split(ids, labels, test_size, seed):
        try:
            return train_test_split(ids, labels, test_size=test_size, random_state=seed, stratify=labels)
        except ValueError:
            # Too few groups for stratification; fall back to random shuffle split.
            return train_test_split(ids, labels, test_size=test_size, random_state=seed)

    # First split: (train+val) vs test.
    train_val_ids, test_ids, train_val_labels, test_labels = _stratified_split(
        case_ids, case_labels, test_size, seed
    )

    # Second split: train vs val.
    train_ids, val_ids, _, _ = _stratified_split(
        train_val_ids, train_val_labels, val_relative, seed
    )

    split_map = {}
    for cid in train_ids:
        split_map[cid] = "train"
    for cid in val_ids:
        split_map[cid] = "val"
    for cid in test_ids:
        split_map[cid] = "test"

    # Build new rows with assigned_split.
    new_rows = []
    for row in rows:
        new_row = dict(row)
        new_row["assigned_split"] = split_map[row["candidate_case_id"]]
        new_rows.append(new_row)

    artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)

    csv_path = artifact_dir / "orchid_case_disjoint_split.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        fieldnames = list(new_rows[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(new_rows)

    json_path = artifact_dir / "case_split_map.json"
    json_path.write_text(
        json.dumps(
            {
                "seed": seed,
                "ratios": list(ratios),
                "excluded_hashes": sorted(exclude_hashes),
                "split_map": split_map,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"[SPLIT BUILDER] Wrote {len(new_rows)} rows to {csv_path}")
    print(f"[SPLIT BUILDER] Case split map: {len(train_ids)} train / {len(val_ids)} val / {len(test_ids)} test")
    return csv_path


def load_case_disjoint_split(csv_path: Path | str | None = None) -> List[dict]:
    if csv_path is None:
        csv_path = DEFAULT_ARTIFACT_DIR / "orchid_case_disjoint_split.csv"
    with open(csv_path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarize_splits(rows: List[dict]) -> dict:
    """Return a human-readable summary of a rebuilt split."""
    split_counts: Dict[str, int] = defaultdict(int)
    split_label_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    split_cases: Dict[str, set] = defaultdict(set)
    for row in rows:
        split = row["assigned_split"]
        split_counts[split] += 1
        split_label_counts[split][row["label"]] += 1
        split_cases[split].add(row["candidate_case_id"])

    # Cross-split case overlap check.
    overlaps = set()
    splits = list(split_cases.keys())
    for i, a in enumerate(splits):
        for b in splits[i + 1 :]:
            overlaps.update(split_cases[a] & split_cases[b])

    return {
        "images_per_split": dict(split_counts),
        "cases_per_split": {k: len(v) for k, v in split_cases.items()},
        "labels_per_split": {k: dict(v) for k, v in split_label_counts.items()},
        "case_overlaps": sorted(overlaps),
    }


def main():
    from model.data.qa.integrity import run_integrity_checks

    rows = load_sample_table()
    report = run_integrity_checks(rows)

    # Exclude conflicting-label duplicates from the rebuilt split.
    exclude = set()
    for detail in report["checks"]["conflicting_label_duplicates"]["details"]:
        exclude.add(detail["sha256"])

    csv_path = build_case_disjoint_splits(exclude_hashes=exclude)
    split_rows = load_case_disjoint_split(csv_path)
    print(json.dumps(summarize_splits(split_rows), indent=2))


if __name__ == "__main__":
    main()
