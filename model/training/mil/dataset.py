"""
OralPath — MIL datasets.

The OralPatho repo stores all slide embeddings in a single HDF5 file. We prefer
one lightweight ``.pt`` file per case so that:

  - We can load only the cases in a given split (case-disjoint CV).
  - We avoid contention on one large HDF5 in distributed/remote training.
  - We can inspect individual cases quickly.

The expected ``.pt`` format is a dict with keys:
    {
        "case_id": str,
        "label": int or torch.Tensor,
        "embeddings": torch.Tensor of shape (N_patches, L),
        "coords": optional (N_patches, 2) tensor,
        "paths": optional list[str],
    }
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import torch
from torch.utils.data import Dataset


class EmbeddingBagDataset(Dataset):
    """
    Dataset for MIL training from precomputed per-case embedding files.

    Args:
        root: Directory containing ``{case_id}.pt`` files.
        split: Optional iterable of case IDs to include. If None, all files are used.
        label_map: Optional mapping from stored label values to target label values.
    """

    def __init__(
        self,
        root: Path | str,
        split: Iterable[str] | None = None,
        label_map: dict[int, int] | None = None,
    ):
        self.root = Path(root)
        self.label_map = label_map or {}
        allowed = set(split) if split is not None else None

        self.case_ids: list[str] = []
        self.embeddings: list[torch.Tensor] = []
        self.labels: list[torch.Tensor] = []

        for pt_path in sorted(self.root.glob("*.pt")):
            data = torch.load(pt_path, map_location="cpu", weights_only=False)
            case_id = data.get("case_id", pt_path.stem)

            if allowed is not None and case_id not in allowed:
                continue

            emb = data["embeddings"]
            if not isinstance(emb, torch.Tensor):
                emb = torch.from_numpy(emb)
            emb = emb.float()

            label = data["label"]
            if isinstance(label, torch.Tensor):
                label = int(label.item())
            label = self.label_map.get(label, label)

            self.case_ids.append(case_id)
            self.embeddings.append(emb)
            self.labels.append(torch.tensor(label, dtype=torch.long))

        if len(self.case_ids) == 0:
            raise ValueError(f"No cases found in {self.root}")

    def __len__(self) -> int:
        return len(self.case_ids)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, torch.Tensor, str]:
        return self.embeddings[index], self.labels[index], self.case_ids[index]
