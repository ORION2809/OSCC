"""
OralPath — Multi-source per-case embedding extraction for MIL.

Consumes a unified ``cases_manifest.json`` produced by
:mod:`model.data.datasets.orchestrator` and writes one ``{source}__{case_id}.pt``
file per case with keys:

    {
      "case_id": "<source>__<raw_case_id>",
      "raw_case_id": "<raw_case_id>",
      "source": "orchid" | "tcga_oscc" | "cptac_oscc" | "multi_oscc" | "ndb_ufes",
      "label": "wd" | "md" | "pd",
      "embeddings": torch.Tensor (N_patches, L),
      "paths": ["patch1.png", "patch2.png", ...],  # best-effort
      "backbone": "uni" | "resnet50",
      "feature_dim": int,
      "patch_size": int,
  }

Three source layouts are dispatched automatically based on fields in the manifest:

  * ``slide_path`` is set and points to a .svs/.tif file -> OpenSlide patch
    extraction at 256x256 with >= 75% tissue filtering + Reinhard normalisation,
    then UNI embeddings over the cached patches.
  * ``image_paths[0]`` ends with ``.npy`` -> Multi-OSCC patient file: load numpy
    array of shape (6, 3, H, W), convert each of the six frames to a PIL image,
    embed each.
  * Otherwise ``image_paths[0]`` is treated as a directory image_dir containing
    PNG/JPG patches (ORCHID, NDB-UFES).

This maintains backward compatibility with the original ORCHID-only ``--data_dir``
mode for users running the older script directly.

Example (Lightning):

    python model/training/mil/extract_embeddings.py \
        --manifest /home/zeus/oralpath_runs/mil_prod/cases_manifest.json \
        --output_dir /home/zeus/oralpath_runs/mil_prod/embs \
        --backbone uni \
        --patch_cache_dir /home/zeus/oralpath_data/patch_cache \
        --batch_size 32 --device cuda --resume
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.data.datasets.base import CaseRecord, canonicalize_grade
from model.data.qa.reinhard import ReinhardNormalizer

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tif", ".tiff")


# ---------------------------------------------------------------------------
# Manifest loading
# ---------------------------------------------------------------------------

def load_cases_manifest(manifest_path: Path) -> List[CaseRecord]:
    """Read ``cases_manifest.json`` and return the list of CaseRecord objects."""
    payload = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    records: List[CaseRecord] = []
    for entry in payload.get("cases", []):
        records.append(
            CaseRecord(
                case_id=entry["raw_case_id"],
                source=entry["source"],
                label=entry["label"],
                image_paths=list(entry.get("image_paths") or []),
                slide_path=entry.get("slide_path"),
                meta=entry.get("meta") or {},
            )
        )
    return records


# ---------------------------------------------------------------------------
# Backbones
# ---------------------------------------------------------------------------

def load_backbone(backbone: str, device: torch.device) -> Tuple[callable, int, callable]:
    """Load a frozen feature extractor; return (forward_fn, feature_dim, transform).

    ``forward_fn`` accepts a tensor ``(B, 3, H, W)`` already on device and
    returns CPU embeddings ``(B, L)``. ``transform`` accepts ``List[Image.Image]``
    and returns a torch tensor of shape ``(B, 3, H, W)`` on device.
    """
    if backbone == "uni":
        from transformers import AutoImageProcessor, AutoModel

        processor = AutoImageProcessor.from_pretrained("mahmoodlab/UNI", trust_remote_code=True)
        model = AutoModel.from_pretrained("mahmoodlab/UNI", trust_remote_code=True).to(device)
        model.eval()
        for p in model.parameters():
            p.requires_grad = False

        def transform(images: List[Image.Image]) -> torch.Tensor:
            return processor(images, return_tensors="pt").pixel_values.to(device)

        def forward_fn(pixel_values: torch.Tensor) -> torch.Tensor:
            with torch.no_grad():
                return model(pixel_values).last_hidden_state[:, 0, :].cpu()

        return forward_fn, 1024, transform

    if backbone == "resnet50":
        from torchvision import models, transforms

        weights = models.ResNet50_Weights.IMAGENET1K_V2
        model = models.resnet50(weights=weights)
        model.fc = nn.Identity()
        model.to(device)
        model.eval()
        for p in model.parameters():
            p.requires_grad = False
        transform = transforms.Compose(
            [
                transforms.Resize(256),
                transforms.CenterCrop(224),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ]
        )

        def transform_fn(images: List[Image.Image]) -> torch.Tensor:
            return torch.stack([transform(i) for i in images]).to(device)

        def forward_fn(pixel_values: torch.Tensor) -> torch.Tensor:
            with torch.no_grad():
                return model(pixel_values).cpu()

        return forward_fn, 2048, transform_fn

    raise ValueError(f"Unsupported backbone: {backbone}")


# ---------------------------------------------------------------------------
# Per-source image iterators
# ---------------------------------------------------------------------------

def iter_patches_for_record(
    record: CaseRecord,
    patch_cache_dir: Path,
    patch_size: int,
    normalizer: Optional[ReinhardNormalizer],
) -> Tuple[List[Image.Image], List[str]]:
    """Expand a CaseRecord into a list of PIL patches plus a paths-or-notes list.

    Dispatch:
      * ``record.slide_path`` -> OpenSlide patch extraction (cached on disk).
      * ``record.image_paths[0]`` ends with ``.npy`` -> Multi-OSCC numpy loader.
      * Otherwise: ``record.image_paths[0]`` is a directory of patch PNGs.
    """
    if record.slide_path:
        from model.data.datasets.wsi_patch_extraction import (
            PatchExtractionConfig,
            extract_patches_from_slide,
            list_cached_patches,
        )

        slide_path = Path(record.slide_path)
        if not slide_path.exists():
            return [], [f"[MISSING_SLIDE] {slide_path}"]
        case_cache = patch_cache_dir / record.source / record.case_id
        patches = list_cached_patches(case_cache, slide_path.stem)
        if patches:
            return [Image.open(p).convert("RGB") for p in patches], [str(p) for p in patches]
        patches = extract_patches_from_slide(
            slide_path=slide_path,
            cache_dir=case_cache,
            config=PatchExtractionConfig(patch_size=patch_size, stride=patch_size),
            normalizer=normalizer,
        )
        return [Image.open(p).convert("RGB") for p in patches], [str(p) for p in patches]

    if record.image_paths:
        first = record.image_paths[0]
        if first.endswith(".npy"):
            # Multi-OSCC: one (6, 3, H, W) numpy file.
            arr = np.load(first).astype(np.uint8)
            images: List[Image.Image] = []
            notes: List[str] = []
            if arr.ndim != 4 or arr.shape[0] != 6 or arr.shape[1] != 3:
                return [], [f"[BAD_NPY_SHAPE] {first} shape={tuple(arr.shape)}"]
            for i in range(arr.shape[0]):
                rgb = arr[i].transpose(1, 2, 0)  # H, W, 3
                pil = Image.fromarray(rgb).convert("RGB")
                if normalizer is not None:
                    pil = normalizer(pil)
                images.append(pil)
                notes.append(f"{Path(first).name}#{i}")
            return images, notes

        # Directory / file listing case: ORCHID-style image_dir or NDB-UFES folder.
        target = Path(first)
        if target.is_dir():
            paths = sorted(
                p for p in target.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
            )
        elif target.is_file():
            paths = [target]
        else:
            return [], [f"[MISSING] {target}"]
        images: List[Image.Image] = []
        notes: List[str] = []
        for p in paths:
            try:
                img = Image.open(p).convert("RGB")
            except Exception as exc:
                notes.append(f"[OPEN_FAIL] {p}: {exc}")
                continue
            if normalizer is not None:
                img = normalizer(img)
            images.append(img)
            notes.append(str(p))
        return images, notes

    return [], ["[EMPTY_RECORD]"]


# ---------------------------------------------------------------------------
# Embedding extraction per case
# ---------------------------------------------------------------------------

def extract_case_embeddings(
    images: List[Image.Image],
    forward_fn: callable,
    transform: callable,
    batch_size: int,
) -> torch.Tensor:
    if not images:
        return torch.empty(0)
    feats: List[torch.Tensor] = []
    for start in range(0, len(images), batch_size):
        chunk = images[start : start + batch_size]
        batch = transform(chunk)
        feats.append(forward_fn(batch))
    return torch.cat(feats, dim=0)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract per-case UNI/ResNet50 embeddings for MIL training."
    )
    parser.add_argument("--manifest", type=Path, required=True, help="cases_manifest.json from the orchestrator")
    parser.add_argument("--output_dir", type=Path, required=True)
    parser.add_argument("--backbone", type=str, default="uni", choices=["uni", "resnet50"])
    parser.add_argument("--patch_cache_dir", type=Path, default=Path("/home/zeus/oralpath_data/patch_cache"))
    parser.add_argument("--patch_size", type=int, default=256)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--device", type=str, default="auto")
    parser.add_argument("--resume", action="store_true", help="Skip cases whose .pt already exists")
    parser.add_argument("--sources", type=str, nargs="+", default=None, help="Optional source allow-list")
    parser.add_argument(
        "--stain_norm", type=str, default="reinhard", choices=["reinhard", "none"],
        help="Apply Reinhard normalization at patch load time",
    )
    args = parser.parse_args()

    if args.device == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(args.device)
    print(f"[EXTRACT] Using device: {device}")

    normalizer = None
    if args.stain_norm == "reinhard":
        normalizer = ReinhardNormalizer()
        print("[EXTRACT] Reinhard normalization enabled (OralPatho TCGA reference).")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.patch_cache_dir.mkdir(parents=True, exist_ok=True)

    records = load_cases_manifest(args.manifest)
    if args.sources is not None:
        allowed = set(args.sources)
        records = [r for r in records if r.source in allowed]
    print(f"[EXTRACT] Manifest has {len(records)} cases across sources: "
          f"{sorted(set(r.source for r in records))}")

    forward_fn, feature_dim, transform = load_backbone(args.backbone, device)
    print(f"[EXTRACT] Backbone={args.backbone} feature_dim={feature_dim}")

    skipped_resume = 0
    failed: List[Tuple[str, str]] = []
    for record in tqdm(records, desc="cases"):
        out_path = args.output_dir / f"{record.source}__{record.case_id}.pt"
        if args.resume and out_path.exists():
            skipped_resume += 1
            continue
        t0 = time.time()
        images, notes = iter_patches_for_record(
            record, args.patch_cache_dir, args.patch_size, normalizer
        )
        if not images:
            print(f"[EXTRACT][WARN] {record.source}__{record.case_id}: no patches; "
                  f"reasons={notes[:3]}")
            failed.append((record.source, record.case_id))
            continue
        emb = extract_case_embeddings(images, forward_fn, transform, args.batch_size)
        if emb.numel() == 0:
            failed.append((record.source, record.case_id))
            continue
        torch.save(
            {
                "case_id": f"{record.source}__{record.case_id}",
                "raw_case_id": record.case_id,
                "source": record.source,
                "label": record.label,
                "embeddings": emb.float(),
                "paths": notes[: min(len(notes), 256)],
                "backbone": args.backbone,
                "feature_dim": feature_dim,
                "patch_size": args.patch_size,
                "stain_norm": args.stain_norm,
            },
            out_path,
        )
        dt = time.time() - t0
        print(
            f"[EXTRACT] {record.source}__{record.case_id}: {emb.shape[0]} patches, "
            f"L={emb.shape[1]}, {dt:.1f}s"
        )

    if skipped_resume:
        print(f"[EXTRACT] Skipped {skipped_resume} already-embedded cases (--resume).")
    print(f"[EXTRACT] Failed cases: {len(failed)}")
    if failed:
        (args.output_dir / "_failed_cases.json").write_text(json.dumps(failed, indent=2))
    print(f"[EXTRACT] Done. Output: {args.output_dir}")


if __name__ == "__main__":
    main()