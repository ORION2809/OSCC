"""
OralPath — MIL heads adapted from OralPatho.

Original source:
    external/oralpatho/src/models/mil_models_multiclass.py

Adaptations:
  - Removed hardcoded ``torch.cuda.init()`` / ``.cuda()`` calls.
  - Made the module device-agnostic (CPU/CUDA/MPS).
  - Kept the exact architecture: gated attention -> softmax -> Top-K -> mean pool -> classifier.
  - Added ``FocalLoss`` because the reference training recipe uses it.

License: MIT (see external/oralpatho/LICENSE).
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class AttentionTopK(nn.Module):
    """
    Gated-attention MIL head with Top-K patch selection.

    This matches the Stage 2 grading model from the OralPatho paper:
    WD / MD / PD classification from a bag of patch embeddings.

    Args:
        L: Patch embedding dimension (paper uses 512 from ResNet50).
        D: Attention hidden dimension (paper uses 128).
        K: Number of attention vectors (paper uses 1).
        num_classes: Number of output classes (3 for WD/MD/PD).
        top_k: Number of highest-attention patches to keep for pooling.
        dropout: Dropout applied after the attention weights.
    """

    def __init__(
        self,
        L: int = 512,
        D: int = 128,
        K: int = 1,
        num_classes: int = 3,
        top_k: int = 70,
        dropout: float = 0.3,
    ):
        super().__init__()
        self.top_k = top_k

        # Gated attention mechanism.
        self.attention_V = nn.Linear(L, D)
        self.attention_U = nn.Linear(L, D)
        self.attention_weights = nn.Linear(D, K)

        self.attention_dropout = nn.Dropout(dropout)

        # Classification head (matches the repo exactly).
        self.classifier = nn.Sequential(
            nn.Linear(L, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, num_classes),
        )

        self._init_weights()

    def _init_weights(self) -> None:
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.kaiming_uniform_(m.weight, nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(
        self, x: torch.Tensor, mask: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Args:
            x: Patch embeddings of shape ``(B, N, L)``.
            mask: Binary mask of shape ``(B, N)`` where 1 marks valid patches.

        Returns:
            ``(Y_prob, Y_hat, A)``:
            - Y_prob: classifier logits, shape ``(B, num_classes)``.
            - Y_hat: predicted class indices, shape ``(B,)``.
            - A: attention weights over patches, shape ``(B, N)``.
        """
        A_V = torch.tanh(self.attention_V(x))  # (B, N, D)
        A_U = torch.sigmoid(self.attention_U(x))  # (B, N, D)
        A = self.attention_weights(A_V * A_U)  # (B, N, K)
        A = torch.softmax(A, dim=1).squeeze(-1)  # (B, N)

        if mask is not None:
            A = A * mask
            A = A / (A.sum(dim=1, keepdim=True) + 1e-8)

        A = self.attention_dropout(A)

        # Safe Top-K selection: do not request more patches than exist.
        k = min(self.top_k, x.size(1))
        topk_vals, topk_idxs = torch.topk(A, k, dim=1)  # (B, k)
        topk_features = torch.gather(
            x,
            dim=1,
            index=topk_idxs.unsqueeze(-1).expand(-1, -1, x.size(-1)),
        )  # (B, k, L)

        pooled = topk_features.mean(dim=1)  # (B, L)
        Y_prob = self.classifier(pooled)  # (B, num_classes)
        Y_hat = torch.argmax(Y_prob, dim=1)

        return Y_prob, Y_hat, A

    def calculate_objective(
        self,
        x: torch.Tensor,
        y: torch.Tensor,
        mask: torch.Tensor | None = None,
        loss_fn: nn.Module | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """Helper used by the reference training loop."""
        if loss_fn is None:
            raise ValueError("loss_fn is required for calculate_objective")
        y = y.long()
        Y_prob, _, _ = self.forward(x, mask=mask)
        loss = loss_fn(Y_prob, y)
        return loss, Y_prob, y


class FocalLoss(nn.Module):
    """
    Focal loss used by the OralPatho multiclass training recipe.

    Reference:
        external/oralpatho/src/training/multiclass/train_multiclass.py
    """

    def __init__(self, gamma: float = 2.0, weight: torch.Tensor | None = None):
        super().__init__()
        self.gamma = gamma
        self.register_buffer("weight", weight)

    def forward(self, input: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        log_prob = F.log_softmax(input, dim=-1)
        prob = torch.exp(log_prob)
        focal = (1 - prob) ** self.gamma
        return F.nll_loss(focal * log_prob, target, weight=self.weight)
