# OralPath version 1.0: research guide

What was built, how, and what it measured. Frozen on 17 December 2026.

For how to use the app see [USER_GUIDE.md](USER_GUIDE.md). For what comes next see
[NEXT_STAGE_PLAN.md](NEXT_STAGE_PLAN.md).

## 1. Summary

Version 1.0 is an Android app that classifies one photo of an H&E-stained oral biopsy slide into five
classes (normal, OSMF, well / moderately / poorly differentiated OSCC), entirely on the phone.

- **The app works end to end:** camera or gallery, photo quality check, result, case history, PDF
  report. It needs no internet and no developer tools.
- **The model is weak.** On 79 clean slide images run on the phone it named the exact class in 37
  (47%). It caught 41 of 47 cancers and cleared 25 of 32 non-cancers. It graded 18 of 41 cancers
  correctly.
- **It is not stable on phone-style photos.** Darker, brighter, yellow-tinted or eyepiece-ringed
  copies of the same image changed the answer in about half the cases or more.
- **Use:** testing the workflow and collecting real phone photos with pathologist labels. Not for
  diagnosis.

## 2. Goal

A free, research-only assistant for an oral pathologist or dentist with a phone and a basic
microscope, for settings without an oral pathology department. The full vision is in the repository
(`docs/VISION.md`, `docs/VISION_DIRECTOR.md`). Version 1 covers "Level 1": a five-class result for a
single image.

## 3. Timeline

| When | What |
|---|---|
| 8 to 22 June 2026 | Repository, data loaders, Colab and Kaggle training automation. Kaggle never trained: it gave no GPU. |
| 22 June to 3 July 2026 | All training on a Lightning AI Studio: Runs A, B, C, the patient-separated run, the MIL run D, and a production MIL run that crashed. |
| 17 December 2026 | Models recovered from Lightning and pushed to GitHub. Run B converted for the phone. App built, tested on a Mivi One, and frozen as 1.0. |

## 4. Data

**ORCHID** (Chaudhary et al., 2024, CC BY 4.0) is the only dataset the version 1 model was trained
on. Training used the Kaggle mirror `nazmulxdxd/orchid-oscc-classification`, with ORCHID's own split.

| Split | Normal | OSMF | WD | MD | PD | Total |
|---|---:|---:|---:|---:|---:|---:|
| Train | 1,045 | 2,095 | 2,790 | 2,699 | 1,599 | 10,228 |
| Validation | 294 | 592 | 788 | 760 | 451 | 2,885 |
| Test | 163 | 328 | 433 | 421 | 247 | 1,592 |

The test split holds 150 patients: 14 normal, 31 OSMF, 44 WD, 42 MD, 19 PD.

Three properties of this data shaped the results:

1. **The split shares patients.** Our integrity check (`model/data/qa/artifacts/integrity_report.json`
   in the repository) found 149 patients on both sides of the split and 61 images that
   are byte-for-byte identical across it. Scores on this split are optimistic.
2. **Brightness is nearly constant.** The images we measured have mean brightness 154 to 160 out of
   255. The model never saw lighting vary.
3. **Image sizes vary.** The 70 test images we sampled come in four sizes, from 1280×960 to
   2880×2048, and all are squashed to 224×224 for the model.

Other sources were downloaded to Lightning but not used: TCGA (504 graded patients, whole slides)
and Multi-OSCC (1,325 patients; the loader skipped every one). CPTAC and NDB-UFES yielded nothing.

## 5. Training runs

All runs used the UNI encoder (ViT-L/16, about 303 million parameters) with a small classifier head.

| Run | Task | What was trained | Split | Test result |
|---|---|---|---|---|
| A | 5 classes | Head only | ORCHID's own | 30% exact, macro-F1 0.26 |
| **B** | **5 classes** | **Head + last 2 UNI blocks + final norm** | **ORCHID's own** | **48% exact, macro-F1 0.48** |
| C | 3 grades (WD/MD/PD) | Head + last 4 UNI blocks | ORCHID's own | 47% exact, macro-F1 0.44 |
| Patient-separated | 5 classes | Head only | Patients kept apart | 34% exact (patches); 8 of 22 patients |
| D (MIL) | 3 grades, per slide | Attention pooling over UNI embeddings | Patients kept apart | 5 of 15 slides |
| MIL production | per slide | Never trained | | Crashed while making folds |

**Run B is the version 1 model.** Its settings (`model/training/stage2_grading/config.lightning_run_b.yaml`):

- Head: 1024 → 1024 → 5, dropout 0.35. Trainable parameters: 26,249,221 of 304,356,357.
- AdamW, learning rate 3e-4 for the head and 1e-5 for the UNI blocks, weight decay 5e-5.
- Cosine schedule with 3 warm-up epochs, 35 epochs, batch size 16, label smoothing 0.05.
- Class balance by weighted sampling.
- Augmentation: horizontal and vertical flips, rotation up to 20°, mild colour jitter.
- No stain normalisation (the Macenko reference file was missing, so it was switched off).

Run B on ORCHID's own test split (rows are the truth, columns the prediction):

| | Normal | OSMF | WD | MD | PD | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 117 | 31 | 3 | 4 | 8 | 0.72 |
| OSMF | 100 | 182 | 29 | 10 | 7 | 0.55 |
| WD | 36 | 54 | 199 | 56 | 88 | 0.46 |
| MD | 25 | 26 | 100 | 126 | 144 | 0.30 |
| PD | 5 | 15 | 44 | 42 | 141 | 0.57 |

Collapsed to cancer vs not cancer, that is 85% of cancers caught and 88% of non-cancers cleared.

## 6. Known flaws in the training

1. **UNI was loaded without its LayerScale weights.** `Stage2GradingModel` loads UNI with
   `transformers.AutoModel`, which builds the network without LayerScale and reports all 48
   `ls1.gamma` / `ls2.gamma` tensors as unexpected. Every run therefore used features that are not the
   published UNI features. The fix is to load it as its model card shows:
   `timm.create_model("hf-hub:MahmoodLab/UNI", pretrained=True, init_values=1e-5, dynamic_img_size=True)`.
2. **Run B has no patient-separated score.** The only patient-separated measurement is of the frozen
   variant: 34% exact class, 67% of cancers caught, 69% of non-cancers cleared.
3. **The production MIL run never trained.** It tried to make 5 folds out of 2 groups and stopped.

## 7. Recovering the models

The checkpoints were never in git (`.gitignore` excluded `*.pt`) and existed only on the Lightning
Studio, under `/home/zeus/oralpath_runs`.

- Run B's 1.2 GB checkpoint was split into the parts that were trained: the head (1,054,725
  parameters, 4 MB) and the fine-tuned UNI layers (25,194,496 parameters, about 100 MB).
- The other 268 backbone tensors were compared with stock UNI and are identical.
- Rebuilding from stock UNI plus the parts gives the original checkpoint exactly: 298 tensors compared,
  0 different.
- UNI revision used: `b55a5ec6cade1a39edfe6534189a9b8ca7a022f0`.

Where things are:

| What | Where |
|---|---|
| Head, fine-tuned UNI layers, settings, loader | GitHub `ORION2809/OSCC`, folder `trained_models/stage2_run_b/` |
| The phone model | `trained_models/phone_model/`, in 13 parts that the app build joins |
| Reports and logs of every run | `trained_models/other_runs/` |
| Training code that had only been on Lightning | `model/` |
| Android app source | `android/` |
| Conversion and phone-test tools | `tools/phone/` |
| This folder | `releases/v1.0/`, without the APK, which is rebuilt from `android/` |

`RESUME.md` at the top of the repository explains how to continue from a fresh clone.

## 8. Converting the model for the phone

Script: `source/convert_run_b.py`. It ran on the Mac with torch 2.15.0, transformers 5.12.1,
timm 1.0.27, onnx 1.23.2 and onnxruntime 1.32.0.

1. Rebuild Run B from stock UNI, the head and the fine-tuned layers.
2. Check it against the result recorded on Lightning for one test image: largest difference in any
   class probability 7e-7.
3. Export to ONNX with softmax included (input `pixel_values` 1×3×224×224, output `probs` 1×5).
   This is the exact model, 1,220 MB.
4. Quantise the weights to 8 bits (`quantize_dynamic`, per channel). This is the small model, 309 MB,
   and the one inside the APK.

Small vs exact model on the phone, same 79 clean images:

| | Small (in the app) | Exact |
|---|---|---|
| Exact class right | 37 of 79 | 40 of 79 |
| Cancers caught / non-cancer cleared | 41 of 47 / 25 of 32 | 42 of 47 / 25 of 32 |
| Time per image | 1.0 s | 3.2 s |
| App memory | 0.44 GB | 1.3 GB |

The two gave the same class on 76 of 79 images.

## 9. The app

Kotlin and Jetpack Compose, package `com.oralpath`, Android 10 or later, 64-bit ARM. Built with
Android Gradle Plugin 9.4.0, Kotlin 2.3.21, CameraX 1.7.0 and ONNX Runtime Android 1.32.0. The APK is
377 MB because the small model is inside it; on first launch the app copies the model to its own
storage (about 4 seconds on the test phone).

| File | Job |
|---|---|
| `Classifier.kt` | Runs the ONNX model on the CPU and prepares the image |
| `ImageQuality.kt` | The photo guard |
| `Cases.kt` | Case storage, summary wording, certainty wording |
| `Report.kt` | The PDF report |
| `CameraScreen.kt`, `Screens.kt` | Camera and the other screens |
| `AppViewModel.kt`, `MainActivity.kt` | App logic and the test hooks |

**Image preparation.** Portrait photos are turned sideways. The whole image is then squashed to
224×224 without cropping, as training did, and normalised with the ImageNet mean and spread. The
resize is done by halving and then bilinear scaling, which is close to, but not the same as, the
resize used in training. That difference flipped 1 of the first 9 test images, a near-tie.

**Photo guard.** Each warning has a threshold taken from the phone test in section 10.

| Check | Warns when |
|---|---|
| Stain colours | Under 60% of the lit picture is pink or purple (red and blue both clearly above green) |
| Sharpness | Variance of the Laplacian under 60 |
| Eyepiece ring | More than 25% of the picture is near black |
| Brightness | Mean of the lit area under 120 or over 185 (training images: 154 to 160) |
| Colour cast | On empty glass, red and blue differ by more than 25 |
| Blank | More than 40% of the picture is near white |

**Result wording.** The summary always names the runner-up when it has 20% or more and gives the
total for all cancer grades. Certainty has three levels: higher (top class 60% or more, and no
warnings), low (under 60%), and not reliable (any warning).

**Privacy.** The app requests only the camera. ONNX Runtime's library adds an internet permission and
a telemetry start-up component to any app that includes it; the manifest removes both. Cases are
stored inside the app and leave the phone only in a shared PDF.

## 10. The phone test

Phone: Mivi One, Snapdragon 4 Gen 2, 8 GB RAM, Android 16. Every image went through the app's own
classifier and image preparation, using a test hook driven over USB. Scripts are in `source/`, raw
results in `test-results/`.

**Test sets**

| Set | Images | What |
|---|---:|---|
| Clean | 79 | ORCHID test images as scanned: 14 per class picked across patients, plus 9 from the first check |
| Altered | 180 | 15 of the clean images (3 per class), each changed 12 ways to imitate a phone photo |
| Not tissue | 12 | Blank, black, plain pink, noise, patterns, a text page and four ordinary photos |

All 271 ran with no failures. A second full run gave the same class on 271 of 271.

**Clean images, small model** (rows are the truth)

| | Normal | OSMF | WD | MD | PD |
|---|---:|---:|---:|---:|---:|
| Normal (16) | 10 | 5 | 0 | 1 | 0 |
| OSMF (16) | 1 | 9 | 3 | 3 | 0 |
| WD (15) | 0 | 4 | 3 | 4 | 4 |
| MD (16) | 1 | 1 | 3 | 6 | 5 |
| PD (16) | 0 | 0 | 2 | 5 | 9 |

- Exact class: 37 of 79. Normal / OSMF / cancer: 60 of 79.
- Cancers caught: 41 of 47. Non-cancers cleared: 25 of 32.
- Right grade among cancers called cancer: 18 of 41, with 6 swaps between WD and PD.
- When the top class had 60% or more: 10 of 11 right. Under 60%: 27 of 68 right.

**Altered images.** "Same answer" compares with the unaltered image.

| Change | Same answer | Exact class right (unaltered: 8 of 15) | Guard warned |
|---|---:|---:|---:|
| Phone held upright | 15 of 15 | 8 | 0 |
| Mild blur | 15 of 15 | 8 | 0 |
| Small, heavily compressed | 14 of 15 | 8 | 0 |
| Strong blur | 12 of 15 | 7 | 10 |
| Mirrored | 12 of 15 | 10 | 0 |
| Upside down | 9 of 15 | 9 | 0 |
| Zoomed in 2× | 8 of 15 | 7 | 0 |
| Washed out | 7 of 15 | 7 | 15 |
| Eyepiece ring | 7 of 15 | 5 | 15 |
| Yellow tint | 5 of 15 | 3 | 13 |
| Small eyepiece circle | 5 of 15 | 3 | 15 |
| Darker | 4 of 15 | 5 | 15 |

With a yellow tint the model's average confidence rose to 70% while its accuracy fell to 3 of 15.

**Not tissue.** The model gave every image a class. Seven of the 12 got 60% to 92%; a plain pink
field was called MD-OSCC at 61%. The guard flagged 11 of 12. The one it missed is a purple and pink
photo.

**Guard false alarms.** None on the 79 clean images.

**Does correcting the colours help?** `source/try_normalisation.py` matched each photo's colour
statistics to the training images before the model. It raised yellow-tinted photos from 3 to 8 right
and dark ones from 5 to 7, but it changed the answer on 27 of 70 clean images. The instability is in
the model, so version 1.0 warns about bad photos and does not try to correct them.

## 11. What version 1.0 can and cannot be used for

- **Can:** test the capture-to-report workflow; give a rough cancer / not-cancer second opinion on a
  well-taken photo; collect phone photos and pathologist labels for version 2.
- **Cannot:** grade tumours reliably; be trusted on a photo with a quality warning; stand in for a
  diagnosis in any setting.

## 12. How to reproduce

In the repository, use the tools in `tools/phone/` and follow `RESUME.md`; they do the same with
paths inside the repository. The commands below are how it ran on the original computer, in a
working folder that holds `OSCC/`, `oralpath-convert/` and `models/`.

```bash
# 1. Convert Run B (needs stock UNI in models/uni_b55a5ec6; the head and layer files are in OSCC/trained_models)
cd oralpath-convert && .venv/bin/python convert_run_b.py

# 2. Build the APK (copies of the small model go in app/src/main/assets, which is not in git)
cp out/oralpath_run_b_int8.onnx ../OSCC/android/app/src/main/assets/
cd ../OSCC/android && ./gradlew assembleRelease

# 3. Phone test: build the image sets, push them, run, summarise
cd ../../oralpath-convert && .venv/bin/python make_quality_sets.py
adb push quality_sets/. /sdcard/Android/data/com.oralpath/files/
python3 phone_quality_run.py INT8 && python3 analyze_quality.py INT8
```

The APK is signed with this Mac's debug key. A build signed on another computer will not install
over it; uninstall first.

## 13. What is in this folder

| Item | What |
|---|---|
| `OralPath-v1.0.apk` | The app, with the model inside (the phone model is the file `assets/oralpath_run_b_int8.onnx` in the APK, which is a zip archive) |
| `USER_GUIDE.pdf`, `USER_GUIDE.md`, `images/` | The user guide and its pictures |
| `RESEARCH_GUIDE.md` | This document |
| `NEXT_STAGE_PLAN.md` | The plan for version 2 |
| `sample-report.pdf` | A report produced by the app |
| `sample-images/` | Nine ORCHID test images for trying the app without a microscope |
| `test-results/` | Raw phone results and the conversion check |
| `source/` | The app source as built, and the conversion and test scripts |
| `SHA256SUMS.txt` | Checksums of the files above |

## 14. Licences and credit

- **ORCHID images:** CC BY 4.0. Chaudhary N. et al., "ORCHID: Oral Cancer Histology Image Database",
  2024. The sample images here come from its test split.
- **UNI:** CC BY-NC-ND 4.0, with access granted per person on Hugging Face (Chen et al., Nature
  Medicine 2024). The APK and `trained_models/stage2_run_b` contain weights derived from UNI.
  Rebuilding the model from its parts needs UNI access on Hugging Face.
- **App and scripts:** no licence chosen yet.
