"""
OralPath — ORCHID downloader on Lightning.

ORCHID is published as a Kaggle mirror (``nazmulxdxd/orchid-oscc-classification``)
that unzips into::

    ORCHID_train/train/<class>/<case_id>/*.png
    ORCHID_val/val/<class>/<case_id>/*.png
    ORCHID_test/test/<class>/<case_id>/*.png

We only care about the OSCC grading branches ``wd`` / ``md`` / ``pd`` (the same
class aliases ``wdoscc`` / ``mdoscc`` / ``pdoscc`` are tolerated). Normal and OSMF
cases are dropped because Stage 2 of the pipeline is a 3-class grading model.

The downloader creates a ``cases.csv`` describing every kept case as a
``{case_id, label, image_dir}`` row that the downstream extraction code can
iterate over without re-scanning the (potentially hundreds of GB) tree.
"""

from __future__ import annotations

import csv
import os
import subprocess
from pathlib import Path
from typing import ClassVar, List

from .base import (
    CASE_DISJOINT_TARGET_LABELS,
    CaseRecord,
    GRADE_ALIASES,
    SourceDownloader,
    canonicalize_grade,
)


class OrchidSource(SourceDownloader):
    name: ClassVar[str] = "orchid"
    label: ClassVar[str] = "ORCHID (Kaggle mirror)"
    # ORCG/HNSC path used by the previous Lightning launcher to the dataset root.
    _KAGGLE_DATASET: ClassVar[str] = "nazmulxdxd/orchid-oscc-classification"
    # Allowed source directory names; others (normal/osmf, archived) are skipped.
    _ALLOWED_DIRS: ClassVar[set[str]] = {"wd", "md", "pd", "wdoscc", "mdoscc", "pdoscc"}

    @property
    def _split_dirs(self) -> List[Path]:
        return [
            self.source_root / "ORCHID_train" / "train",
            self.source_root / "ORCHID_val" / "val",
            self.source_root / "ORCHID_test" / "test",
        ]

    # ---------------------------------------------------------------
    def ensure_downloaded(self, force: bool = False) -> None:
        self.source_root.mkdir(parents=True, exist_ok=True)
        if not force and all(d.exists() for d in self._split_dirs):
            print(f"[ORCHID] Tree already present at {self.source_root}")
            self._write_cases_csv()
            return
        print(f"[ORCHID] Downloading Kaggle dataset {self._KAGGLE_DATASET}")
        # Kaggle CLI must be on PATH with ~/.kaggle/kaggle.json configured.
        cmd = [
            "kaggle",
            "datasets",
            "download",
            "-d",
            self._KAGGLE_DATASET,
            "-p",
            str(self.source_root),
            "--unzip",
        ]
        env = os.environ.copy()
        env.setdefault("KAGGLE_CONFIG_DIR", "/home/zeus/.kaggle")
        subprocess.run(cmd, check=True, env=env)
        self._write_cases_csv()

    # ---------------------------------------------------------------
    def _write_cases_csv(self) -> None:
        rows: List[dict] = []
        seen: set[str] = set()
        for split_dir in self._split_dirs:
            if not split_dir.exists():
                continue
            for class_dir in sorted(split_dir.iterdir()):
                if not class_dir.is_dir() or class_dir.name not in self._ALLOWED_DIRS:
                    continue
                label = canonicalize_grade(class_dir.name)
                if label is None or label not in CASE_DISJOINT_TARGET_LABELS:
                    continue
                for case_dir in sorted(class_dir.iterdir()):
                    if not case_dir.is_dir():
                        continue
                    case_id = case_dir.name
                    key = (label, case_id)
                    if key in seen:
                        continue
                    seen.add(key)
                    rows.append(
                        {
                            "case_id": case_id,
                            "label": label,
                            "raw_grade": class_dir.name,
                            "image_dir": str(case_dir),
                            "slide_path": "",
                        }
                    )
        self._write(rows)

    def _write(self, rows: List[dict]) -> None:
        csv_path = self._metadata_csv()
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh, fieldnames=["case_id", "label", "raw_grade", "image_dir", "slide_path"]
            )
            writer.writeheader()
            writer.writerows(rows)
        print(f"[ORCHID] cases.csv written: {len(rows)} cases at {csv_path}")

    # ---------------------------------------------------------------
    def discover_cases(self) -> List[CaseRecord]:
        # The default discover reads ``cases.csv`` but stores ``image_dir`` rather
        # than enumerated patch paths; rename the column into a form the base
        # reader understands.
        records: List[CaseRecord] = []
        csv_path = self._metadata_csv()
        if not csv_path.exists():
            return records
        with csv_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                label = canonicalize_grade(row.get("label"))
                if label is None or label not in CASE_DISJOINT_TARGET_LABELS:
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