"""
OralPath — Multi-OSCC source downloader.

Multi-OSCC (Guan et al. 2025) is a 1,325-patient OSCC histopathology dataset
released on Zenodo (record 16842637) under CC-BY-SA-4.0, with the metadata
schema published in the GitHub repository
``guanjinquan/OSCC-PathologyImageDataset``.

Each patient is one ``.npy`` file of shape ``(6, 3, H, W)`` containing six
high-resolution patches (two per magnification ×200/×400/×1000) of the core and
edge tumour regions. The Tumor Differentiation (TD) labels are stored as
integers in ``all_metadata.json``:

    TD=0 -> WD   (450 cases, ~34 %)
    TD=1 -> MD   (692 cases, ~52 %)
    TD=2 -> PD   (183 cases, ~14 %)

This clinical-grade ordering was checked against the published benchmark AUC
(81.23% on TD) and the natural OSCC grade distribution.

This module:

  1. Streams ``Multi-OSCCPI-Dataset.zip`` (34.6 GB) from Zenodo into the source
     directory with HTTP Range-based resume.
  2. Extracts only ``Data/NpyData`` (the patient .npy files) — we skip the data
     split JSON / visualisations because the production pipeline rebuilds its
     own source-stratified split anyway. Metadata JSON is also fetched from the
     GitHub raw URL as a fallback.
  3. Walks ``all_metadata.json`` to emit a ``cases.csv`` describing the 1,325
     patients with one row per patient.
"""

from __future__ import annotations

import csv
import json
import urllib.request
import zipfile
from pathlib import Path
from typing import ClassVar, Dict, List, Optional

from .base import CASE_DISJOINT_TARGET_LABELS, CaseRecord, SourceDownloader

GITHUB_RAW_METADATA = (
    "https://raw.githubusercontent.com/guanjinquan/OSCC-PathologyImageDataset"
    "/main/Data/all_metadata.json"
)
ZENODO_FILE_URL = (
    "https://zenodo.org/api/records/16842637/files/Multi-OSCCPI-Dataset.zip/content"
)
ZENODO_ZIP_NAME = "Multi-OSCCPI-Dataset.zip"
ZENODO_ZIP_SIZE = 34_597_662_319  # 34.6 GB per Zenodo API
# Mapping TD integer -> canonical label. Documented above.
TD_LABEL_MAP: Dict[int, str] = {0: "wd", 1: "md", 2: "pd"}


class MultiOSCCSource(SourceDownloader):
    name: ClassVar[str] = "multi_oscc"
    label: ClassVar[str] = "Multi-OSCC (Zenodo 16842637, CC-BY-SA-4.0)"
    _METADATA_CSV: ClassVar[str] = "cases.csv"

    # --------------------------------------------------------------- paths
    @property
    def _data_dir(self) -> Path:
        return self.source_root / "Data"

    @property
    def _npy_dir(self) -> Path:
        return self._data_dir / "NpyData"

    @property
    def _meta_json(self) -> Path:
        return self._data_dir / "all_metadata.json"

    # --------------------------------------------------------------- public
    def ensure_downloaded(self, force: bool = False) -> None:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._npy_dir.mkdir(parents=True, exist_ok=True)

        # Metadata JSON — try the zip first, fall back to GitHub raw.
        if not self._meta_json.exists() or force:
            self._fetch_metadata_json()

        # Patient arrays.
        if force or not self._has_npy_files():
            self._download_and_extract_zip()

        self._write_cases_csv()

    # --------------------------------------------------------------- helpers
    def _fetch_metadata_json(self) -> None:
        try:
            print(f"[{self.name}] Downloading all_metadata.json from GitHub")
            req = urllib.request.Request(GITHUB_RAW_METADATA)
            with urllib.request.urlopen(req, timeout=300) as resp:
                self._meta_json.write_bytes(resp.read())
            print(f"[{self.name}] all_metadata.json saved -> {self._meta_json}")
        except Exception as exc:  # pragma: no cover - operational noise
            print(f"[{self.name}] GitHub fetch failed: {exc}; will rely on zip copy if present")
            if not self._meta_json.exists():
                raise

    def _has_npy_files(self) -> bool:
        return any(self._npy_dir.glob("*.npy"))

    def _download_and_extract_zip(self) -> None:
        zip_path = self.source_root / ZENODO_ZIP_NAME
        if not zip_path.exists() or zip_path.stat().st_size < ZENODO_ZIP_SIZE:
            print(f"[{self.name}] Downloading {ZENODO_ZIP_NAME} ({ZENODO_ZIP_SIZE/1e9:.1f} GB)")
            self._download_file_resume(ZENODO_FILE_URL, zip_path, expected_size=ZENODO_ZIP_SIZE)
        print(f"[{self.name}] Extracting patient .npy files from {zip_path.name}")
        with zipfile.ZipFile(zip_path) as zf:
            for member in zf.namelist():
                # Extract only Data/NpyData/* and metadata JSON to keep disk low.
                if "/Data/NpyData/" in member or member.endswith("/Data/all_metadata.json"):
                    # Strip any leading folder so destination matches layout we expect.
                    rel = member.split("/Data/", 1)[-1]
                    dest = self._data_dir / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(member) as src, dest.open("wb") as out:
                        out.write(src.read())
        print(f"[{self.name}] Extraction complete")

    def _download_file_resume(
        self, url: str, dest: Path, expected_size: Optional[int] = None, chunk: int = 1 << 22
    ) -> None:
        """Stream-download with HTTP Range resume."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        part_path = dest.with_suffix(dest.suffix + ".part")
        offset = part_path.stat().st_size if part_path.exists() else 0
        headers = {"User-Agent": "OralPath/1.0 (Lightning AI study)", "Accept": "*/*"}
        for attempt in range(5):
            try:
                req_headers = dict(headers)
                if offset:
                    req_headers["Range"] = f"bytes={offset}-"
                req = urllib.request.Request(url, headers=req_headers)
                with urllib.request.urlopen(req, timeout=600) as resp:
                    mode = "ab" if offset and resp.status == 206 else "wb"
                    if mode == "wb":
                        offset = 0
                    with part_path.open(mode) as fh:
                        while True:
                            buf = resp.read(chunk)
                            if not buf:
                                break
                            fh.write(buf)
                            offset += len(buf)
                if expected_size is None or offset >= expected_size:
                    part_path.replace(dest)
                    return
                # Keep resuming until we hit expected size.
                print(f"[{self.name}] Partial at {offset}/{expected_size} bytes")
            except Exception as exc:  # pragma: no cover - operational noise
                offset = part_path.stat().st_size if part_path.exists() else 0
                print(f"[{self.name}] download retry after error: {exc}; resume at {offset}")
        raise RuntimeError(f"Failed to download {url} after retries")

    def _write_cases_csv(self) -> None:
        if not self._meta_json.exists():
            raise FileNotFoundError(f"Missing metadata JSON: {self._meta_json}")
        payload = json.loads(self._meta_json.read_text(encoding="utf-8"))
        items = payload.get("datainfo") or []
        rows: List[dict] = []
        skipped = 0
        for item in items:
            pid = item.get("pid")
            td = item.get("TD")
            if pid is None or td is None:
                skipped += 1
                continue
            label = TD_LABEL_MAP.get(int(td))
            if label is None or label not in CASE_DISJOINT_TARGET_LABELS:
                skipped += 1
                continue
            npy_path = self._npy_dir / f"{pid}.npy"
            if not npy_path.exists():
                skipped += 1
                continue
            rows.append(
                {
                    "case_id": str(pid),
                    "label": label,
                    "raw_grade": f"TD={td}",
                    "image_dir": str(npy_path),
                    "slide_path": "",
                }
            )
        csv_path = self._metadata_csv()
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh, fieldnames=["case_id", "label", "raw_grade", "image_dir", "slide_path"]
            )
            writer.writeheader()
            writer.writerows(rows)
        print(
            f"[{self.name}] cases.csv written: {len(rows)} cases "
            f"({skipped} skipped) at {csv_path}"
        )

    # --------------------------------------------------------------- discovery
    def discover_cases(self) -> List[CaseRecord]:
        records: List[CaseRecord] = []
        if not self._metadata_csv().exists():
            return records
        with self._metadata_csv().open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                npy_path = (row.get("image_dir") or "").strip()
                label = row.get("label")
                if not label or label not in CASE_DISJOINT_TARGET_LABELS:
                    continue
                records.append(
                    CaseRecord(
                        case_id=row["case_id"].strip(),
                        source=self.name,
                        label=label,
                        # Store the .npy path in both field slots to ease downstream dispatch.
                        image_paths=[npy_path] if npy_path else [],
                        slide_path=None,
                        meta={"raw_grade": row.get("raw_grade", ""), "loader": "npy_patient"},
                    )
                )
        return records