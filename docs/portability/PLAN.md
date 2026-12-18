# Plan: an oral cancer model that does not read the microscope

Written 18 December 2026, after one day of tests on real images. It replaces the "magnification"
idea of 17 December, which the first test did not support.

Numbers below are AUROC unless stated: 0.5 is a coin flip, 1.0 is perfect, below 0.5 means the model
is systematically the wrong way round. "Patient" means a case folder in ORCHID.

## 1. Verdict

1. **The magnification idea was wrong.** Resampling two collections to the same physical scale did
   not improve transfer between them (section 2.1).
2. **The benchmark everyone uses is broken, in two ways nobody has reported.**
   - In ORCHID, *which camera took the picture gives away the diagnosis*. One camera (2048×1536
     images) was used only for normal and pre-cancer tissue, two others (2592×1944, 2880×2048) only
     for cancer. A rule that looks at nothing but the image size separates normal from cancer with
     97.1% accuracy (section 2.2).
   - The best published result with a modern encoder (UNI-2, "independent external validation",
     AUC 0.9992, 2026) was tested on 528 images that are all inside its own training set, byte for
     byte (section 2.5).
3. **So today nobody, including the groups ahead of us, can show that their oral cancer model
   recognises cancer and not the microscope.** The published successes (0.94 to 0.99 inside one
   collection) and the published failures (0.50 to 0.58 between collections) are both distorted by
   this.
4. **Measured fairly, the problem is half open.** On the one ORCHID camera that photographed every
   class, a plain classifier trained on a different collection reaches about 0.85 (interval 0.73 to
   0.96, small sample). Good, not good enough, and not yet proven on a third collection.
5. **The unique thing to build** is therefore three pieces that belong together:
   - a test that a model cannot pass by reading the camera,
   - the first model shown to pass it across collections from three countries,
   - a way to put that model on a new microscope with about ten normal images and no cancer labels.

## 2. What was tested on 18 December, and what came out

Encoder throughout: UNI (ViT-L/16), frozen, loaded correctly with its LayerScale weights. Classifier:
logistic regression on the averaged tile features, strength chosen by cross-validation inside the
training collection only. No label of the test collection is ever used. Samples were small on the
first day; where that matters it is said. Section 7 has the commands.

### 2.1 Matching physical scale does not fix transfer

Nuclei were used as a ruler: about 64 pixels across in ORCHID (1000×), 32 in Rahman 400×, 10 in
Rahman 100×. With the pixel size from Rahman's camera data sheet (0.16 and 0.64 µm per pixel,
assuming the usual 0.5× adapter) both Rahman values give nuclei of 5 to 6 µm, which is plausible.
Images were then resampled so nuclei have the same size in both collections ("nd16" = nuclei 16
pixels across) and cut into 224-pixel tiles.

Trained on Rahman 400× (60 images), tested on ORCHID (167 images, 61 patients):

| Same setting on both sides | whole image | nd8 | nd11 | nd16 | nd23 | nd32 | nd45 | nd64 |
|---|---|---|---|---|---|---|---|---|
| All ORCHID images | 0.74 | 0.70 | 0.65 | 0.56 | 0.40 | 0.39 | 0.33 | 0.23 |
| ORCHID, one camera only | 0.77 | 0.67 | 0.71 | 0.67 | 0.57 | 0.74 | 0.70 | 0.60 |

No pairing of settings did better than the usual whole-image pipeline. At fine scales the result on
all of ORCHID falls far below 0.5: the model's idea of "cancer" is reversed. That reversal led to
the next finding.

### 2.2 In ORCHID the camera gives away the class

Image size of all 14,705 ORCHID images, read from the first bytes of each file in the Kaggle mirror
(`tools/portability/orchid_image_sizes.py`, list saved in `evidence/orchid_image_sizes.json`). The
mirror is exact: every one of its 14,705 files has the same name, split, size and CRC-32 as the file
in the authors' Zenodo records (12636426 and 12646943), so the table describes ORCHID as published.

| Class | 1280×960 | 2048×1536 | 2592×1944 | 2880×2048 | Total |
|---|---|---|---|---|---|
| Normal | 343 | 1,159 | 0 | 0 | 1,502 |
| OSMF | 1,063 | 1,952 | 0 | 0 | 3,015 |
| Well differentiated OSCC | 3,276 | 0 | 367 | 368 | 4,011 |
| Moderately differentiated OSCC | 2,803 | 0 | 1,077 | 0 | 3,880 |
| Poorly differentiated OSCC | 1,315 | 0 | 982 | 0 | 2,297 |

Patients per class and image size: normal 3 / 11 / 0 / 0, OSMF 14 / 17 / 0 / 0, well 36 / 0 / 3 / 5,
moderate 32 / 0 / 10 / 0, poor 11 / 0 / 9 / 0. One of the 150 case folders holds two image sizes.

A rule that never looks at the tissue ("2048 wide means not cancer, 2592 or 2880 wide means cancer,
1280 wide means the commoner answer"):

| Task | Accuracy | Balanced accuracy |
|---|---|---|
| Normal against cancer | 97.1% | 88.6% |
| Normal or OSMF against cancer | 90.4% | 84.4% |

Grade is affected too: 2880×2048 images are all well differentiated, and 43% of poorly
differentiated images are 2592×1944 against 9% of well differentiated ones.

The ORCHID paper names five hospitals and two microscope set-ups but does not say that classes were
photographed on different ones, and a literature search found nobody reporting it. The 2026 papers
on leakage in ORCHID are about patients shared between train and test, which is a different fault:
a patient-level split does not remove this one.

### 2.3 The encoder sees the camera, and models use it

On the ORCHID images downloaded during the day (333 images from about 120 patients, tiles at nd32,
unless a smaller first sample is named).

- **Camera recognition, with whole patients held out and one class at a time** (so the answer cannot
  come from the diagnosis): for normal tissue the encoder tells the 2048 camera from the 1280 camera
  with AUROC 1.000 (126 against 37 images, 11 against 3 patients); for cancer it tells the 2592/2880
  cameras from the 1280 camera with 0.946 (38 against 116 images, 26 against 64 patients).
- **Inside ORCHID** (first sample, 167 images, patients kept together), normal against cancer scores
  0.96 to 0.99 when all cameras are mixed, and between 0.38 and 0.88 on the 1280 camera alone. The
  second figure is unstable because only three normal patients were photographed with that camera;
  that scarcity is itself part of the problem.
- **Trained where class and camera coincide** (non-cancer at 2048, cancer at 2592/2880), tested on
  the 1280 camera: 0.67 (interval 0.44 to 0.80).
- **Trained on Rahman 400× (160 images), tested on ORCHID:** 0.42 on all images, 0.85 (0.73 to 0.96)
  on the 1280 camera alone. The apparent collapse between collections is mostly ORCHID's camera
  effect, not a failure to recognise cancer.

### 2.4 What helped and what did not (first, small tests)

| Tried | Result |
|---|---|
| Matching physical scale | No gain (2.1). At fine scales the camera effect is strongest; whole images suffer least |
| More training images from the other collection (60 → 160) | 0.74 → 0.85 on the clean camera |
| Training on ORCHID without the camera link (one camera only, or each class's cameras moved to a common average) and testing on Rahman | 0.44–0.50 → 0.57–0.71 at nd16 to nd32; no change for whole images (0.72–0.73) |
| Removing colour, equalising sharpness and compression before the encoder | Camera recognition falls from 1.00 to 0.89 (normal) and from 0.95 to 0.52 (cancer); training where class = camera improves from 0.67 to 0.82 on the clean camera; Rahman → all ORCHID from 0.42 to 0.60 |
| Colour normalisation (Reinhard, per image) | Harmful: Rahman → clean camera falls from 0.85 to 0.64, and to 0.32 combined with blur and JPEG |
| Subtracting the camera directions from the features (up to 30) | Does not repair the reversal |
| Centring the new collection's features on their own average | Cannot change a ranking, so no effect on AUROC; it matters for the decision threshold (stage 4) |

### 2.5 The best published "external validation" is a leak

Yan, Sun and Wang (Translational Cancer Research, July 2026) trained a multiple-instance model on
UNI-2 features with the Kaggle set `mangalmanan/oscc-normal` (5,192 images) and report AUC 0.9992 on an "independent
external validation cohort": the 100× part of Rahman's Mendeley repository (528 images).

Checked here without downloading the Kaggle set, from the checksums stored in the archives:

- All 1,224 images of Rahman's repository are inside `oscc-normal` under the same file names, with
  identical size and CRC-32. The other 3,968 files are named `aug_*`.
- All 1,224 local Rahman files have the same SHA-256 as the original Mendeley listing (versions 1
  and 2), so the mirror used for the comparison is exact.

The external set is therefore a subset of the training data. Evidence files are in `evidence/`.
Independently confirmed on the way: Rahman's repository contains 16 pairs of byte-identical images,
14 of them filed once as normal and once as OSCC (28 images with contradictory labels), as Hua and
Zhou reported in 2026.

### 2.6 What this says about the groups ahead of us

| Published result | What our checks say |
|---|---|
| ORCHID three classes, patient-level split, macro-F1 0.94 (Frontiers in Oncology, Nov 2026) | A patient-level split leaves the camera link in place. How much of the 0.94 survives on one camera is unknown and is ours to measure |
| UNI-2, external AUC 0.9992 (Transl Cancer Res, 2026) | Test images are in the training set |
| Rahman → ORCHID 0.50–0.58, "scale is the dominant factor" (Frontiers in Medicine, Sep 2026) | Reproduced as 0.23–0.74 on all of ORCHID, but 0.85 on one camera. The cause is the camera link, not scale |
| Oral-to-oral leave-one-dataset-out 0.34–0.72, rescued by 50 labels per class (Cancers, 2026) | Same distortion; and where ORCHID is the new collection, a few of its labels can teach the camera |
| Multi-OSCC baselines, 1,325 patients (2025) | One hospital, never tested elsewhere. Its stated magnifications (×200, ×400, ×1000) do not fit the pictures (section 2.7) |
| Our own version 1 | Trained and tested inside ORCHID, so its numbers carry the same camera effect |

### 2.7 Multi-OSCC's magnifications are not what is stated

Each Multi-OSCC tissue section is photographed three times (files `2X`, `4X`, `10X`; the paper says
×200, ×400 and ×1000). Shrinking a zoomed photo until it matches a region of the wider photo gives
the true ratio between two magnifications without assuming anything about nuclei
(`tools/portability/multi_oscc_scale.py`, 12 patients, 24 sections, matches of 0.6 to 0.94):

| Pair | Stated ratio | Measured |
|---|---|---|
| middle against lowest | 2 | 2.5 in 20 sections, 2.0 in 2 (one patient), 2 unclear |
| highest against middle | 2.5 | 2.0 in 15 sections, 2.5 in 2 (the same patient), 7 unclear |
| highest against lowest | 5 | 5.1 in all 20 sections with a clear match |

So the middle magnification is not the stated one for most patients, and patients differ. The
absolute level looks off too: nuclei in the highest-magnification photos are about 25 to 30 pixels
across in 2592-pixel-wide images, against about 137 pixels in ORCHID's ×1000 images of the same
width. The most likely reading is ×40, ×100 and ×200 (objectives 4, 10 and 20). Anyone who pools
ORCHID with Multi-OSCC "at ×1000" is mixing pictures four to six times apart in scale.

The same check gave the nucleus ruler its error: it reads 4.0 between lowest and highest where the
true ratio is 5.1, so it under-reads large, textured nuclei by about a fifth.

## 3. What exactly we build

### 3.1 The test: a benchmark the camera cannot answer

Collections (all public):

| Collection | Country | What it gives | State |
|---|---|---|---|
| ORCHID, 1280×960 images only | India, five hospitals | Every class on one camera: 3 normal, 14 OSMF, 36 well, 32 moderate, 11 poor patients | 3,000 images being processed (20 per patient) |
| ORCHID, other cameras | India | Same class on a second camera: the material for camera tests | same |
| Rahman et al. 2020 | India (Assam) | Normal and OSCC at 100× and 400×, one Leica microscope, 1,224 images | Downloaded, all files verified |
| Alexandria 2026 (Mendeley `7m9zkcx539`) | Egypt | Normal and OSCC at 100× and 400×, one Olympus microscope, 1,778 files, 115 cases, **file names carry the case number** | Needs a browser download (0.7 GB); scripted download is refused |
| Multi-OSCC 2025 | China | 1,325 OSCC patients, three magnifications, grade and five outcome labels | 34.6 GB on Zenodo, to be streamed |
| OCDC 2023, NDB-UFES 2023 | Brazil | Tumour outlines inside single images; OSCC against leukoplakia | To be examined |

Rules of the test:

1. **A collection counts as external only after a lineage check**: no byte-identical or
   near-identical images shared with the training data (archive checksums first, then image
   fingerprints). Kaggle re-uploads are traced to their source and not counted twice.
2. **Positive and negative images are compared only within one camera.** The headline number is
   AUROC over same-camera pairs, with patients resampled for the interval.
3. **Three baselines that never see tissue must be reported next to every result**: the image-size
   rule; camera recognition from the encoder's features with patients held out; a classifier fed
   only tissue-free corners of the images. A result means something only by its distance from these.
4. **Camera shift**: for every class photographed on two cameras, how far the model's score moves
   between them, in standard deviations. A camera-blind model scores near zero.
5. **Leave one collection out**, and inside ORCHID leave one camera out.
6. Decisions, not only rankings: balanced accuracy at a threshold fixed before the test collection
   is seen.

### 3.2 The model: trained so that the camera cannot help it

Five ingredients, ordered by how much evidence each already has. Each is switched on and off in an
ablation so the final paper can say what mattered.

1. **Training sets where the camera does not predict the class.** Class evidence comes only from
   cameras that photographed at least two classes; images from one-class cameras are used after
   their class average has been moved onto the shared camera's, or not at all. (First test: +0.2 at
   fine scales.)
2. **Several collections pooled.** Rahman, Alexandria and ORCHID's shared camera together, classes
   balanced inside each. (First test: more and more varied training images raised the clean result
   from 0.74 to 0.85.)
3. **Input stripped of what cameras differ in**: brightness-only image, sharpness and compression
   equalised, at one physical scale. (First test: camera recognition on cancer images fell from
   0.95 to 0.52, with some loss of accuracy that has to be weighed.) Per-image colour normalisation
   is excluded; it made things worse.
4. **A penalty on camera dependence in the classifier**: within one class the score may not differ
   between cameras. Untested so far.
5. **An adapter that makes the encoder device-blind**, learned from public images of the same
   tissue taken with different scanners and phones (PLISM), then frozen. Untested; needed only if
   1 to 4 fall short.

Encoders are compared on the same footing (UNI, UNI2-h, Virchow2, H-optimus, CONCH, Phikon-v2, an
ImageNet network as the floor), chosen by camera shift and clean transfer, not by accuracy inside
one collection.

### 3.3 Putting it on a new microscope

A new lab photographs about ten fields of normal mucosa. Those set the zero point of the score for
that microscope (the model reports distance from that lab's normal tissue), and their acquisition
measurements (image size, sharpness, colour, nucleus size) are compared with the range the model was
proven on. Outside that range the app says so instead of answering. No cancer labels are needed.
Tested by pretending each held-out collection is the new lab, with 5, 10 and 20 normal images.

## 4. Stages and gates

Effort is in weeks of part-time work on this Mac. Each stage ends in something usable even if the
next one fails.

| Stage | Work | Pass when |
|---|---|---|
| 0. First tests | Done on 18 December (section 2) | — |
| 1. Lock the evidence (1 week) | Acquisition card for every image of every collection (size, file type, capture data, sharpness, colour, nucleus size). Camera recognition per class with patients held out, on the full per-patient sample and four encoders. Lineage table across the public collections and their Kaggle copies | Both findings of section 1 hold on the original files |
| 2. The clean benchmark and the honest baseline (1–2 weeks) | Build the test of 3.1. Run the plain recipe (frozen encoder, linear classifier) for every pair of collections and every encoder, with whole images and matched scale | A table of same-camera AUROC with intervals for every pair; the three no-tissue baselines beside it |
| 3. The camera-blind model (3–4 weeks) | Ingredients 1 to 5, one at a time | On every held-out collection: same-camera AUROC ≥ 0.90 with the interval's lower end ≥ 0.85, camera shift ≤ 0.3 standard deviations, and a gain over stage 2 whose interval excludes zero on at least two collections |
| 4. New microscope (1 week) | Normal-anchoring as in 3.3 | Balanced accuracy ≥ 0.85 at the fixed threshold on each held-out collection with ten normal images |
| 5. Grading and the Multi-OSCC labels (2–3 weeks) | Same protocol for well/moderate/poor between ORCHID's shared camera, Multi-OSCC and Alexandria | Reported honestly whatever it is; grading has never been tested between collections |
| 6. Version 2 of the app, and the paper | The stage 3 model in the Android app with the stage 4 set-up screen. Preprint after stage 2, full paper after stage 4 | — |

If stage 3 stops at 0.85–0.90, the result is still new: the first valid measurement, what does and
does not help, and a corrected benchmark others must use. That is a smaller paper, not a failed
project.

## 5. Risks

- **Three normal patients on ORCHID's shared camera.** Normal-against-cancer cannot rest on ORCHID.
  Rahman and Alexandria carry that task; ORCHID's shared camera carries OSMF against cancer and
  grading.
- **"Camera" may be "hospital".** Image size marks a set-up; stain and tissue handling may differ
  with it. For the test this changes nothing (the class is still given away). For the model it means
  input stripping (ingredient 3) will not remove everything, which is why 1, 2 and 4 come first.
- **Rahman has no patient numbers** and 28 images with contradictory labels. Remove the duplicates;
  treat its intervals as too narrow.
- **Someone publishes the ORCHID finding first.** It takes one afternoon to find once you look.
  Stages 1 and 2 are the part to finish and post quickly.
- **Our earlier numbers are affected too.** Version 1 was trained and tested inside ORCHID. Version 2
  has to be measured on the new test.

## 6. Data and compute on this Mac

- Network: one connection gives about 1 MB/s, 24 connections about 6 MB/s. All downloads use
  parallel range requests (`fetch_parallel.py`).
- Disk: about 9 GB free. ORCHID (57 GB) and Multi-OSCC (34.6 GB) are streamed: fetch 200 images,
  compute features, delete (`stream_features.py`). Features for everything fit in a few GB. Freeing
  20 GB would allow keeping one full collection for visual checks.
- Encoder speed on the Mac's GPU: about 11 tiles per second. ORCHID sampled at 20 images per patient
  takes about an hour; all 14,705 images about six.
- Jobs are restartable: a power cut loses at most the current batch of 200 images.
- Other encoders are gated on Hugging Face like UNI; each needs its terms accepted once.

## 7. Repeat the checks

```bash
pip install -r tools/phone/requirements.txt -r tools/portability/requirements.txt
python tools/phone/fetch_uni.py                               # stock UNI into work/
# a Kaggle access token in ~/.kaggle/access_token

python tools/portability/orchid_image_sizes.py                # image size of all 14,705 ORCHID files, no download
python tools/portability/orchid_confound.py                   # class by camera, and the image-size rule

python tools/portability/fetch_parallel.py rahman             # all Rahman images, 3.1 GB
python tools/portability/measure_scale.py                     # nucleus size per image and per group
python tools/portability/stream_features.py orchid 20         # 20 images per patient: fetch, embed, delete
python tools/portability/stream_features.py rahman

python tools/portability/features.py orchid rahman400         # first-day tests: eight scale settings
python tools/portability/transfer.py rahman400 orchid         # the grid of section 2.1
python tools/portability/harmonise_test.py features           # section 2.4, input treatments
python tools/portability/harmonise_test.py report

python tools/portability/fetch_multi_oscc_sample.py 4         # 12 Multi-OSCC patients
python tools/portability/multi_oscc_scale.py                  # section 2.7, true magnification ratios
python tools/portability/confirm.py                           # every finding again on the full samples
```

`tools/portability/scale_match.py` (finding the scale of a new collection without labels) is written
but was not needed after 2.1.

## 8. To verify before anything is said in public

- Which hospital and microscope each ORCHID image size belongs to (file metadata, or ask the
  authors).
- All honest transfer numbers on the full samples, with patients held out. The first-day figures
  rest on 60 to 160 training images and three normal patients.
- That Alexandria is independent of the other collections and its files match its description
  (1,778 files listed, 1,714 described).
- Multi-OSCC's absolute magnification (the ratios are measured, the level is inferred from nucleus
  size), with its authors or with a stage micrometer image if they have one. The nucleus ruler needs
  a detector that does not under-read large nuclei.
- Whether the UNI-2 paper's authors or the dataset authors should be told. The checks are
  reproducible from `evidence/`; when and how to raise it is a decision for the project owner.

## 9. Sources

- ORCHID: Chaudhary et al., Scientific Data 2024, doi 10.1038/s41597-024-03836-6; Kaggle mirror
  `nazmulxdxd/orchid-oscc-classification`; Zenodo 12636426 and 12646943.
- Rahman et al.: Data in Brief 2020; Mendeley Data `ftmp4cvtmb` versions 1 and 2; Kaggle mirror
  `arastuthakur/histopathological-imaging-oral-cancer-analysis`.
- Alexandria: Bahaa, Mendeley Data `7m9zkcx539`, 2026.
- Multi-OSCC: arXiv 2507.16360; Zenodo 16842637.
- OCDC: arXiv 2303.10172. NDB-UFES: Mendeley Data `bbmmm4wgr8`.
- Yan, Sun, Wang: Translational Cancer Research 15(7), 2026, doi 10.21037/tcr-2026-0470; Kaggle
  `mangalmanan/oscc-normal`.
- Hua and Zhou, Frontiers in Medicine, September 2026 (Rahman → ORCHID, duplicate images).
- Ganie, Turkmen, Pacal, Frontiers in Oncology, November 2026 (ORCHID with a patient-level split).
- Howard et al., Nature Communications 2021 (hospital signatures in digital histology), for the
  method of checking.
