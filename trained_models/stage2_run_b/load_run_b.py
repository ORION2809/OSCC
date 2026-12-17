"""Rebuild OralPath Stage 2 Run B from its saved parts and classify an image.

Run B is the best Stage 2 model: 5-class grading (normal / osmf / wd / md / pd) on a UNI
backbone whose last two transformer blocks and final norm were fine-tuned, plus a
1024-unit MLP head. Test accuracy 0.48, macro-F1 0.48 (see stage2_report.json).

The 1.2 GB training checkpoint was split into:
  head.pt                     the trained head (this folder)
  uni_finetuned_blocks22.pt   fine-tuned UNI layers. These are modified UNI weights, which
  uni_finetuned_blocks23.pt   UNI's licence does not allow publishing, so they are kept
  uni_finetuned_norm.pt       outside this public repo (pass their folder with --layers-dir).
Every other backbone weight is stock MahmoodLab/UNI (checked tensor by tensor), so stock UNI
from Hugging Face plus these parts is exactly the original checkpoint.

Usage, from the repo root, with a Hugging Face token that has access to MahmoodLab/UNI:
  python trained_models/stage2_run_b/load_run_b.py --layers-dir /path/to/layers --image patch.png
Add --verify-against stage2_best.pt to check the rebuilt model equals an original checkpoint.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.training.stage2_grading.train import Stage2GradingModel, get_transforms  # noqa: E402

LAYER_FILES = ("uni_finetuned_blocks22.pt", "uni_finetuned_blocks23.pt", "uni_finetuned_norm.pt")
USER_LABELS = {"normal": "normal", "osmf": "osmf", "wd": "wdoscc", "md": "mdoscc", "pd": "pdoscc"}


def build_model(layers_dir: Path, device: str = "cpu"):
    meta = json.loads((HERE / "metadata.json").read_text(encoding="utf-8"))
    config = meta["config"]
    m = config["model"]
    model = Stage2GradingModel(
        backbone_name=m["backbone"],
        freeze_backbone=True,
        head_hidden_dim=int(m["head_hidden_dim"]),
        dropout=float(m["dropout"]),
        num_classes=int(m["num_classes"]),
        allow_backbone_fallback=False,
        trainable_last_blocks=int(m.get("trainable_last_blocks", 0)),
        ordinal=config["training"].get("loss") == "ordinal",
    )

    head = torch.load(HERE / "head.pt", map_location="cpu", weights_only=True)
    state = dict(head["head_state_dict"])
    for name in LAYER_FILES:
        path = Path(layers_dir) / name
        if not path.exists():
            raise FileNotFoundError(f"Missing fine-tuned UNI layer file: {path}")
        state.update(torch.load(path, map_location="cpu", weights_only=True))

    result = model.load_state_dict(state, strict=False)
    if result.unexpected_keys:
        raise RuntimeError(f"Unexpected keys in saved parts: {result.unexpected_keys[:5]}")
    not_loaded = [k for k in state if k in result.missing_keys]
    if not_loaded:
        raise RuntimeError(f"Saved parts did not load: {not_loaded[:5]}")
    return model.to(device).eval(), meta, config


def verify_against(model, checkpoint_path: Path) -> None:
    original = torch.load(checkpoint_path, map_location="cpu", weights_only=False)["model_state_dict"]
    rebuilt = model.state_dict()
    diff = [k for k in original if k not in rebuilt or not torch.equal(original[k].cpu(), rebuilt[k].cpu())]
    extra = [k for k in rebuilt if k not in original]
    print(f"[VERIFY] tensors compared={len(original)} different={len(diff)} extra={len(extra)}")
    if diff or extra:
        raise SystemExit(f"Rebuilt model differs from {checkpoint_path}: {(diff + extra)[:5]}")
    print("[VERIFY] rebuilt model is identical to the original checkpoint")


def predict(model, meta, config, image_path: Path, device: str = "cpu") -> dict:
    tensor = get_transforms(config, "test")(Image.open(image_path).convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(tensor), dim=1).squeeze(0).cpu().tolist()
    names = meta["class_names"]
    best = max(range(len(probs)), key=probs.__getitem__)
    return {
        "label": USER_LABELS.get(names[best], names[best]),
        "confidence": probs[best],
        "class_probabilities": {USER_LABELS.get(n, n): p for n, p in zip(names, probs)},
        "model_version": meta["experiment_name"],
        "disclaimer": "research_use_only",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--layers-dir", required=True, type=Path, help="Folder with the uni_finetuned_*.pt files")
    parser.add_argument("--image", type=Path, help="Image to classify")
    parser.add_argument("--verify-against", type=Path, help="Original stage2_best.pt to compare with")
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, meta, config = build_model(args.layers_dir, device)
    if args.verify_against:
        verify_against(model, args.verify_against)
    if args.image:
        print(json.dumps(predict(model, meta, config, args.image, device), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
