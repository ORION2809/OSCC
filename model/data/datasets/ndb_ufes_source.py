"""
OralPath — NDB-UFES downloader (Federal University of Espirito Santo, Brazil).

Published on Mendeley Data as DOI ``10.17632/bbmmm4wgr8.4`` under CC BY 4.0.
The dataset contains 237 OSCC + leukoplakia samples from 77 lesions (~69 patients)
plus a supplementary patch set ("3763 relabeled image patches") — that supplementary
set is what we mine for OSCC grading cases.

The exact schema of the supplementary metadata file is dataset-version dependent,
so this downloader is intentionally defensive:

  1. Stream-download the Mendeley dataset zip (with HTTP-Range resume).
  2. Extract to ``source_root``.
  3. Search every ``*.csv`` file for grade-bearing columns (``differentiation``,
     ``grade`` substring or free text like ``well/moderate/poor``), and find a
     patient/case identifier column (``id``, ``patient``, ``sample``, ``image``).
  4. Group rows by patient ID, take the majority grade label, only emit OSCC cases
     whose grade can be mapped to ``wd``/``md``/``pd`` via :func:`canonicalize_grade`.

If parsing fails the produced ``cases.csv`` is empty (with a warning) so the
production pipeline still trains on the other four sources — NDB-UFES is the
smallest cohort and is a bonus diversity source, not a critical backbone.
"""

from __future__ import annotations

import csv
import io
import re
import urllib.request
import zipfile
from pathlib import Path
from typing import ClassVar, Iterable, List, Optional, Tuple

from .base import (
    CASE_DISJOINT_TARGET_LABELS,
    CaseRecord,
    GRADE_ALIASES,
    SourceDownloader,
    canonicalize_grade,
)

# Several documented Mendeley download URL conventions, tried in order.
MENDELEY_DOI = "10.17632/bbmmm4wgr8.4"
MENDELEY_DATASET_ID = "bbmmm4wgr8"
MENDELEY_VERSION = 4
DOWNLOAD_CANDIDATES: tuple[str, ...] = (
    f"https://data.mendeley.com/datasets/{MENDELEY_DATASET_ID}/zip",
    f"https://data.mendeley.com/datasets/{MENDELEY_DATASET_ID}/{MENDELEY_VERSION}/zip",
    f"https://data.mendeley.com/datasets/{MENDELEY_DATASET_ID}/{MENDELEY_VERSION}/download",
)
ZIP_NAME = "ndb_ufes_mendeley.zip"

# Indicators hinting that a row is OSCC vs. leukoplakia. The dataset scope is
# OSCC + leukoplakia; we only care about OSCC for the grading model.
OSCC_INDICATORS = ("oscc", "squamous cell carcinoma", "carcinoma", "scc", "squamous")


class NDBUFESSource(SourceDownloader):
    name: ClassVar[str] = "ndb_ufes"
    label: ClassVar[str] = "NDB-UFES (Mendeley bbmmm4wgr8, CC BY 4.0)"
    _METADATA_CSV: ClassVar[str] = "cases.csv"

    # --------------------------------------------------------------- public
    def ensure_downloaded(self, force: bool = False) -> None:
        self.source_root.mkdir(parents=True, exist_ok=True)
        # Marker file to indicate extraction succeeded.
        extracted_marker = self.source_root / ".extracted_ok"
        if force or not extracted_marker.exists():
            zip_path = self.source_root / ZIP_NAME
            if not zip_path.exists() or zip_path.stat().st_size < 1024:
                self._download_zip(zip_path)
            self._extract_zip(zip_path)
            extracted_marker.touch()
        else:
            print(f"[{self.name}] Already extracted at {self.source_root}")
        self._build_cases_csv()

    # --------------------------------------------------------------- download
    def _download_zip(self, dest: Path) -> None:
        last_err: Optional[Exception] = None
        for url in DOWNLOAD_CANDIDATES:
            try:
                print(f"[{self.name}] Attempting Mendeley download: {url}")
                self._http_get_resume(url, dest)
                if dest.exists() and dest.stat().st_size > 1024:
                    print(f"[{self.name}] Got {dest.stat().st_size/1e6:.1f} MB")
                    return
            except Exception as exc:  # pragma: no cover - operational noise
                last_err = exc
                print(f"[{self.name}] {url} failed: {exc}")
                if dest.exists():
                    dest.unlink(missing_ok=True)
        if last_err is not None:
            raise last_err
        raise RuntimeError(f"Could not download NDB-UFES from any of {DOWNLOAD_CANDIDATES}")

    def _extract_zip(self, zip_path: Path) -> None:
        print(f"[{self.name}] Unpacking {zip_path.name}")
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(self.source_root)
        print(f"[{self.name}] Unpack complete")

    def _http_get_resume(self, url: str, dest: Path, chunk: int = 1 << 22) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_suffix(dest.suffix + ".part")
        offset = part.stat().st_size if part.exists() else 0
        headers = {"User-Agent": "OralPath/1.0 (Lightning AI)", "Accept": "*/*"}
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
                    with part.open(mode) as fh:
                        while True:
                            buf = resp.read(chunk)
                            if not buf:
                                break
                            fh.write(buf)
                            offset += len(buf)
                part.replace(dest)
                return
            except Exception as exc:  # pragma: no cover
                offset = part.stat().st_size if part.exists() else 0
                print(f"[{self.name}] resume retry {attempt+1}: {exc}; offset={offset}")
        raise RuntimeError(f"Failed to download {url}")

    # --------------------------------------------------------------- discover rows from csv
    def _build_cases_csv(self) -> None:
        rows: List[dict] = []
        for csv_path in self.source_root.rglob("*.csv"):
            try:
                rows.extend(self._rows_from_csv(csv_path))
            except Exception as exc:  # pragma: no cover
                print(f"[{self.name}] Skipped {csv_path}: {exc}")
        # Deduplicate by case_id (keep first valid).
        seen: set[str] = set()
        deduped: List[dict] = []
        for row in rows:
            if row["case_id"] in seen:
                continue
            seen.add(row["case_id"])
            deduped.append(row)
        csv_path = self._metadata_csv()
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh, fieldnames=["case_id", "label", "raw_grade", "image_dir", "slide_path"]
            )
            writer.writeheader()
            writer.writerows(deduped)
        print(f"[{self.name}] cases.csv written: {len(deduped)} cases at {csv_path}")

    def _rows_from_csv(self, csv_path: Path) -> List[dict]:
        """Detect the patient-ID + grade columns in a metadata CSV and emit cases."""
        # Read with the Excel CSV dialect (handles quoting).
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh, dialect="excel")
            try:
                header = next(reader)
            except StopIteration:
                return []
            rows = list(reader)
        if not header or not rows:
            return []

        lower_headers = [h.strip().lower() for h in header]
        label_col, raw_col = self._find_grade_column(lower_headers, rows)
        if label_col is None:
            return []
        case_col = self._find_case_column(lower_headers)
        diagnosis_col = self._find_diagnosis_column(lower_headers)
        if case_col is None:
            return []

        rows_out: List[dict] = []
        for row in rows:
            if len(row) <= max(case_col, label_col):
                continue
            # Restrict to OSCC rows if a diagnosis column is available; otherwise
            # treat everything as OSCC (the dataset's primary scope).
            if diagnosis_col is not None and len(row) > diagnosis_col:
                diag_value = (row[diagnosis_col] or "").lower()
                if diag_value and not any(token in diag_value for token in OSCC_INDICATORS):
                    continue
            raw_grade = row[raw_col]
            label = canonicalize_grade(raw_grade)
            if label is None or label not in CASE_DISJOINT_TARGET_LABELS:
                continue
            case_id = (row[case_col] or "").strip()
            if not case_id:
                continue
            # Resolve the patient image directory by convention: many UFES releases
            # keep patches under a folder named after the patient ID.
            image_dir = self._find_image_dir(case_id)
            rows_out.append(
                {
                    "case_id": case_id,
                    "label": label,
                    "raw_grade": str(raw_grade),
                    "image_dir": str(image_dir) if image_dir else "",
                    "slide_path": "",
                }
            )
        return rows_out

    @staticmethod
    def _find_grade_column(
        lower_headers: List[str], rows: List[List[str]]
    ) -> Tuple[Optional[int], Optional[int]]:
        """Locate a column whose values look like grade codes.

        Returns ``(label_idx, raw_idx)`` — columns where label values canonicalize
        to wd/md/pd. ``label_idx`` indexes the column we treat as the canonical
        label string (e.g. "well"/"wd"); ``raw_idx`` indexes the raw grade string
        we use in reporting only.
        """
        candidates = []
        for idx, name in enumerate(lower_headers):
            if any(token in name for token in ("grad", "differentiation", "grade", "diff")):
                candidates.append(idx)
        # Fall back: any column whose majority of values canonicalize to wd/md/pd.
        if not candidates:
            for idx in range(len(lower_headers)):
                hits = 0
                for row in rows[:50]:
                    if len(row) > idx and canonicalize_grade(row[idx]) is not None:
                        hits += 1
                if hits >= max(2, len(rows[:50]) // 4):
                    candidates.append(idx)
                    break
        for idx in candidates:
            return idx, idx
        return None, None

    @staticmethod
    def _find_case_column(lower_headers: List[str]) -> Optional[int]:
        for idx, name in enumerate(lower_headers):
            if name in {"id", "patient", "patient_id", "case_id", "pid", "sampl", "sample"}:
                return idx
        for idx, name in enumerate(lower_headers):
            if name.startswith(("patient", "id", "case", "sample", "patch")):
                return idx
        return None

    @staticmethod
    def _find_diagnosis_column(lower_headers: List[str]) -> Optional[int]:
        for idx, name in enumerate(lower_headers):
            if any(token in name for token in ("diagnos", "histo", "class", "label", "lesion")):
                return idx
        return None

    def _find_image_dir(self, case_id: str) -> Optional[Path]:
        """Look for a directory matching the case id anywhere under source_root."""
        for cand in self.source_root.rglob(case_id):
            if cand.is_dir():
                return cand
        # Try a flattened "/<case_id>/" suffix match.
        pat = re.compile(re.escape(case_id) + r"\b", re.IGNORECASE)
        for cand in self.source_root.rglob("*"):
            if cand.is_dir() and pat.search(cand.name):
                return cand
        return None

    # --------------------------------------------------------------- discovery
    def discover_cases(self) -> List[CaseRecord]:
        records: List[CaseRecord] = []
        if not self._metadata_csv().exists():
            return records
        with self._metadata_csv().open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                label = row.get("label")
                if not label or label not in CASE_DISJOINT_TARGET_LABELS:
                    continue
                image_dir = (row.get("image_dir") or "").strip()
                records.append(
                    CaseRecord(
                        case_id=row["case_id"].strip(),
                        source=self.name,
                        label=label,
                        image_paths=[image_dir] if image_dir else [],
                        slide_path=None,
                        meta={"raw_grade": row.get("raw_grade", "")},
                    )
                )
        return records