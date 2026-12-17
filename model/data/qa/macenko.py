"""
OralPath — Macenko Stain Normalization

Reference implementation of the Macenko method for H&E stain normalization.
This is the preprocessing step that was claimed in configs but never wired up.

Use:
    normalizer = MacenkoNormalizer()
    target = normalizer.fit(target_image)
    normalized = normalizer.transform(source_image)

For training/inference we pre-fit a reference on a representative subset and
reuse it. The reference is saved as a numpy archive so preprocessing is
reproducible across training and Android/export.

If Macenko is disabled (stain_norm != "macenko" in config), training falls back
to ImageNet normalization only. This lets us ablate the effect of stain norm.
"""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image


class MacenkoNormalizer:
    """Macenko H&E stain normalization."""

    def __init__(
        self,
        alpha: float = 1.0,
        beta: float = 0.15,
        reference_max_concentration: float = 1.0,
        reference_intensity: float = 240.0,
    ):
        self.alpha = alpha
        self.beta = beta
        self.reference_max_concentration = reference_max_concentration
        self.reference_intensity = reference_intensity
        self.stain_matrix: np.ndarray | None = None
        self.max_concentrations: np.ndarray | None = None

    @staticmethod
    def _rgb_to_od(image: np.ndarray) -> np.ndarray:
        """Convert RGB [0,255] to optical density."""
        image = image.astype(np.float32) + 1.0
        return -np.log(image / 255.0)

    @staticmethod
    def _od_to_rgb(od: np.ndarray) -> np.ndarray:
        """Convert optical density back to RGB [0,255]."""
        rgb = np.clip(np.exp(-od) * 255.0 - 1.0, 0, 255)
        return rgb.astype(np.uint8)

    @staticmethod
    def _get_stain_matrix(od: np.ndarray, alpha: float, beta: float) -> np.ndarray:
        """SVD-based stain matrix extraction."""
        # Remove transparent pixels.
        od_hat = od[(od > beta).any(axis=1), :]
        if od_hat.shape[0] < 2:
            raise ValueError("Not enough tissue pixels for Macenko normalization.")

        # SVD on OD.
        _, _, vh = np.linalg.svd(od_hat, full_matrices=False)
        vecs = vh[:2, :].T  # two strongest eigenvectors

        # Project onto the plane and find angle for H/E.
        t_hat = od_hat @ vecs
        phi = np.arctan2(t_hat[:, 1], t_hat[:, 0])

        min_phi, max_phi = np.percentile(phi, [alpha, 100 - alpha])

        v_min = vecs @ np.array([np.cos(min_phi), np.sin(min_phi)])
        v_max = vecs @ np.array([np.cos(max_phi), np.sin(max_phi)])

        # Heuristic: H is first vector, E is second.
        if v_min[0] > v_max[0]:
            stain_matrix = np.array([v_min, v_max])
        else:
            stain_matrix = np.array([v_max, v_min])
        return stain_matrix

    @staticmethod
    def _get_concentrations(od: np.ndarray, stain_matrix: np.ndarray) -> np.ndarray:
        """Least-squares estimate of stain concentrations."""
        return np.linalg.lstsq(stain_matrix.T, od.T, rcond=None)[0].T

    def fit(self, image: np.ndarray | Image.Image):
        """Fit reference stain matrix and max concentrations from an image."""
        if isinstance(image, Image.Image):
            image = np.array(image)
        od = self._rgb_to_od(image.reshape(-1, 3))
        self.stain_matrix = self._get_stain_matrix(od, self.alpha, self.beta)
        concentrations = self._get_concentrations(od, self.stain_matrix)
        self.max_concentrations = np.percentile(concentrations, 99, axis=0)
        if (self.max_concentrations == 0).any():
            self.max_concentrations[self.max_concentrations == 0] = 1.0
        return self

    def transform(self, image: np.ndarray | Image.Image) -> Image.Image:
        """Normalize a single image to the fitted reference."""
        if self.stain_matrix is None or self.max_concentrations is None:
            raise RuntimeError("MacenkoNormalizer must be fit before transform.")
        if isinstance(image, Image.Image):
            image = np.array(image)
        h, w, _ = image.shape
        od = self._rgb_to_od(image.reshape(-1, 3))
        concentrations = self._get_concentrations(od, self.stain_matrix)
        concentrations *= self.reference_max_concentration / self.max_concentrations

        # Rebuild OD with reference stain matrix and concentrations.
        od_out = concentrations @ self.stain_matrix
        rgb = self._od_to_rgb(od_out).reshape(h, w, 3)
        return Image.fromarray(rgb)

    def fit_transform(self, image: np.ndarray | Image.Image) -> Image.Image:
        return self.fit(image).transform(image)

    def save(self, path: Path | str):
        if self.stain_matrix is None or self.max_concentrations is None:
            raise RuntimeError("Cannot save an unfitted normalizer.")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            path,
            stain_matrix=self.stain_matrix,
            max_concentrations=self.max_concentrations,
            reference_max_concentration=self.reference_max_concentration,
            reference_intensity=self.reference_intensity,
            alpha=self.alpha,
            beta=self.beta,
        )

    def load(self, path: Path | str):
        path = Path(path)
        data = np.load(path)
        self.stain_matrix = data["stain_matrix"]
        self.max_concentrations = data["max_concentrations"]
        self.reference_max_concentration = float(data["reference_max_concentration"])
        self.reference_intensity = float(data["reference_intensity"])
        self.alpha = float(data["alpha"])
        self.beta = float(data["beta"])
        return self


def fit_macenko_reference(
    image_paths: list[str],
    output_path: Path | str,
    sample_size: int = 100,
    seed: int = 42,
) -> MacenkoNormalizer:
    """
    Fit a Macenko reference on a random subset of images.

    Args:
        image_paths: list of image paths (file or zip://).
        output_path: where to save the .npz reference.
        sample_size: number of images to use for fitting.
        seed: random seed.

    Returns:
        Fitted MacenkoNormalizer.
    """
    rng = np.random.default_rng(seed)
    selected = image_paths if len(image_paths) <= sample_size else rng.choice(image_paths, size=sample_size, replace=False).tolist()

    from model.data.preprocessing.dataset_loader import open_image_from_zip_path

    # Average the stain matrices and max concentrations across the subset.
    stain_matrices = []
    max_concs = []
    for path in selected:
        if path.startswith("zip://"):
            img = open_image_from_zip_path(path)
        else:
            img = Image.open(path).convert("RGB")
        norm = MacenkoNormalizer()
        try:
            norm.fit(np.array(img))
        except ValueError:
            continue
        stain_matrices.append(norm.stain_matrix)
        max_concs.append(norm.max_concentrations)

    if not stain_matrices:
        raise RuntimeError("Could not fit Macenko on any reference image.")

    ensemble = MacenkoNormalizer()
    ensemble.stain_matrix = np.median(np.stack(stain_matrices, axis=0), axis=0)
    ensemble.max_concentrations = np.median(np.stack(max_concs, axis=0), axis=0)
    ensemble.save(output_path)
    return ensemble


def main():
    # Smoke test: normalize a single patch.
    from model.data.preprocessing.dataset_loader import open_image_from_zip_path

    path = "zip://model/data/raw/train_new.zip!train/normal/o-0-00-10/o-0-00-10-085.png"
    img = open_image_from_zip_path(path)
    norm = MacenkoNormalizer()
    out = norm.fit_transform(img)
    print("Input size:", img.size, "Output size:", out.size)


if __name__ == "__main__":
    main()
