"""
OralPath -- Stage 2 Grading Script
Five-class classification: normal / OSMF / WD / MD / PD.

Usage:
    python model/training/stage2_grading/train.py --config model/training/stage2_grading/config.yaml

Backbone options (frozen):
    - uni:          HuggingFace mahmoodlab/UNI
    - ctranspath:   CTransPath (academic download)
    - efficientnetb3: timm efficientnet_b3 (fallback benchmark)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.optim.lr_scheduler import LambdaLR
    from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
    from torchvision import transforms
except ModuleNotFoundError:
    torch = None
    nn = None
    optim = None
    DataLoader = None
    transforms = None
    Dataset = object

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.data.preprocessing.dataset_loader import DatasetManifest, open_image_from_zip_path
from model.evaluation.case_level import default_case_id_from_path, evaluate_case_level
from model.training.stage2_grading.ordinal_loss import (
    OrdinalCrossEntropyLoss,
    OrdinalGradingHead,
    ordinal_predict,
)


def require_torch() -> None:
    if torch is None or nn is None or DataLoader is None or transforms is None:
        raise RuntimeError(
            "PyTorch/torchvision are required for training. Install dependencies with "
            "`pip install -r requirements.txt` or run this command from the Colab runtime."
        )


class Stage2GradingModel(nn.Module if nn is not None else object):
    """Stage 2: Five-class grading with frozen backbone + trainable head."""

    def __init__(
        self,
        backbone_name: str = "uni",
        freeze_backbone: bool = True,
        head_hidden_dim: int = 512,
        dropout: float = 0.3,
        num_classes: int = 5,
        allow_backbone_fallback: bool = True,
        trainable_last_blocks: int = 0,
        ordinal: bool = False,
    ):
        super().__init__()
        require_torch()
        self.backbone_name = backbone_name
        self.allow_backbone_fallback = allow_backbone_fallback
        self.trainable_backbone_modules: list[str] = []
        self.ordinal = ordinal
        self.backbone, self.feature_dim, self.actual_backbone_name = self._load_backbone(backbone_name)

        self._configure_backbone_gradients(
            freeze_backbone=freeze_backbone,
            trainable_last_blocks=trainable_last_blocks,
        )

        if ordinal:
            self.head = OrdinalGradingHead(self.feature_dim, head_hidden_dim, num_classes, dropout)
        else:
            self.head = nn.Sequential(
                nn.Linear(self.feature_dim, head_hidden_dim),
                nn.ReLU(),
                nn.Dropout(dropout),
                nn.Linear(head_hidden_dim, num_classes),
            )

    def _load_backbone(self, name: str):
        if name == "efficientnetb3":
            try:
                import timm

                model = timm.create_model("efficientnet_b3", pretrained=True, num_classes=0)
                return model, 1536, "efficientnetb3"
            except ImportError:
                raise ImportError("timm is required for EfficientNetB3. Install: pip install timm")

        if name == "uni":
            try:
                from transformers import AutoModel

                model = AutoModel.from_pretrained("mahmoodlab/UNI", trust_remote_code=True)
                return model, 1024, "uni"
            except Exception as exc:
                if not self.allow_backbone_fallback:
                    raise RuntimeError("Could not load UNI and backbone fallback is disabled.") from exc
                print(f"[WARN] Could not load UNI: {exc}")
                print("[WARN] Falling back to EfficientNetB3")
                return self._load_backbone("efficientnetb3")

        if name == "ctranspath":
            if not self.allow_backbone_fallback:
                raise RuntimeError("CTransPath loading is not implemented and backbone fallback is disabled.")
            print("[WARN] CTransPath not yet loaded. Using EfficientNetB3 placeholder.")
            return self._load_backbone("efficientnetb3")

        raise ValueError(f"Unknown backbone: {name}")

    def _nested_attr(self, root, attr_path: str):
        current = root
        for name in attr_path.split("."):
            current = getattr(current, name, None)
            if current is None:
                return None
        return current

    def _find_block_container(self):
        for attr_path in (
            "timm_model.blocks",
            "model.blocks",
            "blocks",
            "encoder.layer",
            "encoder.layers",
            "vit.encoder.layer",
        ):
            blocks = self._nested_attr(self.backbone, attr_path)
            if blocks is not None and hasattr(blocks, "__len__"):
                return attr_path, blocks
        return None, None

    def _configure_backbone_gradients(self, freeze_backbone: bool, trainable_last_blocks: int) -> None:
        if self.backbone is None:
            return

        if not freeze_backbone:
            for param in self.backbone.parameters():
                param.requires_grad = True
            self.trainable_backbone_modules = ["all"]
            return

        for param in self.backbone.parameters():
            param.requires_grad = False

        if trainable_last_blocks <= 0:
            self.trainable_backbone_modules = []
            return

        block_path, blocks = self._find_block_container()
        if blocks is None:
            raise RuntimeError(
                f"Could not find transformer blocks for {self.actual_backbone_name}; "
                "cannot unfreeze last blocks safely."
            )

        block_list = list(blocks)
        if not block_list:
            raise RuntimeError(f"Backbone block container is empty: {block_path}")

        blocks_to_unfreeze = block_list[-trainable_last_blocks:]
        for offset, block in enumerate(blocks_to_unfreeze, start=len(block_list) - len(blocks_to_unfreeze)):
            for param in block.parameters():
                param.requires_grad = True
            self.trainable_backbone_modules.append(f"{block_path}.{offset}")

        for norm_path in ("timm_model.norm", "model.norm", "norm", "fc_norm"):
            norm_module = self._nested_attr(self.backbone, norm_path)
            if norm_module is None:
                continue
            for param in norm_module.parameters():
                param.requires_grad = True
            self.trainable_backbone_modules.append(norm_path)

    def forward(self, x):
        if self.actual_backbone_name == "uni":
            features = self.backbone(x).last_hidden_state[:, 0, :]
        else:
            features = self.backbone(x)
        return self.head(features)


class ImageSplitDataset(Dataset):
    """Simple multiclass image dataset backed by DatasetManifest split samples."""

    def __init__(self, samples: list[tuple[str, int]], transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        image_path, label = self.samples[idx]
        if image_path.startswith("zip://"):
            image = open_image_from_zip_path(image_path)
        else:
            image = Image.open(image_path).convert("RGB")
        if self.transform:
            image = self.transform(image)
        return image, torch.tensor(label, dtype=torch.long)


def _load_macenko_normalizer(config: dict):
    """Return a Macenko normalizer if configured and available, else None."""
    stain_norm = config.get("dataset", {}).get("stain_norm")
    if stain_norm is None or stain_norm.lower() == "none":
        return None
    if stain_norm.lower() != "macenko":
        raise ValueError(f"Unsupported stain_norm: {stain_norm}. Use 'macenko' or omit.")

    from model.data.qa.macenko import MacenkoNormalizer

    ref_path = Path(config["logging"].get("macenko_reference", "model/data/qa/artifacts/macenko_reference.npz"))
    if ref_path.exists():
        normalizer = MacenkoNormalizer().load(ref_path)
        print(f"[PREPROCESS] Loaded Macenko reference: {ref_path}")
        return normalizer
    print(f"[WARN] Macenko reference not found at {ref_path}; stain norm disabled for this run.")
    return None


def get_transforms(config: dict, split: str = "train"):
    require_torch()
    target_size = tuple(config["dataset"]["target_size"])
    aug = config.get("augmentation", {})

    transform_steps = [transforms.Resize(target_size)]

    if split == "train":
        if aug.get("horizontal_flip"):
            transform_steps.append(transforms.RandomHorizontalFlip())
        if aug.get("vertical_flip"):
            transform_steps.append(transforms.RandomVerticalFlip())
        if aug.get("rotation_degrees"):
            transform_steps.append(transforms.RandomRotation(aug.get("rotation_degrees")))
        if aug.get("color_jitter"):
            jitter = aug["color_jitter"]
            transform_steps.append(
                transforms.ColorJitter(
                    brightness=jitter.get("brightness", 0),
                    contrast=jitter.get("contrast", 0),
                    saturation=jitter.get("saturation", 0),
                    hue=jitter.get("hue", 0),
                )
            )

    transform_steps.append(transforms.ToTensor())
    transform_steps.append(
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    )
    return transforms.Compose(transform_steps)


def compute_class_distribution(splits: dict[str, list], class_names: list[str]) -> dict:
    """Return sample counts per split and class, plus max/min train ratio."""
    distribution = {}
    for split_name, samples in splits.items():
        counts = {name: 0 for name in class_names}
        for _, label_idx in samples:
            counts[class_names[label_idx]] += 1
        distribution[split_name] = counts

    train_counts = list(distribution["train"].values())
    max_count = max(train_counts)
    min_count = min(train_counts)
    distribution["train_max_min_ratio"] = round(max_count / min_count, 3) if min_count > 0 else float("inf")
    return distribution


def build_class_weights(train_counts: dict[str, int], method: str = "inverse_frequency") -> torch.Tensor:
    """Compute per-class weights for CrossEntropyLoss."""
    counts = torch.tensor([train_counts[name] for name in train_counts], dtype=torch.float32)
    if method == "effective_samples":
        beta = 0.9999
        effective_num = 1.0 - torch.pow(beta, counts)
        weights = (1.0 - beta) / effective_num
    else:
        weights = 1.0 / counts
    weights = weights / weights.sum() * len(weights)
    return weights


class FocalLoss(nn.Module if nn is not None else object):
    """Multiclass focal loss for hard-example emphasis."""

    def __init__(
        self,
        weight: torch.Tensor | None = None,
        gamma: float = 2.0,
        label_smoothing: float = 0.0,
    ):
        super().__init__()
        require_torch()
        self.weight = weight
        self.gamma = gamma
        self.label_smoothing = label_smoothing

    def forward(self, logits, targets):
        ce_loss = nn.functional.cross_entropy(
            logits,
            targets,
            weight=self.weight,
            reduction="none",
            label_smoothing=self.label_smoothing,
        )
        pt = torch.exp(-ce_loss)
        return ((1.0 - pt) ** self.gamma * ce_loss).mean()


def build_criterion(config: dict, class_weights: torch.Tensor | None = None):
    training_cfg = config["training"]
    loss_name = training_cfg.get("loss", "cross_entropy")
    label_smoothing = float(training_cfg.get("label_smoothing", 0.0))

    if loss_name == "focal":
        gamma = float(training_cfg.get("focal_gamma", 2.0))
        print(f"[LOSS] Using focal loss. gamma={gamma} label_smoothing={label_smoothing}", flush=True)
        return FocalLoss(weight=class_weights, gamma=gamma, label_smoothing=label_smoothing)

    if loss_name == "ordinal":
        print(f"[LOSS] Using ordinal cross-entropy. label_smoothing={label_smoothing}", flush=True)
        return OrdinalCrossEntropyLoss(weight=class_weights, label_smoothing=label_smoothing)

    if loss_name != "cross_entropy":
        raise ValueError(f"Unknown loss: {loss_name}")

    print(f"[LOSS] Using cross entropy. label_smoothing={label_smoothing}", flush=True)
    return nn.CrossEntropyLoss(weight=class_weights, label_smoothing=label_smoothing)


def count_trainable_parameters(model) -> dict[str, int]:
    total = sum(param.numel() for param in model.parameters())
    trainable = sum(param.numel() for param in model.parameters() if param.requires_grad)
    return {"total": total, "trainable": trainable, "frozen": total - trainable}


def build_optimizer(model, config: dict):
    training_cfg = config["training"]
    head_lr = float(training_cfg["lr"])
    backbone_lr = float(training_cfg.get("backbone_lr", head_lr))
    weight_decay = float(training_cfg["weight_decay"])

    head_params = [param for param in model.head.parameters() if param.requires_grad]
    backbone_params = [
        param for param in model.backbone.parameters() if param.requires_grad
    ] if getattr(model, "backbone", None) is not None else []

    param_groups = []
    if head_params:
        param_groups.append({"params": head_params, "lr": head_lr, "name": "head"})
    if backbone_params:
        param_groups.append({"params": backbone_params, "lr": backbone_lr, "name": "backbone"})
    if not param_groups:
        raise RuntimeError("No trainable parameters found.")

    print(
        "[OPTIMIZER] "
        + " / ".join(
            f"{group['name']}: lr={group['lr']} params={sum(p.numel() for p in group['params'])}"
            for group in param_groups
        ),
        flush=True,
    )
    return optim.AdamW(param_groups, weight_decay=weight_decay)


def build_warmup_cosine_scheduler(optimizer, warmup_epochs: int, total_epochs: int):
    """Linear warmup for warmup_epochs, then cosine annealing for remaining epochs."""
    require_torch()

    def lr_lambda(epoch: int):
        if epoch < warmup_epochs:
            return float(epoch + 1) / float(max(1, warmup_epochs))
        progress = float(epoch - warmup_epochs) / float(max(1, total_epochs - warmup_epochs))
        return 0.5 * (1.0 + np.cos(np.pi * progress))

    return LambdaLR(optimizer, lr_lambda)


def build_loaders(config: dict, sampler: WeightedRandomSampler | None = None):
    require_torch()
    manifest = DatasetManifest(config["dataset"]["manifest"])
    splits = manifest.load_split()
    batch_size = int(config["dataset"]["batch_size"])
    num_workers = int(config["dataset"].get("num_workers", 0))

    return {
        "splits": splits,
        "train": DataLoader(
            ImageSplitDataset(splits["train"], get_transforms(config, "train")),
            batch_size=batch_size,
            shuffle=(sampler is None),
            sampler=sampler,
            num_workers=num_workers,
        ),
        "val": DataLoader(
            ImageSplitDataset(splits["val"], get_transforms(config, "val")),
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
        ),
        "test": DataLoader(
            ImageSplitDataset(splits["test"], get_transforms(config, "test")),
            batch_size=batch_size,
            shuffle=False,
            num_workers=num_workers,
        ),
    }


def iter_limited(loader, max_batches: int | None):
    for index, batch in enumerate(loader):
        if max_batches is not None and index >= max_batches:
            break
        yield batch


def train_one_epoch(
    model,
    loader,
    criterion,
    optimizer,
    device,
    max_batches: int | None = None,
    epoch: int | None = None,
):
    model.train()
    losses = []

    for batch_index, (images, targets) in enumerate(iter_limited(loader, max_batches), start=1):
        images = images.to(device)
        targets = targets.to(device)

        optimizer.zero_grad(set_to_none=True)
        logits = model(images)
        loss = criterion(logits, targets)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))

        if batch_index == 1 or batch_index % 25 == 0:
            prefix = f"Epoch {epoch:03d}" if epoch is not None else "Train"
            print(f"{prefix} batch {batch_index}/{len(loader)} loss={float(loss.item()):.4f}", flush=True)

    return float(np.mean(losses)) if losses else 0.0


def evaluate(model, loader, criterion, device, class_names: list[str], max_batches: int | None = None):
    model.eval()
    losses = []
    labels = []
    predictions = []
    all_logits = []
    all_paths = []

    with torch.no_grad():
        for images, targets in iter_limited(loader, max_batches):
            images = images.to(device)
            targets = targets.to(device)
            logits = model(images)
            if model.ordinal if hasattr(model, "ordinal") else False:
                preds = ordinal_predict(logits)
                # Map ordinal loss to a scalar for logging.
                ce_for_loss = nn.functional.cross_entropy(
                    logits[:, : len(class_names)], targets, reduction="none"
                )
                loss = ce_for_loss.mean()
            else:
                loss = criterion(logits, targets)
                preds = torch.argmax(logits, dim=1)
            losses.append(float(loss.item()))
            predictions.extend(preds.detach().cpu().numpy().astype(int).tolist())
            labels.extend(targets.detach().cpu().numpy().astype(int).tolist())
            all_logits.append(logits.detach().cpu().numpy())
            all_paths.extend(loader.dataset.samples[len(all_paths) : len(all_paths) + len(images)])

    present_labels = list(range(len(class_names)))
    logits_arr = np.concatenate(all_logits, axis=0) if all_logits else np.array([])

    patch_metrics = {
        "loss": float(np.mean(losses)) if losses else 0.0,
        "accuracy": float(accuracy_score(labels, predictions)) if labels else 0.0,
        "weighted_f1": float(f1_score(labels, predictions, average="weighted", zero_division=0)) if labels else 0.0,
        "macro_f1": float(f1_score(labels, predictions, average="macro", zero_division=0)) if labels else 0.0,
        "confusion_matrix": confusion_matrix(labels, predictions, labels=present_labels).astype(int).tolist()
        if labels
        else [],
        "classification_report": classification_report(
            labels,
            predictions,
            labels=present_labels,
            target_names=class_names,
            output_dict=True,
            zero_division=0,
        )
        if labels
        else {},
    }

    # Case-level metrics.
    if labels and all_paths:
        paths_only = [p for p, _ in all_paths]
        case_metrics = evaluate_case_level(
            paths_only,
            np.array(labels),
            logits_arr,
            np.array(predictions),
            class_names,
            default_case_id_from_path,
        )
    else:
        case_metrics = {"case_count": 0}

    return {"patch": patch_metrics, "case": case_metrics}


def print_per_class_metrics(prefix: str, metrics: dict, class_names: list[str], min_recall_warn: float = 0.0) -> None:
    report = metrics.get("classification_report", {})
    parts = []
    low_recall = []
    for class_name in class_names:
        values = report.get(class_name, {})
        precision = float(values.get("precision", 0.0))
        recall = float(values.get("recall", 0.0))
        f1 = float(values.get("f1-score", 0.0))
        parts.append(f"{class_name}:p={precision:.3f},r={recall:.3f},f1={f1:.3f}")
        if recall < min_recall_warn:
            low_recall.append(f"{class_name}={recall:.3f}")

    print(f"{prefix} per_class | " + " | ".join(parts), flush=True)
    if low_recall:
        print(f"{prefix} low_recall_warning | " + " / ".join(low_recall), flush=True)


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def dict_sha256(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()


def manifest_split_hash(manifest_path: str) -> str:
    """Hash the split assignment CSV or manifest file if present."""
    from model.data.qa.split_builder import DEFAULT_ARTIFACT_DIR

    csv_path = DEFAULT_ARTIFACT_DIR / "orchid_case_disjoint_split.csv"
    if csv_path.exists():
        return file_sha256(csv_path)
    return dict_sha256({"manifest": str(manifest_path)})


def main():
    parser = argparse.ArgumentParser(description="Train OralPath Stage 2 grading model")
    parser.add_argument("--config", type=str, default="model/training/stage2_grading/config.yaml")
    parser.add_argument("--dry-run", action="store_true", help="Print config and dataset counts, then exit")
    parser.add_argument("--max-batches", type=int, default=None, help="Limit batches per split for smoke tests")
    parser.add_argument("--max-epochs", type=int, default=None, help="Limit epochs for this run")
    parser.add_argument("--resume-state", type=str, default=None, help="Resume from a head-only training state")
    parser.add_argument("--state-output", type=str, default=None, help="Write head-only training state after each epoch")
    args = parser.parse_args()

    config_path = Path(args.config)
    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)
    config_hash = dict_sha256(config)

    class_names = config["evaluation"]["class_names"]
    print("=" * 50)
    print(f"Experiment: {config['experiment_name']}")
    print(f"Backbone: {config['model']['backbone']} (frozen={config['model']['freeze_backbone']})")
    print(f"Trainable last blocks: {int(config['model'].get('trainable_last_blocks', 0))}")
    print(f"Classes: {class_names}")
    print(f"Dataset: {config['dataset']['manifest']}")
    print("=" * 50)

    require_torch()
    torch.manual_seed(int(config.get("seed", 42)))
    np.random.seed(int(config.get("seed", 42)))

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # --- Dataset distribution preflight (Task 4.0) ---
    manifest = DatasetManifest(config["dataset"]["manifest"])
    splits = manifest.load_split()
    class_distribution = compute_class_distribution(splits, class_names)

    imbalance_cfg = config.get("imbalance", {})
    imbalance_mode = imbalance_cfg.get("mode", "none")
    auto_threshold = float(imbalance_cfg.get("auto_enable_threshold", 2.0))
    max_min_ratio = class_distribution["train_max_min_ratio"]

    if imbalance_mode == "auto":
        imbalance_mode = "weighted_loss" if max_min_ratio > auto_threshold else "none"
    if imbalance_mode == "weighted_sampler_loss":
        imbalance_mode = "weighted_sampler_loss"

    print("\n[DATASET DISTRIBUTION]")
    for split_name in ("train", "val", "test"):
        counts = class_distribution[split_name]
        line = "  " + split_name + ": " + " / ".join(f"{cls}={counts[cls]}" for cls in class_names)
        print(line)
    print(f"  train max/min ratio = {max_min_ratio:.3f}")
    print(f"  imbalance handling = {imbalance_mode}")

    if args.dry_run:
        print("\n[Dry run] Config loaded successfully.")
        print(json.dumps(config, indent=2))
        manifest.dry_run()
        return

    # Optional Macenko reference.
    _ = _load_macenko_normalizer(config)

    sampler = None
    train_labels = [label_idx for _, label_idx in splits["train"]]
    if imbalance_mode in ("weighted_sampler", "weighted_sampler_loss"):
        class_counts = [train_labels.count(idx) for idx in range(len(class_names))]
        sample_weights = [1.0 / class_counts[idx] for idx in train_labels]
        sampler = WeightedRandomSampler(
            torch.tensor(sample_weights, dtype=torch.float64),
            num_samples=len(train_labels),
            replacement=True,
        )
        print("[IMBALANCE] Using WeightedRandomSampler.", flush=True)

    loaders = build_loaders(config, sampler=sampler)

    ordinal = config["training"].get("loss") == "ordinal"
    model = Stage2GradingModel(
        backbone_name=config["model"]["backbone"],
        freeze_backbone=bool(config["model"]["freeze_backbone"]),
        head_hidden_dim=int(config["model"]["head_hidden_dim"]),
        dropout=float(config["model"]["dropout"]),
        num_classes=int(config["model"]["num_classes"]),
        allow_backbone_fallback=bool(config["model"].get("allow_backbone_fallback", True)),
        trainable_last_blocks=int(config["model"].get("trainable_last_blocks", 0)),
        ordinal=ordinal,
    ).to(device)
    param_counts = count_trainable_parameters(model)
    print(
        f"[MODEL] actual_backbone={model.actual_backbone_name} "
        f"trainable_backbone_modules={model.trainable_backbone_modules or ['none']} "
        f"params=trainable {param_counts['trainable']:,} / total {param_counts['total']:,}",
        flush=True,
    )

    class_weights = None
    if imbalance_mode in ("weighted_loss", "weighted_sampler_loss"):
        class_weights = build_class_weights(
            class_distribution["train"], method=imbalance_cfg.get("weight_method", "inverse_frequency")
        )
        class_weights = class_weights.to(device)
        print(f"[IMBALANCE] Using weighted CrossEntropyLoss. weights={class_weights.cpu().tolist()}", flush=True)

    criterion = build_criterion(config, class_weights=class_weights)
    optimizer = build_optimizer(model, config)

    warmup_epochs = int(config["training"].get("warmup_epochs", 0))
    total_epochs = int(config["training"]["epochs"])
    if warmup_epochs > 0:
        scheduler = build_warmup_cosine_scheduler(optimizer, warmup_epochs, total_epochs)
        print(f"[SCHEDULER] Warmup cosine: warmup={warmup_epochs}, total={total_epochs}", flush=True)
    else:
        scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=total_epochs)
        print("[SCHEDULER] Cosine annealing (no warmup)", flush=True)

    checkpoint_dir = Path(config["logging"]["checkpoint_dir"])
    log_dir = Path(config["logging"]["log_dir"])
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    best_metric = -1.0
    best_epoch = -1
    best_path = checkpoint_dir / "stage2_best.pt"
    state_path = Path(args.state_output) if args.state_output else checkpoint_dir / "stage2_last.pt"
    history = []
    stale_epochs = 0
    patience = int(config["training"]["early_stopping_patience"])
    start_epoch = 1

    if args.resume_state:
        resume_path = Path(args.resume_state)
        if resume_path.exists():
            state = torch.load(resume_path, map_location=device)
            if "model_state_dict" in state:
                model.load_state_dict(state["model_state_dict"], strict=False)
            else:
                model.head.load_state_dict(state["head_state_dict"])
            optimizer.load_state_dict(state["optimizer_state_dict"])
            scheduler.load_state_dict(state["scheduler_state_dict"])
            best_metric = float(state.get("best_metric", best_metric))
            best_epoch = int(state.get("best_epoch", best_epoch))
            history = list(state.get("history", []))
            stale_epochs = int(state.get("stale_epochs", 0))
            start_epoch = int(state["epoch"]) + 1
            print(f"[RESUME] Loaded {resume_path}; next epoch: {start_epoch}", flush=True)
        else:
            print(f"[RESUME] State file not found, starting fresh: {resume_path}", flush=True)

    configured_epochs = int(config["training"]["epochs"])
    epoch_count = configured_epochs
    if args.max_epochs is not None:
        epoch_count = min(epoch_count, start_epoch + args.max_epochs - 1)

    for epoch in range(start_epoch, epoch_count + 1):
        train_loss = train_one_epoch(
            model,
            loaders["train"],
            criterion,
            optimizer,
            device,
            args.max_batches,
            epoch,
        )
        val_metrics = evaluate(model, loaders["val"], criterion, device, class_names, args.max_batches)
        scheduler.step()
        print_per_class_metrics(
            f"Epoch {epoch:03d} val",
            val_metrics["patch"],
            class_names,
            min_recall_warn=float(config.get("evaluation", {}).get("min_class_recall_warn", 0.0)),
        )

        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss,
                "val": val_metrics,
                "backbone_requested": config["model"]["backbone"],
                "backbone_actual": model.actual_backbone_name,
            }
        )
        print(
            f"Epoch {epoch:03d} | train_loss={train_loss:.4f} "
            f"val_acc={val_metrics['patch']['accuracy']:.4f} "
            f"val_macro_f1={val_metrics['patch']['macro_f1']:.4f} "
            f"val_weighted_f1={val_metrics['patch']['weighted_f1']:.4f}",
            flush=True,
        )

        current_metric = float(val_metrics["patch"].get("macro_f1", val_metrics["patch"]["accuracy"]))
        if current_metric > best_metric:
            best_metric = current_metric
            best_epoch = epoch
            stale_epochs = 0
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "config": config,
                    "epoch": epoch,
                    "val_metrics": val_metrics,
                    "backbone_actual": model.actual_backbone_name,
                    "class_names": class_names,
                },
                best_path,
            )
        else:
            stale_epochs += 1

        torch.save(
            {
                "model_state_dict": model.state_dict(),
                "head_state_dict": model.head.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "scheduler_state_dict": scheduler.state_dict(),
                "config": config,
                "epoch": epoch,
                "best_metric": best_metric,
                "best_epoch": best_epoch,
                "history": history,
                "stale_epochs": stale_epochs,
                "backbone_requested": config["model"]["backbone"],
                "backbone_actual": model.actual_backbone_name,
                "trainable_backbone_modules": model.trainable_backbone_modules,
                "class_names": class_names,
            },
            state_path,
        )
        print(f"[STATE] Saved resumable state: {state_path}", flush=True)

        if stale_epochs >= patience:
            print(f"Early stopping after {epoch} epochs.", flush=True)
            break

    # --- FIX: reload best checkpoint before test evaluation ---
    if best_path.exists():
        print(f"[TEST] Reloading best checkpoint from epoch {best_epoch}: {best_path}", flush=True)
        best_state = torch.load(best_path, map_location=device)
        model.load_state_dict(best_state["model_state_dict"])
    else:
        print("[WARN] Best checkpoint not found; testing the final in-memory model.", flush=True)

    test_metrics = evaluate(model, loaders["test"], criterion, device, class_names, args.max_batches)
    print_per_class_metrics(
        "Test",
        test_metrics["patch"],
        class_names,
        min_recall_warn=float(config.get("evaluation", {}).get("min_class_recall_warn", 0.0)),
    )

    # Provenance hashes.
    checkpoint_hash = file_sha256(best_path) if best_path.exists() else ""
    split_hash = manifest_split_hash(config["dataset"]["manifest"])

    report = {
        "experiment_name": config["experiment_name"],
        "best_val_metric": best_metric,
        "best_val_metric_name": "macro_f1",
        "best_epoch": best_epoch,
        "class_distribution": class_distribution,
        "imbalance_handling": {
            "mode": imbalance_mode,
            "auto_threshold": auto_threshold,
            "train_max_min_ratio": max_min_ratio,
            "class_weights": class_weights.cpu().tolist() if class_weights is not None else None,
            "sampler": "WeightedRandomSampler" if sampler is not None else None,
        },
        "test": test_metrics,
        "history": history,
        "checkpoint": str(best_path),
        "provenance": {
            "config_path": str(config_path),
            "config_hash": config_hash,
            "checkpoint_hash": checkpoint_hash,
            "split_hash": split_hash,
            "best_epoch": best_epoch,
            "tested_with_best_checkpoint": best_path.exists(),
        },
        "model": {
            "backbone_requested": config["model"]["backbone"],
            "backbone_actual": model.actual_backbone_name,
            "trainable_backbone_modules": model.trainable_backbone_modules,
            "parameters": param_counts,
            "ordinal": ordinal,
        },
        "class_names": class_names,
    }
    report_path = log_dir / "stage2_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\nTraining complete.")
    print(f"Best checkpoint: {best_path}")
    print(f"Report: {report_path}")
    print(json.dumps({"test": test_metrics}, indent=2))


if __name__ == "__main__":
    main()
