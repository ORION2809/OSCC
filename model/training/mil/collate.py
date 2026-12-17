"""
OralPath — MIL collate function.

Adapted from:
    external/oralpatho/src/utils/collate_fn.py

Packs variable-length bags of patch embeddings into a single padded tensor
and returns a binary mask indicating which patches are real vs padding.
"""

from __future__ import annotations

import numpy as np
import torch


def tumor_pad_collate_fn(
    batch: list[tuple[torch.Tensor, torch.Tensor, str]],
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, tuple[str, ...]]:
    """
    Collate a batch of bags for MIL training.

    Args:
        batch: List of ``(embeddings, label, case_id)`` tuples.
            ``embeddings`` has shape ``(N, L)`` where ``N`` varies per case.

    Returns:
        ``(padded_bags, labels, mask, case_ids)``:
        - padded_bags: ``(B, N_max, L)`` padded with ``-inf``.
        - labels: ``(B,)`` long tensor.
        - mask: ``(B, N_max)`` float tensor (1 for valid patches, 0 for padding).
        - case_ids: tuple of case identifiers.
    """
    # Sort by bag size descending (convenient for RNN-style processing).
    batch.sort(key=lambda x: x[0].shape[0], reverse=True)

    bags, labels, case_ids = zip(*batch)

    padded_bags = torch.nn.utils.rnn.pad_sequence(
        bags, batch_first=True, padding_value=-np.inf
    )
    labels = torch.stack(labels)

    # A patch is valid if none of its embedding dimensions are the pad value.
    mask = (padded_bags != -np.inf).any(dim=-1).float()

    return padded_bags, labels, mask, case_ids
