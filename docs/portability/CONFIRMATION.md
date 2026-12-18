# Confirmation on collections kept aside

Written 19 December 2026, 00:20, and committed **before** any result on the collections below was
computed. The git history shows the order: this file and `tools/portability/confirm_cptac.py` first,
the results after.

## Why

The nine held-out sets of `SCOREBOARD.md` were each held out from training, but the method's settings
were chosen while looking at them. The latest choice is an example: the physical scale. A result only
counts as confirmed on pictures that had no part in any choice. Three such collections exist.

## What is frozen

The method of `tools/portability/portable.py` as it stands in this commit, with these settings:

| Setting | Value |
|---|---|
| Encoders | UNI and Phikon-v2, both frozen, used side by side |
| Scales | about 0.40 and 0.57 um per pixel, 224-pixel tiles, used side by side |
| Experts | one per training collection, per encoder, per scale: tile-level logistic regression, C = 0.01, four rounds keeping the top 30% of tiles in cancer pictures; a picture scores as the mean of its top 30% of tiles |
| Combination | weights from the experts' agreement on the new collection's unlabelled pictures (leading vector of the off-diagonal covariance of their ranked scores) |
| Adaptation | two rounds; pictures with mixture posterior of 0.9 or more teach a logistic regression (C = 0.01) on the new collection's own features, cross-fitted by patient, mixed half and half with the previous score by rank |
| Teachers | Rahman 100x and 400x, ORCHID clean camera, TCGA, NDB-UFES fine and coarse, Alexandria 400x (the quarter on disk), OCDC; second draw of ORCHID and TCGA |
| Threshold | mean + 1.2816 sd of ten known non-cancer pictures of the new collection |

How this was chosen, on the nine held-out sets (second draw, AUROC after adaptation):

| Held out | UNI, 0.40 (setting until now) | UNI, 0.57 | UNI, both scales | UNI + Phikon-v2, 0.40 | UNI + Phikon-v2, both scales |
|---|---|---|---|---|---|
| Rahman 100x | 0.875 | 0.907 | 0.895 | 0.879 | 0.893 |
| Rahman 400x | 0.819 | 0.840 | 0.833 | 0.824 | 0.841 |
| ORCHID, normal against cancer | 0.877 | 0.901 | 0.897 | 0.879 | 0.899 |
| ORCHID, OSMF against cancer | 0.903 | 0.928 | 0.922 | 0.900 | 0.924 |
| TCGA | 0.982 | 0.933 | 0.968 | 0.992 | 0.977 |
| NDB-UFES fine | 0.950 | 0.954 | 0.955 | 0.952 | 0.959 |
| NDB-UFES coarse | 0.910 | 0.940 | 0.926 | 0.923 | 0.939 |
| Alexandria 400x | 1.000 | 0.998 | 1.000 | 1.000 | 1.000 |
| OCDC | 0.972 | 0.972 | 0.971 | 0.970 | 0.972 |
| Mean | 0.921 | 0.930 | 0.930 | 0.924 | 0.934 |

The rule set before the comparison: take the variant that is best on average with no set losing more
than 0.01 against the setting until now. 0.57 alone fails it (TCGA loses 0.05). UNI at both scales
fails it narrowly (TCGA loses 0.014). Both encoders at both scales passes: six sets gain 0.01 to 0.03
and the largest loss is 0.005. A reason to expect two scales to be the sturdier choice: the scale of
a microscope-camera picture is only an estimate, and two scales a factor 1.4 apart bracket the error.

## The collections kept aside

**1. CPTAC-HNSCC** (Clinical Proteomic Tumor Analysis Consortium, head and neck). 390 scanned slides of
112 patients, 20x, about 0.49 um per pixel, CC BY 4.0, in the public bucket of the NCI Imaging Data
Commons. 111 slides are marked tumour and 70 normal tissue; the 209 unmarked ones are left out. Other
hospitals and another consortium than TCGA. Never opened in this project before today. Eight tissue
tiles per slide are read over the network (`cptac_features.py`, `idc_slide.py`); the features were
being computed while this file was written, and no label had been used for anything.

**2. The rest of Alexandria** (Egypt). 542 of its 1,778 pictures are on disk and are in the scoreboard
and among the teachers. The other 1,236 have never been downloaded. When they are, the same frozen
method is run on them, with the Alexandria teacher left out as for any held-out lab.

*Added 19 December, 00:50, before either camera collection was on disk.* What "the rest" means, fixed
now: the 542 pictures seen are listed in `features/portability/lists/alexandria_seen_before_confirmation.json`
(all from the 400x set: its 480 normal pictures and 62 cancer pictures). Primary: the 100x set, normal
against OSCC, of which nothing has been seen. Also reported: the 400x cancer pictures not in that list
against the 480 normal 400x pictures. `python tools/portability/confirm_kept_aside.py alexandria`.

**3. SinaiU-OMP** (Sinai University, Egypt; Mendeley Data `y9cjhmf8rz`, January 2026, CC BY 4.0). Found
on 19 December after the CPTAC run; never downloaded. 300 pictures taken through a microscope: 71
normal oral mucosa, 100 OSCC, and three benign lesions (52 odontogenic keratocyst, 22 ameloblastoma,
55 pleomorphic adenoma). No patient numbers. Primary: normal against OSCC. Also reported: normal and
the three benign lesions together against OSCC; no teacher has seen such lesions, so this is the
harder question. Same frozen method, same pass mark, all teachers.
`python tools/portability/confirm_kept_aside.py sinai`.

*Added 19 December, 02:27, before any SinaiU-OMP picture was on disk.* A public copy of SinaiU-OMP is on
Kaggle (`radwahashiesh/sinaiu-omp-dataset`, 303 files, 595 MB). The pictures are fetched from it and every
file is checked against the SHA-256 that Mendeley lists for it (`fetch_parallel.py sinai`). Nothing else in
the plan changes: same questions, same frozen method, same pass mark, run once.

*Added 19 December, 02:36, with the pictures on disk and before any score.* All 303 files match Mendeley's
checksums. What the pictures are, from the scale readings and a look at sixteen of them:

- About 35 image sizes, from 318 x 222 to 4500 x 3000, and magnifications that differ several-fold inside
  one size. The plan gives each image size one scale, so many pictures will be tiled at the wrong scale.
  That is run as planned; a run with a scale read per picture is added afterwards, marked as an extra.
- The normal class is normal tissue of many kinds (salivary gland, bone, tooth, muscle, mucosa), some with
  arrows and letters drawn on, strongly stained. No teacher has seen normal gland or bone. The cancer
  pictures come mostly at two sizes, some with scale bars. So class and source are tied here, as in
  ORCHID: a model trained inside this collection can tell the classes by source, and the inside bar
  will flatter it.
- No file has the same bytes as a file of Rahman, NDB-UFES, OCDC or Alexandria. Half the pictures have
  Rahman's pixel size, so re-saved copies are being looked for as well (`shared_content.py`).

*Added 19 December, 02:38, before any further Alexandria picture was on disk.* The whole Alexandria
collection is also on Kaggle, inside a combined dataset (`shuvoalok/duplicate-aware-oscc-datset`, folder
"Alexandria OSCC", 1,778 files, under other folder names). Each file is fetched from it, matched to
Mendeley's listing by its SHA-256 and saved under Mendeley's folder and name; a file whose checksum is not
in the listing is not kept (`fetch_parallel.py alexandria`). The scale of the two 400x groups stays as read
in November, since the teacher's features were made with it; the 100x groups are read now. Nothing else
in the plan changes: same questions, same frozen method, same pass mark, run once. The steps are at the top of
`confirm_kept_aside.py`. The script was tried once on stand-in pictures (34 Alexandria pictures
already seen, saved under Sinai's folder names) to see that it runs; they were deleted afterwards.

## What will be reported, whatever it shows

- Primary: AUROC of the frozen method on the collection, after adaptation, with a 95% interval from
  resampling patients; and the same before adaptation.
- Secondary: UNI at both scales, and UNI at 0.40 alone.
- Yardstick: the same recipe trained inside the collection with whole patients held out, at each
  scale; the higher of the two is the bar.
- Decision: sensitivity and specificity with ten of its known non-cancer slides setting the threshold.

**Pass mark:** the primary AUROC is within 0.03 of the bar.

## What this does and does not show

CPTAC slides are scanned, like TCGA's. A pass says the method carries to a new consortium of
hospitals and scanners with nothing tuned on it. It does not add a new microscope-camera lab; of
those, the rest of Alexandria is the only untouched material, and it comes from a lab of which a
quarter has been seen.

## Tumour grade: a second plan, written before its results

Written 19 December 2026, 01:08. Cancer against non-cancer is the question above. Tumour grade between
labs is the next one, and so far it carried over only in part (`PLAN.md` 2.15). A first look on the
two labs that have features at 0.57 um per pixel showed grade carrying much better at that scale than
at 0.40 (by patient, ORCHID held out 0.78 to 0.88, TCGA held out 0.66 to 0.76). Multi-OSCC is being
recomputed at 0.57 and 0.80 while this is written; no three-lab result exists yet.

Fixed now:

- Question: poorly against well differentiated carcinoma, by patient (mean of the patient's pictures).
- Candidates: UNI experts at 0.40, at 0.57, and at both, in the method of `portable.py` as frozen above.
  0.80 is looked at for information only, since ORCHID has no features there.
- Choice: the candidate with the highest mean by-patient AUROC over the three labs held out in turn
  (ORCHID clean camera, TCGA, Multi-OSCC). `python tools/portability/grading.py`.
- Confirmation: the chosen candidate, with all three labs as teachers, on the CPTAC-HNSCC tumour slides
  whose patients are graded G1 or G3 in the GDC's clinical data (20 well and 11 poorly differentiated
  patients). CPTAC's features exist already (0.40 and 0.53); its grades have not been set against any
  score. Reported whatever it shows, with the other two candidates beside it and a model trained
  inside CPTAC as yardstick.
- With 31 patients the interval will be about 0.2 wide on each side. So the mark is modest: the
  result counts as support if the by-patient AUROC is 0.70 or more and its interval excludes 0.5.


## Results

### 1. CPTAC-HNSCC (run on 19 December 2026, after commit e954916 that fixed the plan above)

180 of the 181 marked slides: 69 normal and 111 tumour, 110 patients. One normal slide was left out
because fewer than three tissue tiles were found on it. `python tools/portability/confirm_cptac.py`;
figures in `evidence/confirm_cptac.json`.

| Setting | Before adaptation | After adaptation | Sensitivity / specificity, threshold from ten normal slides |
|---|---|---|---|
| **Primary: UNI + Phikon-v2, 0.40 and 0.57** | 0.990 [0.98-1.00] | **0.995 [0.99-1.00]** | 0.98 / 0.86 |
| UNI, 0.40 and 0.57 | 0.986 [0.97-1.00] | 0.996 [0.99-1.00] | 0.98 / 0.86 |
| UNI, 0.40 (earlier setting) | 0.984 [0.97-1.00] | 0.995 [0.99-1.00] | 0.98 / 0.86 |
| Trained inside CPTAC, patients held out | | 1.000 [1.00-1.00] | |

**Passed:** 0.995 against a bar of 1.000, margin 0.03. With no label from CPTAC the method is level
with a model trained on CPTAC's own labels.

What this run does not settle: the three settings come out the same here, so CPTAC confirms the method
but not the choice between one scale and two. That choice rests on the nine sets in the table above.

Added after the run, not part of the plan. TCGA is the one teacher made of the same kind of material
(scanned slides, normal tissue against tumour), so the frozen setting was run again with teachers
taken away:

| Teachers | After adaptation | Sensitivity / specificity |
|---|---|---|
| All but TCGA | 0.991 [0.98-1.00] | 0.97 / 0.87 |
| Microscope-camera collections only (Rahman, ORCHID, NDB-UFES, Alexandria; no TCGA, no OCDC) | 0.976 [0.96-0.99] | 0.94 / 0.86 |

So experts taught only on photographs taken through microscopes in India, Brazil and Egypt reach 0.98
on scanned slides of a consortium they never saw.

Also added after the run: the tumour site of each patient, from the GDC's clinical data. CPTAC's
"head and neck" is about half larynx: of the 110 patients, 49 have a tumour of the larynx, 53 of the
mouth (tongue, floor of mouth, lip, gum, cheek), 8 elsewhere. All are squamous cell carcinoma. The
planned scores of the frozen method, read by site (a patient's normal slides count with that patient):

| Patients with a tumour of the | Normal / tumour slides | AUROC |
|---|---|---|
| Mouth | 25 / 53 | 0.985 [0.96-1.00] |
| Larynx | 38 / 50 | 1.000 [1.00-1.00] |

The result holds on the mouth alone, on fewer slides.

A note on how the tiles were read. The CPTAC files have no table of tile positions, so tiles come from
random places in the file, which favours dense tissue over fat and empty glass (`idc_slide.py`). This
is the same for tumour and normal slides and uses no label.

Correction to the first line of this file: it was committed at 00:01 on 19 December, not 00:20.

### 2. The rest of Alexandria

Not run yet: the 1,236 pictures are not on disk. The collection's site refuses scripted downloads, so
they have to come through a browser (`data.mendeley.com/datasets/7m9zkcx539/1`, "Download all",
unpacked into `work/portability/alexandria/`).

### 3. SinaiU-OMP (run once on 19 December 2026, 02:51, after commit 60c2da8)

291 of the 300 pictures: nine come at sizes too small to cut a tile from (four OSCC, five pleomorphic
adenoma). Teachers: all eight. `python tools/portability/confirm_kept_aside.py sinai`; figures in
`evidence/confirm_sinai.json`.

**Primary, normal against OSCC** (71 normal, 96 OSCC pictures):

| Setting | Before adaptation | After adaptation | Sensitivity / specificity, threshold from ten non-cancer pictures |
|---|---|---|---|
| **Primary: UNI + Phikon-v2, 0.40 and 0.57** | 0.921 [0.88-0.96] | **0.971 [0.95-0.99]** | 0.92 / 0.85 |
| UNI, 0.40 and 0.57 | 0.924 [0.88-0.96] | 0.980 [0.96-0.99] | 0.93 / 0.85 |
| UNI, 0.40 (earlier setting) | 0.908 [0.86-0.95] | 0.965 [0.94-0.98] | 0.90 / 0.85 |
| Trained inside SinaiU-OMP, pictures held out | | 1.000 [1.00-1.00] | |

**Passed, at the edge of the margin:** 0.971 against a bar of 1.000, margin 0.03. Before adaptation the
combined experts score 0.92; adapting to the collection's own unlabelled pictures adds five points.
The bar is flattered, as noted before the run: normal and cancer pictures come from different sources
here, and a model trained inside can tell them by source.

**Also planned, normal and the three benign lesions against OSCC** (195 not cancer, 96 OSCC):

| Setting | Before adaptation | After adaptation | Sensitivity / specificity, threshold from ten non-cancer pictures |
|---|---|---|---|
| **Primary: UNI + Phikon-v2, 0.40 and 0.57** | 0.829 [0.77-0.89] | **0.867 [0.82-0.91]** | 0.62 / 0.86 |
| UNI, 0.40 and 0.57 | 0.801 [0.74-0.86] | 0.840 [0.79-0.89] | 0.57 / 0.86 |
| UNI, 0.40 (earlier setting) | 0.795 [0.74-0.85] | 0.803 [0.74-0.86] | 0.52 / 0.86 |
| Trained inside SinaiU-OMP, pictures held out | | 0.999 [1.00-1.00] | |

**Not passed:** 0.867 against 0.999. With a threshold from ten non-cancer pictures, 62% of the cancers
are found at 86% specificity. On this question both encoders at both scales is the best of the three
settings (on the primary question UNI at both scales is one point higher).

Added after the run, not in the plan: the same scores read by kind of non-cancer picture.

| Kind | Pictures | AUROC against the OSCC pictures | Share called cancer |
|---|---|---|---|
| Normal tissue | 71 | 0.973 [0.95-0.99] | 0.01 |
| Odontogenic keratocyst | 52 | 0.874 [0.82-0.92] | 0.11 |
| Pleomorphic adenoma | 50 | 0.761 [0.68-0.84] | 0.29 |
| Ameloblastoma | 22 | 0.752 [0.65-0.85] | 0.31 |

The two benign tumours are what the method confuses with carcinoma: about three in ten of their
pictures are called cancer, against one in a hundred normal pictures. The teachers know normal tissue
and carcinoma; none has seen a benign tumour.

Are the pictures new to the teachers? No file has the bytes of a teacher's file, and no picture is a
re-saved copy either: thumbnails of all 300 were compared with every picture of Rahman, NDB-UFES and
Alexandria, and the closest pair correlates 0.84, where a copy would be near 1 (`shared_content.py`,
`evidence/shared_content_sinai.json`). ORCHID, OCDC and the scanned slides were not compared. Inside
SinaiU-OMP six pairs are near-copies of each other, each pair within one class; that touches only the
inside bar.

What this adds to CPTAC: a microscope-camera collection from a lab the method had never seen, with
mixed magnifications and a normal class unlike the teachers', and cancer against normal still carries
(0.97). What it shows is missing: the method separates carcinoma from normal tissue, not carcinoma
from other tumours. That needs teachers that hold such lesions; no label-free step can supply it.
