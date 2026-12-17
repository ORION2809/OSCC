"""
OralPath — WSI patch extraction for TCGA-OSCC / CPTAC-OSCC SVS files.

Implements the same recipe :mod:`external/oralpatho/interface/combined_wsi_patch_extractor_feature`
uses, but in our code style:

  * 256x256 patches at native level-0 with non-overlapping stride 256.
  * >= 75% tissue area via Canny edge + morphological close.
  * Reinhard normalisation (see :mod:`model.data.qa.reinhard`).
  * Patch images cached as PNG on disk so MIL embedding extraction can stream
    them later without re-loading the expensive whole-slide.

OpenSlide is the only required dependency for reading SVS. If OpenSlide native
binaries are not on the runtime path, the module falls back gracefully to a
clear error with installation instructions.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

import numpy as np
from PIL import Image

from model.data.qa.reinhard import ReinhardNormalizer


@dataclass
class PatchExtractionConfig:
    patch_size: int = 256
    stride: int = 256
    tissue_area_ratio_min: float = 0.75
    level: int = 0
    cache_patches: bool = True
    cache_format: str = "png"
    max_patches_per_slide: Optional[int] = 8192


def _ensure_openslide() -> "object":
    try:
        import openslide  # type: ignore
    except Exception as exc:
        hint = (
            "OpenSlide is required to extract patches from .svs files. "
            "On Lightning AI (Ubuntu) run: `apt-get install -y openslide-tools "
            "python3-openslide && pip install openslide-python`."
        )
        print(f"[WSI] OpenSlide import failed: {exc}\n[WSI] {hint}", file=sys.stderr, flush=True)
        raise
    return openslide


def _install_openslide_system() -> bool:
    if shutil.which("apt-get") is None:
        return False
    print("[WSI] Installing openslide system libraries via apt-get")
    cmds = [
        ["apt-get", "update", "-y"],
        ["apt-get", "install", "-y", "openslide-tools"],
    ]
    for cmd in cmds:
        rc = subprocess.run(cmd, check=False).returncode
        if rc != 0:
            print(f"[WSI] FAILED: {' '.join(cmd)} (rc={rc})")
            return False
    return True


def ensure_openslide_or_install() -> object:
    """Try OpenSlide import; if it fails attempt apt-get; import again."""
    try:
        return _ensure_openslide()
    except Exception:
        if _install_openslide_system():
            return _ensure_openslide()
        raise


# ---------------------------------------------------------------------------
# Tissue mask: Canny + morphological close (paper recipe)
# ---------------------------------------------------------------------------

def _tissue_mask(rgb: np.ndarray, ratio_min: float) -> np.ndarray:
    """Return a boolean HxW mask: True where Canny+close predicts tissue."""
    try:
        import cv2
    except ImportError as exc:  # pragma: no cover - tiny boot legibility only
        raise ImportError("OpenCV is required for WSI tissue masking: pip install opencv-python") from exc
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
    closed = (closed > 0).astype(np.uint8)
    # Filled area estimate via bitwise mask: tissue region local density.
    return closed


def _patch_is_tissue(rgb: np.ndarray, ratio_min: float) -> bool:
    mask = _tissue_mask(rgb, ratio_min)
    return float(mask.mean()) >= ratio_min


# ---------------------------------------------------------------------------
# Public extraction entry point
# ---------------------------------------------------------------------------

def extract_patches_from_slide(
    slide_path: Path,
    cache_dir: Path,
    config: Optional[PatchExtractionConfig] = None,
    normalizer: Optional[ReinhardNormalizer] = None,
) -> List[Path]:
    """Extract 256x256 tissue patches from a WSI at native level-0.

    Args:
        slide_path: Path to ``.svs`` / ``.tif`` / etc readable by OpenSlide.
        cache_dir: Where to write cached patches (one per slide). If the slide
            was already extracted (cache_dir contains >= 1 patch file with the
            expected prefix) and ``config.cache_patches`` is True, the existing
            cached patches are returned unchanged.
        config: Patch extraction parameters.
        normalizer: Optional Reinhard normalizer applied to every patch.

    Returns:
        Sorted list of patch file paths on disk for this slide.
    """
    config = config or PatchExtractionConfig()
    normalizer = normalizer or ReinhardNormalizer()
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    slide_path = Path(slide_path)
    prefix = slide_path.stem
    existing = sorted(cache_dir.glob(f"{prefix}__*.png"))
    if existing and config.cache_patches:
        return existing

    openslide = ensure_openslide_or_install()
    slide = openslide.OpenSlide(str(slide_path))
    try:
        width, height = slide.level_dimensions[config.level]
        downsample = slide.level_downsamples[config.level]
        step = config.stride
        size = config.patch_size

        coords: List[Tuple[int, int]] = []
        for y in range(0, max(1, height - size), step):
            for x in range(0, max(1, width - size), step):
                coords.append((x, y))

        if config.max_patches_per_slide is not None:
            rng = np.random.default_rng(42)
            if len(coords) > config.max_patches_per_slide:
                idx = rng.choice(len(coords), size=config.max_patches_per_slide, replace=False)
                coords = [coords[i] for i in sorted(idx.tolist())]

        out: List[Path] = []
        for x, y in coords:
            region = slide.read_region((int(x * downsample), int(y * downsample)), config.level, (size, size))
            rgb = np.array(region.convert("RGB"))
            if not _patch_is_tissue(rgb, config.tissue_area_ratio_min):
                continue
            rgb_norm = np.array(normalizer(rgb))
            patch_path = cache_dir / f"{prefix}__{x:07d}_{y:07d}.png"
            Image.fromarray(rgb_norm).save(patch_path, format=config.cache_format.upper(), optimize=False)
            out.append(patch_path)
        return out
    finally:
        try:
            slide.close()
        except Exception:
            pass


def list_cached_patches(cache_dir: Path, prefix: str) -> List[Path]:
    return sorted(Path(cache_dir).glob(f"{prefix}__*.png"))