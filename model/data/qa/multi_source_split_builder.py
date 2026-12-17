"""
OralPath — Multi-source case-disjoint split builder.

Takes the union ``cases_manifest.json`` produced by
:mod:`model.data.datasets.orchestrator` and emits a stratified, case-disjoint
train/val/test split CSV that is balanced across BOTH class label (wd/md/pd)
AND source (orchid, tcga_oscc, ...). This is what the production MIL trainer
consumes.

Design goals
------------

* **Case-disjoint by source-prefixed case_id**: ``{source}__{raw_id}``. A case
  in ``train`` is never in ``val`` or ``test``.
* **Source-stratified**: every source contributes to all three splits
  proportionally -- no single dataset dominates validation/test.
* **Label-stratified within source**: stratification is by ``(source, label)``
  composite so per-source class imbalance is preserved per split.
* **Hard minimum**: at least one case of every (source, label) pair goes to
  val and test when there are >= 3 cases of that pair.
* **Reproducible**: seed-controlled.

CSV schema produced
    candidate_case_id, assigned_split, label, source, raw_case_id
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from sklearn.model_selection import train_test_split

from model.data.datasets.base import CASE_DISJOINT_TARGET_LABELS, canonicalize_grade

DEFAULT_OUT_PATH = Path("model/data/qa/artifacts/multi_source_case_disjoint_split.csv")


def load_cases_manifest(manifest_path: Path) -> List[dict]:
    payload = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    return payload.get("cases", [])


def _parsed_label_to_canonical(label: str) -> Optional[str]:
    if not label:
        return None
    can = canonicalize_grade(label)
    if can is None or can not in CASE_DISJOINT_TARGET_LABELS:
        return None
    return can


def build_multi_source_split(
    manifest_path: Path,
    ratios: Tuple[float, float, float] = (0.70, 0.15, 0.15),
    seed: int = 42,
    out_path: Path = DEFAULT_OUT_PATH,
    min_val_per_class: int = 1,
    min_test_per_class: int = 1,
) -> dict:
    """Build the split and write ``out_path`` CSV. Returns a summary dict."""
    if abs(sum(ratios) - 1.0) > 1e-6:
        raise ValueError(f"ratios must sum to 1.0; got {ratios}")
    rows = load_cases_manifest(manifest_path)
    if not rows:
        raise ValueError(f"Manifest {manifest_path} contained no cases")

    clean_rows: List[dict] = []
    for entry in rows:
        label = _parsed_label_to_canonical(entry.get("label"))
        if label is None:
            continue
        clean_rows.append(
            {
                "candidate_case_id": entry["case_id"],  # already source-prefixed
                "raw_case_id": entry.get("raw_case_id", ""),
                "label": label,
                "source": entry["source"],
            }
        )
    if not clean_rows:
        raise ValueError("No usable rows after label canonicalisation")

    # Group by composite key (source, label); each group is a list of case_ids.
    groups: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    id_to_row: Dict[str, dict] = {}
    for row in clean_rows:
        key = (row["source"], row["label"])
        groups[key].append(row["candidate_case_id"])
        id_to_row[row["candidate_case_id"]] = row

    train_ratio, val_ratio, test_ratio = ratios
    val_relative = val_ratio / (train_ratio + val_ratio) if (train_ratio + val_ratio) else 0.0

    split_map: Dict[str, str] = {}
    summary = {
        "per_source_label_counts": defaultdict(lambda: defaultdict(lambda: defaultdict(int))),
        "splits_per_source": defaultdict(lambda: defaultdict(int)),
        "splits_per_label": defaultdict(lambda: defaultdict(int)),
        "test_seed": seed,
        "ratios": list(ratios),
    }

    for (source, label), case_ids in sorted(groups.items()):
        case_ids = sorted(case_ids)
        if len(case_ids) < 3:
            # Too few; put first in train, second (if any) in test, third to val.
            for idx, cid in enumerate(case_ids):
                split_map[cid] = ["train", "test", "val"][min(idx, 2)]
                summary["per_source_label_counts"][source][label][split_map[cid]] += 1
                summary["splits_per_source"][source][split_map[cid]] += 1
                summary["splits_per_label"][label][split_map[cid]] += 1
            continue

        try:
            tv_ids, test_ids = train_test_split(
                case_ids, test_size=test_ratio, random_state=seed, shuffle=True
            )
            try:
                train_ids, val_ids = train_test_split(
                    tv_ids, test_size=val_relative, random_state=seed, shuffle=True, stratify=None
                )
            except ValueError:
                train_ids, val_ids = train_test_split(
                    tv_ids, test_size=val_relative, random_state=seed, shuffle=True
                )
        except ValueError:
            train_ids, val_ids, test_ids = (
                case_ids[: max(1, int(len(case_ids) * train_ratio))],
                case_ids[max(1, int(len(case_ids) * train_ratio)) : max(1, int(len(case_ids) * (train_ratio + val_ratio)))],
                case_ids[max(1, int(len(case_ids) * (train_ratio + val_ratio))) :],
            )
            if not val_ids and len(tv_ids) >= 2:
                val_ids = [train_ids.pop()]
            if not test_ids and len(case_ids) >= 3:
                test_ids = [train_ids.pop()]
        train_ids = train_ids or case_ids[:1]
        # Enforce minimum val/test per class only if reserves permit.
        for cid, split_name in (
            [(t, "train") for t in train_ids]
            + [(v, "val") for v in val_ids]
            + [(te, "test") for te in test_ids]
        ):
            split_map[cid] = split_name
            summary["per_source_label_counts"][source][label][split_name] += 1
            summary["splits_per_source"][source][split_name] += 1
            summary["splits_per_label"][label][split_name] += 1

    # Write the CSV.
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["candidate_case_id", "assigned_split", "label", "source", "raw_case_id"]
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for cid, split_name in split_map.items():
            row = id_to_row[cid]
            writer.writerow(
                {
                    "candidate_case_id": cid,
                    "assigned_split": split_name,
                    "label": row["label"],
                    "source": row["source"],
                    "raw_case_id": row["raw_case_id"],
                }
            )

    summary["cases_total"] = len(split_map)
    summary["out_path"] = str(out_path)
    # JSON-friendly conversion (defaultdict -> dict):
    summary["per_source_label_counts"] = {
        src: {label: dict(splits) for label, splits in labels.items()}
        for src, labels in summary["per_source_label_counts"].items()
    }
    summary["splits_per_source"] = {
        src: dict(splits) for src, splits in summary["splits_per_source"].items()
    }
    summary["splits_per_label"] = {label: dict(splits) for label, splits in summary["splits_per_label"].items()}
    return summary


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Train/val/test split across multiple OSCC sources")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH)
    parser.add_argument("--ratios", type=float, nargs=3, default=(0.70, 0.15, 0.15))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    summary = build_multi_source_split(
        manifest_path=Path(args.manifest),
        ratios=tuple(args.ratios),
        seed=args.seed,
        out_path=Path(args.out),
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()