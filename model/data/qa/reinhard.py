"""
OralPath — Reinhard stain normalization.

Reference implementation constants are taken directly from:
    external/oralpatho/interface/display_attention_on_wsi.py

The OralPatho paper uses HistomicsTK's ``reinhard`` function with the following
target statistics derived from TCGA-A2-A3XS-DX1:

    mu    = [8.74108109, -0.12440419,  0.0444982]
    sigma = [0.6135447,   0.10989545,  0.0286032]

This module re-implements Reinhard normalization with OpenCV so we do not need
to install HistomicsTK on the remote training box.
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image

try:
    import cv2
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "Reinhard normalization requires OpenCV. Install with `pip install opencv-python`."
    ) from exc


# Target LAB statistics from the OralPatho reference implementation.
ORALPATHO_TARGET_MU = np.array([8.74108109, -0.12440419, 0.0444982])
ORALPATHO_TARGET_SIGMA = np.array([0.6135447, 0.10989545, 0.0286032])


class ReinhardNormalizer:
    """
    Reinhard color normalization in the CIE Lab color space.

    For each channel, the source image is standardized to the target mean and
    standard deviation:

        out = (src - src_mean) / src_std * target_std + target_mean

    Args:
        target_mu: Target Lab channel means. Defaults to the OralPatho reference.
        target_sigma: Target Lab channel standard deviations. Defaults to the OralPatho reference.
    """

    def __init__(
        self,
        target_mu: np.ndarray | None = None,
        target_sigma: np.ndarray | None = None,
    ):
        self.target_mu = (
            target_mu if target_mu is not None else ORALPATHO_TARGET_MU.copy()
        )
        self.target_sigma = (
            target_sigma if target_sigma is not None else ORALPATHO_TARGET_SIGMA.copy()
        )

    def _image_to_array(self, image: np.ndarray | Image.Image) -> np.ndarray:
        if isinstance(image, Image.Image):
            image = np.array(image.convert("RGB"))
        if image.dtype != np.uint8:
            image = np.clip(image, 0, 255).astype(np.uint8)
        return image

    def normalize(
        self, image: np.ndarray | Image.Image
    ) -> Image.Image:
        """Normalize a single RGB image to the target LAB statistics."""
        rgb = self._image_to_array(image)
        lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab).astype(np.float32)

        src_mu = lab.reshape(-1, 3).mean(axis=0)
        src_sigma = lab.reshape(-1, 3).std(axis=0)
        # Avoid division by zero on empty/flat channels.
        src_sigma = np.where(src_sigma == 0, 1.0, src_sigma)

        lab = (lab - src_mu) / src_sigma * self.target_sigma + self.target_mu
        lab = np.clip(lab, 0, 255).astype(np.uint8)

        rgb_out = cv2.cvtColor(lab, cv2.COLOR_Lab2RGB)
        return Image.fromarray(rgb_out)

    def __call__(self, image: np.ndarray | Image.Image) -> Image.Image:
        return self.normalize(image)

    def save(self, path: Path | str) -> None:
        """Save target statistics so normalization is reproducible."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, mu=self.target_mu, sigma=self.target_sigma)

    def load(self, path: Path | str) -> "ReinhardNormalizer":
        """Load previously saved target statistics."""
        path = Path(path)
        data = np.load(path)
        self.target_mu = np.array(data["mu"])
        self.target_sigma = np.array(data["sigma"])
        return self


def main() -> None:
    """Smoke test: normalize a single patch."""
    from model.data.preprocessing.dataset_loader import open_image_from_zip_path

    path = "zip://model/data/raw/train_new.zip!train/normal/o-0-00-10/o-0-00-10-085.png"
    img = open_image_from_zip_path(path)
    norm = ReinhardNormalizer()
    out = norm(img)
    print("Input size:", img.size, "Output size:", out.size)


if __name__ == "__main__":
    main()
