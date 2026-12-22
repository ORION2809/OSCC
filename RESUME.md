# Resume guide

How to pick this project up again from this repository alone, on any computer.

**Working on the paper? Start with [paper/HANDOVER.md](paper/HANDOVER.md)** (22 December 2026): the current manuscript, its supplement
additions, the scripts and results behind them, what is still open, and which branch to work on.

State: **version 1.0, frozen on 17 December 2026.** What it is and how it was measured:
[releases/v1.0/RESEARCH_GUIDE.md](releases/v1.0/RESEARCH_GUIDE.md).

What to do next, since 18 December 2026: **[docs/portability/PLAN.md](docs/portability/PLAN.md)**, a model
and a test that work across image collections and do not rely on which microscope took the picture
(section 9 below). It replaces the research direction in
[releases/v1.0/NEXT_STAGE_PLAN.md](releases/v1.0/NEXT_STAGE_PLAN.md); the app fixes listed there still stand.

## 1. What is in this repository

| Folder | What |
|---|---|
| `android/` | The Android app (Kotlin, Jetpack Compose) |
| `trained_models/stage2_run_b/` | The version 1 model as trained: head, fine-tuned UNI layers, settings, loader |
| `trained_models/phone_model/` | The same model converted for the phone, in 13 parts; the app build joins them |
| `trained_models/other_runs/`, `trained_models/stage2_run_d_mil/` | Reports and logs of the other training runs, and the MIL model |
| `model/` | Training, data and evaluation code |
| `tools/phone/` | Convert the model for the phone, test on a phone, rebuild the user guide |
| `tools/portability/` | The portability study: fetch collections, measure them, encoder features, transfer tests |
| `docs/portability/` | Its plan, first results, and the evidence files behind the two findings |
| `releases/v1.0/` | The frozen release: guides, pictures, sample images, test results |
| `docs/`, `scripts/` | The original plans, and the Colab and Kaggle automation from June 2026 |

## 2. Set up a computer

```bash
git clone https://github.com/ORION2809/OSCC.git
cd OSCC

# Python 3.12, for the tools and for training
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r tools/phone/requirements.txt
```

For the app you also need JDK 17 and the Android SDK (platform 36). Tell Gradle where the SDK is,
either with the `ANDROID_HOME` environment variable or in `android/local.properties`:

```
sdk.dir=/path/to/Android/sdk
```

## 3. Build and install the app

```bash
cd android
./gradlew assembleRelease
adb install -r app/build/outputs/apk/release/app-release.apk
```

The build joins the phone model parts into `android/app/src/main/assets/` and checks the result
against its checksum. The APK is about 377 MB.

The APK is signed with the debug key of the computer that builds it. A phone that has a build from
another computer must uninstall it first, which deletes its cases.

## 4. Rebuild the phone model from the trained weights

Only needed after retraining or changing the conversion. The tested phone model is already in
`trained_models/phone_model/`.

```bash
huggingface-cli login                       # an account that has accepted MahmoodLab/UNI
python tools/phone/fetch_uni.py             # stock UNI, 1.2 GB, into work/
python tools/phone/convert_run_b.py         # writes work/phone_model/*.onnx and checks them
python tools/phone/model_parts.py split     # replaces the parts in trained_models/phone_model
```

`convert_run_b.py` rebuilds Run B from stock UNI plus the head and layers in git, checks it against
the result recorded when it was trained, and compares the phone version with the original on the
nine sample images.

## 5. Test on a phone

Connect an Android phone with USB debugging on, install the app and open it once.

```bash
python tools/phone/analyze_quality.py                 # the frozen version 1.0 results, no phone needed

python tools/phone/fetch_test_images.py               # 70 ORCHID test images from Kaggle (kaggle CLI, logged in)
python tools/phone/make_quality_sets.py               # adds phone-style altered copies and non-tissue images
adb push work/quality_sets/. /sdcard/Android/data/com.oralpath/files/
adb push releases/v1.0/sample-images/. /sdcard/Android/data/com.oralpath/files/
python tools/phone/phone_quality_run.py INT8          # runs every image through the app
python tools/phone/analyze_quality.py INT8            # summary tables
```

Push the images next to each other in that folder, not into a subfolder created over adb: the app
cannot open folders that the adb shell created. `adb shell pm clear com.oralpath` removes them again.

`tools/phone/uiauto/shots.py` walks through every screen and saves screenshots, for the user guide.

## 6. Train

Start with [releases/v1.0/NEXT_STAGE_PLAN.md](releases/v1.0/NEXT_STAGE_PLAN.md). Two things must be
fixed before any new run, both described in the research guide:

1. UNI is loaded without its LayerScale weights in `model/training/stage2_grading/train.py`.
2. ORCHID's own train/test split shares patients. Use a patient-separated split
   (`scripts/build_lightning_case_disjoint_split.py`, `model/data/qa/`).

Data, all public:

| Dataset | Where |
|---|---|
| ORCHID | Kaggle `nazmulxdxd/orchid-oscc-classification`, or Zenodo records 12636426 and 12646943 |
| Multi-OSCC | Zenodo record 16842637 (34.6 GB); labels at `github.com/guanjinquan/OSCC-PathologyImageDataset` |
| TCGA oral cancer slides | NCI Genomic Data Commons; `model/data/datasets/gdc_source.py` downloads them |

`python model/training/stage2_grading/train.py --config model/training/stage2_grading/config.lightning_run_b.yaml`
is the command that trained Run B. The config's paths point at the Lightning Studio; change
`dataset.manifest` and the `logging` folders for another computer.

## 7. What is not in this repository, and where to get it

| Not here | Why | How to get it |
|---|---|---|
| Stock UNI weights | Gated on Hugging Face | `python tools/phone/fetch_uni.py` |
| Datasets | Too large; public | Section 6 |
| The exact (unquantised) phone model, 1.2 GB | Too large; rebuildable | `python tools/phone/convert_run_b.py` |
| The version 1.0 APK as tested | 377 MB; rebuildable | Section 3. The tested file is in the `OralPath-v1` folder on the original computer |
| Checkpoints of Runs A and C and the patient-separated run | 1.2 GB each; weaker than Run B | Their reports are in `trained_models/other_runs/`. The files were on the Lightning Studio |
| App signing key | Should not be public | A new debug key is created on each computer |

## 8. Services this project used

No passwords or tokens are stored in this repository.

| Service | Used for |
|---|---|
| GitHub `ORION2809/OSCC` | This repository |
| Hugging Face `MahmoodLab/UNI` | The encoder; each person needs to accept its terms |
| Kaggle | The ORCHID mirror. Kaggle gave this project's account no GPU in June 2026, probably because the account is not phone-verified |
| Lightning AI, Studio `optimize-training-devbox` | All training in June and July 2026. Runs were under `/home/zeus/oralpath_runs`, data under `/home/zeus/oralpath_data` |


## 9. The portability study (started 18 December 2026)

Read [docs/portability/PLAN.md](docs/portability/PLAN.md) first: what was found, what is being built, the
stages and their pass marks. Section 7 of the plan lists the commands in order. The settings were frozen
on 19 December and then run once on each collection kept aside (CPTAC-HNSCC, the rest of Alexandria,
SinaiU-OMP, then the Gdańsk slides), and tumour grade once on CPTAC:
[docs/portability/CONFIRMATION.md](docs/portability/CONFIRMATION.md). No public collection is left
untouched. The largest open gap is carcinoma against benign tumours: a second judge beside the frozen
method closes more than half of it (`tools/portability/benign_aware.py`; plan, sections 0 and 2.19), and
its repaired recipe still needs a collection with benign tumours that has not been seen. One is waiting:
access to HISTAI's slides (`histai/HISTAI-mixed` on Hugging Face) was requested on 19 December from the owner's
account. When it is granted: the cases to use are already fixed in `features/portability/lists/histai_mixed_cases.json`
(`tools/portability/histai_cases.py`), the plan and marks are in `CONFIRMATION.md` sections 14 and 16, the reader is
written and tested on another slide collection (`histai_features.py`, `tiff_slide.py`), and the scoring script is written
and rehearsed on stand-in slides (`confirm_histai.py`). What is left: `python tools/portability/histai_features.py probe`,
then `ORALPATH_ENCODERS=uni,phikon python tools/portability/histai_features.py`, then `confirm_histai.py`, once.
Only `histai/HISTAI-metadata` (a pointer to the case list) had been granted on 21 December; the slides had not.

Added 21 December. When cancer is rare among a lab's pictures the frozen self-teaching step falls below the experts'
plain combination (`prevalence.py`); an anchored step that leans on the ten known non-cancer pictures does not
(`adapt2.py`, chosen in `prevalence_dev.py`; `CONFIRMATION.md` section 15). It is "version 2": development only, to be
confirmed on HISTAI. `ablation.py` says what each part is worth; `self_check.py` shows that no label-free reading
tells how well the method does on a lab. `new_lab.py` is the whole method as one command for a new lab's folder of
pictures ([docs/portability/NEW_LAB.md](docs/portability/NEW_LAB.md)); `new_lab_check.py` checks it. The manuscript
draft is [docs/portability/MANUSCRIPT.md](docs/portability/MANUSCRIPT.md); its numbers are pulled from the evidence
files by `paper_numbers.py` and its figures drawn by `figures.py`; what is left before submission is in
`docs/portability/MANUSCRIPT_TODO.md`.

Added 21 December, afternoon. Whole slides: every Gdańsk slide now has 64 tiles (`store_gumed_more`), and a rule fixed
beforehand chose 64 tiles with the highest tile (`tiles_study.py`; beside a model trained inside on the same tiles in
`tiles_more.py`). It is development, and it is written into HISTAI's plan as one further analysis: `confirm_histai.py`
already computes it, so the HISTAI steps above are unchanged. The tool has it as an option
(`new_lab.py --tiles 64 --slide-summary highest`). Published label-free adaptation methods on the same pools:
`uda_baselines.py` (settings checked in `docs/portability/evidence/reference_checks/verify_refs_D.md`). Age, sex and
site of the tumour: `fetch_demographics.py`, `subgroups.py`. What another computer's arithmetic can move:
`precision_check.py`. The manuscript has all of these (new section 3.5, tables S12 to S19).
A third blinded sheet for the pathologist (the deciding field of 57 Gdańsk slides): `gumed_tile_sheet.py`, PDF in
`work/portability/out/` (not on GitHub; the script rebuilds it). Her answers on all three sheets: `score_review.py`.

```bash
pip install -r tools/phone/requirements.txt -r tools/portability/requirements.txt
python tools/phone/fetch_uni.py                         # stock UNI into work/
python tools/portability/orchid_confound.py             # needs orchid_image_sizes.py to have run once
```

Working files go to `work/portability/` (not in git): downloaded images, feature stores
(`out/store_<collection>/`), result files. The evidence that should not be lost is copied to
`docs/portability/evidence/`.

The computed features of every collection are kept in git under `features/portability/` (about
990 MB: two encoders, scales of about 0.40, 0.57 and 0.80 um per pixel), so nothing has to be
downloaded to repeat the analysis:

```bash
python tools/portability/sync_stores.py restore     # after a fresh clone: features -> work/portability/out
python tools/portability/portable.py                # the method on every held-out collection
python tools/portability/scoreboard.py              # the whole result: docs/portability/SCOREBOARD.md
python tools/portability/confirm_cptac.py           # the frozen method on the scanned slides kept aside
python tools/portability/confirm_kept_aside.py alexandria   # ... on the rest of Alexandria (also: sinai, sinai_each)
python tools/portability/grading.py                 # tumour grade between three labs, every scale
python tools/portability/confirm_grade_cptac.py     # tumour grade on CPTAC, kept aside
python tools/portability/confirm_gumed.py           # the frozen method on the Gdańsk slides
python tools/portability/benign_aware.py develop    # benign tumours: round 1 on SinaiU-OMP (then develop2, develop3)
python tools/portability/benign_aware.py confirm    # the round 2 recipe on the Gdańsk slides
python tools/portability/benign_aware.py safety     # the round 3 recipe on CPTAC and the rest of Alexandria
python tools/portability/gumed_by_case.py           # the Gdańsk scores read by case
python tools/portability/prevalence.py              # every collection with cancer thinned to a half ... a fiftieth
python tools/portability/prevalence_dev.py          # which self-teaching step holds up (then prevalence_dev2.py: with two judges)
python tools/portability/ablation.py                # one pooled model, single experts, plain average, combination, self-teaching
python tools/portability/self_check.py              # can the method tell how well it does? (no)
python tools/portability/new_lab_check.py scores    # new_lab.py computes the frozen method (CPTAC, slide for slide)
python tools/portability/collection_counts.py       # counts for the manuscript's table of collections
python tools/portability/paper_numbers.py           # docs/portability/PAPER_NUMBERS.md from the evidence files
python tools/portability/figures.py                 # docs/portability/figures/ from the evidence files
python tools/portability/robustness.py              # fourth plan: ablation, share of cancer, label-free self-estimate (ROBUSTNESS.md)
python tools/portability/prevalence_guard.py develop   # fifth plan: anchored adaptation, development (then: confirm)
python tools/portability/sync_stores.py save        # after computing new features: copy them back, then commit
```

Checked on 19 December 2026: a fresh clone of `main`, `sync_stores.py restore`, then `confirm_cptac.py`,
`confirm_kept_aside.py` (alexandria, sinai, sinai_each), `grading.py` and `confirm_grade_cptac.py` give
result files identical to those in `docs/portability/evidence/`. No picture and no encoder is needed for that.
Checked again the same day for the benign-tumour work, from a clean checkout of the pushed commit: `confirm_gumed.py`,
`benign_aware.py` (develop, develop2, develop3, confirm, safety), `gumed_by_case.py` and `gumed_by_cancer.py` give result
files identical to the evidence. `benign_aware.py` sets itself to one thread for that: with several, a few figures on the
largest set (ORCHID) moved by 0.001 to 0.002 from run to run.

Checked on 21 December 2026, from a clean clone of the pushed commit after `sync_stores.py restore`: `new_lab_check.py scores`,
`self_check.py`, `collection_counts.py`, `prevalence_dev.py`, `prevalence_dev2.py` and `ablation.py` give result files identical to
the evidence; `paper_numbers.py` rewrites `PAPER_NUMBERS.md` unchanged.

Correction, 21 December, afternoon: this paragraph also said that `figures.py` rewrote every figure unchanged. That check
compared nothing: the figure files were not in the repository (a rule in `.gitignore` left out every PNG and PDF below
`docs/portability/figures/`), so the draft on GitHub had no pictures either. They are tracked since commit
`938ee4c`; drawn again on this computer the PNG files are identical byte for byte, and the PDF files no longer carry a
date, so they are identical from run to run as well.

Raw pictures are deleted once their features exist; the fetch tools below bring them back.

| Collection | How it gets here |
|---|---|
| Rahman (1,224 images, 3.1 GB) | `python tools/portability/fetch_parallel.py rahman` |
| ORCHID (57 GB) | Streamed: `python tools/portability/stream_features.py orchid 20` fetches, embeds and deletes |
| Alexandria (0.7 GB, 1,778 files) | `python tools/portability/fetch_parallel.py alexandria` takes it from a public copy on Kaggle (`shuvoalok/duplicate-aware-oscc-datset`, folder "Alexandria OSCC") and keeps only files whose SHA-256 is in Mendeley's listing (`7m9zkcx539`), under Mendeley's names. Mendeley itself refuses scripted downloads. Then `python tools/portability/scale_tool.py measure alexandria` and `ORALPATH_ENCODERS=uni,phikon python tools/portability/stream_features.py alexandria dense`. The teacher and the scoreboard row use only the 542 pictures listed in `features/portability/lists/alexandria_seen_before_confirmation.json` |
| SinaiU-OMP (0.6 GB, 303 files) | `python tools/portability/fetch_parallel.py sinai` takes it from Kaggle (`radwahashiesh/sinaiu-omp-dataset`) and checks every file against Mendeley's SHA-256 (`y9cjhmf8rz`). Then the commands at the top of `tools/portability/confirm_kept_aside.py`; `stream_features.py sinai_each dense` is the variant with a scale read for each picture. `shared_content.py sinai` looks for re-saved copies of other collections' pictures |
| NDB-UFES (1.7 GB) | `python tools/portability/fetch_parallel.py ndb` |
| Gdańsk slides (566 slides of 0.5 to 13 GB each) | Never downloaded: `python tools/portability/gumed_features.py list` builds the slide list from the DOI registry and the catalogue's viewer (the list is in `features/portability/lists/gumed_slides.json`), then `ORALPATH_ENCODERS=uni,phikon python tools/portability/gumed_features.py` reads 16 tiles per slide through the viewer's image interface (1.2 GB in all, about 1.5 hours). Do not request a slide's own download address: it streams a whole archive, and a request cut short keeps their server busy |
| DOLCHID (1.2 GB of a 42.6 GB archive) | `python tools/portability/fetch_parallel.py dolchid` takes only the 262 microscope pictures from Figshare; then `scale_tool.py measure dolchid all` and `stream_features.py dolchid dense` |
| TCGA head-and-neck slides | Never downloaded: `python tools/portability/tcga_features.py` reads a few tiles per slide over the network |
| CPTAC head-and-neck slides (the collection kept aside) | Never downloaded: `python tools/portability/cptac_features.py` reads eight tiles per slide from the Imaging Data Commons' public bucket. The slide list is in `features/portability/lists/`; rebuilding it needs `pip install idc-index` |
| Multi-OSCC (34.6 GB) | Streamed: `python tools/portability/stream_features.py multioscc std` (0.40 um per pixel; `multioscc grade` for 0.57 and 0.80) fetches the two "4X" pictures of each of the 1,325 patients from Zenodo, embeds and deletes (about 3 hours; features in git). `fetch_multi_oscc_sample.py` takes a few whole patients |

A Kaggle access token is expected in `~/.kaggle/access_token`. This network is slow per connection
and fast in parallel; the fetch tools use many connections for that reason.
