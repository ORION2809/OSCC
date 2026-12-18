"""Cut an image into 224-pixel tiles at a chosen physical scale.

`factor` is the resampling applied to the image before tiling (0.5 = shrink to half). A tile therefore covers
224 / factor pixels of the original. Tiles are cut from the original and resized once, which gives the same
result as resampling the whole image first and costs far less.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

TILE = 224


def tissue_fraction(tile: Image.Image) -> float:
    """Share of the tile that is stained tissue rather than empty glass (optical density above a small floor)."""
    a = np.asarray(tile.convert("RGB").resize((56, 56), Image.BILINEAR), dtype=np.float32)
    od = -np.log10((a + 1.0) / 256.0).sum(axis=2)
    return float((od > 0.25).mean())


def _positions(length: int, crop: int) -> list[int]:
    n = max(1, length // crop)
    if n == 1:
        return [max(0, (length - crop) // 2)]
    return [int(round(x)) for x in np.linspace(0, length - crop, n)]


def tiles_at_factor(img: Image.Image, factor: float, max_tiles: int = 16, min_tissue: float = 0.5, seed: int = 0) -> tuple[list[Image.Image], dict]:
    """Tiles of `img` after resampling by `factor`. Returns the tiles and a note on what was done."""
    img = img.convert("RGB")
    w, h = img.size
    crop = max(8, int(round(TILE / factor)))
    padded = False
    if crop > w or crop > h:                                   # the tile is larger than the image: mirror the edges
        arr = np.asarray(img)
        pw, ph = max(0, crop - w), max(0, crop - h)
        arr = np.pad(arr, ((ph // 2, ph - ph // 2), (pw // 2, pw - pw // 2), (0, 0)), mode="symmetric")
        img = Image.fromarray(arr)
        w, h = img.size
        padded = True
    boxes = [(x, y, x + crop, y + crop) for y in _positions(h, crop) for x in _positions(w, crop)]
    if len(boxes) > max_tiles:
        rng = np.random.default_rng(seed)
        boxes = [boxes[i] for i in sorted(rng.choice(len(boxes), size=max_tiles, replace=False))]
    resample = Image.LANCZOS if crop > TILE else Image.BICUBIC
    tiles = [img.crop(b).resize((TILE, TILE), resample) for b in boxes]
    fracs = [tissue_fraction(t) for t in tiles]
    keep = [t for t, f in zip(tiles, fracs) if f >= min_tissue]
    if not keep:                                               # nothing passes: keep the tile with the most tissue
        keep = [tiles[int(np.argmax(fracs))]]
    return keep, {"crop_px": crop, "cut": len(tiles), "kept": len(keep), "padded": padded}


def whole_image(img: Image.Image) -> Image.Image:
    """What most published pipelines do: squash the whole image to the network input size."""
    return img.convert("RGB").resize((TILE, TILE), Image.LANCZOS)
