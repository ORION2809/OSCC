"""
OralPath — Multiple-Instance Learning (MIL) module.

This package ports the MIL architecture from the OralPatho reference
implementation (MIT License, https://github.com/NishaChaudhary23/oralpatho)
into our training pipeline.
"""

from model.training.mil.collate import tumor_pad_collate_fn
from model.training.mil.dataset import EmbeddingBagDataset
from model.training.mil.mil_models import AttentionTopK, FocalLoss

__all__ = [
    "AttentionTopK",
    "FocalLoss",
    "EmbeddingBagDataset",
    "tumor_pad_collate_fn",
]
