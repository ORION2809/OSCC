"""
OralPath — Immutable Sample Table Builder

Builds a canonical, immutable table of every image in the ORCHID dataset:
    image_path, sha256, source_archive, label, candidate_case_id, original_split

The canonical source is the zip archives under model/data/raw/ because:
  * They are the original Zenodo downloads.
  * The extracted/processed tree was rewritten by scripts/extract_orchid.py and
    is not the authoritative source.

Candidate case/slide IDs are derived from the directory name that groups patches
from the same WSI/slide (e.g. train/normal/o-0-00-10/o-0-00-10-085.png -> o-0-00-10).
This is a *candidate* ID; it must be validated against source metadata before it
is treated as a patient identifier.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ARTIFACT_DIR = ROOT / "model" / "data" / "qa" / "artifacts"
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tif", ".tiff")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_image(image: Image.Image) -> str:
    """Deterministic hash of an RGB image (ignores metadata)."""
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    return sha256_bytes(buf.getvalue())


def file_sha256(path: Path) -> str:
    """SHA-256 of a file's raw bytes."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def encode_zip_path(zip_path: Path, entry_name: str) -> str:
    return f"zip://{zip_path}!{entry_name}"


def infer_candidate_case_id(entry_name: str) -> str:
    """
    Return the candidate case/slide ID from a zip entry path.

    ORCHID stores patches grouped by slide directory:
        train/normal/o-0-00-10/o-0-00-10-085.png
    We use the deepest directory name as the slide/case grouping key.
    The filename stem without the trailing patch number is a fallback.
    """
    parts = Path(entry_name).parts
    if len(parts) >= 2:
        # Directory immediately containing the patch file.
        return parts[-2]
    # Fallback: filename without last hyphen chunk (patch counter).
    stem = Path(entry_name).stem
    if "-" in stem:
        return stem.rsplit("-", 1)[0]
    return stem


def list_image_entries(zip_path: Path) -> List[str]:
    """Return all image entries in a zip file."""
    if not zip_path.exists():
        raise FileNotFoundError(zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        return [
            name
            for name in zf.namelist()
            if name.lower().endswith(IMAGE_EXTENSIONS) and not name.endswith("/")
        ]


def load_image_from_zip(zip_path: Path, entry_name: str) -> Image.Image:
    with zipfile.ZipFile(zip_path, "r") as zf:
        with zf.open(entry_name) as f:
            return Image.open(io.BytesIO(f.read())).convert("RGB")


def canonical_label_from_path(entry_name: str, class_names: Iterable[str]) -> str | None:
    """Return the canonical label by matching lower-cased path parts."""
    parts = [p.lower() for p in Path(entry_name).parts]
    aliases = {
        "wd": ["wdoscc"],
        "md": ["mdoscc"],
        "pd": ["pdoscc"],
    }
    for cls in class_names:
        if cls.lower() in parts:
            return cls
        for alias in aliases.get(cls, []):
            if alias.lower() in parts:
                return cls
    return None


def _iter_image_files(directory: Path):
    """Yield image file paths under directory."""
    for ext in IMAGE_EXTENSIONS:
        for fp in directory.rglob(f"*{ext}"):
            yield fp


def _build_rows_from_directory(
    split: str,
    directory: Path,
    class_names: List[str],
    hash_mode: str,
    progress_every: int,
) -> List[dict]:
    """Build sample-table rows from an extracted ORCHID split directory."""
    files = list(_iter_image_files(directory))
    print(f"[SAMPLE TABLE] {split}: {len(files)} image files in {directory}", flush=True)
    rows: List[dict] = []
    for idx, fp in enumerate(files, start=1):
        entry = str(fp.relative_to(directory))
        label = canonical_label_from_path(entry, class_names)
        if label is None:
            continue
        case_id = infer_candidate_case_id(entry)
        if hash_mode == "decoded_image":
            image_hash = sha256_image(Image.open(fp).convert("RGB"))
        elif hash_mode == "raw_bytes":
            image_hash = file_sha256(fp)
        else:
            raise ValueError(f"Unknown hash_mode: {hash_mode}")
        rows.append(
            {
                "image_path": str(fp),
                "sha256": image_hash,
                "source_archive": directory.name,
                "label": label,
                "candidate_case_id": case_id,
                "original_split": split,
            }
        )
        if idx % progress_every == 0:
            print(f"[SAMPLE TABLE] {split}: hashed {idx}/{len(files)}", flush=True)
    return rows


def _build_rows_from_zip(
    split: str,
    zip_path: Path,
    class_names: List[str],
    hash_mode: str,
    progress_every: int,
) -> List[dict]:
    """Build sample-table rows from a zip archive."""
    entries = list_image_entries(zip_path)
    print(f"[SAMPLE TABLE] {split}: {len(entries)} image entries in {zip_path}", flush=True)
    rows: List[dict] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for idx, entry in enumerate(entries, start=1):
            label = canonical_label_from_path(entry, class_names)
            if label is None:
                continue
            case_id = infer_candidate_case_id(entry)
            image_path = encode_zip_path(zip_path, entry)
            if hash_mode == "decoded_image":
                with zf.open(entry) as f:
                    image = Image.open(io.BytesIO(f.read())).convert("RGB")
                image_hash = sha256_image(image)
            elif hash_mode == "raw_bytes":
                with zf.open(entry) as f:
                    image_hash = sha256_bytes(f.read())
            else:
                raise ValueError(f"Unknown hash_mode: {hash_mode}")
            rows.append(
                {
                    "image_path": image_path,
                    "sha256": image_hash,
                    "source_archive": zip_path.name,
                    "label": label,
                    "candidate_case_id": case_id,
                    "original_split": split,
                }
            )
            if idx % progress_every == 0:
                print(f"[SAMPLE TABLE] {split}: hashed {idx}/{len(entries)}", flush=True)
    return rows


def build_sample_table(
    zip_splits: Dict[str, str | Path] | None = None,
    dir_splits: Dict[str, str | Path] | None = None,
    class_names: Iterable[str] = ("normal", "osmf", "wd", "md", "pd"),
    artifact_dir: Path | str = DEFAULT_ARTIFACT_DIR,
    hash_mode: str = "raw_bytes",
    progress_every: int = 500,
) -> Path:
    """
    Build the immutable ORCHID sample table and write it to CSV.

    Args:
        zip_splits: mapping {split_name: path_to_zip}. Either zip_splits or
            dir_splits must be provided.
        dir_splits: mapping {split_name: path_to_directory}. Use this for
            extracted trees such as those downloaded by Kaggle on Lightning AI.
        class_names: canonical class names to extract.
        artifact_dir: where to write orchid_sample_table.csv.
        hash_mode: "raw_bytes" (fast) or "decoded_image" (slow). Both detect
            exact duplicates.
        progress_every: print progress every N images.

    Returns:
        Path to the written CSV.
    """
    if zip_splits is None and dir_splits is None:
        raw = ROOT / "model" / "data" / "raw"
        zip_splits = {
            "train": raw / "train_new.zip",
            "val": raw / "val.zip",
            "test": raw / "test.zip",
        }

    artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    csv_path = artifact_dir / "orchid_sample_table.csv"

    class_names = list(class_names)
    rows: List[dict] = []

    if zip_splits:
        for split, zip_path in zip_splits.items():
            rows.extend(_build_rows_from_zip(split, Path(zip_path), class_names, hash_mode, progress_every))
    elif dir_splits:
        for split, directory in dir_splits.items():
            rows.extend(_build_rows_from_directory(split, Path(directory), class_names, hash_mode, progress_every))

    rows.sort(key=lambda r: (r["original_split"], r["image_path"]))

    rows.sort(key=lambda r: (r["original_split"], r["image_path"]))

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "image_path",
                "sha256",
                "source_archive",
                "label",
                "candidate_case_id",
                "original_split",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"[SAMPLE TABLE] Wrote {len(rows)} rows to {csv_path}")
    return csv_path


def load_sample_table(csv_path: Path | str | None = None) -> List[dict]:
    """Load the sample table CSV."""
    if csv_path is None:
        csv_path = DEFAULT_ARTIFACT_DIR / "orchid_sample_table.csv"
    with open(csv_path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarize_sample_table(rows: List[dict]) -> dict:
    """Return a compact summary of the sample table."""
    split_counts: Dict[str, int] = defaultdict(int)
    label_counts: Dict[str, int] = defaultdict(int)
    case_ids: Dict[str, set] = defaultdict(set)
    for row in rows:
        split_counts[row["original_split"]] += 1
        label_counts[row["label"]] += 1
        case_ids[row["original_split"]].add(row["candidate_case_id"])

    return {
        "total_images": len(rows),
        "per_split_images": dict(split_counts),
        "per_label_images": dict(label_counts),
        "per_split_cases": {k: len(v) for k, v in case_ids.items()},
        "unique_cases": len(set().union(*case_ids.values())),
    }


def main():
    csv_path = build_sample_table()
    rows = load_sample_table(csv_path)
    summary = summarize_sample_table(rows)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
