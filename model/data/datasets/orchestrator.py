"""
OralPath — Multi-source orchestrator.

A single entry point the Lightning launcher uses to drive every dataset:

  1. ``download_all(data_root, sources=None)`` — idempotent fetch every source.
  2. ``discover_all(data_root, sources=None)`` — return every case currently on
     disk, normalised to :class:`CaseRecord`.
  3. ``write_union_manifest(data_root, out_path, sources=None)`` — write a single
     ``cases_manifest.json`` consumed by the multi-source split builder.

Run directly from Lightning as:

    python -m model.data.datasets.orchestrator download --data_root /home/zeus/oralpath_data
    python -m model.data.datasets.orchestrator manifest --data_root /home/zeus/oralpath_data --out /home/zeus/oralpath_runs/mil_prod/cases_manifest.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

from .base import CaseRecord, SourceDownloader, write_cases_manifest
from .gdc_source import CPTACOSCSource, TCGAOSCSource
from .multi_oscc_source import MultiOSCCSource
from .ndb_ufes_source import NDBUFESSource
from .orchid_source import OrchidSource

DEFAULT_SOURCES: tuple[str, ...] = (
    OrchidSource.name,
    TCGAOSCSource.name,
    CPTACOSCSource.name,
    MultiOSCCSource.name,
    NDBUFESSource.name,
)


def _build(source_name: str, data_root: Path) -> SourceDownloader:
    mapping = {
        OrchidSource.name: OrchidSource,
        TCGAOSCSource.name: TCGAOSCSource,
        CPTACOSCSource.name: CPTACOSCSource,
        MultiOSCCSource.name: MultiOSCCSource,
        NDBUFESSource.name: NDBUFESSource,
    }
    cls = mapping[source_name]
    return cls(data_root=data_root)


def download_all(
    data_root: Path,
    sources: Sequence[str] = DEFAULT_SOURCES,
    fail_fast: bool = False,
) -> Dict[str, bool]:
    """Run ``ensure_downloaded`` for each source. Return per-source success."""
    data_root = Path(data_root)
    data_root.mkdir(parents=True, exist_ok=True)
    statuses: Dict[str, bool] = {}
    for src in sources:
        print(f"\n[ORCHESTRATOR] === Ensuring source: {src} ===")
        try:
            downloader = _build(src, data_root)
            downloader.ensure_downloaded()
            statuses[src] = True
        except Exception as exc:  # pragma: no cover - operational noise
            print(f"[ORCHESTRATOR] FAILED on {src}: {exc}")
            statuses[src] = False
            if fail_fast:
                raise
    return statuses


def discover_all(
    data_root: Path, sources: Sequence[str] = DEFAULT_SOURCES
) -> List[CaseRecord]:
    data_root = Path(data_root)
    out: List[CaseRecord] = []
    for src in sources:
        downloader = _build(src, data_root)
        try:
            records = downloader.discover_cases()
            print(f"[ORCHESTRATOR] {src}: {len(records)} cases discovered")
            out.extend(records)
        except Exception as exc:  # pragma: no cover
            print(f"[ORCHESTRATOR] discovery FAIL on {src}: {exc}")
    return out


def write_union_manifest(
    data_root: Path, out_path: Path, sources: Sequence[str] = DEFAULT_SOURCES
) -> Dict:
    records = discover_all(data_root, sources=sources)
    payload = write_cases_manifest(records, Path(out_path))
    payload_summary = {
        "out_path": str(out_path),
        "total_cases": len(payload["cases"]),
        "label_counts": payload["label_counts"],
        "source_counts": payload["source_counts"],
        "source_label_counts": payload["source_label_counts"],
    }
    print(json.dumps(payload_summary, indent=2))
    return payload


# ---------------------------------------------------------------------------
# CLI entry point (used by the Lightning setup script).
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-source OSCC orchestrator")
    subparsers = parser.add_subparsers(dest="command", required=True)
    base_data_root = "/home/zeus/oralpath_data"

    p_download = subparsers.add_parser("download", help="Run ensure_downloaded per source")
    p_download.add_argument("--data_root", default=base_data_root)
    p_download.add_argument("--sources", nargs="+", default=list(DEFAULT_SOURCES))

    p_discover = subparsers.add_parser("discover", help="Discover cases without downloading")
    p_discover.add_argument("--data_root", default=base_data_root)
    p_discover.add_argument("--sources", nargs="+", default=list(DEFAULT_SOURCES))

    p_manifest = subparsers.add_parser("manifest", help="Write cases_manifest.json for all sources")
    p_manifest.add_argument("--data_root", default=base_data_root)
    p_manifest.add_argument("--out", default="/home/zeus/oralpath_runs/mil_prod/cases_manifest.json")
    p_manifest.add_argument("--sources", nargs="+", default=list(DEFAULT_SOURCES))

    args = parser.parse_args()
    if args.command == "download":
        download_all(Path(args.data_root), sources=args.sources)
    elif args.command == "discover":
        import json

        records = discover_all(Path(args.data_root), sources=args.sources)
        print(json.dumps({"count": len(records)}, indent=2))
    elif args.command == "manifest":
        write_union_manifest(Path(args.data_root), Path(args.out), sources=args.sources)


if __name__ == "__main__":
    main()