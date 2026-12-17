"""
Evaluate a trained MIL model on a given split.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.training.mil import AttentionTopK, EmbeddingBagDataset, tumor_pad_collate_fn


def parse_label_map(texts: list[str] | None) -> Dict[str, int] | None:
    if not texts:
        return None
    out: Dict[str, int] = {}
    for item in texts:
        key, value = item.split(":")
        out[key.strip()] = int(value.strip())
    return out


def load_case_splits(
    split_csv: Path,
    label_map: Dict[str, int] | None,
    allowed_labels: set[str] | None,
) -> Tuple[Dict[str, List[str]], Dict[str, int]]:
    rows: Dict[str, Dict[str, Counter]] = {}
    with open(split_csv, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            case_id = row["candidate_case_id"]
            split = row["assigned_split"]
            raw_label = row["label"]

            if allowed_labels is not None and raw_label not in allowed_labels:
                continue

            target_label = label_map.get(raw_label, raw_label) if label_map else raw_label
            try:
                target_label = int(target_label)
            except ValueError as exc:
                raise ValueError(f"Label '{target_label}' is not numeric.") from exc

            rows.setdefault(split, {}).setdefault(case_id, Counter())
            rows[split][case_id][target_label] += 1

    splits: Dict[str, List[str]] = {s: [] for s in rows}
    case_labels: Dict[str, int] = {}
    for split, cases in rows.items():
        for case_id, label_counts in cases.items():
            splits[split].append(case_id)
            case_labels[case_id] = label_counts.most_common(1)[0][0]

    return splits, case_labels


def get_metrics(true: np.ndarray, pred: np.ndarray, num_classes: int) -> Dict[str, float]:
    from sklearn.metrics import (
        accuracy_score,
        classification_report,
        cohen_kappa_score,
        confusion_matrix,
        f1_score,
        matthews_corrcoef,
        precision_score,
        recall_score,
    )

    return {
        "accuracy": float(accuracy_score(true, pred)),
        "macro_precision": float(precision_score(true, pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(true, pred, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(true, pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(true, pred, average="weighted", zero_division=0)),
        "kappa": float(cohen_kappa_score(true, pred)),
        "mcc": float(matthews_corrcoef(true, pred)),
        "confusion_matrix": confusion_matrix(true, pred, labels=list(range(num_classes))).tolist(),
        "classification_report": classification_report(
            true, pred, labels=list(range(num_classes)), digits=4, zero_division=0
        ),
    }


def evaluate(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> Tuple[Dict[str, float], List[Tuple[str, int, int]]]:
    model.eval()
    all_true: List[int] = []
    all_pred: List[int] = []
    all_cases: List[str] = []
    all_probs: List[np.ndarray] = []

    with torch.no_grad():
        for bags, labels, mask, case_ids in loader:
            bags = bags.to(device)
            labels = labels.to(device)
            mask = mask.to(device)

            y_prob, y_hat, _ = model(bags, mask=mask)
            all_true.extend(labels.cpu().tolist())
            all_pred.extend(y_hat.cpu().tolist())
            all_cases.extend(case_ids)
            all_probs.extend(y_prob.softmax(dim=-1).cpu().numpy())

    num_classes = model.classifier[-1].out_features
    metrics = get_metrics(np.array(all_true), np.array(all_pred), num_classes)
    predictions = list(zip(all_cases, all_true, all_pred, all_probs))
    return metrics, predictions


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--embedding_dir", type=Path, required=True)
    parser.add_argument("--split_csv", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--split", type=str, default="test")
    parser.add_argument("--num_classes", type=int, default=3)
    parser.add_argument("--top_k", type=int, default=70)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--L", type=int, default=1024)
    parser.add_argument("--D", type=int, default=128)
    parser.add_argument("--label_map", type=str, nargs="+", default=None)
    parser.add_argument("--allowed_labels", type=str, nargs="+", default=None)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--device", type=str, default="cpu")
    parser.add_argument("--output_json", type=Path, default=None)
    args = parser.parse_args()

    device = torch.device(args.device)
    label_map = parse_label_map(args.label_map)
    allowed_labels = set(args.allowed_labels) if args.allowed_labels else None

    splits, case_labels = load_case_splits(args.split_csv, label_map, allowed_labels)
    if args.split not in splits:
        available = ", ".join(sorted(splits.keys()))
        raise ValueError(f"Split '{args.split}' not found. Available: {available}")

    case_ids = splits[args.split]
    ds = EmbeddingBagDataset(args.embedding_dir, split=case_ids, label_map=None)
    for i, case_id in enumerate(ds.case_ids):
        ds.labels[i] = torch.tensor(case_labels[case_id], dtype=torch.long)

    loader = DataLoader(
        ds,
        batch_size=args.batch_size,
        shuffle=False,
        collate_fn=tumor_pad_collate_fn,
    )

    model = AttentionTopK(
        L=args.L,
        D=args.D,
        K=1,
        num_classes=args.num_classes,
        top_k=args.top_k,
        dropout=args.dropout,
    ).to(device)
    model.load_state_dict(torch.load(args.checkpoint, map_location=device))

    metrics, predictions = evaluate(model, loader, device)

    print(f"Evaluated {len(predictions)} cases from split '{args.split}'")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Macro F1: {metrics['macro_f1']:.4f}")
    print(f"Weighted F1: {metrics['weighted_f1']:.4f}")
    print(f"Cohen's kappa: {metrics['kappa']:.4f}")
    print(f"MCC: {metrics['mcc']:.4f}")
    print("Confusion matrix:")
    print(np.array(metrics["confusion_matrix"]))
    print("Classification report:")
    print(metrics["classification_report"])

    if args.output_json:
        out = {
            "split": args.split,
            "num_cases": len(predictions),
            "metrics": {k: v for k, v in metrics.items() if k != "classification_report"},
            "predictions": [
                {
                    "case_id": cid,
                    "true": int(y_true),
                    "pred": int(y_pred),
                    "probs": [float(p) for p in probs],
                }
                for cid, y_true, y_pred, probs in predictions
            ],
        }
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output_json, "w") as f:
            json.dump(out, f, indent=2)
        print(f"Saved detailed results to {args.output_json}")


if __name__ == "__main__":
    main()
