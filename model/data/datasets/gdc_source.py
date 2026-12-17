"""
OralPath — GDC Data Portal downloader for TCGA-OSCC and CPTAC-OSCC WSIs.

Both OSCC cohorts are pulled from the Genomic Data Commons (GDC) by filtering on
``project.project_id`` and a curated set of oral-cavity topography codes.

A single ``GDCSource`` implementation serves both:

  ``TCGAOSCSource`` — ``project_id="TCGA-HNSC"``, OSCC subset filtered to oral cavity sites.
  ``CPTACOSCSource`` — ``project_id="CPTAC-3"``, same oral cavity restriction.

Workflow per source::

    1. Query the GDC ``/cases`` endpoint for OSCC cases plus nested slide files.
    2. Restrict each case to a single diagnostic slide (we keep the first .svs
       per case unless multiple submitter-distinct slides exist; each one of
       those becomes its own row in cases.csv).
    3. Map ``diagnoses.tumor_grade`` (G1/G2/G3/G4) → wd/md/pd/pd.
       Drop cases whose grade can't be mapped (those slides are too ambiguous to
       help grading).
    4. Stream every slide to ``slides/<case_id>__<file_name>.svs`` with idempotent
       resume (HTTP Range) and retries.
    5. Write a ``cases.csv`` sidecar so downstream patch extraction + discovery
       can walk the source without re-querying GDC.

Override:
    Set ``ORALPATH_<NAME>_CASELIST=<path>`` to a CSV containing a
    ``submitter_id`` column to restrict to an explicit case subset (this is how a
    user can match a published 257-case OSCC list exactly).
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import ClassVar, Dict, Iterable, List, Optional, Set

from .base import (
    CASE_DISJOINT_TARGET_LABELS,
    CaseRecord,
    SourceDownloader,
    canonicalize_grade,
)


# Lowercased topography descriptors that count as oral cavity for TCGA-HNSC.
# ICD-O-3 codes C00-C06 cover lip/oral cavity; GDC exposes
# ``diagnoses.tissue_or_organ_of_origin`` with descriptive strings.
ORAL_CAVITY_SITES: Set[str] = {
    "oral cavity",
    "oral cavity, nos",
    "floor of mouth",
    "floor of mouth, nos",
    "tongue",
    "tongue, nos",
    "base of tongue",
    "base of tongue, nos",
    "anterior 2/3 of tongue",
    "anterior two-thirds of tongue",
    "border of tongue",
    "dorsal surface of tongue",
    "ventral surface of tongue",
    "lateral surface of tongue",
    "hard palate",
    "hard palate, nos",
    "soft palate",
    "soft palate, nos",
    "palate",
    "palate, nos",
    "gum",
    "gum, nos",
    "upper gum",
    "lower gum",
    "lip",
    "lip, nos",
    "upper lip",
    "lower lip",
    "lip, inner aspect",
    "buccal mucosa",
    "buccal mucosa, nos",
    "inner cheek",
    "retromolar area",
    "retromolar region",
    "retromolar area, nos",
    "mouth, nos",
    "overlapping lesion of oral cavity",
}

GDC_API_BASE = "https://api.gdc.cancer.gov"
GDC_FIELDS = ",".join(
    [
        "case_id",
        "submitter_id",
        "project.project_id",
        "demographic.vital_status",
        "diagnoses.tumor_grade",
        "diagnoses.grade",
        "diagnoses.tissue_or_organ_of_origin",
        "diagnoses.primary_diagnosis",
        "files.file_id",
        "files.file_name",
        "files.file_size",
        "files.data_format",
        "files.experimental_strategy",
    ]
)


class GDCSource(SourceDownloader):
    """Base GDC source; subclasses set :pyattr:`project_id`."""

    name: ClassVar[str] = "gdc_source"
    project_id: ClassVar[str] = ""
    _METADATA_CSV: ClassVar[str] = "cases.csv"

    # ------------------------------------------------------------ download
    def ensure_downloaded(self, force: bool = False) -> None:
        slides_dir = self.source_root / "slides"
        slides_dir.mkdir(parents=True, exist_ok=True)

        if not force and self._metadata_csv().exists():
            print(f"[{self.name}] cases.csv already present at {self._metadata_csv()}")
            # Still try to download any missing slides listed in the metadata.
            self._download_missing_slides()
            return

        print(f"[{self.name}] Querying GDC for project={self.project_id}")
        cases = self._query_cases()
        caselist = self._load_override_caselist()
        if caselist is not None:
            cases = [c for c in cases if c["submitter_id"] in caselist]
            print(f"[{self.name}] Override caselist reduced pool to {len(cases)} of those")

        rows = self._flatten_rows(cases)
        self._write_rows(rows)
        self._download_missing_slides()
        print(f"[{self.name}] Done. {len(rows)} cases catalogued.")

    # ------------------------------------------------------------ query GDC
    def _filters(self) -> Dict:
        return {
            "op": "and",
            "content": [
                {"op": "=", "content": {"field": "project.project_id", "value": self.project_id}},
                {"op": "=", "content": {"field": "files.data_format", "value": "SVS"}},
                {
                    "op": "=",
                    "content": {"field": "files.experimental_strategy", "value": "Diagnostic Slide"},
                },
                {"op": "=", "content": {"field": "files.data_type", "value": "Slide Image"}},
                {
                    "op": "=",
                    "content": {
                        "field": "cases.diagnoses.primary_diagnosis",
                        "value": "Squamous cell carcinoma, NOS",
                    },
                },
            ],
        }

    def _query_cases(self) -> List[dict]:
        url = f"{GDC_API_BASE}/cases"
        filters = self._filters()
        all_hits: List[dict] = []
        from_record = 0
        page_size = 500
        while True:
            payload = {
                "filters": filters,
                "fields": GDC_FIELDS,
                "format": "JSON",
                "size": page_size,
                "from": from_record,
            }
            data = self._http_post_json(url, payload)
            hits = data.get("data", {}).get("hits", []) or []
            all_hits.extend(hits)
            pagination = data.get("data", {}).get("pagination", {})
            total = pagination.get("total", 0)
            if len(all_hits) >= total or not hits:
                break
            from_record += page_size
        print(f"[{self.name}] GDC returned {len(all_hits)} case hits.")
        return all_hits

    def _load_override_caselist(self) -> Optional[Set[str]]:
        env_var = f"ORALPATH_{self.name.upper()}_CASELIST"
        path = os.environ.get(env_var)
        if not path:
            return None
        path_obj = Path(path)
        if not path_obj.exists():
            print(f"[{self.name}] {env_var}={path} does not exist; ignoring.")
            return None
        ids: Set[str] = set()
        with path_obj.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                sid = (row.get("submitter_id") or row.get("case_id") or "").strip()
                if sid:
                    ids.add(sid)
        print(f"[{self.name}] Override caselist => {len(ids)} submitter ids")
        return ids

    def _flatten_rows(self, hits: List[dict]) -> List[dict]:
        """Emit one row per (case_submitter_id, file_uuid) with a valid grade."""
        rows: List[dict] = []
        seen: Set[str] = set()
        for hit in hits:
            submitter_id = hit.get("submitter_id")
            if not submitter_id:
                continue
            diagnoses = hit.get("diagnoses") or []
            if isinstance(diagnoses, list):
                # Flatten list-of-lists from GDC nesting.
                flat_diag: List[dict] = []
                for entry in diagnoses:
                    if isinstance(entry, list):
                        flat_diag.extend(entry)
                    else:
                        flat_diag.append(entry)
            else:
                flat_diag = [diagnoses]

            grade_value = self._extract_grade(flat_diag)
            label = canonicalize_grade(grade_value) if grade_value is not None else None
            if label is None or label not in CASE_DISJOINT_TARGET_LABELS:
                continue

            # Restrict to oral cavity sites (oral SCC subset).
            if not self._is_oral_cavity(flat_diag):
                continue

            files = hit.get("files") or []
            if isinstance(files, list) and files and isinstance(files[0], list):
                flat_files = [f for sub in files for f in sub]
            elif isinstance(files, list):
                flat_files = files
            else:
                flat_files = []
            flat_files = [f for f in flat_files if f.get("data_format") == "SVS"]

            if not flat_files:
                continue

            for f in flat_files:
                file_id = f.get("file_id")
                file_name = (f.get("file_name") or "").strip() or f"{file_id}.svs"
                safe_name = file_name.replace("/", "_")
                row_key = file_id
                if row_key in seen:
                    continue
                seen.add(row_key)
                case_id = f"{submitter_id}__{file_id[:8]}"
                slide_path = str(self.source_root / "slides" / safe_name)
                rows.append(
                    {
                        "case_id": case_id,
                        "label": label,
                        "raw_grade": str(grade_value),
                        "image_dir": "",
                        "slide_path": slide_path,
                        "file_uuid": file_id,
                    }
                )
        return rows

    @staticmethod
    def _extract_grade(diagnoses: List[dict]) -> Optional[str]:
        """Find the first non-empty grade-style field inside a case's diagnoses."""
        for diag in diagnoses:
            if not isinstance(diag, dict):
                continue
            for field in ("tumor_grade", "grade"):
                value = diag.get(field)
                if value and str(value).strip().lower() not in {"", "not reported", "unknown", "na"}:
                    return str(value).strip()
        return None

    @staticmethod
    def _is_oral_cavity(diagnoses: List[dict]) -> bool:
        """True if any diagnosis' tissue origin matches ORAL_CAVITY_SITES."""
        if not ORAL_CAVITY_SITES:
            return True  # validation convenience
        for diag in diagnoses:
            if not isinstance(diag, dict):
                continue
            origin = (diag.get("tissue_or_organ_of_origin") or "").strip().lower()
            if origin and origin in ORAL_CAVITY_SITES:
                return True
        # Conservative fallback: if origin is empty and head_and_neck is implied,
        # we still accept (the project filter on HNSC already restricts).
        return any(diag.get("tissue_or_organ_of_origin") for diag in diagnoses if isinstance(diag, dict)) is False

    # ------------------------------------------------------------ download files
    def _download_missing_slides(self) -> None:
        rows = self._read_rows()
        to_download = [
            row
            for row in rows
            if row["slide_path"] and not Path(row["slide_path"]).exists() and row.get("file_uuid")
        ]
        if not to_download:
            print(f"[{self.name}] All slides already on disk.")
            return
        print(f"[{self.name}] Downloading {len(to_download)} missing slides")
        for idx, row in enumerate(to_download, start=1):
            url = f"{GDC_API_BASE}/data/{row['file_uuid']}"
            dest = Path(row["slide_path"])
            try:
                self._download_file(url, dest)
            except Exception as exc:  # pragma: no cover - operational noise
                print(f"[{self.name}] FAIL {url}: {exc}; row {idx}/{len(to_download)}")
                continue
            if idx % 10 == 0:
                print(f"[{self.name}] Progress: {idx}/{len(to_download)} slides")
        print(f"[{self.name}] Download round complete.")

    @staticmethod
    def _download_file(url: str, dest: Path, chunk_size: int = 1 << 20, tries: int = 5) -> None:
        """Stream-download with HTTP Range resume and backoff."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        partial_path = dest.with_suffix(dest.suffix + ".part")
        offset = partial_path.stat().st_size if partial_path.exists() else 0
        headers = {"User-Agent": "OralPath/1.0 (Lightning AI training)", "Accept": "*/*"}
        last_exc: Optional[Exception] = None
        for attempt in range(1, tries + 1):
            try:
                req_headers = dict(headers)
                if offset > 0:
                    req_headers["Range"] = f"bytes={offset}-"
                req = urllib.request.Request(url, headers=req_headers)
                with urllib.request.urlopen(req, timeout=300) as resp:
                    total = resp.getheader("Content-Range")
                    expected = int(total.split("/")[-1]) if total else None
                    mode = "ab" if offset > 0 else "wb"
                    with partial_path.open(mode) as fh:
                        while True:
                            chunk = resp.read(chunk_size)
                            if not chunk:
                                break
                            fh.write(chunk)
                            offset += len(chunk)
                    if expected is None or offset >= expected:
                        partial_path.replace(dest)
                        return
                # Server returned a full response without Content-Range; rename.
                partial_path.replace(dest)
                return
            except Exception as exc:  # pragma: no cover - operational noise
                last_exc = exc
                backoff = min(2 ** (attempt - 1), 30)
                print(f"[GDC] retry {attempt}/{tries} after {backoff}s: {exc}")
                time.sleep(backoff)
        if last_exc is not None:  # pragma: no cover
            raise last_exc

    # ------------------------------------------------------------ helpers
    def _http_post_json(self, url: str, payload: dict, tries: int = 5) -> dict:
        last_exc: Optional[Exception] = None
        for attempt in range(1, tries + 1):
            try:
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(
                    url, data=data, headers={"Content-Type": "application/json"}, method="POST"
                )
                with urllib.request.urlopen(req, timeout=300) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except Exception as exc:  # pragma: no cover - operational noise
                last_exc = exc
                backoff = min(2 ** (attempt - 1), 30)
                print(f"[GDC] query retry {attempt}/{tries} after {backoff}s: {exc}")
                time.sleep(backoff)
        if last_exc is not None:  # pragma: no cover
            raise last_exc
        return {}

    def _write_rows(self, rows: List[dict]) -> None:
        csv_path = self._metadata_csv()
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=["case_id", "label", "raw_grade", "image_dir", "slide_path", "file_uuid"],
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"[{self.name}] cases.csv written: {len(rows)} cases at {csv_path}")

    def _read_rows(self) -> List[dict]:
        if not self._metadata_csv().exists():
            return []
        with self._metadata_csv().open(newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    # -- discover -------------------------------------------------------
    def discover_cases(self) -> List[CaseRecord]:
        # Base reader already does this; we just want the on-disk slides here.
        records = super().discover_cases()
        out: List[CaseRecord] = []
        for rec in records:
            if rec.slide_path and Path(rec.slide_path).exists():
                out.append(rec)
        return out


class TCGAOSCSource(GDCSource):
    name: ClassVar[str] = "tcga_oscc"
    project_id: ClassVar[str] = "TCGA-HNSC"


class CPTACOSCSource(GDCSource):
    name: ClassVar[str] = "cptac_oscc"
    project_id: ClassVar[str] = "CPTAC-3"