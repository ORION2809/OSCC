"""Read tiles of any tiled pyramidal TIFF over the network by byte-range requests (a generalisation of remote_slide.py).

remote_slide.py reads Aperio SVS files from the Genomic Data Commons. This module takes any address that answers range
requests, optional request headers, and an optional function that renews an address that has expired (signed download links
do). It finds the pyramid levels, the scale in microns per pixel (from an Aperio or OME description, else from the TIFF
resolution tags), an overview picture, and returns any square of any level stitched from the TIFF tiles that cover it.
"""
from __future__ import annotations

import re
import time
from typing import Callable

import numpy as np
import requests
import tifffile
from PIL import Image

from remote_slide import HttpFile


class RangeFile(HttpFile):
    """HttpFile with request headers and an address that can be renewed when the server starts refusing it."""

    def __init__(self, url: str, size: int, headers: dict | None = None, renew: Callable[[], str] | None = None, **kw):
        super().__init__(url, size, **kw)
        self.headers, self.renew = dict(headers or {}), renew

    def _get(self, start: int, end: int) -> bytes:
        for attempt in range(5):
            try:
                r = self.session.get(self.url, headers={**self.headers, "Range": f"bytes={start}-{end}"}, timeout=120)
                if r.status_code in (200, 206):
                    self.fetched += len(r.content)
                    return r.content
                if r.status_code in (400, 401, 403) and self.renew is not None:
                    self.url = self.renew()
                    continue
            except requests.RequestException:
                pass
            time.sleep(1 + 2 * attempt)
        raise OSError(f"range {start}-{end} failed")


def scale_of(page) -> float | None:
    """Microns per pixel of a TIFF page, or None when the file does not say."""
    desc = page.description or ""
    for pattern in (r"MPP\s*=\s*([0-9.]+)", r'PhysicalSizeX="([0-9.eE+-]+)"', r'"?mpp"?\s*[:=]\s*"?([0-9.]+)'):
        m = re.search(pattern, desc)
        if m and 0.05 < float(m.group(1)) < 5:
            return float(m.group(1))
    tags = page.tags
    if "XResolution" in tags and "ResolutionUnit" in tags:
        num, den = tags["XResolution"].value
        unit = int(tags["ResolutionUnit"].value)
        if num and den and unit in (2, 3):
            per_unit = num / den                                  # pixels per inch (2) or per centimetre (3)
            mpp = (25400.0 if unit == 2 else 10000.0) / per_unit
            if 0.05 < mpp < 5:
                return float(mpp)
    return None


class TiffSlide:
    def __init__(self, fh: HttpFile, name: str = "slide.tiff"):
        self.fh = fh
        self.tif = tifffile.TiffFile(fh, name=name)
        series = self.tif.series[0]
        pages = [lvl.pages[0] for lvl in getattr(series, "levels", [series])]
        base = pages[0]
        ratio = base.imagewidth / base.imagelength
        if len(pages) < 2:                                        # a pyramid stored as plain pages one after another
            pages = [p for p in self.tif.pages if p.is_tiled and abs(p.imagewidth / p.imagelength / ratio - 1) < 0.03]
        self.levels = sorted({p.imagewidth: p for p in pages if p.is_tiled}.values(), key=lambda p: -p.imagewidth) or [base]
        self.width, self.height = self.levels[0].imagewidth, self.levels[0].imagelength
        self.mpp = scale_of(self.levels[0])

    def level_mpp(self, page) -> float:
        return self.mpp * self.width / page.imagewidth

    def level_for(self, um_per_px: float):
        """The coarsest stored level that is still at least as fine as the wanted scale (the finest if none is)."""
        best = self.levels[0]
        for p in self.levels:
            if self.level_mpp(p) <= um_per_px * 1.02 and p.imagewidth < best.imagewidth:
                best = p
        return best

    def _tile(self, page, idx: int) -> np.ndarray | None:
        if idx >= len(page.dataoffsets) or page.databytecounts[idx] == 0:
            return None
        self.fh.seek(page.dataoffsets[idx])
        data = self.fh.read(page.databytecounts[idx])
        tile = np.squeeze(page.decode(data, idx, jpegtables=page.jpegtables)[0])
        if tile.ndim == 2:
            tile = np.stack([tile] * 3, axis=2)
        return tile[..., :3]

    def square(self, page, x0: int, y0: int, side: int) -> Image.Image:
        """The `side`-pixel square of `page` with its top-left corner at (x0, y0), stitched from the TIFF tiles that cover it."""
        tw, th = page.tilewidth, page.tilelength
        across = (page.imagewidth + tw - 1) // tw
        tx0, ty0, tx1, ty1 = x0 // tw, y0 // th, (x0 + side - 1) // tw, (y0 + side - 1) // th
        canvas = np.full(((ty1 - ty0 + 1) * th, (tx1 - tx0 + 1) * tw, 3), 255, np.uint8)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                tile = self._tile(page, ty * across + tx)
                if tile is not None:
                    canvas[(ty - ty0) * th:(ty - ty0) * th + tile.shape[0], (tx - tx0) * tw:(tx - tx0) * tw + tile.shape[1]] = tile
        return Image.fromarray(canvas[y0 - ty0 * th:y0 - ty0 * th + side, x0 - tx0 * tw:x0 - tx0 * tw + side])

    def overview(self, longest: int = 1024) -> Image.Image:
        """The whole slide, small: the coarsest level, read whole if it is small enough, else thinned to every n-th tile row and column."""
        page = self.levels[-1]
        if max(page.imagewidth, page.imagelength) > 6000:
            raise ValueError(f"the coarsest level is {page.imagewidth} x {page.imagelength}: too large for an overview")
        img = self.square(page, 0, 0, max(page.imagewidth, page.imagelength)).crop((0, 0, page.imagewidth, page.imagelength))
        img.thumbnail((longest, longest), Image.BILINEAR)
        return img

    def close(self) -> None:
        self.fh.session.close()
