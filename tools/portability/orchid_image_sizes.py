"""Read the pixel size of every ORCHID image without downloading the images.

  python tools/portability/orchid_image_sizes.py [threads, default 8]

Each PNG states its width and height in its first 24 bytes. The archive on Kaggle is a zip, so those bytes can
be fetched with one small range request per file. The result shows which camera (image size) each class and
each case was photographed with. Writes work/portability/lists/orchid_sizes.json; rerun to continue.
"""
from __future__ import annotations

import json
import struct
import sys
import threading
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from remotezip import RemoteZip

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, ORCHID_KAGGLE  # noqa: E402

OUT = LISTS / "orchid_sizes.json"
CLASSES = ("normal", "osmf", "wdoscc", "mdoscc", "pdoscc")


def signed_url() -> str:
    token = (Path.home() / ".kaggle" / "access_token").read_text().strip()
    r = requests.get(f"https://www.kaggle.com/api/v1/datasets/download/{ORCHID_KAGGLE}",
                     headers={"Authorization": f"Bearer {token}"}, allow_redirects=False, timeout=60)
    r.raise_for_status()
    return r.headers["Location"]


def png_size(session: requests.Session, url: str, info) -> tuple[int, int] | None:
    """Width and height from the first bytes of one zip member."""
    start = info.header_offset
    r = session.get(url, headers={"Range": f"bytes={start}-{start + 600}"}, timeout=60)
    r.raise_for_status()
    b = r.content
    if b[:4] != b"PK\x03\x04":
        return None
    name_len, extra_len = struct.unpack("<HH", b[26:30])
    data = b[30 + name_len + extra_len:]
    if info.compress_type == 8:                                # deflate: inflate just the beginning
        data = zlib.decompressobj(-15).decompress(data, 64)
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def main() -> int:
    threads = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    done = json.loads(OUT.read_text()) if OUT.exists() else {}
    url = signed_url()
    with RemoteZip(url) as z:
        infos = [i for i in z.infolist() if i.filename.lower().endswith(".png")]
    todo = [i for i in infos if i.filename not in done]
    print(f"{len(infos)} images in the archive, {len(todo)} to read", flush=True)
    lock = threading.Lock()
    local = threading.local()

    def work(info) -> None:
        if not hasattr(local, "s"):
            local.s = requests.Session()
        for attempt in range(3):
            try:
                size = png_size(local.s, url, info)
                break
            except Exception:
                size = None
        with lock:
            done[info.filename] = list(size) if size else None
            if len(done) % 500 == 0:
                OUT.write_text(json.dumps(done))
                print(f"  {len(done)}/{len(infos)}", flush=True)

    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(work, todo))
    OUT.write_text(json.dumps(done))
    table: dict[str, Counter] = defaultdict(Counter)
    cases: dict[tuple[str, str], set] = defaultdict(set)
    for name, size in done.items():
        parts = [p.lower() for p in name.split("/")]
        cls = next((p for p in parts if p in CLASSES), "?")
        key = "unread" if not size else f"{size[0]}x{size[1]}"
        table[cls][key] += 1
        cases[(cls, key)].add(name.split("/")[-2])
    sizes = sorted({k for c in table.values() for k in c})
    print("\nimages per class and image size")
    print(f"{'class':8s}" + "".join(f"{s:>12s}" for s in sizes))
    for cls in CLASSES:
        print(f"{cls:8s}" + "".join(f"{table[cls][s]:12d}" for s in sizes))
    print("\ncase folders per class and image size")
    for cls in CLASSES:
        print(f"{cls:8s}" + "".join(f"{len(cases[(cls, s)]):12d}" for s in sizes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
