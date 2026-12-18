# Plan: an oral cancer model that works on another lab's microscope

Written 18 December 2026 after a day of tests on real images; second version of the same day. The
first version said that magnification does not matter. That came from 60 training images and a test
set that mixed cameras, and the full samples overturned it (section 2.3).

Numbers are AUROC unless stated: 0.5 is a coin flip, 1.0 is perfect, below 0.5 means the model is
systematically the wrong way round. Square brackets are 95% intervals. "Patient" means a case folder
in ORCHID. "Nuclei at 16 px" means the image was resampled until its nuclei are about 16 pixels
across, then cut into 224-pixel tiles.

## 1. Verdict

1. **Three things that are not disease decide whether an oral cancer model works on another
   collection: the physical scale of the picture, the camera, and what was photographed.** Published
   work controls none of them. Each one is measured below.
2. **The public benchmarks are faulty in ways nobody has reported.**
   - In ORCHID the camera gives away the class. One camera photographed only normal and pre-cancer
     tissue, two others only cancer. Image size alone separates normal from cancer with 97.1%
     accuracy (2.1).
   - The best published result with a modern encoder (UNI-2, "independent external validation",
     AUC 0.9992) tested on 528 images that are all inside its own training set (2.5).
   - Multi-OSCC's stated magnifications do not fit its pictures (2.6).
3. **Measured fairly, the usual pipeline carries no information to another lab.** Trained on one
   collection with whole images and tested on ORCHID's one clean camera it scores 0.49 to 0.51.
4. **Bringing both collections to the same physical scale recovers most of it**: 0.87 [0.74–0.95]
   and 0.91 [0.86–0.97] in the two best settings, and about 0.71 → 0.87 between Rahman's two
   magnifications on one microscope. But it is fragile: the setting that gives 0.91 on one camera
   gives 0.43 when ORCHID's cameras are mixed, and the tool that measures scale is not yet accurate.
5. **The unique thing to build**: a pipeline that measures the scale of any collection from the
   images themselves, brings every image to one scale, and is proven on a test where neither the
   camera nor the choice of field can give the answer. Then a set-up step for a new microscope that
   needs about ten normal images and no cancer labels.

## 2. What was measured

Encoder: UNI (ViT-L/16), frozen, loaded correctly with its LayerScale weights. Classifier: logistic
regression on averaged tile features, its strength chosen inside the training collection only. No
label of the test collection is used. Samples: all 1,224 Rahman images (1,194 after removing
duplicates), ORCHID at 20 images per patient (2,600 images from all 150 patients). Patients are
always kept together. Commands are in section 7, result files in `evidence/`.

### 2.1 In ORCHID the camera gives away the class

Image size of all 14,705 ORCHID images, read from the first bytes of each file. The Kaggle mirror
used for this is exact: every file has the same name, split, size and CRC-32 as in the authors'
Zenodo records, so the table describes ORCHID as published.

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
1280 wide means the commoner answer") reaches 97.1% accuracy (88.6% balanced) for normal against
cancer and 90.4% (84.4% balanced) for normal or OSMF against cancer. Grade is tied to the camera
too: 2880×2048 images are all well differentiated, and 43% of poorly differentiated images are
2592×1944 against 9% of well differentiated ones.

The ORCHID paper names five hospitals but does not say that classes were photographed on different
set-ups, and a literature search found nobody reporting it. The 2026 papers on leakage in ORCHID
are about patients shared between train and test; a patient-level split does not remove this fault.
The image files carry no metadata, so image size is the only marker of the set-up.

### 2.2 What the camera link does

**The encoder recognises the camera.** One class at a time, so the answer cannot come from the
diagnosis, and with every image of the tested patient held out:

| Class (cameras compared) | Whole image | Nuclei at 16 px | Nuclei at 32 px |
|---|---|---|---|
| Normal (2048 against 1280) | 0.92 | 0.94 | 1.00 |
| OSMF (2048 against 1280) | 0.99 | 1.00 | 1.00 |
| Well differentiated (2592/2880 against 1280) | 0.90 | 0.92 | 0.97 |
| Moderately differentiated (2592 against 1280) | 0.88 | 0.90 | 0.98 |
| Poorly differentiated (2592 against 1280) | 0.69 | 0.64 | 0.88 |

**Inside ORCHID** (patients held out), all cameras mixed against the 1280 camera alone:

| Task | All cameras | Trained and tested on one camera |
|---|---|---|
| Normal or OSMF against cancer | 0.97–0.98 | 0.93–0.94 [0.87–0.98] |
| Well against poorly differentiated | 0.80–0.86 | 0.69–0.81 |
| Well against moderately differentiated | 0.70–0.74 | 0.62–0.65 |
| Moderately against poorly differentiated | 0.69–0.74 | 0.54–0.65 [0.35–0.81] |

So cancer detection inside ORCHID is inflated only a little (0.98 against 0.94), grading more. The
honest grading numbers are low: moderate against poor is close to chance on one camera.

**Where it does real damage:**

- Training where class and camera coincide (non-cancer at 2048, cancer at 2592/2880) and testing on
  the 1280 camera: 0.72–0.78 [0.64–0.85], against 0.93–0.94 for honest training.
- A model from another collection tested on all of ORCHID. With nuclei at 32 px a Rahman-trained
  score for normal tissue is 2.7 standard deviations higher on the 2048 camera than on the 1280
  camera, more than the gap between cancer and normal on one camera (1.9). Result: 0.91 on the 1280
  camera, 0.43 on all cameras. With nuclei at 16 px the shift is 0.15 standard deviations.
- Training on ORCHID and testing elsewhere: removing the camera link from the training set (one
  camera only, or each class's cameras moved to a common average) raises ORCHID → Rahman 400× from
  0.54 [0.50–0.59] to 0.66–0.67 [0.62–0.71] at 32 px.

### 2.3 Physical scale matters

Rahman photographed the same lab's slides at 100× and 400× on one microscope, so moving a classifier
from one magnification to the other changes scale and nothing else (1,194 images):

| Preparation | Inside one magnification | 400× → 100× | 100× → 400× |
|---|---|---|---|
| Whole image squashed to 224 px | 0.97–0.99 | 0.70 [0.64–0.77] | 0.72 [0.67–0.76] |
| Nuclei at 11 px, up to 16 tiles | 0.98 | 0.86 [0.82–0.89] | 0.88 [0.84–0.91] |
| Nuclei at 16 px, up to 16 tiles | 0.98–0.99 | 0.81 [0.75–0.86] | 0.88 [0.85–0.90] |

Rahman → ORCHID, normal against cancer:

| Preparation on both sides | Trained on | ORCHID 1280 camera | All ORCHID cameras |
|---|---|---|---|
| Whole image | Rahman 400× | 0.49 [0.37–0.70] | 0.63 |
| Whole image | Rahman 100× | 0.51 [0.42–0.60] | 0.59 |
| Nuclei at 16 px | Rahman 100× | 0.87 [0.74–0.95] | 0.86 |
| Nuclei at 16 px | Rahman 400× | 0.68 [0.53–0.83] | 0.65 |
| Nuclei at 32 px | Rahman 400× | 0.91 [0.86–0.97] | 0.43 |
| Nuclei at 32 px | Rahman 100× | 0.58 [0.46–0.76] | 0.53 |

At 16 px a Rahman-100× model scores each of the 14 normal ORCHID patients, on both cameras, below
at least 82% of the cancer patients (median 99%). With whole images the typical normal patient
scores below only about 70% of them, and the worst below 17%.

Two limits. ORCHID's clean camera has three normal patients, so its intervals understate the
uncertainty. And the settings are only roughly matched, because the tool that measures scale is
not accurate yet (2.7).

Why the usual pipeline fails: squashing whole images to 224 pixels leaves ORCHID at about 0.6 µm per
pixel, Rahman 400× at about 1.5 and Rahman 100× at about 5.9 (estimates from camera data). The same
nucleus is 11 pixels, 3.5 pixels or 1 pixel wide.

### 2.4 What was photographed differs between collections

Not measured yet; two observations point to it.

- At the same scale, a model trained on Rahman's 100× photos transfers to ORCHID (0.85–0.87) and one
  trained on its 400× photos does not (0.48–0.68), although both come from the same slides. Tile
  sharpness does not explain it (ORCHID's tiles are as sharp as Rahman's 400× tiles), and neither
  does training on single tiles or on the tiles most similar to ORCHID's.
- Side by side (`work/portability/out/tiles_nd16.png`), ORCHID's "normal" fields are largely
  connective tissue and surface cells, Rahman's 400× "normal" fields are epithelium, and both
  collections' cancer fields are tumour cells. "Normal against cancer" is a different question in
  each collection.

### 2.5 The best published "external validation" is a leak

Yan, Sun and Wang (Translational Cancer Research, July 2026) trained a multiple-instance model on
UNI-2 features with the Kaggle set `mangalmanan/oscc-normal` (5,192 images) and report AUC 0.9992 on
an "independent external validation cohort": the 100× part of Rahman's Mendeley repository (528
images). Checked from the checksums stored in the archives, without downloading the Kaggle set:

- All 1,224 images of Rahman's repository are inside `oscc-normal` under the same file names, with
  identical size and CRC-32. The other 3,968 files are named `aug_*`.
- All 1,224 local Rahman files have the same SHA-256 as the original Mendeley listing (versions 1
  and 2), so the mirror used for the comparison is exact.

The external set is a subset of the training data. Confirmed on the way: Rahman's repository holds
16 pairs of byte-identical images, 14 of them filed once as normal and once as OSCC (28 images with
contradictory labels), as Hua and Zhou reported in 2026.

### 2.6 Multi-OSCC's magnifications are not what is stated

Each Multi-OSCC tissue section is photographed three times (files `2X`, `4X`, `10X`; the paper says
×200, ×400 and ×1000). Shrinking a zoomed photo until it matches a region of the wider photo gives
the true ratio between two magnifications with no assumption about nuclei (12 patients, 24
sections, matches of 0.6 to 0.94):

| Pair | Stated ratio | Measured |
|---|---|---|
| middle against lowest | 2 | 2.5 in 20 sections, 2.0 in 2 (one patient), 2 unclear |
| highest against middle | 2.5 | 2.0 in 15 sections, 2.5 in 2 (the same patient), 7 unclear |
| highest against lowest | 5 | 5.1 in all 20 sections with a clear match |

The absolute level looks off too: nuclei in the highest-magnification photos are about 25 to 30
pixels across in 2592-pixel-wide images, against about 137 pixels in ORCHID's ×1000 images of the
same width. The most likely reading is ×40, ×100 and ×200. Anyone who pools ORCHID with Multi-OSCC
"at ×1000" is mixing pictures four to six times apart in scale.

### 2.7 The scale tool is not accurate enough yet

The nucleus ruler (`scale.py`) finds the blob size at which the haematoxylin channel responds most.
Against known answers it under-reads large, textured nuclei:

| Known ratio | Ruler |
|---|---|
| Rahman 400× to 100×: 4.0 | 3.4 |
| Multi-OSCC highest to lowest: 5.1 | 4.0 |
| Multi-OSCC middle to lowest: 2.5 | 1.8 |

Mixing Rahman's two magnifications in one training set, which needs them truly matched, made things
worse than either alone (0.33 with whole images, 0.78 at 16 px). These known ratios are the test
any better scale tool has to pass.

A first learned tool was tried the same day and also fails (`scale_regressor.py`): a ridge
regression on the encoder's features, trained on Rahman tiles resampled by known random factors.

| Check | Result |
|---|---|
| Rahman photos held out, both magnifications in training | Typical error 14%; 73% of tiles within 25% |
| One Rahman magnification predicted from the other alone | Off by a factor of 2.0 to 3.4 |
| Multi-OSCC highest to lowest (true 5.1) | 3.7 |
| Multi-OSCC middle to lowest (true 2.5) | 2.0 |

It reads scale well only for the kind of photo it was trained on. Searching for the resampling at
which a photo matches a fixed reference scale, instead of trusting the direct reading, did not
change that. What it needs is training photos from many set-ups with known scale (whole-slide
scans state theirs), or nucleus outlines in place of features.

### 2.8 What did not help

| Tried | Result |
|---|---|
| Colour normalisation per image (Reinhard) | Harmful on the first sample: Rahman → clean camera fell from 0.85 to 0.64 |
| Removing colour and equalising sharpness and compression | Camera recognition on cancer images fell from 0.95 to 0.52 and class = camera training improved from 0.67 to 0.82 (first sample, 333 images), with some loss of accuracy. Worth repeating on the full sample |
| Subtracting up to 30 camera directions from the features | Did not repair the reversal |
| Training on tiles, or only on tiles similar to the target's | No gain |
| Pooling Rahman's two magnifications | Worse than the better one alone |

### 2.9 What this says about the groups ahead of us

| Published result | What our checks say |
|---|---|
| ORCHID three classes, patient-level split, macro-F1 0.94 (Frontiers in Oncology, Nov 2026) | A patient-level split leaves the camera link in place. For cancer detection the inflation we measure is small; for anything trained mostly on one-class cameras, and for grading, it is not |
| UNI-2, external AUC 0.9992 (Transl Cancer Res, 2026) | Test images are in the training set |
| Rahman → ORCHID 0.50–0.58, "the dominant factor is scale" (Frontiers in Medicine, Sep 2026) | Reproduced with whole images (0.49–0.63). They named scale but did not test it; matched scale gives 0.87–0.91 on a clean camera |
| Oral-to-oral leave-one-dataset-out 0.34–0.72, rescued by 50 labels per class (Cancers, 2026) | Whole images at unmatched scales, tested on mixed cameras |
| Multi-OSCC baselines, 1,325 patients (2025) | One hospital, never tested elsewhere; magnification labels unreliable; images resized to 512 px |
| Our own version 1 | Whole images inside ORCHID: carries the camera effect and no scale control |

## 3. What exactly we build

### 3.1 A scale measurement that is right

Every collection gets its microns per pixel measured from its images, per camera set-up. Candidates,
tested against the known ratios of 2.7 and against Rahman's camera data sheet:

1. Matching zoomed photos inside wider ones, where a collection has both (exact; Multi-OSCC has
   1,325 patients of them).
2. A regressor on encoder features trained on copies of images rescaled by known factors. Trained
   on Rahman alone it fails (2.7); it needs photos from many set-ups, for which whole-slide scans
   with their stated scale are the obvious source.
3. Nucleus outlines from a detector that does not depend on size, replacing the blob ruler.

Pass mark: within 10% on every known ratio.

### 3.2 One standard picture

Every image is brought to one physical scale close to what the encoder was trained on (about 0.4 to
0.5 µm per pixel) and tiled. Shrinking is preferred to enlarging: at 16 px the camera shift was
0.15 standard deviations, at 32 px it was 2.7.

### 3.3 A test that neither the camera nor the choice of field can answer

| Collection | Country | What it gives | State |
|---|---|---|---|
| ORCHID, 1280×960 only | India, five hospitals | Every class on one camera: 3 normal, 14 OSMF, 36 well, 32 moderate, 11 poor patients | 2,948 sampled images processed (20 per patient) |
| ORCHID, other cameras | India | The same class on a second camera, for camera tests | same |
| Rahman 2020 | India (Assam) | Normal and OSCC at 100× and 400×, one Leica microscope | All 1,224 images here and verified |
| Alexandria 2026 (Mendeley `7m9zkcx539`) | Egypt | Normal and OSCC at 100× and 400×, one Olympus microscope, 1,778 files, 115 cases, **file names carry the case number** | Needs a browser download (0.7 GB) |
| Multi-OSCC 2025 | China | 1,325 OSCC patients, three magnifications, grade and outcome labels | 12 patients here; rest to be streamed |
| OCDC 2023, NDB-UFES 2023 | Brazil | Tumour outlines inside single images; OSCC against leukoplakia | To be examined |

Rules:

1. A collection counts as external only after a lineage check (archive checksums, then image
   fingerprints). Kaggle re-uploads are traced to their source.
2. Positive and negative images are compared only within one camera set-up; patients are resampled
   for intervals.
3. Three baselines that never see tissue are reported next to every result: the image-size rule,
   camera recognition from the features with patients held out, and a classifier fed only
   tissue-free corners.
4. Camera shift: for every class photographed on two cameras, how far the score moves between them.
5. The tissue compartment of every tile is known (epithelium, tumour, connective tissue, keratin,
   inflammation, other), so results can be reported for like against like. This needs about 1,500
   tiles labelled once by a pathologist; a small labelling page will be built for it.
6. Leave one collection out. Decisions as well as rankings: balanced accuracy at a threshold fixed
   before the test collection is seen.

### 3.4 The model

Frozen encoder, standard picture, and then, each switched on and off so the paper can say what
mattered:

1. Training sets where the camera does not predict the class (measured: nothing at 16 px, up to +0.13 at 32 px).
2. Several labs pooled at the standard scale.
3. Like compared with like: classify within the epithelial compartment.
4. Input stripped of colour, with sharpness and compression equalised (first sample: promising).
5. A penalty on camera dependence in the classifier. Untested.

Encoders are compared on the same footing (UNI, UNI2-h, Virchow2, H-optimus, CONCH, Phikon-v2, an
ImageNet network as the floor) and chosen by clean transfer and camera shift.

### 3.5 Putting it on a new microscope

A new lab photographs about ten fields of normal mucosa. The scale tool measures that microscope,
the normal fields set the zero point of the score, and the app refuses to answer if the
measurements fall outside the range the model was proven on. No cancer labels are needed. Tested by
treating each held-out collection as the new lab.

## 4. Stages and pass marks

Effort is in weeks of part-time work on this Mac. Each stage leaves something usable.

| Stage | Work | Pass when |
|---|---|---|
| 0. First tests | Done on 18 December (section 2) | — |
| 1. Finish the evidence (a few days) | Alexandria in. Lineage table for the public collections and their Kaggle copies. Ask ORCHID's authors which hospital and microscope each image size is. Repeat the input-stripping test on the full sample | Section 8 is empty |
| 2. Scale tool (1–2 weeks) | 3.1 | Within 10% on every known ratio |
| 3. Clean benchmark and honest baseline (1–2 weeks) | 3.2 and 3.3. Plain recipe for every pair of collections and every encoder. Compartment labels from the pathologist | A table of same-camera AUROC with intervals and the three no-tissue baselines |
| 4. Close the gap (3–4 weeks) | 3.4, one ingredient at a time | On every held-out collection: same-camera AUROC ≥ 0.90 with the interval's lower end ≥ 0.85, and camera shift ≤ 0.3 standard deviations |
| 5. New microscope (1 week) | 3.5 | Balanced accuracy ≥ 0.85 at the fixed threshold with ten normal images |
| 6. Grading (2–3 weeks) | Same protocol for well/moderate/poor between ORCHID's clean camera, Multi-OSCC and Alexandria | Reported whatever it is; inside ORCHID it is 0.54–0.81 on one camera |
| 7. App version 2 and the paper | The stage 4 model and the stage 5 set-up screen in the Android app. Preprint after stage 3, full paper after stage 5 | — |

If stage 4 stops short, stages 1 to 3 are still new: the faults in the benchmarks, the first fair
measurement, and the size of the scale effect.

## 5. Risks

- **Three normal patients on ORCHID's clean camera.** Normal against cancer has to rest on Rahman
  and Alexandria; ORCHID's clean camera carries OSMF against cancer and grading.
- **"Camera" may be "hospital".** Image size marks a set-up; stain and tissue handling may differ
  with it. For the test that changes nothing. For the model it means input stripping will not remove
  everything.
- **Rahman has no patient numbers.** Its intervals are too narrow and its inside-collection numbers
  optimistic.
- **Results moved with sample size once already.** Nothing here should be quoted outside before
  Alexandria confirms it on a third lab.
- **Someone publishes the ORCHID finding first.** It takes an afternoon to find once you look.
  Stages 1 to 3 are the part to finish and post quickly.

## 6. Data and compute on this Mac

- Network: one connection gives about 1 MB/s, 24 connections about 6 MB/s at good times. All
  downloads use parallel range requests (`fetch_parallel.py`).
- Disk: ORCHID (57 GB) and Multi-OSCC (34.6 GB) are streamed: fetch 200 images, compute features,
  delete (`stream_features.py`). Features for everything fit in a few GB.
- Encoder speed on the Mac's GPU: about 11 tiles per second.
- Jobs are restartable: a power cut or a closed session loses at most the current batch.
- Other encoders are gated on Hugging Face like UNI; each needs its terms accepted once.

## 7. Repeat the checks

```bash
pip install -r tools/phone/requirements.txt -r tools/portability/requirements.txt
python tools/phone/fetch_uni.py                               # stock UNI into work/
# a Kaggle access token in ~/.kaggle/access_token

python tools/portability/orchid_image_sizes.py                # image size of all 14,705 ORCHID files, no download
python tools/portability/orchid_confound.py                   # 2.1: class by camera, and the image-size rule

python tools/portability/fetch_parallel.py rahman             # all Rahman images, 3.1 GB
python tools/portability/measure_scale.py                     # nucleus size per image and per group
python tools/portability/stream_features.py orchid 20         # 20 images per patient: fetch, embed, delete
python tools/portability/stream_features.py rahman
python tools/portability/stream_features.py rahman dense      # up to 16 tiles per image

python tools/portability/confirm.py                           # 2.2 and the ORCHID rows of 2.3
python tools/portability/scale_effect.py                      # 2.3

python tools/portability/fetch_multi_oscc_sample.py 4         # 12 Multi-OSCC patients
python tools/portability/multi_oscc_scale.py                  # 2.6
python tools/portability/scale_regressor.py features          # 2.7, the learned scale tool
python tools/portability/scale_regressor.py report

python tools/portability/features.py orchid rahman400         # first-day tests on small samples
python tools/portability/transfer.py rahman400 orchid
python tools/portability/harmonise_test.py features           # input treatments of 2.8
python tools/portability/harmonise_test.py report
```

## 8. To verify before anything is said in public

- Everything in 2.3 on a third lab (Alexandria), and that Alexandria is independent of the other
  collections (1,778 files listed, 1,714 described).
- Which hospital and microscope each ORCHID image size belongs to.
- Section 2.4 with compartment labels.
- Multi-OSCC's absolute magnification (the ratios are measured, the level is inferred), with its
  authors if possible.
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
