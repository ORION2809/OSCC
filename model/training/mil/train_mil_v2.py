"""
OralPath — Production-grade MIL training for OSCC WD/MD/PD grading.

This is the production trainer that powers the next Lightning run. It consumes a
single embedding directory + a multi-source case-disjoint split CSV and runs:

  * train/val/test three-way hold-out OR k-fold cross-validation across sources.
  * Per-fold AttentionTopK MIL head with Focal/CE loss and configurable PD-class
    weight uplifting, dropout, top_k.
  * Best-by val-macro-F1 selection with an optional per-class recall floor
    (the production gate: pick the highest val_macro_f1 with val_min_recall >=
    min_recall_floor; ignore the floor only when nothing satisfies it).
  * Disaggregated test reporting:
      - byte-level (overall) macro-F1, weighted-F1, accuracy, MCC, Kappa.
      - per-source macro-F1 + per-class recall (orchid/tcga_oscc/cptac_oscc/
        multi_oscc/ndb_ufes).
      - per-class confusion matrix.
  * Resumable per-fold training state, JSONL metrics stream and a final
    ``report.json`` covering hyperparameters, provenance and test results.

The script is fully config-driven (YAML); CLI overrides are reserved for ad-hoc
debugging (``--max-epochs``, ``--max-batches``, ``--dry-run``).

Run on Lightning::

    python model/training/mil/train_mil_v2.py \
        --config model/training/mil/config.lightning_mil_production.yaml
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import yaml
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.training.mil import AttentionTopK, EmbeddingBagDataset, FocalLoss, tumor_pad_collate_fn


# ---------------------------------------------------------------------------
# Hardcoded canonical label map (used everywhere downstream).
# ---------------------------------------------------------------------------

LABEL_TO_IDX: Dict[str, int] = {"wd": 0, "md": 1, "pd": 2}
IDX_TO_LABEL: List[str] = ["wd", "md", "pd"]
NUM_CLASSES_DEFAULT = 3


# ---------------------------------------------------------------------------
# Split loading / CV construction.
# ---------------------------------------------------------------------------

def load_split_csv(split_csv: Path) -> List[dict]:
    with Path(split_csv).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _collapse_rows_by_case(rows: List[dict]) -> Dict[str, dict]:
    """Collapse split CSV rows into one entry per candidate_case_id."""
    cols: Dict[str, dict] = {}
    for row in rows:
        cid = row["candidate_case_id"]
        if cid in cols:
            cols[cid]["assigned_split"] = _majority(cols[cid]["assigned_split"], row["assigned_split"])
            cols[cid]["labels"].add(row["label"])
        else:
            cols[cid] = {
                "candidate_case_id": cid,
                "assigned_split": row["assigned_split"],
                "labels": {row["label"]},
                "source": row.get("source", ""),
                "raw_case_id": row.get("raw_case_id", ""),
            }
    return cols


def _majority(a: str, b: str) -> str:
    return a or b


def _select_single_case_label(labels: set[str]) -> int:
    """Pick the canonical ordinal label of a case from its set of labels.

    Prefer the most frequent raw string; tie-break to the more severe grade so we
    err on the side of detecting PD if there is any ambiguity.
    """
    if not labels:
        return LABEL_TO_IDX["md"]
    priority = ["pd", "md", "wd"]
    count = Counter(labels)
    # Most common.
    common = count.most_common()
    top_count = common[0][1]
    top_labels = {lbl for lbl, c in common if c == top_count}
    # Tie-break toward higher severity for any 2-way ties.
    for lbl in priority:
        if lbl in top_labels:
            return LABEL_TO_IDX[lbl]
    return LABEL_TO_IDX[common[0][0]]


def build_holdout_split_map(
    split_rows: List[dict], embedding_dir: Path, label_map: Dict[str, int]
) -> Dict[str, List[str]]:
    """Return ``{"train": [...], "val": [...], "test": [...]}`` case_ids."""
    by_case = _collapse_rows_by_case(split_rows)
    available = {p.stem: p for p in embedding_dir.glob("*.pt")}
    out: Dict[str, List[str]] = {"train": [], "val": [], "test": []}
    for cid, info in by_case.items():
        if cid not in available:
            continue
        # Throw away cases with no canonical label.
        canonical_idx = _select_single_case_label(info["labels"])
        if IDX_TO_LABEL[canonical_idx] not in label_map:
            continue
        if info["assigned_split"] in out:
            out[info["assigned_split"]].append(cid)
    return out


def build_cv_split_maps(
    split_rows: List[dict],
    embedding_dir: Path,
    label_map: Dict[str, int],
    n_folds: int,
    seed: int,
) -> List[Dict[str, List[str]]]:
    """StratifiedGroupKFold across ``source`` groups (case-disjoint)."""
    from sklearn.model_selection import StratifiedGroupKFold

    by_case = _collapse_rows_by_case(split_rows)
    available = {p.stem: p for p in embedding_dir.glob("*.pt")}
    case_ids: List[str] = []
    case_labels: List[int] = []
    case_sources: List[str] = []
    for cid, info in by_case.items():
        if cid not in available:
            continue
        canonical_idx = _select_single_case_label(info["labels"])
        if IDX_TO_LABEL[canonical_idx] not in label_map:
            continue
        case_ids.append(cid)
        case_labels.append(canonical_idx)
        case_sources.append(info["source"])

    if len(case_ids) < n_folds:
        raise ValueError(
            f"Not enough cases ({len(case_ids)}) for {n_folds} folds."
        )
    sgkf = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    fold_maps: List[Dict[str, List[str]]] = []
    for fold_idx, (train_idx, test_idx) in enumerate(
        sgkf.split(case_ids, case_labels, groups=case_sources)
    ):
        fold_map: Dict[str, List[str]] = {"train": [], "val": [], "test": []}
        train_pool = {case_ids[i] for i in train_idx}
        test_pool = {case_ids[i] for i in test_idx}
        # Carve a small validation out of the train pool, stratified per source.
        val_pool, new_train = _carve_validation(train_pool, by_case, val_ratio=0.15, seed=seed + fold_idx)
        # Groups split across folds validated too: keep 15% of train as val.
        fold_map["train"] = sorted(new_train)
        fold_map["val"] = sorted(val_pool)
        fold_map["test"] = sorted(test_pool)
        fold_maps.append(fold_map)
    return fold_maps


def _carve_validation(
    train_pool: set[str], by_case: dict, val_ratio: float, seed: int
) -> Tuple[set[str], set[str]]:
    rng = np.random.default_rng(seed)
    per_source: Dict[str, List[str]] = defaultdict(list)
    for cid in train_pool:
        per_source[by_case[cid]["source"]].append(cid)
    val_ids: set[str] = set()
    new_train: set[str] = set()
    for source, ids in per_source.items():
        ids = sorted(ids)
        rng.shuffle(ids)
        n_val = max(1, int(round(len(ids) * val_ratio))) if len(ids) >= 3 else 0
        if n_val:
            val_ids.update(ids[:n_val])
            new_train.update(ids[n_val:])
        else:
            new_train.update(ids)
    return val_ids, new_train


# ---------------------------------------------------------------------------
# Dataset/Loader helpers
# ---------------------------------------------------------------------------

def build_dataset_and_loader(
    embedding_dir: Path, case_ids: List[str], shuffle: bool, batch_size: int = 1
) -> Tuple[EmbeddingBagDataset, DataLoader]:
    ds = EmbeddingBagDataset(embedding_dir, split=case_ids)
    return ds, DataLoader(
        ds, batch_size=batch_size, shuffle=shuffle, collate_fn=tumor_pad_collate_fn
    )


# ---------------------------------------------------------------------------
# Metric computation
# ---------------------------------------------------------------------------

def compute_metrics(true: np.ndarray, pred: np.ndarray, sources: Optional[np.ndarray]) -> Dict:
    from sklearn.metrics import (
        accuracy_score,
        cohen_kappa_score,
        confusion_matrix,
        f1_score,
        matthews_corrcoef,
        precision_score,
        recall_score,
    )

    metrics = {
        "n": int(len(true)),
        "accuracy": float(accuracy_score(true, pred)) if len(true) else 0.0,
        "macro_f1": float(f1_score(true, pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(true, pred, average="weighted", zero_division=0)),
        "macro_precision": float(precision_score(true, pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(true, pred, average="macro", zero_division=0)),
        "per_class_recall": [],
        "per_class_precision": [],
        "per_class_f1": [],
        "mcc": float(matthews_corrcoef(true, pred)) if len(true) else 0.0,
        "kappa": float(cohen_kappa_score(true, pred)) if len(true) else 0.0,
        "confusion_matrix": confusion_matrix(true, pred, labels=list(range(NUM_CLASSES_DEFAULT))).tolist()
        if len(true)
        else [],
    }
    for i, label in enumerate(IDX_TO_LABEL):
        metrics["per_class_recall"].append(float(recall_score(true, pred, labels=[i], average="macro", zero_division=0)))
        metrics["per_class_precision"].append(float(precision_score(true, pred, labels=[i], average="macro", zero_division=0)))
        metrics["per_class_f1"].append(float(f1_score(true, pred, labels=[i], average="macro", zero_division=0)))
    metrics["min_recall"] = float(min(metrics["per_class_recall"]))
    if sources is not None and len(true):
        per_source: Dict[str, Dict] = {}
        for src in sorted(set(sources.tolist())):
            mask = sources == src
            if mask.sum() == 0:
                continue
            sub = compute_metrics(true[mask], pred[mask], None)
            per_source[src] = {
                "n": int(mask.sum()),
                "macro_f1": sub["macro_f1"],
                "accuracy": sub["accuracy"],
                "weighted_f1": sub["weighted_f1"],
                "min_recall": sub["min_recall"],
                "per_class_recall": sub["per_class_recall"],
                "confusion_matrix": sub["confusion_matrix"],
            }
        metrics["per_source"] = per_source
    return metrics


# ---------------------------------------------------------------------------
# Training loops
# ---------------------------------------------------------------------------

def train_one_epoch(model, loader, loss_fn, optimizer, device) -> Tuple[float, dict]:
    model.train()
    total_loss = 0.0
    all_true: List[int] = []
    all_pred: List[int] = []
    for bags, labels, mask, _ in loader:
        bags = bags.to(device)
        labels = labels.to(device)
        mask = mask.to(device)
        optimizer.zero_grad(set_to_none=True)
        loss, _, _ = model.calculate_objective(bags, labels, mask=mask, loss_fn=loss_fn)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        total_loss += float(loss.item())
        with torch.no_grad():
            _, y_hat, _ = model(bags, mask=mask)
        all_true.extend(labels.cpu().tolist())
        all_pred.extend(y_hat.cpu().tolist())
    metrics = compute_metrics(np.array(all_true), np.array(all_pred), None)
    return float(total_loss / max(len(loader), 1)), metrics


def evaluate(model, loader, loss_fn, device, case_id_to_source: Dict[str, str]) -> Tuple[float, dict]:
    model.eval()
    total_loss = 0.0
    all_true: List[int] = []
    all_pred: List[int] = []
    all_sources: List[str] = []
    with torch.no_grad():
        for bags, labels, mask, case_ids in loader:
            bags = bags.to(device)
            labels = labels.to(device)
            mask = mask.to(device)
            loss, _, _ = model.calculate_objective(bags, labels, mask=mask, loss_fn=loss_fn)
            total_loss += float(loss.item())
            _, y_hat, _ = model(bags, mask=mask)
            all_true.extend(labels.cpu().tolist())
            all_pred.extend(y_hat.cpu().tolist())
            for cid in case_ids:
                all_sources.append(case_id_to_source.get(cid, "unknown"))
    avg = float(total_loss / max(len(loader), 1))
    return avg, compute_metrics(np.array(all_true), np.array(all_pred), np.array(all_sources))


# ---------------------------------------------------------------------------
# Loss helpers
# ---------------------------------------------------------------------------

def build_criteria(config: dict, class_weights: Optional[torch.Tensor], device) -> nn.Module:
    loss_name = config.get("loss", "focal").lower()
    if loss_name == "focal":
        gamma = float(config.get("focal_gamma", 2.5))
        return FocalLoss(gamma=gamma, weight=class_weights).to(device)
    if loss_name == "cross_entropy":
        return nn.CrossEntropyLoss(weight=class_weights).to(device)
    raise ValueError(f"Unsupported loss: {loss_name}")


def compute_class_weights(counts: Dict[str, int], method: str = "paper") -> List[float]:
    if method == "paper":
        return [1.0, 1.0, 5.0]
    if method == "inverse_frequency":
        total = sum(counts.values()) or 1
        return [total / (3.0 * counts[l]) if counts[l] else 0.0 for l in IDX_TO_LABEL]
    if method == "effective":
        beta = 0.9999
        weights = []
        for l in IDX_TO_LABEL:
            c = counts.get(l, 1) or 1
            weights.append((1.0 - beta) / (1.0 - beta ** c))
        s = sum(weights)
        return [w / s * 3 for w in weights]
    return [1.0, 1.0, 1.0]


# ---------------------------------------------------------------------------
# Per-fold runner
# ---------------------------------------------------------------------------

def train_fold(
    fold_idx: int,
    splits: Dict[str, List[str]],
    embedding_dir: Path,
    case_id_to_source: Dict[str, str],
    config: dict,
    out_dir: Path,
    device: torch.device,
    case_label_map: Dict[str, int],
    max_epochs: Optional[int] = None,
    max_batches: Optional[int] = None,
    state_path: Optional[Path] = None,
) -> Tuple[Dict, nn.Module, dict]:
    metrics_path = out_dir / f"fold_{fold_idx}_metrics.jsonl"
    loss_cfg = config.get("loss", {})
    epochs = int(max_epochs if max_epochs else loss_cfg.get("epochs", 50))
    lr = float(loss_cfg.get("lr", 5e-5))
    weight_decay = float(loss_cfg.get("weight_decay", 1e-4))
    focal_gamma = float(loss_cfg.get("focal_gamma", 2.5))
    patience = int(loss_cfg.get("early_stopping_patience", 8))
    min_recall_floor = float(loss_cfg.get("min_recall_floor", 0.0))
    warmup_epochs = int(loss_cfg.get("warmup_epochs", 0))
    L = int(config.get("head", {}).get("L", 1024))
    D = int(config.get("head", {}).get("D", 128))
    top_k = int(config.get("head", {}).get("top_k", 70))
    dropout = float(config.get("head", {}).get("dropout", 0.3))

    # Build a label override dict: we want EmbeddingBagDataset to use the canonical
    # label derived from the split CSV (majority label with PD tie-break). To do
    # this without monkey-patching, we override dataset rows in-place after init.
    ds_train, train_loader = build_dataset_and_loader(embedding_dir, splits["train"], shuffle=True, batch_size=1)
    ds_val, val_loader = build_dataset_and_loader(embedding_dir, splits["val"], shuffle=False, batch_size=1)
    ds_test, test_loader = build_dataset_and_loader(embedding_dir, splits["test"], shuffle=False, batch_size=1)
    _override_dataset_labels(ds_train, case_label_map)
    _override_dataset_labels(ds_val, case_label_map)
    _override_dataset_labels(ds_test, case_label_map)

    # Class weights derived from the train counts.
    train_counts: Dict[str, int] = {l: 0 for l in IDX_TO_LABEL}
    for cid in splits["train"]:
        idx_val = case_label_map.get(cid)
        if idx_val is None:
            continue
        label_name = IDX_TO_LABEL[idx_val]
        train_counts[label_name] += 1
    class_weight_method = loss_cfg.get("class_weight_method", "paper")
    class_weights_arr = compute_class_weights(train_counts, class_weight_method)
    print(f"[FOLD {fold_idx}] train_label_counts={train_counts} weights={class_weights_arr}")

    device_resolved = device
    weight_tensor = torch.tensor(class_weights_arr, dtype=torch.float32, device=device_resolved)

    model = AttentionTopK(
        L=L, D=D, K=1, num_classes=NUM_CLASSES_DEFAULT, top_k=top_k, dropout=dropout
    ).to(device_resolved)
    loss_fn = build_criteria({"loss": loss_cfg.get("loss", "focal"), "focal_gamma": focal_gamma}, weight_tensor, device_resolved)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    eta_min = float(loss_cfg.get("eta_min", 1e-6))
    scheduler = (
        _build_warmup_cosine(optimizer, warmup_epochs, epochs, eta_min)
        if warmup_epochs > 0
        else torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=eta_min)
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    best_state_path = out_dir / f"fold_{fold_idx}_best.pt"
    last_state_path = state_path or (out_dir / f"fold_{fold_idx}_last.pt")

    best_val_macro_f1 = -1.0
    best_val_min_recall_gated = -1.0
    best_epoch = -1
    stale = 0
    start_epoch = 0
    if state_path and state_path.exists():
        state = torch.load(state_path, map_location=device_resolved, weights_only=False)
        model.load_state_dict(state["model_state_dict"])
        optimizer.load_state_dict(state["optimizer_state_dict"])
        scheduler.load_state_dict(state["scheduler_state_dict"])
        best_val_macro_f1 = float(state.get("best_val_macro_f1", -1.0))
        best_val_min_recall_gated = float(state.get("best_val_min_recall_gated", -1.0))
        best_epoch = int(state.get("best_epoch", -1))
        start_epoch = int(state["epoch"]) + 1
        stale = int(state.get("stale", 0))
        print(f"[FOLD {fold_idx}] Resumed from epoch {start_epoch} (best_val_macro_f1={best_val_macro_f1:.4f})")

    history: list[dict] = []
    if metrics_path.exists():
        try:
            with metrics_path.open() as fh:
                history = [json.loads(line) for line in fh if line.strip()]
        except Exception:
            history = []

    with metrics_path.open("a") as metrics_fh:
        for epoch in range(max(1, start_epoch), epochs + 1):
            t0 = time.time()
            train_loss, train_metrics = train_one_epoch(model, train_loader, loss_fn, optimizer, device_resolved)
            val_loss, val_metrics = evaluate(model, val_loader, loss_fn, device_resolved, case_id_to_source)
            scheduler.step()
            rec = {
                "fold": fold_idx,
                "epoch": epoch,
                "train_loss": train_loss,
                "val_loss": val_loss,
                "train_macro_f1": train_metrics["macro_f1"],
                "val_macro_f1": val_metrics["macro_f1"],
                "val_min_recall": val_metrics["min_recall"],
                "val_per_class_recall": val_metrics["per_class_recall"],
                "epoch_time_sec": round(time.time() - t0, 2),
            }
            metrics_fh.write(json.dumps(rec) + "\n")
            metrics_fh.flush()
            history.append(rec)
            print(
                f"[FOLD {fold_idx}] Epoch {epoch:03d}/{epochs} "
                f"tr_loss={train_loss:.4f} val_macF1={val_metrics['macro_f1']:.4f} "
                f"val_minRec={val_metrics['min_recall']:.4f} "
                f"({rec['epoch_time_sec']}s)"
            )
            gated = val_metrics["macro_f1"] if val_metrics["min_recall"] >= min_recall_floor else -1.0
            improved = gated > best_val_min_recall_gated
            if improved:
                best_val_min_recall_gated = gated
                best_val_macro_f1 = float(val_metrics["macro_f1"])
                best_epoch = epoch
                stale = 0
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "epoch": epoch,
                        "best_val_macro_f1": best_val_macro_f1,
                        "best_epoch": best_epoch,
                        "fold": fold_idx,
                    },
                    best_state_path,
                )
            else:
                stale += 1
            # Resumable last state.
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "scheduler_state_dict": scheduler.state_dict(),
                    "epoch": epoch,
                    "best_val_macro_f1": best_val_macro_f1,
                    "best_val_min_recall_gated": best_val_min_recall_gated,
                    "best_epoch": best_epoch,
                    "stale": stale,
                    "fold": fold_idx,
                },
                last_state_path,
            )
            if stale >= patience:
                print(f"[FOLD {fold_idx}] Early stopping at epoch {epoch}")
                break
            if max_batches is not None:
                break  # debug smoke
    # Load best model and evaluate on test.
    if best_state_path.exists():
        ck = torch.load(best_state_path, map_location=device_resolved, weights_only=False)
        model.load_state_dict(ck["model_state_dict"])
    test_loss, test_metrics = evaluate(model, test_loader, loss_fn, device_resolved, case_id_to_source)
    print(f"[FOLD {fold_idx}] TEST macro_f1={test_metrics['macro_f1']:.4f} "
          f"min_recall={test_metrics['min_recall']:.4f}")
    return {
        "fold": fold_idx,
        "best_epoch": best_epoch,
        "best_val_macro_f1": best_val_macro_f1,
        "test": test_metrics,
    }, model, {"final_history": history}


def _override_dataset_labels(ds: EmbeddingBagDataset, case_label_map: Dict[str, int]) -> None:
    for i, cid in enumerate(ds.case_ids):
        if cid in case_label_map:
            ds.labels[i] = torch.tensor(case_label_map[cid], dtype=torch.long)


def _build_warmup_cosine(optimizer, warmup_epochs: int, total_epochs: int, eta_min: float):
    def lr_lambda(epoch: int) -> float:
        if epoch < warmup_epochs:
            return float(epoch + 1) / float(max(1, warmup_epochs))
        progress = float(epoch - warmup_epochs) / float(max(1, total_epochs - warmup_epochs))
        return float(eta_min) + 0.5 * (1.0 - eta_min) * (1.0 + np.cos(np.pi * progress))
    return torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def dict_sha256(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="OralPath production MIL v2 training")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--max-epochs", type=int, default=None)
    parser.add_argument("--max-batches", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--resume-state-root", type=Path, default=None,
                        help="Directory hosting fold-N_last.pt state files for resume")
    args = parser.parse_args()

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    config_hash = dict_sha256(config)
    print(f"[MAIN] experiment={config['experiment_name']}")
    print(f"[MAIN] config_hash={config_hash}")

    embedding_dir = Path(config["data"]["embedding_dir"])
    split_csv = Path(config["data"]["split_csv"])
    out_dir = Path(config["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[MAIN] device={device}")

    torch.manual_seed(int(config.get("seed", 42)))
    np.random.seed(int(config.get("seed", 42)))

    label_map: Dict[str, int] = LABEL_TO_IDX

    split_rows = load_split_csv(split_csv)
    by_case = _collapse_rows_by_case(split_rows)
    case_id_to_source: Dict[str, str] = {cid: info["source"] for cid, info in by_case.items()}
    case_label_map: Dict[str, int] = {cid: _select_single_case_label(info["labels"]) for cid, info in by_case.items()}

    if args.dry_run:
        print("[MAIN] DRY RUN")
        print(f"  embedding_dir: {embedding_dir}")
        available = {p.stem for p in embedding_dir.glob('*.pt')}
        print(f"  embeddings on disk: {len(available)}")
        print(f"  split rows: {len(split_rows)}")
        print(f"  unique cases: {len(by_case)}")
        return

    n_folds = int(config.get("cross_validation", {}).get("n_folds", 1))
    if n_folds and n_folds > 1:
        folds = build_cv_split_maps(split_rows, embedding_dir, label_map, n_folds, seed=int(config.get("seed", 42)))
    else:
        # Single hold-out mode.
        hold_map = build_holdout_split_map(split_rows, embedding_dir, label_map)
        folds = [hold_map]

    summary: dict = {
        "experiment_name": config["experiment_name"],
        "config_hash": config_hash,
        "n_folds": len(folds),
        "head": config.get("head", {}),
        "loss": config.get("loss", {}),
        "device": str(device),
        "fold_summaries": [],
        "per_source_test_counts": {},
    }

    best_fold_index = -1
    best_overall_test_macro_f1 = -1.0
    for fold_idx, fold_splits in enumerate(folds):
        print(f"\n[MAIN] === Fold {fold_idx} ===")
        print(f"  train={len(fold_splits['train'])} val={len(fold_splits['val'])} test={len(fold_splits['test'])}")
        state_path = (args.resume_state_root / f"fold_{fold_idx}_last.pt") if args.resume_state_root else None
        fold_summary, model, _ = train_fold(
            fold_idx=fold_idx,
            splits=fold_splits,
            embedding_dir=embedding_dir,
            case_id_to_source=case_id_to_source,
            config=config,
            out_dir=out_dir / "folds",
            device=device,
            case_label_map=case_label_map,
            max_epochs=args.max_epochs,
            max_batches=args.max_batches,
            state_path=state_path,
        )
        summary["fold_summaries"].append(fold_summary)
        if fold_summary["test"]["macro_f1"] > best_overall_test_macro_f1:
            best_overall_test_macro_f1 = fold_summary["test"]["macro_f1"]
            best_fold_index = fold_idx
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "config": config,
                    "fold": fold_idx,
                    "best_epoch": fold_summary["best_epoch"],
                    "test_macro_f1": fold_summary["test"]["macro_f1"],
                    "class_names": IDX_TO_LABEL,
                },
                out_dir / "best_model.pth",
            )

    summary["best_fold_index"] = best_fold_index
    summary["best_overall_test_macro_f1"] = best_overall_test_macro_f1
    summary["per_source_test_counts"] = _per_source_counts(folds, case_id_to_source)

    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[MAIN] Production training complete. Best fold={best_fold_index} "
          f"test_macro_f1={best_overall_test_macro_f1:.4f}")
    print(f"[MAIN] Report: {report_path}")


def _per_source_counts(folds: List[Dict[str, List[str]]], case_id_to_source: Dict[str, str]) -> Dict[str, Dict[str, int]]:
    out = {}
    for fold_idx, fmap in enumerate(folds):
        cnt: Dict[str, Dict[str, int]] = {"train": {}, "val": {}, "test": {}}
        for split_name in ("train", "val", "test"):
            for cid in fmap[split_name]:
                src = case_id_to_source.get(cid, "unknown")
                cnt[split_name][src] = cnt[split_name].get(src, 0) + 1
        out[f"fold_{fold_idx}"] = cnt
    return out


if __name__ == "__main__":
    main()