"""Download chosen files out of a remote zip archive, many at once.

One connection to Kaggle or Zenodo is slow from this network (about 1 MB/s) but connections add up (about
6 MB/s with 24), so each file is fetched with its own range request on its own connection. Every file is
checked against the checksum stored in the archive, and written only when complete, so a run can be stopped
and repeated at any time.

  python tools/portability/fetch_parallel.py rahman            # all 1,224 Rahman images (3.1 GB)
  python tools/portability/fetch_parallel.py ocdc              # OCDC patches and their tumour masks (0.7 GB)
  python tools/portability/fetch_parallel.py ndb               # all 237 NDB-UFES images and their metadata (1.7 GB)
  python tools/portability/fetch_parallel.py alexandria        # Alexandria from a Kaggle copy, matched to Mendeley's listing by checksum (0.7 GB)
  python tools/portability/fetch_parallel.py sinai             # SinaiU-OMP from its Kaggle copy, checked against Mendeley's checksums (0.6 GB)
  python tools/portability/fetch_parallel.py dolchid           # DOLCHID's 262 microscope pictures out of its 42.6 GB archive on Figshare (1.2 GB)
"""
from __future__ import annotations

import struct
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

import requests
from remotezip import RemoteZip

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import ALEXANDRIA, ALEXANDRIA_KAGGLE, ALEXANDRIA_MENDELEY, DOLCHID, DOLCHID_URL, LISTS, NDB_UFES, NDB_UFES_KAGGLE, OCDC, OCDC_KAGGLE, RAHMAN, RAHMAN_KAGGLE, SINAI, SINAI_KAGGLE, SINAI_MENDELEY  # noqa: E402

MULTI_OSCC_URL = "https://zenodo.org/api/records/16842637/files/Multi-OSCCPI-Dataset.zip/content"


def kaggle_url(dataset: str) -> str:
    """A temporary direct link to a Kaggle dataset's archive."""
    token = (Path.home() / ".kaggle" / "access_token").read_text().strip()
    r = requests.get(f"https://www.kaggle.com/api/v1/datasets/download/{dataset}",
                     headers={"Authorization": f"Bearer {token}"}, allow_redirects=False, timeout=60)
    r.raise_for_status()
    return r.headers["Location"]


class RemoteArchive:
    def __init__(self, get_url: Callable[[], str]):
        self._get_url = get_url
        self._lock = threading.Lock()
        self._local = threading.local()
        self.url = get_url()
        with RemoteZip(self.url) as z:
            self.infos = {i.filename: i for i in z.infolist() if not i.is_dir()}

    def _refresh(self, old: str) -> None:
        with self._lock:
            if self.url == old:                       # another thread may already have renewed it
                self.url = self._get_url()

    def read(self, name: str) -> bytes:
        info = self.infos[name]
        if not hasattr(self._local, "session"):
            self._local.session = requests.Session()
        start = info.header_offset
        end = start + 30 + len(info.filename.encode()) + 1024 + info.compress_size      # a little past the data
        last = None
        for attempt in range(5):
            url = self.url
            try:
                r = self._local.session.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=180)
                if r.status_code in (400, 401, 403):  # the temporary link has expired
                    self._refresh(url)
                    continue
                r.raise_for_status()
                b = r.content
                if b[:4] != b"PK\x03\x04":
                    raise ValueError("not a zip entry")
                name_len, extra_len = struct.unpack("<HH", b[26:30])
                data = b[30 + name_len + extra_len:30 + name_len + extra_len + info.compress_size]
                if info.compress_type == 8:
                    data = zlib.decompress(data, -15)
                elif info.compress_type != 0:
                    raise ValueError(f"unsupported compression {info.compress_type}")
                if zlib.crc32(data) != info.CRC:
                    raise ValueError("checksum mismatch")
                return data
            except Exception as exc:
                last = exc
                time.sleep(2 + 3 * attempt)
        raise RuntimeError(f"{name}: {last}")

    def fetch_many(self, names: list[str], dest: Path, threads: int = 16, label: str = "") -> list[str]:
        """Fetch `names` into `dest` (keeping their folders). Returns the names that could not be fetched."""
        todo = [n for n in names if not ((dest / n).exists() and (dest / n).stat().st_size == self.infos[n].file_size)]
        failed: list[str] = []
        done = [0, 0]
        t0 = time.time()

        def work(name: str) -> None:
            try:
                data = self.read(name)
                out = dest / name
                out.parent.mkdir(parents=True, exist_ok=True)
                tmp = out.with_name(out.name + ".part")
                tmp.write_bytes(data)
                tmp.replace(out)
                size = len(data)
            except Exception as exc:
                failed.append(name)
                size = 0
                print(f"  failed: {exc}", flush=True)
            with self._lock:
                done[0] += 1
                done[1] += size
                if done[0] % 100 == 0 or done[0] == len(todo):
                    dt = time.time() - t0
                    print(f"  {label} {done[0]}/{len(todo)} files, {done[1] / 1e9:.2f} GB, {done[1] / dt / 1e6:.1f} MB/s", flush=True)

        with ThreadPoolExecutor(threads) as pool:
            list(pool.map(work, todo))
        return failed


def mendeley_listing(dataset: str, version: int = 1) -> list[dict]:
    """Every file of a public Mendeley Data dataset: folder, name, size, link and SHA-256."""
    head = {"Accept": "application/json", "User-Agent": "python-requests"}
    base = f"https://data.mendeley.com/public-api/datasets/{dataset}"
    folders = requests.get(f"{base}/folders/{version}", headers=head, timeout=120).json()
    by_id = {f["id"]: f for f in folders}

    def full(f: dict) -> str:
        parts = [f["name"]]
        while f.get("parent_id") in by_id:
            f = by_id[f["parent_id"]]
            parts.append(f["name"])
        return "/".join(reversed(parts))

    out = []
    for f in folders:
        files = requests.get(f"{base}/files", params={"folder_id": f["id"], "version": version}, headers=head, timeout=120).json()
        out += [{"folder": full(f), "name": x["filename"], "size": x.get("size"), "url": x["content_details"]["download_url"],
                 "sha256": x["content_details"].get("sha256_hash")} for x in files]
    return out


def check_mendeley(dataset: str, dest: Path) -> int:
    """Compare the files in `dest` with the dataset's public listing (name, size, SHA-256).

    Mendeley Data refuses scripted downloads of the files themselves, so the images have to be downloaded in a
    browser ("Download All" on the dataset page) and unpacked into `dest`. This only checks the result.
    """
    import hashlib
    import json
    listing = mendeley_listing(dataset)
    (LISTS / f"mendeley_{dataset}_files.json").write_text(json.dumps(listing))
    local = {p.name: p for p in dest.rglob("*") if p.is_file()}
    ok = bad = missing = 0
    for x in listing:
        p = local.get(x["name"]) if (dest / x["folder"] / x["name"]).exists() is False else dest / x["folder"] / x["name"]
        if p is None:
            missing += 1
        elif x.get("sha256") and hashlib.sha256(p.read_bytes()).hexdigest() != x["sha256"]:
            bad += 1
        else:
            ok += 1
    print(f"{dataset}: {len(listing)} files listed ({sum(x['size'] for x in listing) / 1e9:.2f} GB); in {dest}: {ok} correct, {bad} different, {missing} missing")
    if missing:
        print(f"Download it in a browser from https://data.mendeley.com/datasets/{dataset}/1 and unpack it into {dest}")
    return 1 if (bad or missing) else 0


def fetch_by_checksum(kaggle: str, folder: str, dataset: str, dest: Path) -> None:
    """Fetch a Mendeley dataset from a Kaggle copy that uses other folder names: every file under `folder` is read,
    matched to Mendeley's listing by its SHA-256 and saved under Mendeley's own folder and name. A file whose
    checksum is not in the listing is not kept."""
    import hashlib
    by_sha: dict[str, list[dict]] = {}
    for x in mendeley_listing(dataset):
        by_sha.setdefault(x["sha256"], []).append(x)
    have = {s for s, xs in by_sha.items() if all((dest / x["folder"] / x["name"]).exists() and (dest / x["folder"] / x["name"]).stat().st_size == x["size"] for x in xs)}
    if len(have) == len(by_sha):
        return
    sizes_wanted = {xs[0]["size"] for s, xs in by_sha.items() if s not in have}
    arc = RemoteArchive(lambda: kaggle_url(kaggle))
    names = sorted(n for n in arc.infos if folder in n and "audit" not in n and arc.infos[n].file_size in sizes_wanted)
    print(f"{dataset}: {len(by_sha) - len(have)} files wanted, {len(names)} candidates in the Kaggle copy, {sum(arc.infos[n].file_size for n in names) / 1e9:.2f} GB", flush=True)
    count = {"kept": 0, "unknown": 0, "failed": 0}
    lock = threading.Lock()

    def work(n: str) -> None:
        try:
            data = arc.read(n)
        except Exception as exc:
            print(f"  failed: {exc}", flush=True)
            with lock:
                count["failed"] += 1
            return
        xs = by_sha.get(hashlib.sha256(data).hexdigest())
        if xs:
            for x in xs:
                out = dest / x["folder"] / x["name"]
                out.parent.mkdir(parents=True, exist_ok=True)
                tmp = out.with_name(out.name + ".part")
                tmp.write_bytes(data)
                tmp.replace(out)
        with lock:
            count["kept" if xs else "unknown"] += 1
            done = sum(count.values())
            if done % 200 == 0 or done == len(names):
                print(f"  {done}/{len(names)} read: {count}", flush=True)

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(work, names))


def main() -> int:
    what = sys.argv[1] if len(sys.argv) > 1 else "rahman"
    if what == "alexandria":
        fetch_by_checksum(ALEXANDRIA_KAGGLE, "Alexandria OSCC/", ALEXANDRIA_MENDELEY, ALEXANDRIA)
        return check_mendeley(ALEXANDRIA_MENDELEY, ALEXANDRIA)
    if what == "sinai":
        # The Kaggle copy keeps Mendeley's folders under one more folder. That outer folder is dropped here, so the
        # pictures land where the checksum check and stream_features.py expect them.
        arc = RemoteArchive(lambda: kaggle_url(SINAI_KAGGLE))
        cut = "SinaiU-OMP Dataset/"
        arc.infos = {n[n.index(cut):]: i for n, i in arc.infos.items() if cut in n}
        print(f"SinaiU-OMP: {len(arc.infos)} files, {sum(i.file_size for i in arc.infos.values()) / 1e9:.2f} GB", flush=True)
        failed = arc.fetch_many(sorted(arc.infos), SINAI, threads=12, label="sinai")
        print("failed:", len(failed))
        return 1 if failed else check_mendeley(SINAI_MENDELEY, SINAI)
    if what == "dolchid":
        # One archive holds a CBCT scan and a microscope picture per patient; only the pictures are fetched (each
        # is checked against the checksum the archive stores for it).
        arc = RemoteArchive(lambda: DOLCHID_URL)
        names = sorted(n for n in arc.infos if "hist_image" in n.lower() and n.lower().endswith((".png", ".jpg", ".jpeg")))
        print(f"DOLCHID: {len(names)} pictures, {sum(arc.infos[n].file_size for n in names) / 1e9:.2f} GB", flush=True)
        failed = arc.fetch_many(names, DOLCHID, threads=10, label="dolchid")
        print("failed:", len(failed))
        return 1 if failed else 0
    if what == "ocdc":
        arc = RemoteArchive(lambda: kaggle_url(OCDC_KAGGLE))
        names = sorted(n for n in arc.infos if "/01-original/" in n or "/02-mask/" in n)
        print(f"OCDC: {len(names)} files, {sum(arc.infos[n].file_size for n in names) / 1e9:.2f} GB", flush=True)
        failed = arc.fetch_many(names, OCDC, threads=16, label="ocdc")
        print("failed:", len(failed))
        return 1 if failed else 0
    if what == "ndb":
        arc = RemoteArchive(lambda: kaggle_url(NDB_UFES_KAGGLE))
        names = sorted(arc.infos)
        if len(sys.argv) > 2 and sys.argv[2] == "coarse":       # only the low-magnification pictures (and the metadata)
            import json
            from paths import OUT
            table = json.loads((OUT / "scale_table_v2.json").read_text())["ndb_2048x1536"]["per_image"]
            names = [n for n in names if not n.lower().endswith(".png") or table.get(n, 0) >= 0.4]
        print(f"NDB-UFES: {len(names)} files, {sum(arc.infos[n].file_size for n in names) / 1e9:.2f} GB", flush=True)
        failed = arc.fetch_many(names, NDB_UFES, threads=12, label="ndb")
        print("failed:", len(failed))
        return 1 if failed else 0
    if what != "rahman":
        print(__doc__)
        return 2
    arc = RemoteArchive(lambda: kaggle_url(RAHMAN_KAGGLE))
    names = sorted(n for n in arc.infos if n.lower().endswith(".jpg") and (len(sys.argv) < 3 or sys.argv[2] in n))
    print(f"Rahman: {len(names)} images, {sum(arc.infos[n].file_size for n in names) / 1e9:.2f} GB", flush=True)
    failed = arc.fetch_many(names, RAHMAN, threads=16, label="rahman")
    print("failed:", len(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
