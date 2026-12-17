"""
OralPath — Ordinal Loss for Histologic Grading

Treats WD → MD → PD (and normal → OSMF → WD → MD → PD) as ordered categories.
Implementation: CORAL-style cumulative logit model.

Instead of C independent class logits, the model outputs C-1 thresholds.
For a sample of true class y (0-indexed), the target is a binary vector of
length C-1 where positions i < y are 1 and positions i >= y are 0.
The loss is binary cross-entropy over the C-1 tasks.

Prediction: argmax over cumulative probabilities (number of thresholds crossed).

References:
    Cao, Weiping, et al. "Deep learning for ordinal classification of
    cervical cytology images." (CORAL, 2020).
"""

from __future__ import annotations

import torch
import torch.nn as nn


def class_to_ordinal_targets(labels: torch.Tensor, num_classes: int) -> torch.Tensor:
    """Convert class indices [0, C-1] to (N, C-1) binary cumulative targets."""
    device = labels.device
    N = labels.size(0)
    C = num_classes
    targets = torch.zeros(N, C - 1, dtype=torch.float32, device=device)
    for i in range(N):
        if labels[i] > 0:
            targets[i, : labels[i]] = 1.0
    return targets


class OrdinalCrossEntropyLoss(nn.Module):
    """CORAL-style ordinal cross-entropy loss."""

    def __init__(self, weight: torch.Tensor | None = None, label_smoothing: float = 0.0):
        super().__init__()
        self.register_buffer("weight", weight)
        self.label_smoothing = label_smoothing

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits: (N, C-1) threshold logits.
            targets: (N,) class indices.
        """
        ordinal_targets = class_to_ordinal_targets(targets, logits.size(1) + 1)
        loss = nn.functional.binary_cross_entropy_with_logits(
            logits,
            ordinal_targets,
            weight=self.weight,
            reduction="none",
        )
        if self.label_smoothing > 0:
            ordinal_targets = ordinal_targets * (1 - self.label_smoothing) + 0.5 * self.label_smoothing
            loss = nn.functional.binary_cross_entropy_with_logits(
                logits,
                ordinal_targets,
                weight=self.weight,
                reduction="none",
            )
        return loss.mean()


def ordinal_logits_to_class_probs(logits: torch.Tensor) -> torch.Tensor:
    """Convert (N, C-1) threshold logits to (N, C) class probabilities."""
    probs = torch.sigmoid(logits)
    # Cumulative probability of being <= each threshold.
    C = logits.size(1) + 1
    N = logits.size(0)
    class_probs = torch.zeros(N, C, device=logits.device, dtype=logits.dtype)
    class_probs[:, 0] = 1 - probs[:, 0]
    for k in range(1, C - 1):
        class_probs[:, k] = probs[:, k - 1] - probs[:, k]
    class_probs[:, -1] = probs[:, -1]
    return torch.clamp(class_probs, min=1e-7)


def ordinal_predict(logits: torch.Tensor) -> torch.Tensor:
    """Convert (N, C-1) threshold logits to class predictions."""
    probs = torch.sigmoid(logits)
    # Number of thresholds crossed = class index.
    return (probs >= 0.5).sum(dim=1).long()


class OrdinalGradingHead(nn.Module):
    """Replace the final Linear(C) with a C-1 threshold output head."""

    def __init__(self, feature_dim: int, head_hidden_dim: int, num_classes: int, dropout: float = 0.3):
        super().__init__()
        self.num_classes = num_classes
        self.net = nn.Sequential(
            nn.Linear(feature_dim, head_hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(head_hidden_dim, num_classes - 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.net(features)


def main():
    logits = torch.randn(4, 4)  # 5 classes -> 4 thresholds
    targets = torch.tensor([0, 2, 4, 1])
    criterion = OrdinalCrossEntropyLoss()
    loss = criterion(logits, targets)
    preds = ordinal_predict(logits)
    print("loss:", loss.item())
    print("preds:", preds.tolist())


if __name__ == "__main__":
    main()
