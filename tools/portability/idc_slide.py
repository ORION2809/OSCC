"""Read a few tiles of a whole-slide scan held as DICOM in the Imaging Data Commons, without downloading the slide.

The Commons keeps every slide as a handful of DICOM files in a public bucket (one file per zoom level). The
full-resolution file is 50 to 400 MB: thousands of 240-pixel JPEG tiles ("frames") one after the other. These
files carry no table of where each frame starts, so a frame cannot be looked up by its position on the slide.
What can be done with a few small byte-range requests:
  - read the header (scale in microns per pixel, tile size, number of frames, where the pixel data start)
  - jump to a random byte of the pixel data, find the next frame boundary there and read that frame whole
A frame boundary is the 4-byte item tag FE FF 00 E0, a 4-byte length, then a JPEG that starts FF D8 and is
followed, `length` bytes on, by the next item tag: checked before a frame is accepted.

A random byte falls in a large frame more often than in a small one, and frames of empty glass are small, so
most probes land on tissue; the frame taken is the fifth after the one hit, which loosens the tie between a
frame's size and its chance of being picked. Where a frame sits on the slide stays unknown; it is not needed.
"""
from __future__ import annotations

import io
import re
import struct

import numpy as np
import requests
from PIL import Image

BUCKET = "https://idc-open-data.s3.amazonaws.com/"
ITEM, END = b"\xfe\xff\x00\xe0", b"\xfe\xff\xdd\xe0"


def series_files(series_uuid: str, session: requests.Session | None = None) -> list[tuple[str, int]]:
    """(key, size in bytes) of every file of one series, largest first."""
    r = (session or requests).get(BUCKET, params={"list-type": "2", "prefix": f"{series_uuid}/"}, timeout=60)
    r.raise_for_status()
    files = [(k, int(s)) for k, s in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", r.text)]
    return sorted(files, key=lambda f: -f[1])


class IdcSlide:
    def __init__(self, series_uuid: str):
        import pydicom
        self.session = requests.Session()
        self.fetched = 0
        self.key, self.size = series_files(series_uuid, self.session)[0]           # the full-resolution level is the largest file
        for n in (400_000, 2_000_000, 12_000_000):                 # some headers are long: read more until it parses
            head = self._get(0, n)
            fp = io.BytesIO(head)
            try:
                ds = pydicom.dcmread(fp, stop_before_pixels=True)
                pos = fp.tell()
                if len(head) >= pos + 20:
                    break
            except Exception:
                if n == 12_000_000:
                    raise
        if head[pos:pos + 4] != b"\xe0\x7f\x10\x00" or head[pos + 8:pos + 12] != b"\xff\xff\xff\xff":
            raise ValueError("pixel data not found where the header ends, or not stored as separate frames")
        table = struct.unpack("<I", head[pos + 16:pos + 20])[0]                      # length of the (here empty) offset table
        self.data_start = pos + 20 + table
        self.frames = int(ds.NumberOfFrames)
        self.tile = (int(ds.Columns), int(ds.Rows))
        self.width, self.height = int(ds.TotalPixelMatrixColumns), int(ds.TotalPixelMatrixRows)
        self.mpp = float(ds.SharedFunctionalGroupsSequence[0].PixelMeasuresSequence[0].PixelSpacing[0]) * 1000.0
        self.photometric = str(ds.PhotometricInterpretation)
        self.patient, self.container = str(ds.get("PatientID", "")), str(ds.get("ContainerIdentifier", ""))
        self.mean_frame = (self.size - self.data_start) / self.frames

    def _get(self, start: int, end: int) -> bytes:
        end = min(end, self.size - 1)
        for _ in range(4):
            try:
                r = self.session.get(BUCKET + self.key, headers={"Range": f"bytes={start}-{end}"}, timeout=120)
                if r.status_code in (200, 206):
                    self.fetched += len(r.content)
                    return r.content
            except requests.RequestException:
                pass
        raise OSError(f"range {start}-{end} failed")

    def _decode(self, data: bytes) -> Image.Image:
        if self.photometric == "RGB":                              # the JPEG holds red, green, blue as they are, not luminance and colour
            import imagecodecs
            return Image.fromarray(imagecodecs.jpeg8_decode(data, colorspace="RGB", outcolorspace="RGB"))
        return Image.open(io.BytesIO(data)).convert("RGB")

    def frames_near(self, offset: int, skip: int = 5, want: int = 1) -> list[Image.Image]:
        """`want` consecutive frames, starting `skip` frames after the first frame boundary found from `offset` on."""
        span = int(self.mean_frame * (skip + want + 3)) + 65536
        buf = self._get(offset, offset + span)
        out: list[Image.Image] = []
        i = buf.find(ITEM)
        while i >= 0:
            if i + 12 <= len(buf):
                n = struct.unpack("<I", buf[i + 4:i + 8])[0]
                nxt = buf[i + 8 + n:i + 12 + n]
                if 100 < n < 4_000_000 and buf[i + 8:i + 10] == b"\xff\xd8" and (nxt in (ITEM, END) or len(nxt) < 4):
                    break                                          # a real frame boundary
            i = buf.find(ITEM, i + 1)
        seen = 0
        while i >= 0 and len(out) < want:
            if i + 8 > len(buf):
                buf += self._get(offset + len(buf), offset + len(buf) + 65536)
            if buf[i:i + 4] != ITEM:
                break                                              # the end of the pixel data
            n = struct.unpack("<I", buf[i + 4:i + 8])[0]
            if i + 12 + n > len(buf):
                buf += self._get(offset + len(buf), offset + i + 12 + n + int(self.mean_frame * 2))
                if i + 8 + n > len(buf):
                    break
            if seen >= skip:
                out.append(self._decode(buf[i + 8:i + 8 + n]))
            seen += 1
            i += 8 + n
        return out

    def random_frames(self, n: int, rng: np.random.Generator, keep, probes: int = 60, skip: int = 5) -> list[Image.Image]:
        """Up to `n` frames for which `keep(frame)` is true, from random places in the file."""
        out: list[Image.Image] = []
        last = self.size - int(self.mean_frame * 12) - 65536
        for _ in range(probes):
            if len(out) >= n or last <= self.data_start:
                break
            for f in self.frames_near(int(rng.integers(self.data_start, last)), skip=skip):
                if f.size == self.tile and keep(f):
                    out.append(f)
        return out

    def close(self) -> None:
        self.session.close()
