"""
OralPath — Data QA package.

Public helpers for building a trustworthy ORCHID benchmark:
  * sample_table: build immutable sample table from canonical zip archives.
  * integrity: detect duplicate-hash conflicts, split leakage, case overlap.
  * split_builder: create case-disjoint stratified group splits.
"""

from model.data.qa.integrity import run_integrity_checks, write_integrity_report
from model.data.qa.sample_table import build_sample_table, load_sample_table, summarize_sample_table
from model.data.qa.split_builder import (
    build_case_disjoint_splits,
    load_case_disjoint_split,
    summarize_splits,
)

__all__ = [
    "build_sample_table",
    "load_sample_table",
    "summarize_sample_table",
    "run_integrity_checks",
    "write_integrity_report",
    "build_case_disjoint_splits",
    "load_case_disjoint_split",
    "summarize_splits",
]
