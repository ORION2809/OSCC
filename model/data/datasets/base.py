"""
OralPath — Common types for the multi-source dataset package.

This module is intentionally lightweight so that downloading and discovery logic
in per-source modules can be unit-tested without importing heavy backbones or
template-rendering helpers.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import ClassVar, Dict, List, Optional, Sequence

# ---------------------------------------------------------------------------
# Canonical label space
# ---------------------------------------------------------------------------

# The three OSCC histologic differentiation grades the production model targets.
CASE_DISJOINT_TARGET_LABELS: tuple[str, ...] = ("wd", "md", "pd")

# Canonical enum-like names used by the trainer string->int map.
CanonicalLabel = str  # one of "wd" / "md" / "pd"

# Map every observed source-native grade code to the canonical label.
GRADE_ALIASES: Dict[str, CanonicalLabel] = {
    # ORCHID-style strings
    "wd": "wd",
    "md": "md",
    "pd": "pd",
    "wdoscc": "wd",
    "mdoscc": "md",
    "pdoscc": "pd",
    # Long-form clinical spellings
    "well": "wd",
    "well_differentiated": "wd",
    "moderate": "md",
    "moderately": "md",
    "moderately_differentiated": "md",
    "moderately_diff": "md",
    "poor": "pd",
    "poorly": "pd",
    "poorly_differentiated": "pd",
    "poorly_diff": "pd",
    # TCGA/CPTAC G-codes
    "g1": "wd",
    "g2": "md",
    "g3": "pd",
    "g4": "pd",
    "gx": "pd",  # rare undifferentiated; bucket as PD.
    # Numeric (rare sources)
    "1": "wd",
    "2": "md",
    "3": "pd",
    "4": "pd",
    # Other free-text
    "low_grade": "wd",
    "high_grade": "pd",
}


def canonicalize_grade(value: object) -> Optional[CanonicalLabel]:
    """Return the canonical label for ``value`` or ``None`` if it cannot be mapped.

    The lookup is robust to upper/lower case and surrounding whitespace and to the
    ``G2 (Moderately differentiated)`` free-text style by scanning for tokens.
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        sval = str(int(value))
        direct = GRADE_ALIASES.get(sval)
        return direct
    sval = str(value).strip().lower()
    if not sval:
        return None
    direct = GRADE_ALIASES.get(sval)
    if direct is not None:
        return direct
    # Token scan for free-text strings (e.g. "G3, poorly differentiated, NOS").
    for token in sval.replace(";", " ").replace(",", " ").replace("(", " ").split():
        mapped = GRADE_ALIASES.get(token)
        if mapped is not None:
            return mapped
    return None


# ---------------------------------------------------------------------------
# Case record + downloader interface
# ---------------------------------------------------------------------------


@dataclass
class CaseRecord:
    """A single discoverable case from any source."""

    case_id: str
    source: str  # one of "orchid", "tcga_oscc", "cptac_oscc", "multi_oscc", "ndb_ufes"
    label: CanonicalLabel  # "wd"/"md"/"pd"
    # Either pre-extracted image patches OR a single whole-slide image (.svs).
    image_paths: List[str] = field(default_factory=list)
    slide_path: Optional[str] = None
    # Free metadata for traceability (download date, raw grade string, ...).
    meta: Dict[str, object] = field(default_factory=dict)


class SourceDownloader:
    """Base contract for a per-source downloader.

    Subclasses set :pyattr:`name`, implement :pymeth:`ensure_downloaded`, and
    override :pymeth:`discover_cases` (the default uses
    :pymeth:`_metadata_csv` when each source is on disk).
    """

    #: The source name written into every ``CaseRecord.source``.
    name: ClassVar[str]
    #: Canonical short documentation shown by the orchestrator.
    label: ClassVar[str] = "Source"
    #: Whether the source exposes raw WSIs (and needs OpenSlide patch extraction).
    is_wsi_source: ClassVar[bool] = False
    #: Filename of the source-published case-metadata CSV (if any).
    _METADATA_CSV: ClassVar[str] = "cases.csv"

    def __init__(self, data_root: Path):
        self.data_root = Path(data_root)

    # -- Path conventions -------------------------------------------------
    @property
    def source_root(self) -> Path:
        return self.data_root / self.name

    def _metadata_csv(self) -> Path:
        return self.source_root / self._METADATA_CSV

    # -- Lifecycle --------------------------------------------------------
    def ensure_downloaded(self, force: bool = False) -> None:
        """Fetch all raw files for this source into ``self.source_root``.

        Implementations MUST be idempotent: if files already exist and pass a
        minimal sanity check, they are left untouched unless ``force`` is set.
        They MUST also create a ``cases.csv`` sidecar describing every case with
        at minimum the columns: ``case_id,label,slide_path_or_dir``. This lets
        the broader pipeline avoid re-scanning expensive WSIs.
        """
        raise NotImplementedError

    def discover_cases(self) -> List[CaseRecord]:
        """Return the list of cases currently present on disk for this source."""
        records: List[CaseRecord] = []
        csv_path = self._metadata_csv()
        if not csv_path.exists():
            return records
        with csv_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                label = canonicalize_grade(row.get("label"))
                if label is None or label not in CASE_DISJOINT_TARGET_LABELS:
                    continue
                slide_path = (row.get("slide_path") or "").strip() or None
                image_dir = (row.get("image_dir") or "").strip()
                image_paths = [image_dir] if image_dir else []
                records.append(
                    CaseRecord(
                        case_id=row["case_id"].strip(),
                        source=self.name,
                        label=label,
                        image_paths=image_paths,
                        slide_path=slide_path,
                        meta={"raw_grade": row.get("raw_grade", "")},
                    )
                )
        return records


# ---------------------------------------------------------------------------
# Helpers shared across sources
# ---------------------------------------------------------------------------


def write_cases_manifest(
    records: Sequence[CaseRecord], path: Path
) -> Dict[str, object]:
    """Persist a deduplicated case manifest consumed by the split builder.

    The JSON is intentionally simple and the ``case_id`` field is prefixed with
    ``{source}__`` so two sources cannot produce a colliding case identifier.
    """
    by_key: Dict[str, CaseRecord] = {}
    for rec in records:
        key = f"{rec.source}__{rec.case_id}"
        # Earlier downstream code expects no leading ``__`` in labels.
        if key not in by_key:
            by_key[key] = rec
    unique = list(by_key.values())

    payload = {
        "cases": [
            {
                "case_id": f"{rec.source}__{rec.case_id}",
                "raw_case_id": rec.case_id,
                "source": rec.source,
                "label": rec.label,
                "slide_path": rec.slide_path,
                "image_paths": rec.image_paths,
                "meta": rec.meta,
            }
            for rec in unique
        ],
        "label_counts": _label_counts(unique),
        "source_counts": _source_counts(unique),
        "source_label_counts": _source_label_counts(unique),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def _label_counts(records: Sequence[CaseRecord]) -> Dict[str, int]:
    out: Dict[str, int] = {label: 0 for label in CASE_DISJOINT_TARGET_LABELS}
    for rec in records:
        out[rec.label] += 1
    return out


def _source_counts(records: Sequence[CaseRecord]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for rec in records:
        out[rec.source] = out.get(rec.source, 0) + 1
    return out


def _source_label_counts(records: Sequence[CaseRecord]) -> Dict[str, Dict[str, int]]:
    out: Dict[str, Dict[str, int]] = {}
    for rec in records:
        out.setdefault(rec.source, {l: 0 for l in CASE_DISJOINT_TARGET_LABELS})[rec.label] += 1
    return out