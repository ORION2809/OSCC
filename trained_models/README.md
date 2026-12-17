# Trained models

Recovered on 2026-12-17 from the Lightning AI Studio `optimize-training-devbox`, where every
OralPath training run was done (June–July 2026). None of these files were in git before.

## Runs

| Run | Task | Backbone | Test accuracy | Test macro-F1 | Files |
|---|---|---|---|---|---|
| **Run B (best)** | 5 classes: normal / osmf / wd / md / pd | UNI, last 2 blocks + norm fine-tuned | 0.48 | **0.48** | `stage2_run_b/` |
| Run C | 3 classes: wd / md / pd | UNI, last 4 blocks fine-tuned | 0.47 | 0.44 | `other_runs/stage2_run_c/` (report only) |
| Run A | 5 classes | UNI, frozen | 0.30 | 0.26 | `other_runs/stage2_run_a/` (report only) |
| Case-disjoint | 5 classes, patient-separated split | UNI, frozen | not recorded | (val 0.31) | `other_runs/stage2_case_disjoint/` (report only) |
| Run D (MIL) | 3 classes: wd / md / pd, slide level, patient-separated split, 15 test slides | attention MIL on UNI embeddings | 0.33 | 0.24 | `stage2_run_d_mil/` |
| MIL production | slide level | — | embeddings finished, training never ran | — | `other_runs/mil_prod/` (logs) |

Per-class Run B test F1: normal 0.53, osmf 0.57, wd 0.49, md 0.38, pd 0.44.

## Read these numbers with two caveats

1. **ORCHID's own train/val/test split leaks.** `model/data/qa/artifacts/integrity_report.json`
   finds 149 patients with patches on both sides of the split and 61 images that appear
   byte-for-byte in both train and test. Runs A, B and C use that split, so their test scores are
   optimistic. The case-disjoint run is the honest measurement, and it only reached 0.31 on
   validation.
2. **UNI was loaded without its LayerScale weights.** `Stage2GradingModel` loads UNI with
   `transformers.AutoModel`, which builds the ViT without LayerScale and discards all 48
   `blocks.*.ls1.gamma` / `ls2.gamma` tensors as "unexpected". Every run therefore trained on
   features that are not the ones Mahmood Lab published, which may explain why even the frozen
   linear probe (Run A) is weak. For new runs, load UNI the way its model card does:
   `timm.create_model("hf-hub:MahmoodLab/UNI", pretrained=True, init_values=1e-5, dynamic_img_size=True)`.

## Run B files

The 1.2 GB training checkpoint was split into its trained parts. Everything else in the
backbone is stock UNI, checked tensor by tensor, so stock UNI plus these parts rebuilds the
original checkpoint exactly (verified: 298 tensors, 0 differences).

| File | What | Where |
|---|---|---|
| `head.pt` | trained head, 1,054,725 parameters (1024 → 1024 → 5 MLP) | here |
| `metadata.json` | class order, full training config, validation and test metrics | here |
| `load_run_b.py` | rebuilds the model and classifies an image | here |
| `uni_finetuned_blocks22.pt`, `uni_finetuned_blocks23.pt`, `uni_finetuned_norm.pt` | fine-tuned UNI layers, 25,194,496 parameters | **not in this repo** |

The three `uni_finetuned_*` files are modified UNI weights. UNI's licence (CC BY-NC-ND 4.0, and
the Hugging Face access terms) does not allow publishing them, so they are kept privately. Their
SHA-256 hashes are in `SHA256SUMS` so a private copy can be checked.

Rebuild and classify, from the repo root, with a Hugging Face token that has UNI access:

```bash
python trained_models/stage2_run_b/load_run_b.py --layers-dir /path/to/private/layers --image patch.png
```

Preprocessing is resize to 224×224 and ImageNet normalisation (Run B was trained without Macenko
stain normalisation). Output follows the Level 1 contract: `label`, `confidence`,
`class_probabilities`, `model_version`, `disclaimer`.

The model only rebuilds identically with the same UNI loading path, so keep the library versions
it was trained with: Python 3.12.3, torch 2.12.1, transformers 5.12.1, timm 1.0.27. If a newer
`transformers` starts keeping LayerScale, the rebuilt model will differ from the trained one.

## Run D (MIL) files

`best_model.pth` is the attention-MIL aggregator only (1.6 MB). It contains no UNI weights; it
runs on UNI patch embeddings produced by `model/training/mil/extract_embeddings.py`.
`summary.json` has its settings (top-k 70, focal loss γ 2.5) and `test_eval_best.json` has
per-slide predictions. Its split file `model/data/qa/artifacts/orchid_case_disjoint_split.csv`
was not recovered; rebuild it with `scripts/build_lightning_case_disjoint_split.py` (the
case-to-split assignment is also in `model/data/qa/artifacts/case_split_map.json`).
