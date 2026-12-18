"""Read small regions of a whole-slide scan over the network, without downloading the slide.

TCGA slides on the NCI Genomic Data Commons are 50 MB to 2 GB each, but the server answers byte-range
requests. An SVS slide is a tiled TIFF, so the file's index and just the tiles that cover a wanted region can
be fetched: a few megabytes per slide. The slide's stated scale (microns per pixel) comes from its header.
"""
from __future__ import annotations

import io
import re

import numpy as np
import requests
import tifffile
from PIL import Image

GDC_DATA = "https://api.gdc.cancer.gov/data/"


class HttpFile(io.RawIOBase):
    """A read-only, seekable file backed by HTTP range requests, with a small block cache."""

    def __init__(self, url: str, size: int, block: int = 1 << 17, max_blocks: int = 400):
        self.url, self.size, self.block, self.max_blocks = url, size, block, max_blocks
        self.pos = 0
        self.session = requests.Session()
        self.cache: dict[int, bytes] = {}
        self.fetched = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos

    def _get(self, start: int, end: int) -> bytes:
        for attempt in range(4):
            try:
                r = self.session.get(self.url, headers={"Range": f"bytes={start}-{end}"}, timeout=120)
                if r.status_code in (200, 206):
                    self.fetched += len(r.content)
                    return r.content
            except requests.RequestException:
                pass
        raise OSError(f"range {start}-{end} failed")

    def _blocks(self, first: int, last: int) -> None:
        missing = [b for b in range(first, last + 1) if b not in self.cache]
        while missing:                                           # fetch each run of adjacent missing blocks in one request
            run = [missing[0]]
            while len(run) < len(missing) and missing[len(run)] == run[-1] + 1:
                run.append(missing[len(run)])
            data = self._get(run[0] * self.block, min(self.size, (run[-1] + 1) * self.block) - 1)
            for i, b in enumerate(run):
                self.cache[b] = data[i * self.block:(i + 1) * self.block]
            missing = missing[len(run):]
        while len(self.cache) > self.max_blocks:
            self.cache.pop(next(iter(self.cache)))

    def read(self, n: int = -1) -> bytes:
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos))
        if n == 0:
            return b""
        first, last = self.pos // self.block, (self.pos + n - 1) // self.block
        self._blocks(first, last)
        buf = b"".join(self.cache[b] for b in range(first, last + 1))
        off = self.pos - first * self.block
        self.pos += n
        return buf[off:off + n]

    def readinto(self, b) -> int:
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


class RemoteSlide:
    def __init__(self, file_id: str, size: int):
        self.fh = HttpFile(GDC_DATA + file_id, size)
        self.tif = tifffile.TiffFile(self.fh, name="slide.svs")
        base = self.tif.pages[0]
        desc = base.description or ""
        m = re.search(r"MPP\s*=\s*([0-9.]+)", desc)
        a = re.search(r"AppMag\s*=\s*([0-9.]+)", desc)
        self.mpp = float(m.group(1)) if m else None
        self.app_mag = float(a.group(1)) if a else None
        self.width, self.height = base.imagewidth, base.imagelength
        ratio = self.width / self.height
        self.levels = sorted((p for p in self.tif.pages if p.is_tiled and abs(p.imagewidth / p.imagelength / ratio - 1) < 0.03),
                             key=lambda p: -p.imagewidth)

    def thumbnail(self) -> Image.Image:
        """The small overview picture stored in the slide: the untiled page shaped like the slide itself."""
        ratio = self.width / self.height
        cands = [p for p in self.tif.pages if not p.is_tiled]
        page = min(cands, key=lambda p: abs(p.imagewidth / p.imagelength / ratio - 1))
        return Image.fromarray(page.asarray())

    def level_for(self, um_per_px: float):
        """The coarsest stored level that is still at least as fine as the wanted scale."""
        best = self.levels[0]
        for p in self.levels:
            mpp = self.mpp * self.width / p.imagewidth
            if mpp <= um_per_px * 1.02 and p.imagewidth < best.imagewidth:
                best = p
        return best, self.mpp * self.width / best.imagewidth

    def region(self, cx: float, cy: float, um_per_px: float, out: int = 224) -> Image.Image | None:
        """An `out`-pixel square at `um_per_px`, centred on (cx, cy) given as fractions of the slide."""
        page, mpp = self.level_for(um_per_px)
        side = int(round(out * um_per_px / mpp))
        x0 = int(cx * page.imagewidth - side / 2)
        y0 = int(cy * page.imagelength - side / 2)
        x0 = max(0, min(x0, page.imagewidth - side))
        y0 = max(0, min(y0, page.imagelength - side))
        if side > min(page.imagewidth, page.imagelength):
            return None
        tw, th = page.tilewidth, page.tilelength
        across = (page.imagewidth + tw - 1) // tw
        canvas = np.full(((y0 + side - 1) // th * th + th - y0 // th * th, (x0 + side - 1) // tw * tw + tw - x0 // tw * tw, 3), 255, np.uint8)
        for ty in range(y0 // th, (y0 + side - 1) // th + 1):
            for tx in range(x0 // tw, (x0 + side - 1) // tw + 1):
                idx = ty * across + tx
                if idx >= len(page.dataoffsets) or page.databytecounts[idx] == 0:
                    continue
                self.fh.seek(page.dataoffsets[idx])
                data = self.fh.read(page.databytecounts[idx])
                tile = page.decode(data, idx, jpegtables=page.jpegtables)[0]
                tile = np.squeeze(tile)
                if tile.ndim == 2:
                    tile = np.stack([tile] * 3, axis=2)
                oy, ox = (ty - y0 // th) * th, (tx - x0 // tw) * tw
                canvas[oy:oy + tile.shape[0], ox:ox + tile.shape[1]] = tile[:th, :tw, :3]
        crop = canvas[y0 - y0 // th * th:y0 - y0 // th * th + side, x0 - x0 // tw * tw:x0 - x0 // tw * tw + side]
        img = Image.fromarray(crop)
        return img.resize((out, out), Image.LANCZOS if side > out else Image.BICUBIC)

    def close(self) -> None:
        self.tif.close()
        self.fh.session.close()


def tissue_points(thumb: Image.Image, n: int, rng, margin: float = 0.04) -> list[tuple[float, float]]:
    """Up to n random places (as fractions of the slide) that lie on stained tissue."""
    a = np.asarray(thumb.convert("RGB"), dtype=np.float32)
    od = -np.log10((a + 1.0) / 256.0).sum(axis=2)
    sat = a.max(axis=2) - a.min(axis=2)
    mask = (od > 0.35) & (sat > 18)                                # stained, and coloured (not pen marks or dust)
    ys, xs = np.nonzero(mask)
    if len(ys) < 50:
        return []
    h, w = mask.shape
    pts = []
    for i in rng.permutation(len(ys))[: n * 30]:
        x, y = xs[i] / w, ys[i] / h
        if margin < x < 1 - margin and margin < y < 1 - margin:
            y0, y1, x0, x1 = max(0, ys[i] - 3), ys[i] + 4, max(0, xs[i] - 3), xs[i] + 4
            if mask[y0:y1, x0:x1].mean() > 0.8:                    # well inside tissue
                pts.append((float(x), float(y)))
        if len(pts) >= n:
            break
    return pts
