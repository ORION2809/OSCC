"""
OralPath — Dataset Integrity Checks

Automated QA for the rebuilt ORCHID benchmark:
  * Duplicate images with conflicting labels.
  * Duplicate image hashes across splits (data leakage).
  * Case/slide overlap across splits (group leakage).
  * Class distribution per split.

All checks return a structured report so they can be asserted in tests and
recorded in training reports.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

from model.data.qa.sample_table import DEFAULT_ARTIFACT_DIR, load_sample_table


def group_by_hash(rows: List[dict]) -> Dict[str, List[dict]]:
    groups: Dict[str, List[dict]] = defaultdict(list)
    for row in rows:
        groups[row["sha256"]].append(row)
    return groups


def find_conflicting_label_duplicates(rows: List[dict]) -> List[dict]:
    """
    Find images whose SHA-256 matches another image but whose labels differ.
    Returns one record per duplicate hash, listing paths and labels.
    """
    groups = group_by_hash(rows)
    conflicts = []
    for image_hash, group in groups.items():
        if len(group) <= 1:
            continue
        labels = {r["label"] for r in group}
        if len(labels) <= 1:
            continue
        conflicts.append(
            {
                "sha256": image_hash,
                "count": len(group),
                "labels": sorted(labels),
                "paths": [r["image_path"] for r in group],
                "candidate_case_ids": sorted({r["candidate_case_id"] for r in group}),
                "original_splits": sorted({r["original_split"] for r in group}),
            }
        )
    return conflicts


def find_hash_overlaps_across_splits(rows: List[dict]) -> List[dict]:
    """Find hashes that appear in more than one original split (leakage)."""
    groups = group_by_hash(rows)
    overlaps = []
    for image_hash, group in groups.items():
        splits = {r["original_split"] for r in group}
        if len(splits) <= 1:
            continue
        overlaps.append(
            {
                "sha256": image_hash,
                "splits": sorted(splits),
                "count": len(group),
                "paths": [r["image_path"] for r in group],
                "labels": sorted({r["label"] for r in group}),
            }
        )
    return overlaps


def find_case_overlaps_across_splits(rows: List[dict]) -> Dict[str, Set[str]]:
    """Return candidate case IDs that appear in more than one split."""
    split_cases: Dict[str, Set[str]] = defaultdict(set)
    for row in rows:
        split_cases[row["original_split"]].add(row["candidate_case_id"])

    all_cases = set().union(*split_cases.values())
    overlaps: Dict[str, Set[str]] = defaultdict(set)
    for case in all_cases:
        present_in = sorted(s for s, cases in split_cases.items() if case in cases)
        if len(present_in) > 1:
            overlaps[case] = set(present_in)
    return dict(overlaps)


def class_distribution(rows: List[dict], split_key: str = "assigned_split") -> Dict[str, Dict[str, int]]:
    """Return {split: {label: count}} using the given split key."""
    dist: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for row in rows:
        dist[row[split_key]][row["label"]] += 1
    return {k: dict(v) for k, v in sorted(dist.items())}


def run_integrity_checks(rows: List[dict] | None = None) -> dict:
    """Run the full QA suite and return a report dict."""
    if rows is None:
        rows = load_sample_table()

    label_conflicts = find_conflicting_label_duplicates(rows)
    hash_overlaps = find_hash_overlaps_across_splits(rows)
    case_overlaps = find_case_overlaps_across_splits(rows)
    distribution = class_distribution(rows, split_key="original_split")

    return {
        "sample_count": len(rows),
        "checks": {
            "conflicting_label_duplicates": {
                "count": len(label_conflicts),
                "files_affected": sum(c["count"] for c in label_conflicts),
                "details": label_conflicts,
            },
            "hash_overlaps_across_splits": {
                "count": len(hash_overlaps),
                "files_affected": sum(o["count"] for o in hash_overlaps),
                "details": hash_overlaps,
            },
            "case_overlaps_across_splits": {
                "count": len(case_overlaps),
                "cases": sorted(case_overlaps.keys()),
            },
        },
        "original_split_distribution": distribution,
        "passes": (
            len(label_conflicts) == 0
            and len(hash_overlaps) == 0
            and len(case_overlaps) == 0
        ),
    }


def write_integrity_report(report: dict, path: Path | str | None = None) -> Path:
    if path is None:
        path = DEFAULT_ARTIFACT_DIR / "integrity_report.json"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return path


def main():
    rows = load_sample_table()
    report = run_integrity_checks(rows)
    path = write_integrity_report(report)
    print(json.dumps(report, indent=2))
    print(f"\nWrote integrity report to {path}")


if __name__ == "__main__":
    main()
