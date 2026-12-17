"""
OralPath — MIL training script for slide/case-level grading.

This trainer consumes precomputed per-case embeddings (see
``model/training/mil/extract_embeddings.py``) and trains the ``AttentionTopK``
head ported from the OralPatho reference implementation.

Usage example:
    python model/training/mil/train_mil.py \
        --embedding_dir /path/to/case_embeddings \
        --split_csv model/data/qa/artifacts/orchid_case_disjoint_split.csv \
        --output_dir runs/mil_stage2 \
        --num_classes 3 \
        --label_map wd:0 md:1 pd:2 \
        --class_weights 1.0 1.0 5.0 \
        --top_k 70 \
        --epochs 50
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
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

from model.training.mil import AttentionTopK, EmbeddingBagDataset, FocalLoss, tumor_pad_collate_fn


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
    """
    Read a patch-level split CSV and collapse it to case-level splits.

    Returns:
        splits: mapping ``{split_name: [case_id, ...]}``.
        case_labels: mapping ``{case_id: target_label}``.
    """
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
                raise ValueError(
                    f"Label '{target_label}' is not numeric. Provide a --label_map."
                ) from exc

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
    }


def evaluate(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    device: torch.device,
) -> Tuple[float, Dict[str, float]]:
    model.eval()
    total_loss = 0.0
    all_true: List[int] = []
    all_pred: List[int] = []

    with torch.no_grad():
        for bags, labels, mask, _ in loader:
            bags = bags.to(device)
            labels = labels.to(device)
            mask = mask.to(device)

            loss, _, _ = model.calculate_objective(bags, labels, mask=mask, loss_fn=loss_fn)
            total_loss += loss.item()

            _, y_hat, _ = model(bags, mask=mask)
            all_true.extend(labels.cpu().tolist())
            all_pred.extend(y_hat.cpu().tolist())

    avg_loss = total_loss / max(len(loader), 1)
    metrics = get_metrics(np.array(all_true), np.array(all_pred), model.classifier[-1].out_features)
    return avg_loss, metrics


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> Tuple[float, Dict[str, float]]:
    model.train()
    total_loss = 0.0
    all_true: List[int] = []
    all_pred: List[int] = []

    for bags, labels, mask, _ in loader:
        bags = bags.to(device)
        labels = labels.to(device)
        mask = mask.to(device)

        optimizer.zero_grad()
        loss, _, _ = model.calculate_objective(bags, labels, mask=mask, loss_fn=loss_fn)
        loss.backward()
        optimizer.step()

        total_loss += loss.item()
        with torch.no_grad():
            _, y_hat, _ = model(bags, mask=mask)
        all_true.extend(labels.cpu().tolist())
        all_pred.extend(y_hat.cpu().tolist())

    avg_loss = total_loss / max(len(loader), 1)
    metrics = get_metrics(np.array(all_true), np.array(all_pred), model.classifier[-1].out_features)
    return avg_loss, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train an MIL head on precomputed embeddings.")
    parser.add_argument("--embedding_dir", type=Path, required=True)
    parser.add_argument("--split_csv", type=Path, required=True)
    parser.add_argument("--output_dir", type=Path, default=Path("runs/mil_stage2"))
    parser.add_argument("--num_classes", type=int, default=3)
    parser.add_argument("--top_k", type=int, default=70)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--L", type=int, default=512, help="Patch embedding dimension.")
    parser.add_argument("--D", type=int, default=128, help="Attention hidden dimension.")
    parser.add_argument("--label_map", type=str, nargs="+", default=None)
    parser.add_argument("--allowed_labels", type=str, nargs="+", default=None)
    parser.add_argument("--class_weights", type=float, nargs="+", default=None)
    parser.add_argument("--focal_gamma", type=float, default=2.5)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--weight_decay", type=float, default=1e-4)
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch_size", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", type=str, default="auto")
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    if args.device == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(args.device)
    print(f"Using device: {device}")

    label_map = parse_label_map(args.label_map)
    allowed_labels = set(args.allowed_labels) if args.allowed_labels else None

    splits, case_labels = load_case_splits(args.split_csv, label_map, allowed_labels)
    print(f"Splits: { {k: len(v) for k, v in splits.items()} }")

    datasets = {}
    loaders = {}
    for split_name, case_ids in splits.items():
        if not case_ids:
            continue
        ds = EmbeddingBagDataset(
            args.embedding_dir,
            split=case_ids,
            label_map=None,  # labels are already numeric after load_case_splits.
        )
        # Enforce the case label we derived from the CSV (defense against stale .pt labels).
        for i, case_id in enumerate(ds.case_ids):
            ds.labels[i] = torch.tensor(case_labels[case_id], dtype=torch.long)

        datasets[split_name] = ds
        loaders[split_name] = DataLoader(
            ds,
            batch_size=args.batch_size,
            shuffle=(split_name == "train"),
            collate_fn=tumor_pad_collate_fn,
        )

    if "train" not in loaders:
        raise ValueError("No training cases found. Check --split_csv and --allowed_labels.")

    model = AttentionTopK(
        L=args.L,
        D=args.D,
        K=1,
        num_classes=args.num_classes,
        top_k=args.top_k,
        dropout=args.dropout,
    ).to(device)

    weight_tensor = None
    if args.class_weights:
        if len(args.class_weights) != args.num_classes:
            raise ValueError("--class_weights must have length --num_classes")
        weight_tensor = torch.tensor(args.class_weights, dtype=torch.float32, device=device)

    loss_fn = FocalLoss(gamma=args.focal_gamma, weight=weight_tensor).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs, eta_min=1e-6)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = args.output_dir / "metrics.jsonl"
    best_metric = -1.0
    best_epoch = -1

    for epoch in range(1, args.epochs + 1):
        start = time.time()
        train_loss, train_metrics = train_one_epoch(
            model, loaders["train"], loss_fn, optimizer, device
        )

        val_loss, val_metrics = 0.0, {}
        if "val" in loaders:
            val_loss, val_metrics = evaluate(model, loaders["val"], loss_fn, device)

        scheduler.step()

        record = {
            "epoch": epoch,
            "train_loss": train_loss,
            "val_loss": val_loss,
            "train_metrics": train_metrics,
            "val_metrics": val_metrics,
            "epoch_time_sec": round(time.time() - start, 2),
        }
        with open(metrics_path, "a") as f:
            f.write(json.dumps(record) + "\n")

        val_f1 = val_metrics.get("macro_f1", 0.0)
        print(
            f"Epoch {epoch:03d}/{args.epochs} | "
            f"train_loss={train_loss:.4f} | val_loss={val_loss:.4f} | "
            f"val_macro_f1={val_f1:.4f}"
        )

        if val_f1 > best_metric:
            best_metric = val_f1
            best_epoch = epoch
            torch.save(model.state_dict(), args.output_dir / "best_model.pth")
            print(f"  -> New best model (val macro-F1 = {best_metric:.4f})")

        torch.save(model.state_dict(), args.output_dir / "last_model.pth")

    summary = {
        "best_epoch": best_epoch,
        "best_val_macro_f1": best_metric,
        "num_classes": args.num_classes,
        "top_k": args.top_k,
        "L": args.L,
        "D": args.D,
        "class_weights": args.class_weights,
        "focal_gamma": args.focal_gamma,
        "lr": args.lr,
        "weight_decay": args.weight_decay,
    }
    with open(args.output_dir / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Training complete. Best val macro-F1 = {best_metric:.4f} at epoch {best_epoch}")


if __name__ == "__main__":
    main()
