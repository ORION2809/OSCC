"""Frozen pathology encoders, loaded the way their model cards say.

UNI must be built with LayerScale (init_values); loading it through transformers.AutoModel silently drops
those 48 tensors, which is what happened in every version 1 training run.
"""
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def load_uni(weights: Path) -> torch.nn.Module:
    model = timm.create_model("vit_large_patch16_224", img_size=224, patch_size=16, init_values=1e-5, num_classes=0, dynamic_img_size=True)
    state = torch.load(weights, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)          # strict: every tensor, LayerScale included, must load
    return model.eval().to(device())


class _ClassToken(torch.nn.Module):
    """Wraps a transformers vision model so that calling it returns the class-token feature."""

    def __init__(self, model: torch.nn.Module):
        super().__init__()
        self.model = model

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.model(pixel_values=x).last_hidden_state[:, 0]


def load_phikon_v2() -> torch.nn.Module:
    """Phikon-v2 (owkin/phikon-v2, ViT-L/16, open): the second encoder, to check that results do not hinge on UNI."""
    from transformers import AutoModel
    return _ClassToken(AutoModel.from_pretrained("owkin/phikon-v2")).eval().to(device())


def load(name: str) -> torch.nn.Module:
    if name == "uni":
        from paths import UNI_WEIGHTS
        return load_uni(UNI_WEIGHTS)
    if name == "phikon":
        return load_phikon_v2()
    raise ValueError(name)


def to_batch(tiles: list[Image.Image]) -> torch.Tensor:
    arr = np.stack([(np.asarray(t.convert("RGB").resize((224, 224), Image.BICUBIC), dtype=np.float32) / 255.0 - MEAN) / STD for t in tiles])
    return torch.from_numpy(arr).permute(0, 3, 1, 2)


@torch.no_grad()
def embed(model: torch.nn.Module, tiles: list[Image.Image], batch: int = 48) -> np.ndarray:
    dev = next(model.parameters()).device
    out = []
    for i in range(0, len(tiles), batch):
        out.append(model(to_batch(tiles[i:i + batch]).to(dev)).float().cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, 1024), dtype=np.float32)
