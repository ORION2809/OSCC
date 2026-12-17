"""
OralPath — Case-Level Evaluation Helpers

The unit of clinical interest is the patient/case/slide, not the individual
patch. This module aggregates patch-level predictions to case-level grades and
reports case-level metrics with confidence intervals.

Aggregation strategies:
  * mean_logit: average logits across patches, then argmax.
  * attention: learned attention-based MIL (placeholder for follow-up).
  * majority_vote: majority of patch predictions.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score


def aggregate_mean_logit(
    patch_logits: np.ndarray,
    patch_labels: np.ndarray | None = None,
) -> Tuple[int, np.ndarray]:
    """
    Aggregate patch logits by averaging, return (case_prediction, mean_logits).
    """
    mean_logits = np.mean(patch_logits, axis=0)
    return int(np.argmax(mean_logits)), mean_logits


def aggregate_majority_vote(patch_predictions: np.ndarray) -> int:
    counts = np.bincount(patch_predictions)
    return int(np.argmax(counts))


def build_case_rows(
    paths: List[str],
    labels: np.ndarray,
    logits: np.ndarray,
    predictions: np.ndarray,
    case_id_fn,
) -> List[dict]:
    """
    Build per-case records from patch-level results.

    Args:
        paths: patch paths (used to derive case IDs).
        labels: ground-truth patch labels.
        logits: model logits (N, C).
        predictions: patch predictions.
        case_id_fn: callable(path) -> case_id.
    """
    groups: Dict[str, dict] = defaultdict(lambda: {"labels": [], "logits": [], "predictions": []})
    for path, label, logit, pred in zip(paths, labels, logits, predictions):
        case_id = case_id_fn(path)
        groups[case_id]["labels"].append(int(label))
        groups[case_id]["logits"].append(logit.tolist())
        groups[case_id]["predictions"].append(int(pred))

    rows = []
    for case_id, data in sorted(groups.items()):
        logits_arr = np.array(data["logits"])
        pred_label, _ = aggregate_mean_logit(logits_arr)
        # Case ground truth is the majority label among its patches.
        true_label = int(np.bincount(data["labels"]).argmax())
        rows.append(
            {
                "case_id": case_id,
                "true_label": true_label,
                "pred_label": pred_label,
                "patch_count": len(data["labels"]),
                "patch_predictions": data["predictions"],
            }
        )
    return rows


def evaluate_case_level(
    paths: List[str],
    labels: np.ndarray,
    logits: np.ndarray,
    predictions: np.ndarray,
    class_names: List[str],
    case_id_fn,
    seed: int = 42,
    n_bootstraps: int = 1000,
) -> dict:
    """
    Evaluate at the case level and return metrics plus bootstrap confidence intervals.
    """
    case_rows = build_case_rows(paths, labels, logits, predictions, case_id_fn)
    true = np.array([r["true_label"] for r in case_rows])
    pred = np.array([r["pred_label"] for r in case_rows])

    present_labels = list(range(len(class_names)))
    report = classification_report(
        true,
        pred,
        labels=present_labels,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )

    metrics = {
        "case_count": len(case_rows),
        "accuracy": float(accuracy_score(true, pred)),
        "macro_f1": float(f1_score(true, pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(true, pred, average="weighted", zero_division=0)),
        "per_class": {
            cls: {
                "precision": float(report[cls]["precision"]),
                "recall": float(report[cls]["recall"]),
                "f1": float(report[cls]["f1-score"]),
                "support": int(report[cls]["support"]),
            }
            for cls in class_names
        },
        "confusion_matrix": confusion_matrix(true, pred, labels=present_labels).astype(int).tolist(),
        "case_rows": case_rows,
    }

    # Bootstrap CIs on macro_f1.
    rng = np.random.default_rng(seed)
    boot_scores = []
    for _ in range(n_bootstraps):
        idx = rng.integers(0, len(true), size=len(true))
        boot_scores.append(float(f1_score(true[idx], pred[idx], average="macro", zero_division=0)))
    boot_scores = np.array(boot_scores)
    metrics["macro_f1_ci_95"] = {
        "lower": float(np.percentile(boot_scores, 2.5)),
        "upper": float(np.percentile(boot_scores, 97.5)),
        "mean": float(np.mean(boot_scores)),
    }

    return metrics


def default_case_id_from_path(path: str) -> str:
    """Default extractor for the rebuilt dataset (zip://...!... or file path)."""
    from pathlib import Path

    # Strip zip:// prefix and entry separator.
    if path.startswith("zip://"):
        entry = path.split("!", 1)[1]
        parts = Path(entry).parts
    else:
        parts = Path(path).parts
    # Directory containing the patch file is the slide/case ID in ORCHID.
    if len(parts) >= 2:
        return parts[-2]
    return Path(parts[-1]).stem


def main():
    # Smoke test with random data.
    rng = np.random.default_rng(42)
    n = 200
    labels = rng.integers(0, 3, size=n)
    logits = rng.normal(size=(n, 3))
    predictions = np.argmax(logits, axis=1)
    paths = [f"case_{i // 4}/patch_{i}.png" for i in range(n)]
    result = evaluate_case_level(
        paths,
        labels,
        logits,
        predictions,
        ["wd", "md", "pd"],
        default_case_id_from_path,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "case_rows"}, indent=2))


if __name__ == "__main__":
    main()
