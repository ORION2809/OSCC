"""
OralPath — Multi-source OSCC dataset package.

Registries per-source downloaders and case discovery helpers so multiple datasets
(ORCHID, TCGA-OSCC, CPTAC-OSCC, Multi-OSCC, NDB-UFES) can be:

  1. Downloaded in an idempotent way on a Lightning AI Studio.
  2. Discovered into a uniform ``CaseRecord`` list so downstream patch extraction,
     embedding extraction, and case-disjoint split building get one source-agnostic
     pipeline.

All sources return case records with two label spaces normalized to three string
labels:

    wd  -> well differentiated
    md  -> moderately differentiated
    pd  -> poorly differentiated

The mapping from source-native codes (G1/G2/G3, "Well", "WD", ...) to this canonical
label space lives in :py:data:`GRADE_ALIASES`.
"""

from __future__ import annotations

from .base import (
    CASE_DISJOINT_TARGET_LABELS,
    CaseRecord,
    CanonicalLabel,
    GRADE_ALIASES,
    SourceDownloader,
    canonicalize_grade,
    write_cases_manifest,
)
from .gdc_source import CPTACOSCSource, TCGAOSCSource
from .multi_oscc_source import MultiOSCCSource
from .ndb_ufes_source import NDBUFESSource
from .orchid_source import OrchidSource

#: Registry of every concrete source. The Lightning orchestrator iterates this.
SOURCE_REGISTRY = {
    OrchidSource.name: OrchidSource,
    TCGAOSCSource.name: TCGAOSCSource,
    CPTACOSCSource.name: CPTACOSCSource,
    MultiOSCCSource.name: MultiOSCCSource,
    NDBUFESSource.name: NDBUFESSource,
}

__all__ = [
    "CASE_DISJOINT_TARGET_LABELS",
    "CanonicalLabel",
    "CaseRecord",
    "CPTACOSCSource",
    "GRADE_ALIASES",
    "MultiOSCCSource",
    "NDBUFESSource",
    "OrchidSource",
    "SOURCE_REGISTRY",
    "SourceDownloader",
    "TCGAOSCSource",
    "canonicalize_grade",
    "write_cases_manifest",
]