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

*Added 19 December, 04:31, with the three-lab result in and before CPTAC's grades were set against any
score.* Multi-OSCC now has features at 0.57 and 0.80 (2,650 pictures). Poorly against well
differentiated, each lab held out in turn, by patient (`grading.py`, `evidence/grading_scales.json`):

| UNI experts at | ORCHID clean camera (36 / 11 patients) | TCGA (44 / 76) | Multi-OSCC (450 / 183) | Mean |
|---|---|---|---|---|
| 0.40 | 0.790 [0.56-0.99] | 0.805 [0.71-0.89] | 0.787 [0.75-0.82] | 0.794 |
| **0.57** | 0.836 [0.63-0.98] | 0.857 [0.78-0.93] | 0.751 [0.71-0.80] | **0.815** |
| 0.40 and 0.57 | 0.813 [0.60-0.99] | 0.831 [0.75-0.91] | 0.774 [0.73-0.81] | 0.806 |
| Trained inside, patients held out (at 0.40 / at 0.57) | 0.919 / 0.909 | 0.814 / 0.844 | 0.924 / 0.932 | |

By the rule above the candidate is **UNI at 0.57**. The margin is thin: two points on the mean, with
ORCHID and TCGA each five points better at 0.57 and Multi-OSCC four points worse. The large gain of
the two-lab look (ten points) did not survive the third lab. For information only, at 0.80 (no ORCHID):
TCGA 0.793, Multi-OSCC 0.828.

The script was run once with CPTAC's grades dealt out at random among the same patients
(`confirm_grade_cptac.py dry`), to see that it runs; it writes nothing. That showed how loose 31
patients are: over forty such shuffles a model trained inside CPTAC scores 0.54 on average with a
spread (standard deviation) of 0.14, and reaches 0.69 or more in one shuffle out of six. So the inside
yardstick on CPTAC will say little, and the mark stays as written: 0.70 or more by patient with an
interval that excludes 0.5. Next commit: the run, once.


## Benign tumours: a third plan, written before its results

Written 19 December 2026, 10:25, and committed before any picture of the two new collections below was
scored. Their features were still being computed while this was written.

**What changed.** The open gap after the results below was carcinoma against benign tumours: on
SinaiU-OMP the frozen method reached 0.867 where a model trained inside reaches 0.999, because no
teaching collection holds a benign tumour, and SinaiU-OMP was the only public collection found that
does. A second, wider search (the registries of published datasets instead of Kaggle and the web)
found two more:

- **Gdańsk** (Medical University of Gdańsk, Poland; "ZMDL-GUMED"). About 19,800 scanned slides of
  every organ, published one by one with a DOI in the open research data catalogue of Gdańsk
  University of Technology (mostwiedzy.pl), CC BY-NC-SA 4.0. Each has an ICD-O diagnosis, organ and
  stain. By a rule fixed from the catalogue text alone (`gumed_features.py`: H&E, FFPE; mouth,
  throat, salivary glands, larynx and jaws), 566 slides fit: 151 squamous cell carcinoma, 168 benign
  tumour (Warthin tumour, pleomorphic adenoma, ameloblastoma, papilloma, myoepithelioma and others),
  126 cysts, inflammation and reactive lesions, 121 other malignant tumours. No slide is labelled
  normal. No patient numbers; the catalogue's viewer links the slides of one case, and those links
  define the cases. No slide is downloaded: 16 tissue tiles per slide are read through the viewer's
  image interface, at the scale and layout used for CPTAC.
- **DOLCHID** (Wuhan University, China; Figshare 30156622, CC BY 4.0). One microscope-camera picture
  per patient of four jaw lesions, 262 patients: 92 odontogenic keratocyst, 72 ameloblastoma,
  54 radicular cyst, 44 dentigerous cyst. No cancer and no normal tissue, so it cannot be a test set
  for cancer against non-cancer; it can teach.

Neither has been opened in this project before today. SinaiU-OMP has: it was scored once with the
frozen method (result 3 below), then again with teachers removed and with an unfamiliar-tissue flag.

### Part A. The frozen method, unchanged, on the Gdańsk slides

Settings, teachers and pass mark exactly as for CPTAC (`confirm_gumed.py`). One run. Cases are
resampled for the intervals and held out for the yardstick.

| | Question | Why |
|---|---|---|
| Primary | Non-tumour slides (inflamed tonsil and throat, cysts, reactive lesions) against squamous cell carcinoma | The nearest this collection has to "normal against cancer" |
| Second | Benign tumours against squamous cell carcinoma | The gap. Expected to fall short, as on SinaiU-OMP |
| Third | Both sorts of non-cancer slide against squamous cell carcinoma | What a user would meet |

**Pass mark, each question:** primary setting within 0.03 of a model trained inside the collection.

Written down now so that it is not read into the result afterwards: I expect the primary to be
harder here than on the three earlier collections, because most of the non-tumour slides are
tonsil, which is lymphoid tissue that few teaching pictures show; and I expect the second to fail.

Planned read-outs of each question's primary scores: by kind of non-cancer slide (benign salivary
tumour, benign jaw tumour, papilloma, other benign tumour; inflamed tonsil or throat, cyst, other
non-tumour lesion), each against the cancer slides and as the share called cancer at the threshold
that ten non-cancer slides set; and by site of the cancer (mouth, throat, larynx). Also planned: the
same figures within the slides scanned at the most common scale, since the scan scale differs from
slide to slide (0.24 to 0.50 um per pixel) and could differ between the classes. Descriptive only, in
no pass mark: one run that also holds the 121 other malignant tumours, to see how many of them the
detector calls cancer.

### Part B. Teaching the method benign tumours

**Development, on SinaiU-OMP** (not untouched, as said above; its figures are development figures).
The benign teachers are Gdańsk and DOLCHID: in a benign teacher every non-cancer picture is "not
cancer" and every squamous cell carcinoma "cancer". Everything after the experts stays the frozen
method. Three candidates (`benign_aware.py develop`):

1. *One more expert*: the frozen experts as they are, plus one expert per benign teacher that has
   both classes.
2. *Benign-aware experts*: every expert is trained on its own collection and on the benign teachers
   together, each collection and each class inside it carrying the same weight; a benign teacher with
   both classes is an expert too.
3. *The same, each lab standardised by itself*: as 2, with every collection's features, the new
   lab's too, standardised by that collection's own mean and spread, so that an expert cannot tell
   its own pictures from the borrowed ones by their lab.

SinaiU-OMP is used with the scale read for each picture (the `sinai_each` store: 0.990 normal
against OSCC and 0.881 with the benign lesions under the frozen method).

**Choice rule, fixed now.** The candidate with the highest AUROC on SinaiU-OMP's "normal and benign
lesions against OSCC", provided that (a) it is at least 0.02 above the frozen method there, (b) it
loses no more than 0.01 on "normal against OSCC", and (c) on the nine held-out sets of the
scoreboard, which hold no benign tumour, with all three benign teachers added, its mean is no more
than 0.01 below the frozen mean. If the best fails (b) or (c), the next best is taken. If none
passes, none is adopted, and that is the result.

**Confirmation, on Gdańsk.** The chosen candidate, written into `lists/benign_aware_choice.json` and
committed before it is run, with SinaiU-OMP and DOLCHID as benign teachers (Gdańsk is left out, as
any held-out lab). `benign_aware.py confirm`, once. By then Gdańsk will have been scored once, by
the frozen method in part A; nothing is chosen on it.

- **Mark for "solved on this collection":** benign tumours against squamous cell carcinoma within
  0.03 of a model trained inside Gdańsk.
- **Mark for "improved":** the gain over the frozen method on that question has a 95% interval
  (cases resampled, both methods scored on each draw) that excludes zero.
- **Must not break:** the primary question of part A no more than 0.01 lower than in part A.
- Reported whatever it shows, by kind and by diagnosis. The benign teachers cover keratocyst,
  ameloblastoma, pleomorphic adenoma and two jaw cysts. Gdańsk's largest benign group, Warthin
  tumour, and its papillomas, myoepitheliomas and others are kinds no teacher has. So the table
  will show taught and untaught kinds side by side, and a pass on the taught ones alone is not a pass.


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

### 2. The rest of Alexandria (run once on 19 December 2026, 04:27, after commit a16aee0)

All 1,778 files are on disk and match Mendeley's checksums (1,778 correct, none different, none
missing). Teachers: seven, the Alexandria teacher left out. Before the run two things were checked,
because the Alexandria store grew from 542 to 1,778 pictures: the features of the 542 pictures seen
before are identical in the new store (largest difference 0.0), and the CPTAC confirmation rerun gives
the same file as before, figure for figure. `python tools/portability/confirm_kept_aside.py alexandria`;
figures in `evidence/confirm_alexandria.json`.

**Primary, the 100x set, normal against OSCC** (424 normal, 421 OSCC pictures of 102 cases; nothing of
this set had been seen). The pictures are read at about 0.99 um per pixel, one value for the whole set
so that scale cannot differ between the classes; that is coarser than either scale the experts work
at, so every tile is an enlargement (2.5 times at 0.40, 1.7 times at 0.57).

| Setting | Before adaptation | After adaptation | Sensitivity / specificity, threshold from ten non-cancer pictures |
|---|---|---|---|
| **Primary: UNI + Phikon-v2, 0.40 and 0.57** | 0.965 [0.94-0.99] | **0.975 [0.95-0.99]** | 0.92 / 0.86 |
| UNI, 0.40 and 0.57 | 0.949 [0.91-0.98] | 0.969 [0.94-0.99] | 0.90 / 0.86 |
| UNI, 0.40 (earlier setting) | 0.904 [0.85-0.95] | 0.926 [0.88-0.96] | 0.79 / 0.86 |
| Trained inside the 100x set, cases held out | | 0.998 [0.99-1.00] | |

**Passed:** 0.975 against a bar of 0.998, margin 0.03 (the pass line is 0.968). The lower end of the
interval, 0.95, is below that line, so this is a pass on the figure, not beyond doubt. Intervals are
by case. The earlier setting, UNI at 0.40 alone, would not have passed (0.926): at this magnification
the second scale and the second encoder are what carry it. The single experts range from 0.41 (Rahman
400x, UNI at 0.40) to 0.97 (NDB-UFES coarse, UNI at 0.57); without a label, the agreement step gave
the 0.41 expert a weight of zero.

**Also planned, the 400x cancer pictures not seen before against the 480 normal 400x pictures**
(391 OSCC pictures; 59 cases in all). The normal pictures were in the scoreboard already.

| Setting | Before adaptation | After adaptation | Sensitivity / specificity, threshold from ten non-cancer pictures |
|---|---|---|---|
| **Primary: UNI + Phikon-v2, 0.40 and 0.57** | 1.000 | **1.000 [1.00-1.00]** | 1.00 / 0.85 |
| UNI, 0.40 and 0.57 | 1.000 | 1.000 | 1.00 / 0.85 |
| UNI, 0.40 (earlier setting) | 1.000 | 1.000 | 1.00 / 0.85 |
| Trained inside, cases held out | | 1.000 [1.00-1.00] | |

**Passed:** 1.000 against 1.000. Every single expert scores 0.92 to 1.00 here. That is the figure the
62 cancer pictures seen before already gave (scoreboard: 1.00 against 1.00); six times as many cancer
pictures do not change it. A score this clean on both sides says the two classes of the 400x set are
easy to tell apart, and part of that may be how the two folders were photographed; nothing in this
collection can separate the two readings.

What this adds: a second microscope-camera lab outside the teachers, 845 pictures coarser than any
teacher's (about 1.0 um per pixel; the coarsest teacher, NDB-UFES coarse, is 0.82), and the frozen
setting holds within the margin where the earlier single-scale setting does not. (Wording corrected
at 04:51: this first read "at a magnification no teacher was tiled at", which overstated it.)

Added after the run (19 December, 04:47): are the pictures new to the teachers? Thumbnails of all
1,778 Alexandria pictures were compared with every picture of Rahman and NDB-UFES; the closest pairs
correlate 0.88 and 0.80, where a copy would be near 1 (`shared_content.py alexandria`,
`evidence/shared_content_alexandria.json`). Inside Alexandria four pictures appear twice under
different case numbers (three of 400x OSCC cases 19 and 22, one of 100x OSCC cases 30 and 31); they
are within one class and touch only the inside bar.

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

**Added after the run, not in the plan: the same with a scale read for each picture** (19 December,
04:27; `confirm_kept_aside.py sinai_each`, `evidence/confirm_sinai_each.json`). The plan gave every
image size one scale, and a quarter of the pictures turned out to lie more than twofold from their
size's value. Reading the scale picture by picture changes nothing else: same pictures, same teachers,
same frozen method.

| Question | Planned run (one scale per image size) | Scale read per picture | Trained inside |
|---|---|---|---|
| Normal against OSCC | 0.971 [0.95-0.99], 0.92 / 0.85 | 0.990 [0.98-1.00], 0.97 / 0.87 | 0.999 |
| Normal and benign lesions against OSCC | 0.867 [0.82-0.91], 0.62 / 0.86 | 0.881 [0.84-0.92], 0.63 / 0.86 | 0.998 |

By kind of non-cancer picture, with the scale per picture: normal 0.990 (share called cancer 0.00),
odontogenic keratocyst 0.884 (0.13), pleomorphic adenoma 0.773 (0.28), ameloblastoma 0.765 (0.30).

So the narrow pass on cancer against normal was narrow because of the scale, and with the scale right
it is one point from the inside bar. The benign tumours are not a scale problem: they stay where they
were. The planned figures remain the result; this one was chosen after seeing them and is reported as
what it is.

### 4. Tumour grade on CPTAC-HNSCC (run once on 19 December 2026, 04:31, after commit 9165e5c)

Poorly against well differentiated carcinoma on CPTAC's tumour slides, 20 patients graded G1 and 11
graded G3 (32 slides). Teachers: ORCHID's clean camera, TCGA and Multi-OSCC; no label from CPTAC.
CPTAC's second scale is 0.53 um per pixel, used where the teachers have 0.57.
`python tools/portability/confirm_grade_cptac.py`; figures in `evidence/confirm_grade_cptac.json`.

| UNI experts at | Before adaptation, by slide | After adaptation, by patient |
|---|---|---|
| 0.40 | 0.858 [0.71-0.97] | 0.845 [0.70-0.96] |
| **0.57 (the candidate the three labs chose)** | 0.788 [0.63-0.95] | **0.882 [0.73-0.98]** |
| 0.40 and 0.57 | 0.833 [0.68-0.97] | 0.882 [0.74-0.99] |
| Trained inside CPTAC, patients held out (at 0.40 / at 0.57) | | 0.768 [0.58-0.94] / 0.764 [0.58-0.93] |

**Supported:** 0.882 by patient against a mark of 0.70, and the interval excludes 0.5. All three
candidates clear the mark, so the result does not hang on the choice of scale. The experts taught
elsewhere do better than a model trained on CPTAC's own 31 patients, which says only that 31 patients
are too few to train on. The single experts alone score 0.60 (ORCHID), 0.76 (TCGA) and 0.75
(Multi-OSCC) at 0.57.

Added after the run, not in the plan: grade and tumour site go together in CPTAC. Of the 20 well
differentiated tumours 13 are of the mouth and 7 of the larynx; of the 11 poorly differentiated ones 2
are of the mouth, 8 of the larynx and 1 elsewhere. A score that told larynx from mouth would
therefore look like a grade score. The chosen candidate's patient scores, read apart:

| Read | Patients | AUROC |
|---|---|---|
| Poorly against well, tumours of the mouth only | 13 / 2 | 0.808 [0.45-1.00] |
| Poorly against well, tumours of the larynx only | 7 / 8 | 0.786 [0.50-0.98] |
| Larynx against mouth among the well differentiated | 13 mouth / 7 larynx | 0.692 [0.39-0.94] |
| Larynx against mouth among the poorly differentiated | 2 mouth / 8 larynx | 0.688 [0.11-1.00] |

So part of the 0.88 is the site: the score leans towards the larynx (0.69 at equal grade). Inside
one site the grade still shows, at about 0.8, which is what the three labs gave between themselves
(0.75 to 0.86); with fifteen patients a site neither interval excludes 0.5. The honest reading:
grade carries to a fourth lab at about 0.8, the planned figure of 0.88 flatters it, and thirty-one
patients cannot settle more than that.

### 5. Does a result rest on one teacher? (19 December, 04:41; added after the runs, not in the plan)

The frozen setting again on the primary question of each collection kept aside, with one teaching lab
taken away at a time (a lab is all of its sets: Rahman's two magnifications, NDB-UFES's two).
`python tools/portability/teacher_dependence.py`; figures in `evidence/teacher_dependence.json`.

| Teacher taken away | CPTAC-HNSCC | Alexandria 100x | SinaiU-OMP, normal against OSCC | SinaiU-OMP, with benign lesions |
|---|---|---|---|---|
| None (the planned run) | 0.995 | 0.975 | 0.971 | 0.867 |
| Rahman | 0.998 | 0.983 | 0.962 | 0.805 |
| ORCHID | 0.995 | 0.975 | 0.974 | 0.897 |
| TCGA | 0.991 | 0.977 | 0.963 | 0.876 |
| NDB-UFES | 0.988 | 0.963 | 0.971 | 0.856 |
| Alexandria | 0.999 | (left out anyway) | 0.949 | 0.850 |
| OCDC | 0.991 | 0.973 | 0.945 | 0.827 |
| Trained inside | 1.000 | 0.998 | 1.000 | 0.999 |

No result rests on one teacher: taking any one lab away costs at most 0.7 points on CPTAC, 1.2 on
Alexandria and 2.6 on SinaiU-OMP. SinaiU-OMP does not lean on the other Egyptian lab in particular
(0.949 without Alexandria, 0.945 without OCDC). But the two narrow passes have no room: Alexandria
100x falls just under its pass line (0.968) without NDB-UFES, and SinaiU-OMP under its line (0.970)
without Rahman, TCGA, Alexandria or OCDC. So on microscope-camera pictures the method at this margin
needs all the teachers it has; more teaching labs is the way to widen it, and taking ORCHID or
Rahman away sometimes helps, which says not every teacher is good for every lab.

### 6. Correction on CPTAC's hospitals (19 December, 04:48)

The plan above calls CPTAC-HNSCC "other hospitals and another consortium than TCGA". The consortium
is another one. The hospitals are not named in the public data; only a country of birth is given:
Poland 61 of the 110 patients, Ukraine 26, Bulgaria 7, China 7, Russia 3, Armenia 1, United States 2,
not given 3. The TCGA slides used as a teacher come from 27 hospitals, mostly in the United States
and Canada, and one of them is the Greater Poland Cancer Center (19 of 375 patients). So a shared
hospital cannot be ruled out for CPTAC's Polish patients. The result does not depend on it: without
the TCGA teacher the frozen method scores 0.991 on CPTAC, and with only the microscope-camera
teachers 0.976 (result 1).

### 7. The Gdańsk slides, frozen method (part A of the third plan; run once on 19 December 2026, 12:22, after commit ec97550)

All 566 slides the rule selects were read through the catalogue's viewer, 16 tissue tiles each (9,056 tiles, 1.2 GB
fetched in all, no slide file downloaded, no slide lost). 498 slides were scanned at 0.24 um per pixel, 17 at 0.27, 29 at
0.39 and 22 at 0.50, whatever the catalogue's "20x" says; every tile was fetched at 0.486. Cases are the sets of slides the
viewer links. `python tools/portability/confirm_gumed.py`, result in `evidence/confirm_gumed.json`.

| Question | Slides (cases), not cancer / cancer | Before adaptation | After adaptation (primary setting) | Trained inside Gdańsk, cases held out | Sensitivity / specificity, ten non-cancer slides | Within 0.03 of inside |
|---|---|---|---|---|---|---|
| Primary: non-tumour slides against squamous cell carcinoma | 126 (59) / 151 (37) | 0.842 [0.79-0.90] | **0.898 [0.84-0.94]** | 0.973 [0.94-0.99] | 0.76 / 0.85 | **no** |
| Second: benign tumours against squamous cell carcinoma | 168 (88) / 151 (37) | 0.831 [0.77-0.89] | **0.841 [0.77-0.90]** | 0.990 [0.97-1.00] | 0.59 / 0.83 | **no** |
| Third: all non-cancer slides against squamous cell carcinoma | 294 (146) / 151 (37) | 0.837 [0.79-0.89] | **0.855 [0.80-0.90]** | 0.989 [0.97-1.00] | 0.63 / 0.84 | **no** |

**Not passed, on any of the three questions.** The primary falls 0.075 short of the model trained inside, the second 0.149.
Both were expected to be hard and the plan says so; the size of the primary's gap is larger than I expected.

The other two settings, after adaptation: primary question 0.898 (UNI at both scales) and 0.890 (UNI at 0.40); second question 0.825 (UNI at both scales) and 0.840 (UNI at 0.40); third question 0.843 (UNI at both scales) and 0.834 (UNI at 0.40).

Planned read-outs of the primary setting's scores. By kind of non-cancer slide, each against the cancer slides of its question:

| Kind of non-cancer slide | Slides (cases) | AUROC against the cancer slides | Share called cancer at the ten-slide threshold |
|---|---|---|---|
| Cyst | 16 (8) | 0.953 [0.91-0.99] | 0.02 |
| Inflamed tonsil or throat | 72 (26) | 0.925 [0.89-0.97] | 0.08 |
| Other non-tumour lesion | 38 (25) | 0.824 [0.73-0.94] | 0.33 |
| Benign jaw tumour | 36 (12) | 0.673 [0.46-0.87] | 0.35 |
| Benign salivary tumour | 95 (47) | 0.856 [0.78-0.92] | 0.15 |
| Other benign tumour | 20 (14) | 0.951 [0.89-0.99] | 0.03 |
| Papilloma | 17 (15) | 0.984 [0.96-1.00] | 0.00 |

By site of the cancer, against the non-cancer slides of the question, and within the slides scanned at the most common scale:

| Question | Cancer of the mouth (23 slides) | Throat (49) | Larynx (79) | All slides scanned at 0.24 um per pixel |
|---|---|---|---|---|
| Primary | 0.950 [0.88-1.00] | 0.906 [0.84-0.97] | 0.878 [0.81-0.92] | 0.898 [0.84-0.95] (114 / 128) |
| Second | 0.849 [0.77-0.94] | 0.871 [0.79-0.94] | 0.821 [0.76-0.89] | 0.849 [0.78-0.91] (150 / 128) |
| Third | 0.869 [0.80-0.95] | 0.863 [0.79-0.93] | 0.845 [0.79-0.90] | 0.863 [0.81-0.91] (264 / 128) |

Descriptive only: one run over all 566 slides. Share called cancer at the ten-slide threshold: mouth 0.65 (23 slides); throat 0.59 (49 slides); larynx 0.58 (79 slides); salivary carcinoma 0.28 (56 slides); lymphoma or plasmacytoma 0.15 (47 slides); other malignant tumour 0.25 (18 slides).

What this shows.

- **The frozen method does not carry to this collection as it did to the other three.** On non-tumour tissue against
  carcinoma it reaches 0.90, where CPTAC gave 0.995 and the two Egyptian camera collections 0.97. No single expert does
  well here: alone they score 0.51 to 0.87 on the primary question, half of them below 0.74 (on CPTAC the same 32 experts score 0.68 to 0.99, half of them above 0.94).
  Adaptation helps (0.84 to 0.90) but does not close it.
- **The scan scale is not the reason**: within the slides scanned at 0.24 um per pixel the figures are the same.
- **The benign-tumour gap is there again, and it is the jaw tumours**: ameloblastoma and its relatives score 0.67 against
  carcinoma and more than a third of their slides are called cancer; benign salivary tumours 0.86 and about one in six.
  Papillomas and the other benign soft-tissue tumours are told from carcinoma well (0.98 and 0.95).
- The detector is one for squamous cell carcinoma: it calls about six in ten of the carcinoma slides cancer at this
  threshold, but only a quarter of the salivary carcinomas and one in seven lymphomas.
- Two things differ here from every earlier collection, and this run cannot tell them apart. The slides are whole
  surgical specimens, so sixteen tiles drawn at random from a carcinoma slide can be mostly bone, cartilage, muscle or
  gland (the larynx, with the largest specimens, is the weakest site); the teachers are fields or tumour blocks chosen
  to show the lesion. And the non-cancer tissue is of kinds the teachers hardly show: tonsil, jaw bone, salivary gland.
- The yardstick is flattered here too. Class and organ go together (benign salivary tumours are parotid, the carcinomas
  are larynx, tonsil and mouth), so a model trained inside can learn the organ. The true bar is somewhere below 0.97 to
  0.99; how far is not known from this run.

### 8. Teaching the method benign tumours: development on SinaiU-OMP (part B; 19 December, 12:24 to 12:39)

SinaiU-OMP had been scored before, so every figure in this section is a development figure. The scale is read for each
picture (the `sinai_each` store, 291 pictures: 71 normal, 124 benign, 96 OSCC). `benign_aware.py develop` and `develop2`;
`evidence/benign_aware_develop.json`, `benign_aware_develop2.json`.

**Round 1: the three candidates of the plan. None is adopted.** Benign teachers: Gdańsk and DOLCHID. AUROC after adaptation:

| | Normal against OSCC (71 / 96) | Normal and benign lesions against OSCC (195 / 96) | Gain on the second question [95% interval] | Mean over the nine held-out sets |
|---|---|---|---|---|
| Frozen | 0.990 [0.98-1.00] | 0.881 [0.84-0.92] |  | 0.934 |
| One more expert | 0.990 [0.98-1.00] | 0.881 [0.84-0.92] | -0.000 [-0.007 to +0.006] | 0.935 |
| Benign-aware experts | 0.917 [0.87-0.95] | 0.804 [0.75-0.85] | -0.077 [-0.115 to -0.043] | 0.915 |
| Benign-aware experts, each lab standardised by itself | 0.960 [0.94-0.98] | 0.855 [0.81-0.90] | -0.026 [-0.060 to +0.007] | 0.895 |

The rule asked for a gain of at least 0.02 on the second question. One more expert gains nothing: the four experts that
know benign tumours (Gdańsk, at each encoder and scale) are outvoted by thirty-two that do not. The other two lose 3 to 8 points, and the reason is in the
experts themselves. With the same Gdańsk and DOLCHID pictures in every expert the experts become alike: their agreement
weights rise (mean 0.62 for the frozen experts, 0.78 for the benign-aware ones, none below 0.54) while combining them gains
much less (the frozen experts average 0.72 alone and 0.86 combined; the benign-aware ones 0.73 alone and 0.79 combined).
The method lives on experts that err independently, and shared teaching pictures take that away.

One observation pointed to the way out: the expert trained on Gdańsk alone, with UNI, scores 0.875 (at 0.40) and 0.918
(at 0.57) on the second question by itself, above the whole frozen ensemble (0.881). Its Phikon-v2 twins score 0.65 and 0.71.

**Round 2, not in the plan, designed after round 1: "two judges teach".** The frozen ensemble is left exactly as it is and
becomes the first judge, T (tumour or normal tissue). A second judge, M (carcinoma or not), is one expert per benign teacher
that has both classes, trained on that teacher alone, UNI at both scales, ranked scores averaged. In the new lab, with no label:
pictures both judges are sure are cancer teach "cancer"; pictures either judge is sure are not cancer teach "not cancer";
a picture T is sure is normal and M is sure is cancer teaches nothing. A classifier on the new lab's own features learns from
those pictures (every picture scored by a model that did not see its case) and is mixed half and half by rank with min(T, M),
that is, cancer only if both judges say so. Then one more round as in the frozen adaptation. "Sure", the classifier and its
settings are those of the frozen adaptation (0.9 in a two-group mixture; C = 0.01).

Benign teacher for SinaiU-OMP: Gdańsk. Everything that was tried in round 2:

| Join of the two judges | Normal against OSCC | Normal and benign lesions against OSCC | Sensitivity / specificity on the second question, ten non-cancer pictures | Mean over the nine held-out sets (largest loss on one set) |
|---|---|---|---|---|
| Frozen ensemble (T) | 0.990 [0.98-1.00] | 0.881 [0.84-0.92] | 0.63 / 0.86 | 0.934 (+0.000) |
| Second judge alone (M) | 0.890 [0.83-0.94] | 0.914 [0.88-0.94] | 0.75 / 0.87 | 0.875 (-0.186) |
| M, then the frozen adaptation | 0.956 [0.93-0.98] | 0.959 [0.94-0.98] | 0.86 / 0.88 | 0.893 (-0.157) |
| Min(T, M), then the frozen adaptation | 0.986 [0.97-1.00] | 0.944 [0.92-0.97] | 0.81 / 0.87 | 0.929 (-0.044) |
| Mean(T, M), then the frozen adaptation | 0.986 [0.97-1.00] | 0.960 [0.94-0.98] | 0.85 / 0.87 | 0.926 (-0.056) |
| **Two judges teach, mixed with min(T, M) (chosen)** | 0.983 [0.97-0.99] | 0.974 [0.96-0.99] | 0.90 / 0.87 | 0.928 (-0.047) |
| Two judges teach, mixed with mean(T, M) | 0.983 [0.97-0.99] | 0.971 [0.95-0.99] | 0.89 / 0.87 | 0.927 (-0.057) |
| Two judges teach, mixed with M | 0.971 [0.95-0.99] | 0.976 [0.96-0.99] | 0.91 / 0.88 | 0.915 (-0.100) |

By kind of non-cancer picture, the chosen join against the frozen ensemble (AUROC against the OSCC pictures): ameloblastoma (plexiform) 0.77 to 0.94; normal 0.99 to 0.99; odontogenic keratocyst 0.88 to 0.99; pleomorphic adenoma 0.77 to 0.94.
Gain on the second question +0.094 [+0.062 to +0.128]; on the first -0.007 [-0.018 to +0.003]. A model trained inside SinaiU-OMP: 0.998.
The teaching pictures of the two judges on the second question: 76 taught "cancer", of which 68 are OSCC; 139 taught "not cancer", of which 133 are not; 76 taught nothing.

| Second judge (with the chosen join) | Alone, second question | Two judges teach, second question | Two judges teach, first question |
|---|---|---|---|
| Gdańsk alone, UNI at both scales (chosen) | 0.914 | 0.974 | 0.983 |
| Gdańsk alone, UNI and Phikon-v2 | 0.828 | 0.921 | 0.977 |
| Gdańsk alone, Phikon-v2 at both scales | 0.687 | 0.808 | 0.943 |
| Gdańsk's benign tumours against its carcinomas, UNI | 0.853 | 0.936 | 0.979 |
| Gdańsk with DOLCHID as non-cancer pictures, UNI | 0.885 | 0.953 | 0.985 |
| The same, each lab standardised by itself, UNI | 0.866 | 0.925 | 0.989 |

With the settings moved a little, the chosen join gives on the second question: sure at 0.8 0.964, sure at 0.95 0.982, C 0.003 0.978, C 0.03 0.974, stricter rule for not cancer 0.974; on the first question all five stay between 0.982 and 0.985.

The nine held-out sets of the scoreboard hold no benign tumour; for them the benign teachers are SinaiU-OMP and Gdańsk. Frozen, then the chosen join: rahman100 0.893 to 0.889; rahman400 0.841 to 0.794; orchid 0.899 to 0.937; tcga 0.977 to 0.969; ndbfine 0.959 to 0.952; ndbcoarse 0.939 to 0.952; alexandria400 1.000 to 0.993; ocdc 0.972 to 0.972; orchid_osmf 0.924 to 0.897.

Also tried and dropped: a label-free check of whether the second judge can be trusted in a new lab (does it rank the tenth of
pictures the ensemble scores highest above those the ensemble is sure are not cancer). It reads 0.98 on Rahman 400x, where the
second judge is at its worst (0.66 alone), so it tells nothing.

What the rule of the plan says about the chosen join: (a) the gain on the second question is 0.094, more than 0.02; (b) the
first question loses 0.007, less than 0.01; (c) the mean over the nine sets falls by 0.006, less than 0.01. It passes all
three. Two things the rule does not show: where no benign tumour is present the second judge costs something on the
weakest sets (Rahman 400x 0.841 to 0.794, ORCHID's OSMF question 0.924 to 0.897), and gains on others (ORCHID 0.899 to 0.937).

**What was chosen on SinaiU-OMP, and so is not a result:** the structure itself; UNI alone for the second judge; a second
judge trained on its teacher alone, without DOLCHID (as extra non-cancer pictures DOLCHID made the judge worse, 0.914 to
0.885 alone, even on the kinds it holds); mixing with min(T, M) rather than with the mean or with M (chosen for the nine
sets: 0.928 against 0.927 and 0.915). DOLCHID therefore has no part in the recipe.

**Frozen for the confirmation, 12:39.** `lists/benign_aware_choice.json`, committed with this section and before
`benign_aware.py confirm` is run. On Gdańsk the only benign teacher with both classes is SinaiU-OMP, so the second judge is
two experts: SinaiU-OMP alone, UNI at 0.40 and at 0.57. The marks are those of the plan: *solved on this collection* if
benign tumours against squamous cell carcinoma comes within 0.03 of the model trained inside Gdańsk (0.990, so 0.960);
*improved* if the gain over the frozen method on that question has a 95% interval that excludes zero; *must not break*: the
primary question no more than 0.01 below part A (0.898). Written down beforehand: I do not expect the first mark to be
reached. The frozen ensemble is 7 points short on this collection's main question, its teaching pictures will be less pure
than on SinaiU-OMP, and the second judge has one teacher of 291 pictures, taken through a microscope camera, to judge
whole scanned slides with. The question the run can answer is whether the gain is real.

### 9. "Two judges teach" on the Gdańsk slides (part B, confirmation; run once on 19 December 2026, 12:40, after commit 5676c26)

The recipe of section 8, frozen in `lists/benign_aware_choice.json` before the run. Second judge: SinaiU-OMP alone, UNI at
0.40 and 0.57. `python tools/portability/benign_aware.py confirm`, result in `evidence/confirm_gumed_benign_aware.json`. The
frozen ensemble is recomputed in the same run and equals part A's figures.

| Question | Slides, not cancer / cancer | Frozen method (part A) | Second judge alone | Two judges teach | Gain over the frozen method [95% interval] | Sensitivity / specificity, frozen then two judges | Trained inside |
|---|---|---|---|---|---|---|---|
| Non-tumour slides against squamous cell carcinoma (part A's primary) | 126 / 151 | 0.898 [0.84-0.94] | 0.714 [0.62-0.81] | **0.846 [0.78-0.91]** | -0.052 [-0.102 to -0.005] | 0.76 / 0.85, then 0.66 / 0.85 | 0.973 |
| **Benign tumours against squamous cell carcinoma** | 168 / 151 | 0.841 [0.77-0.90] | 0.866 [0.81-0.92] | **0.945 [0.91-0.97]** | +0.104 [+0.059 to +0.158] | 0.58 / 0.83, then 0.84 / 0.85 | 0.990 |
| All non-cancer slides against squamous cell carcinoma | 294 / 151 | 0.855 [0.80-0.90] | 0.801 [0.73-0.86] | **0.893 [0.85-0.93]** | +0.039 [-0.002 to +0.080] | 0.63 / 0.84, then 0.71 / 0.84 | 0.989 |

Against the three marks written before the run:

- *Improved*: **met.** On benign tumours against carcinoma the gain is +0.104 and its interval (+0.059 to +0.158) excludes zero.
- *Solved on this collection* (within 0.03 of the model trained inside, so 0.960): **not met**, by 0.015 (0.945).
- *Must not break* (the primary question no more than 0.01 below part A): **not met.** It falls from 0.898 to 0.846, a loss of 0.052 whose interval (-0.102 to -0.005) excludes zero.

So the recipe as frozen is not adopted. What it shows stands all the same, on a collection that had no part in designing it.

Benign tumours against carcinoma, by kind and by diagnosis (AUROC against the cancer slides, frozen then two judges; share called cancer, frozen then two judges):

| | Slides | AUROC against the cancer slides | Share called cancer |
|---|---|---|---|
| Benign jaw tumour | 36 | 0.673 to 0.916 | 0.35 to 0.24 |
| Benign salivary tumour | 95 | 0.856 to 0.944 | 0.15 to 0.15 |
| Other benign tumour | 20 | 0.951 to 0.969 | 0.03 to 0.07 |
| Papilloma | 17 | 0.984 to 0.986 | 0.00 to 0.04 |
| Ameloblastoma, NOS | 23 | 0.509 to 0.877 | 0.55 to 0.36 |
| Myoepithelioma, NOS | 11 | 0.697 to 0.928 | 0.30 to 0.23 |
| Pleomorphic adenoma | 24 | 0.731 to 0.875 | 0.34 to 0.32 |
| Squamous cell papilloma, NOS | 16 | 0.991 to 0.988 | 0.00 to 0.04 |
| Warthin tumor | 42 | 0.973 to 0.977 | 0.00 to 0.06 |

Non-tumour slides against carcinoma, the same read-out:

| | Slides | AUROC against the cancer slides | Share called cancer |
|---|---|---|---|
| Cyst | 16 | 0.953 to 0.985 | 0.03 to 0.00 |
| Inflamed tonsil or throat | 72 | 0.925 to 0.848 | 0.08 to 0.13 |
| Other non-tumour lesion | 38 | 0.824 to 0.785 | 0.32 to 0.25 |
| Chronic diseases of tonsils and adenoids | 9 | 0.811 to 0.834 | 0.36 to 0.07 |
| Chronic tonsillitis | 53 | 0.945 to 0.850 | 0.04 to 0.14 |
| Nodules of vocal cords | 11 | 0.976 to 0.918 | 0.02 to 0.04 |
| Other diseases of jaws | 9 | 0.607 to 0.496 | 0.77 to 0.76 |
| Radicular cyst | 9 | 0.928 to 0.985 | 0.04 to 0.00 |

The teaching pictures of the two judges: non-tumour slides against squamous cell carcinoma: 72 taught "cancer" (70 of them carcinoma), 130 taught "not cancer" (87 of them not), 75 taught nothing; benign tumours against squamous cell carcinoma: 88 taught "cancer" (83 of them carcinoma), 158 taught "not cancer" (135 of them not), 73 taught nothing; all non-cancer slides against squamous cell carcinoma: 113 taught "cancer" (97 of them carcinoma), 216 taught "not cancer" (192 of them not), 116 taught nothing.

What this shows.

- **A judge that has seen benign tumours closes most of the benign-tumour gap, in a lab neither judge was built on.** The
  jaw tumours, where the frozen method was at its worst, go from 0.67 to 0.92 against carcinoma, ameloblastoma alone from
  0.51 to 0.88. The second judge had 291 camera pictures from Egypt as its only teacher and judged whole scanned slides from Poland.
- **It also helps on kinds its teacher does not hold**: myoepithelioma 0.70 to 0.93. Warthin tumour and the papillomas were
  told from carcinoma by the frozen method already (0.97 and 0.99) and stay there.
- **It breaks the main question, and the harm sits in particular carcinoma slides** (by site and diagnosis in section 13;
  *this bullet was corrected on 19 December, 13:15: as first written it put the harm on tonsil tissue and on carcinomas of
  the larynx and tonsil, which the figures do not bear out*). Alone, the second judge scores 0.71 on that question. Against
  the non-tumour slides, the carcinomas of the mouth fall from 0.95 to 0.73 (23 slides of 4 cases: one carcinoma that
  infiltrates the jaw bone, 12 slides, 0.93 to 0.62; verrucous carcinoma, 0.98 to 0.83), those of the larynx from 0.88 to
  0.84, and those of the throat do not fall (0.91 to 0.91; HPV-positive tonsil carcinoma 0.94 to 0.96). The teaching
  pictures show the mechanism: on that question 43 of the 130 pictures that taught "not cancer" were carcinoma slides. The
  second judge is "sure" such a slide is not cancer, and the rule let that teach. Chronic tonsillitis reads 0.95 then
  0.85 against the cancer slides because carcinoma slides moved down, not because tonsil moved up.
- So the flaw is in the rule, not in the idea: one judge with one teacher was allowed to say, alone, what is not cancer.

### 10. Round 3: a second judge that does not break the main question (development on both collections; 19 December, 12:44 to 13:02)

Both collections with benign tumours have now been scored with a second judge, so neither is untouched for this purpose and
every figure in this section is a development figure: SinaiU-OMP with Gdańsk as benign teacher, Gdańsk with SinaiU-OMP.
`python tools/portability/benign_aware.py develop3`, `evidence/benign_aware_develop3.json`.

Round 2's judge, with one teacher, takes some carcinoma slides for "surely not cancer" (section 13 says which). Two repairs were tried.

*A benign-tumour detector* (the teacher's benign tumours against everything else in it), so that a picture leaves the cancer
list only when it is recognised as a benign tumour. It does not carry between the two labs: benign tumours against the rest
0.62 (taught on Gdańsk, read on SinaiU-OMP) and 0.60 (the other way); it recognises 31% and 15% of the benign tumours. "Benign tumour" is many different things, and each lab holds different ones. Dropped.

*A pooled judge*: one model on every teaching collection (cancer against normal tissue) and the benign teacher together, with
normal tissue, benign tumours and carcinoma weighing 1 : 1 : 2. It knows the carcinomas of every lab and benign tumours from
the one that has them. Pooling was worse than separate experts for the first judge (`PLAN.md` 2.8); here it is a second
opinion beside the ensemble. Also tried: the two judges' teaching rule changed so that a flat contradiction between them
teaches nothing; three partners for the mixing (min(T, J), their mean, T alone); DOLCHID added to the pooled judge's benign
tumours; other weights and standardisation for the pooled judge.

The rule, written into the script before it was run: among the variants that keep SinaiU-OMP's normal question at 0.980 or
more, Gdańsk's non-tumour question at 0.888 or more and the nine-set mean at 0.924 or more (each 0.01 below the frozen
method), take the one whose smaller benign gain over the two collections is largest. AUROC:

| Second judge, teaching rule, mixed with | SinaiU-OMP, normal | SinaiU-OMP, normal and benign | Gdańsk, non-tumour | Gdańsk, benign tumours | Gdańsk, all non-cancer | Nine sets, mean (largest loss) | Keeps what was there | Smaller benign gain |
|---|---|---|---|---|---|---|---|---|
| Frozen method | 0.990 | 0.881 | 0.898 | 0.841 | 0.855 | 0.934 (+0.000) | yes | +0.000 |
| Own-teacher judge, as in round 2 | 0.983 | 0.974 | 0.846 | 0.945 | 0.893 | 0.928 (-0.046) | no | +0.094 |
| Pooled judge | 0.989 | 0.918 | 0.905 | 0.888 | 0.878 | 0.932 (-0.021) | yes | +0.037 |
| **Mean of the two judges (chosen by the rule)** | 0.989 | 0.939 | 0.889 | 0.930 | 0.895 | 0.931 (-0.034) | yes | +0.059 |
| Max of the two judges | 0.987 | 0.934 | 0.876 | 0.919 | 0.882 | 0.931 (-0.039) | no | +0.053 |
| Mean of the two, contradictions teach nothing | 0.991 | 0.926 | 0.899 | 0.905 | 0.887 | 0.934 (-0.026) | yes | +0.045 |
| Mean of the two, mixed with mean(T, J) | 0.991 | 0.939 | 0.885 | 0.916 | 0.885 | 0.930 (-0.033) | no | +0.058 |
| Mean of the two, mixed with T | 0.990 | 0.918 | 0.903 | 0.895 | 0.885 | 0.935 (-0.019) | yes | +0.037 |
| Pooled judge with DOLCHID among its benign tumours | 0.991 | 0.899 | 0.893 | 0.872 | 0.872 | 0.935 (-0.024) | yes | +0.018 |
| Mean of own-teacher and pooled with DOLCHID | 0.989 | 0.939 | 0.881 | 0.920 | 0.900 | 0.933 (-0.032) | no | +0.058 |
| Pooled judge, every collection and class the same weight | 0.988 | 0.915 | 0.910 | 0.860 | 0.871 | 0.935 (-0.033) | yes | +0.019 |
| Pooled judge, each lab standardised by itself | 0.988 | 0.910 | 0.873 | 0.812 | 0.824 | 0.927 (-0.041) | no | -0.029 |

All 28 variants are in the evidence file.
*Note, 19 December, 14:20.* Run again from a clean checkout, single cells of the nine-set part of the evidence file moved by up to 0.002 for a few variants: on the largest set (ORCHID, 2,244 pictures) the arithmetic was multi-threaded and not identical from run to run. `benign_aware.py` now runs single-threaded and gives the same figures every time; `evidence/benign_aware_develop3.json` holds those. No figure in the table above changed at three decimals, and the five question columns, the choice and the chosen recipe's figures did not move at all.

What the table says:

- The own-teacher judge gives the largest benign gain in both directions (0.09 and 0.10) and breaks Gdańsk's non-tumour question (0.898 to 0.846).
- The pooled judge breaks nothing (Gdańsk's non-tumour question 0.898 to 0.905, nine sets 0.934 to 0.932) and gains less (0.04 and 0.05).
- Their mean keeps most of the gain (SinaiU-OMP 0.881 to 0.939, Gdańsk 0.841 to 0.930) and costs about a point where there is no benign tumour
  (SinaiU-OMP's normal question 0.990 to 0.989, Gdańsk's non-tumour question 0.898 to 0.889, nine sets 0.934 to 0.931). It meets the rule's
  bar on Gdańsk's non-tumour question by 0.001, which on a development set is no margin at all.
- DOLCHID helps in none of the roles tried (rounds 1 to 3). A collection with benign lesions and no cancer cannot teach this method.
- A model trained inside reaches 0.998 (SinaiU-OMP) and 0.990 (Gdańsk). The chosen recipe is 6 points below both. The gap was 12 and 15.

**A check that is still clean, fixed 13:02, before it is run.** CPTAC-HNSCC and the rest of Alexandria hold no benign tumour, were
kept aside for the frozen method, and had no part in rounds 1 to 3 (the guard there used the nine scoreboard sets). The chosen
recipe (`lists/benign_aware_choice_v2.json`), with SinaiU-OMP and Gdańsk both as benign teachers, is run on them once:
`python tools/portability/benign_aware.py safety`. **Mark: no question more than 0.01 below the frozen method** (CPTAC 0.995;
Alexandria 100x 0.975; Alexandria 400x, unseen cancer pictures, 1.000). This confirms or refutes the "does no harm" half only.
The benign half has one clean result, section 9, for the idea; the chosen recipe's benign figures above are development figures
and need a collection with benign tumours that has not been seen.

### 11. The round 3 recipe on CPTAC and the rest of Alexandria (safety check; run once on 19 December 2026, 13:02, after commit f10a3bd)

Benign teachers: SinaiU-OMP and Gdańsk. `python tools/portability/benign_aware.py safety`, `evidence/benign_aware_safety.json`.

| Kept aside, no benign tumour in it | Not cancer / cancer | Frozen method | Second judge alone | Two judges teach | Change [95% interval] | Sensitivity / specificity, frozen then two judges | Within 0.01 of the frozen method |
|---|---|---|---|---|---|---|---|
| CPTAC-HNSCC, normal against tumour slides | 69 / 111 | 0.995 [0.99-1.00] | 0.976 | **0.995 [0.99-1.00]** | +0.001 [-0.004 to +0.005] | 0.98 / 0.86, then 0.98 / 0.87 | **yes** |
| Alexandria, 100x, normal against OSCC (nothing of it seen before) | 424 / 421 | 0.975 [0.95-0.99] | 0.976 | **0.989 [0.97-1.00]** | +0.014 [+0.004 to +0.026] | 0.92 / 0.86, then 0.96 / 0.87 | **yes** |
| Alexandria, 400x, unseen cancer pictures against the normal pictures | 480 / 391 | 1.000 [1.00-1.00] | 0.999 | **1.000 [1.00-1.00]** | -0.000 [-0.000 to +0.000] | 1.00 / 0.86, then 1.00 / 0.86 | **yes** |

**Kept, on all three.** CPTAC and the 400x pictures do not move. The 100x set, one of the two narrow passes of the frozen method
(0.975 against 0.998 for a model trained inside), gains 0.014 with an interval that excludes zero and stands at 0.989.

Where the benign-tumour question stands after sections 7 to 11.

| | What was shown | How clean |
|---|---|---|
| The gap | The frozen method does not tell carcinoma from benign tumours: 0.867 on SinaiU-OMP, 0.841 on Gdańsk, where models trained inside reach 0.99 or more | Two kept-aside collections, each run once (sections 3 and 7) |
| The cure, as an idea | A second judge that has seen benign tumours, beside the unchanged ensemble: Gdańsk 0.841 to 0.945, gain 0.104 [0.059 to 0.158] | One run, recipe fixed beforehand on another collection (section 9) |
| Its flaw | With one teacher, that judge breaks the main question where the carcinomas are unlike its teacher's: 0.898 to 0.846 | The same run |
| The repair | Second judge = mean of the own-teacher judge and a pooled judge. Benign question 0.881 to 0.939 (SinaiU-OMP) and 0.841 to 0.930 (Gdańsk); the questions without benign tumours within about a point | Development on both collections (section 10): not a confirmed result |
| The repair does no harm | CPTAC 0.995 to 0.995, Alexandria 100x 0.975 to 0.989, Alexandria 400x 1.000 to 1.000 | Two kept-aside collections, run once, mark fixed beforehand (this section) |

What is still open: the repaired recipe's benign figures have not been confirmed on a collection that has not been seen, and
they are still 6 points below models trained inside. Both need the same thing, another collection that holds benign tumours
next to carcinoma: as a third teacher it would let each judge have two teachers instead of one, and as a test it would
confirm the figures. None was found in public that can be opened without an account (HISTAI, on Hugging Face, may hold such
cases; its slides are released on request).

### 12. The Gdańsk scores read by case (19 December, 13:04; added after the runs, not in the plan)

The catalogue's diagnosis belongs to the case, and a case has four slides on average. A slide of a carcinoma case can be a
margin, a lymph node or a piece of bone, and sixteen tiles drawn at random from it need not show the tumour: the same
situation as ORCHID, whose label is the patient's (`PLAN.md` 2.13). Here a case's score is the mean of its slides' scores, a
case is cancer if any of its slides in the question is, and cases are resampled for the intervals.
`python tools/portability/gumed_by_case.py`, `evidence/gumed_by_case.json`.

| Question | Cases, not cancer / cancer | Frozen method, by slide | Frozen method, by case | Two judges teach (round 2, the recipe of the confirmation), by case | Two judges teach (round 3), by case | Trained inside Gdańsk, by case |
|---|---|---|---|---|---|---|
| Non-tumour slides against carcinoma | 57 / 37 | 0.898 | 0.954 [0.91-0.99] | 0.906 [0.84-0.96] | 0.945 [0.90-0.98] | 0.969 [0.93-0.99] |
| Benign tumours against carcinoma | 88 / 37 | 0.841 | 0.896 [0.84-0.94] | 0.979 [0.96-0.99] | 0.969 [0.94-0.99] | 0.994 [0.98-1.00] |
| All non-cancer slides against carcinoma | 144 / 37 | 0.855 | 0.896 [0.84-0.94] | 0.935 [0.90-0.97] | 0.936 [0.90-0.97] | 0.990 [0.98-1.00] |

With a case's highest slide in place of the mean the figures are within 0.03 of these, in both directions.

- **By case the frozen method is close to the model trained inside on the main question**: 0.954 against 0.969, where by slide
  it was 0.898 against 0.973. The likeliest reason is slides that carry a cancer case's label without showing its tumour;
  that was not checked slide by slide.
- **The benign-tumour gap is not a matter of reading**: by case the frozen method is still at 0.896 against 0.994.
- **With a second judge it closes to within three points by case**: 0.979 for the recipe of the confirmation (section 9) and 0.969 for the repaired one
  (section 10), against 0.994. The repaired recipe leaves the main question about where the frozen method had it (0.945); the
  first one does not (0.906).
- This reading was chosen after the by-slide results were known. The planned reading is by slide, and by slide no mark of
  parts A and B was met except "improved".

### 13. The carcinoma slides by site and by diagnosis under each recipe (19 December, 13:14; added after the runs, not in the plan)

Written to check the explanation first given in section 9, which it corrects. Each group of carcinoma slides against the
question's non-cancer slides (AUROC): the frozen method, the second judge alone, the round 2 recipe (the one of the
confirmation), the round 3 recipe; and the share of the group that taught "not cancer" in round 2's teaching step.
`python tools/portability/gumed_by_cancer.py`, `evidence/gumed_by_cancer.json`.

Non-tumour slides against carcinoma:

| Carcinoma slides | Slides (cases) | Frozen | Second judge alone | Round 2 | Round 3 | Share that taught "not cancer" in round 2 |
|---|---|---|---|---|---|---|
| Of the mouth | 23 (4) | 0.950 | 0.592 | 0.730 | 0.862 | 0.43 |
| Of the throat | 49 (26) | 0.906 | 0.799 | 0.910 | 0.916 | 0.18 |
| Of the larynx | 79 (7) | 0.878 | 0.697 | 0.841 | 0.880 | 0.30 |
| Squamous cell carcinoma, HPV negative | 9 (4) | 0.847 | 0.771 | 0.897 | 0.886 | 0.33 |
| Squamous cell carcinoma, HPV positive | 27 (10) | 0.943 | 0.878 | 0.962 | 0.956 | 0.04 |
| Squamous cell carcinoma, NOS | 80 (10) | 0.885 | 0.694 | 0.846 | 0.886 | 0.30 |
| Squamous cell carcinoma, keratinizing, NOS | 12 (1) | 0.925 | 0.447 | 0.622 | 0.794 | 0.58 |
| Squamous cell carcinoma, nonkeratinizing, NOS | 13 (10) | 0.838 | 0.678 | 0.794 | 0.824 | 0.38 |
| Verrucous squamous cell carcinoma | 10 (2) | 0.975 | 0.744 | 0.833 | 0.930 | 0.30 |

Benign tumours against carcinoma:

| Carcinoma slides | Slides (cases) | Frozen | Second judge alone | Round 2 | Round 3 | Share that taught "not cancer" in round 2 |
|---|---|---|---|---|---|---|
| Of the mouth | 23 (4) | 0.849 | 0.768 | 0.917 | 0.910 | 0.22 |
| Of the throat | 49 (26) | 0.871 | 0.938 | 0.969 | 0.953 | 0.08 |
| Of the larynx | 79 (7) | 0.821 | 0.849 | 0.939 | 0.921 | 0.18 |
| Squamous cell carcinoma, HPV negative | 9 (4) | 0.802 | 0.907 | 0.940 | 0.907 | 0.22 |
| Squamous cell carcinoma, HPV positive | 27 (10) | 0.902 | 0.987 | 0.987 | 0.977 | 0.00 |
| Squamous cell carcinoma, NOS | 80 (10) | 0.824 | 0.850 | 0.941 | 0.925 | 0.17 |
| Squamous cell carcinoma, keratinizing, NOS | 12 (1) | 0.801 | 0.654 | 0.862 | 0.852 | 0.33 |
| Squamous cell carcinoma, nonkeratinizing, NOS | 13 (10) | 0.845 | 0.864 | 0.945 | 0.916 | 0.15 |
| Verrucous squamous cell carcinoma | 10 (2) | 0.898 | 0.883 | 0.974 | 0.971 | 0.10 |

- **On benign tumours against carcinoma the second judge helps at every site and for every kind of carcinoma**: mouth 0.85 to
  0.92, throat 0.87 to 0.97, larynx 0.82 to 0.94 (round 2), and nearly as much in round 3.
- **On the main question the harm of round 2 is concentrated**: one carcinoma of the floor of the mouth that infiltrates the jaw
  (12 slides of one case; 0.93 to 0.62, and 58% of its slides taught "not cancer"), verrucous carcinoma
  (0.97 to 0.83; a variant that looks bland by design of the disease), and the larynx carcinomas filed as "squamous cell
  carcinoma, NOS" (0.89 to 0.85). HPV-positive carcinoma, nearly all of it tonsil, gains (0.94 to 0.96).
- Round 3 brings the larynx and the verrucous carcinomas back to where the frozen method had them and the jaw-infiltrating
  case most of the way (0.79).
- Whether the slides of that one case show tumour in their sixteen tiles was not checked. The one slide of it whose tiles
  were looked at, before any scoring, showed bone and blood. If the second judge is right about such tiles, part of what
  counts as harm by slide is a slide carrying its case's diagnosis; by case (section 12) round 2 still loses on the main
  question (0.954 to 0.906), so that is not all of it.
- Four cases of mouth carcinoma are too few to say anything firm about the mouth alone.

### 14. A fifth collection, HISTAI: the plan, written before any of its slides could be opened (19 December, 15:07)

HISTAI (hist.ai; Hugging Face `histai/HISTAI-*`; CC BY-NC 4.0) is about 112,800 scanned slides of 47,300 cases from a
laboratory that is none of the others here. Its slide repositories are released on request. Access to `HISTAI-mixed` was
requested on 19 December from the repository owner's Hugging Face account and is awaiting review by HISTAI. Its case list
(a 61 MB file the dataset's page links on Google Drive) is public, and was read at 15:04. No slide has been opened.

What it holds for this question, by a rule on each case's final conclusion alone (`tools/portability/histai_cases.py`; the
list, without any clinical text, is `features/portability/lists/histai_mixed_cases.json`): 445 cases of `HISTAI-mixed` name a
site of the mouth, jaws, salivary glands, throat or larynx. Used: the 299 with an H&E slide and one of three classes.

| Class | Cases | H&E slides | Kinds |
|---|---|---|---|
| Squamous cell carcinoma | 15 | 32 | tonsil 3, larynx and vocal fold 3, oral cavity, cheek, gum, tongue and oral mucosa 6, nasopharynx 2, oropharynx 1 |
| Benign tumours | 40 | 50 | papilloma 21, pleomorphic adenoma 8, other benign salivary tumours 3, jaw tumours 2, other 6 |
| Non-tumour | 244 | 325 | tonsillitis or lymphoid hyperplasia 195, cysts 23, other 26 |

Not used: 16 cases with a metastasis, 18 whose conclusion has several numbered parts (the slides cannot be told apart), 3 with
carcinoma in situ or dysplasia, 67 with another malignant tumour, 22 the rule does not classify, and cases without an H&E slide.

Fixed now, for the day access is given:

- **Reading the slides**: as for Gdańsk, 16 tissue tiles per H&E slide at 0.486 um per pixel, by range requests, no slide
  downloaded; the scale from each file; a slide whose file gives no scale is left out. Both encoders.
- **Methods**: the frozen method; and the round 3 recipe (`lists/benign_aware_choice_v2.json`) with SinaiU-OMP and Gdańsk both as
  benign teachers, the configuration of the safety check. Nothing is tuned on HISTAI. One run.
- **Questions**: non-tumour against squamous cell carcinoma; benign tumours against squamous cell carcinoma; all non-cancer
  against squamous cell carcinoma.
- **By case is the planned reading this time** (a case's score is the mean of its slides; cases resampled for intervals): the
  conclusion belongs to the case, as on Gdańsk. By slide is reported beside it.
- **Marks.** *Must not break*: with the second judge, non-tumour against carcinoma by case no more than 0.01 below the frozen
  method. *Improved*: the gain on benign tumours against carcinoma by case has a 95% interval that excludes zero. No mark
  against a model trained inside: fifteen carcinoma cases cannot train a yardstick; it is reported for information.
- **Read-outs**: by kind of non-cancer case, papillomas apart from the other benign tumours (on Gdańsk the frozen method
  already told papillomas from carcinoma, 0.98).

What this can and cannot settle. Fifteen carcinoma cases give intervals about 0.1 wide on each side, so a real gain can fail
the *improved* mark; that would be "not shown", not "refuted". More than half of the benign tumours are papillomas, the
easy kind. It is nonetheless the only material with benign tumours beside carcinoma that has not been seen.

### 15. When cancer is rare among a new lab's pictures (19 to 21 December; a weakness of the frozen method, and a repair in development)

Every result above scored a collection as it stands, a third to nine tenths of it cancer (Alexandria 400x, a tenth, is the one
exception). A laboratory's own material is mostly not cancer. The frozen method reads its experts' weights from their agreement
on the new lab's pictures and then teaches itself on the pictures it is surest about, found by a two-group mixture of its scores;
both steps assume the lab's pictures hold a cancer group. The literature check pointed at this: a published method with
known-normal pictures and an unlabelled pool fell from 0.91 to 0.57 when cancer became rare in the pool (Sumon et al. 2026).

**The test** (`tools/portability/prevalence.py`, `prevalence_dev.py`). For each collection every non-cancer picture is kept and
cancer pictures are drawn, whole patients at a time, up to a set share of the pool; six drawings a share (three for the two
largest). In each pool ten non-cancer pictures are drawn as the lab's known non-cancer pictures, and AUROC is taken on the rest.
Fourteen collections: the nine held-out sets, CPTAC, the two parts of the rest of Alexandria, SinaiU-OMP and Gdańsk (main question).
All had been seen before, so this is development. Mean over the collections that allow each share:

| | As the collection is (14) | Half cancer (10) | A quarter (13) | A tenth (11) | A twentieth (8) | A fiftieth (6) | All cells | Largest loss in one cell against the combination |
|---|---|---|---|---|---|---|---|---|
| The experts' plain average | 0.925 | 0.905 | 0.904 | 0.922 | 0.925 | 0.941 | 0.918 | -0.016 |
| Their agreement-weighted combination (no self-teaching) | 0.932 | 0.912 | 0.911 | 0.923 | 0.925 | 0.944 | 0.923 | +0.000 |
| The frozen method (combination, then self-teaching) | 0.947 | 0.939 | 0.904 | 0.855 | 0.856 | 0.862 | 0.901 | -0.281 |
| Anchored, skipped below 8 surely-cancer pictures | 0.949 | 0.936 | 0.910 | 0.922 | 0.924 | 0.941 | 0.930 | -0.013 |
| Anchored, skipped below 15 | 0.949 | 0.933 | 0.910 | 0.922 | 0.924 | 0.941 | 0.929 | -0.013 |
| Anchored, skipped below 25 | 0.947 | 0.930 | 0.910 | 0.922 | 0.924 | 0.941 | 0.928 | -0.013 |
| **Anchored, soft (chosen by the rule)** | 0.947 | 0.931 | 0.911 | 0.922 | 0.924 | 0.942 | 0.929 | -0.009 |
| Smoothing over the lab's nearest-neighbour graph | 0.951 | 0.937 | 0.914 | 0.875 | 0.898 | 0.932 | 0.919 | -0.264 |
| Smoothing, then anchored | 0.956 | 0.942 | 0.912 | 0.873 | 0.894 | 0.932 | 0.919 | -0.264 |

**The frozen method's self-teaching step collapses when cancer is rare; the combination before it does not.** With cancer at a tenth of the pool:
CPTAC 0.994 as it is and 0.823 at a tenth (the combination alone: 0.995); SinaiU-OMP 0.989 and 0.798 (0.943); Gdańsk 0.898 and 0.563 (0.844); OCDC at a fiftieth 0.811 (0.959).
The reason is in the step's own rule: when the mixture finds no group of at least eight pictures it takes the top and the bottom
tenth of the pool as "surely cancer" and "surely not", and a classifier is then trained on a handful of pictures.
So the figures of sections 1 to 3 and 7 hold for a pool rich in cancer and not for a pool like a laboratory's own. That limit was not known when they were written.

**A repair** (`tools/portability/adapt2.py`). The new lab already hands over ten known non-cancer pictures for the threshold. In the
anchored step they also fix the non-cancer group of the mixture (centre and spread from the ten, with the allowance a sample of ten
needs); only the cancer group is fitted; there is no fallback; the known pictures teach "not cancer"; and the weight of the
lab's own classifier shrinks with the number of surely-cancer pictures (n / (n + 25), at most a half). The rule, written into
`prevalence_dev.py` before its first run: the candidate with the highest mean over all cells, provided its mean at the collections'
own shares is no more than 0.005 below the frozen method's and no cell is more than 0.01 below the combination. By that rule: the
soft anchored step (0.947 against 0.947 at the collections' own shares; largest loss in a cell -0.009,
against -0.281 for the frozen step). The three hard variants miss the second condition by 0.003. Where cancer is rare the
anchored step mostly stands aside, so it gains nothing there over the combination; it gains where there is something to learn from.
Smoothing over the lab's own neighbour graph, tried as an alternative with no mixture at all, fails as badly as the frozen step in one cell.

**The two-judge recipe with the same anchor** (`adapt2.judges_adapt`, `prevalence_dev2.py`). AUROC, the frozen method, then round 3's
recipe as it was, then the anchored recipe (its first judge being the anchored version above):

| Pool | As the collection is | A quarter cancer | A tenth | A twentieth |
|---|---|---|---|---|
| SinaiU-OMP, normal and benign lesions against OSCC | 0.881 / 0.940 / **0.916** | 0.875 / 0.926 / **0.914** | 0.781 / 0.816 / **0.896** | 0.728 / 0.771 / **0.915** |
| Gdańsk, benign tumours against carcinoma | 0.841 / 0.929 / **0.899** | 0.790 / 0.876 / **0.861** | 0.719 / 0.784 / **0.836** | 0.680 / 0.715 / **0.828** |
| Gdańsk, all non-cancer against carcinoma | 0.855 / 0.895 / **0.861** | 0.833 / 0.878 / **0.861** | 0.745 / 0.757 / **0.836** | 0.707 / 0.737 / **0.839** |
| CPTAC (no benign tumour) | 0.994 / 0.995 / **0.996** | 0.977 / 0.922 / **0.977** | 0.862 / 0.813 / **1.000** |  |
| ORCHID, OSMF against cancer (no benign tumour) | 0.924 / 0.903 / **0.885** | 0.891 / 0.837 / **0.842** | 0.868 / 0.803 / **0.847** | 0.849 / 0.814 / **0.869** |
| Rahman 400x (no benign tumour) | 0.841 / 0.806 / **0.809** | 0.849 / 0.806 / **0.797** | 0.835 / 0.810 / **0.787** | 0.876 / 0.848 / **0.833** |

With the anchor the two-judge recipe no longer falls apart when cancer is rare (0.83 to 0.92 on the benign questions at a tenth and
a twentieth, where round 3's recipe gives 0.72 to 0.82), and it gives up part of round 3's gain where cancer is plentiful (SinaiU-OMP
0.940 to 0.916, Gdańsk 0.929 to 0.899). Where no benign tumour is present the second judge still costs a few points on the weakest
collections (Rahman 400x, ORCHID's OSMF question), as in section 10.

All of this is development on collections already seen. "Version 2" below means: the experts and their agreement-weighted
combination as frozen; the soft anchored step in place of the frozen self-teaching; and, where benign tumours are to be told from
carcinoma, the anchored two-judge recipe. It has not been confirmed on a collection that has not been seen.

### 16. HISTAI: the plan of section 14, amended before any slide is opened (21 December, 09:38)

Access to HISTAI's slides is still awaiting its owners' review; its case-list repository was opened to the account on 21 December and
holds only the pointer to the case list read on the 19th. No slide has been opened. Section 14 stands as written and everything in
it will be reported. This amendment adds what section 15 made necessary.

Why. By the fixed list, HISTAI's pools are poor in cancer: 32 carcinoma slides among 407 (8%), 15 cases among 299 (5%); non-tumour
against carcinoma is 32 slides against 325. Section 15 shows the frozen self-teaching step collapsing at such shares, and round 3's
two-judge recipe with it. So the two methods section 14 names are expected to do badly on two of its three questions for a reason
now known. Written down beforehand: I expect the frozen method after self-teaching to score below its own combination before
self-teaching on the non-tumour and the all-non-cancer questions.

Added, fixed now:

- **Three more methods are scored in the same run**, on the same tiles: the experts' agreement-weighted combination with no
  self-teaching; *version 2*, the combination followed by the soft anchored step (`adapt2.safe_adapt`, soft 25); and the *anchored
  two-judge recipe* (`adapt2.judges_adapt`), its first judge being version 2 and its second judge the mean of the own-teacher judges
  (SinaiU-OMP and Gdańsk) and the pooled judge, as in section 14.
- **The ten known non-cancer pictures** are ten slides drawn at random from the question's non-cancer slides; twenty drawings; every
  figure is the mean over the drawings, on the slides that were not drawn. By case, a case's score is the mean of its slides that
  were not drawn, and a case all of whose slides were drawn is left out of that drawing.
- **Marks for version 2** (by case, as in section 14). *Does no harm*: version 2 is no more than 0.01 below the combination without
  self-teaching on each of the three questions. *Benign tumours, improved*: the anchored two-judge recipe is above version 2 on
  benign tumours against carcinoma with a 95% interval of the difference that excludes zero (cases resampled). *Must not break*: it
  is no more than 0.01 below version 2 on non-tumour against carcinoma. The marks of section 14, for the frozen method and round
  3's recipe, stay and are reported beside these.
- **Tiles.** Up to 64 tissue tiles are read from each slide and stored in the order drawn. Every analysis named here and in section
  14 uses the first 16, summarised as the frozen method does (the mean of the top 30% of tile scores). Whether and how the further
  tiles are used will be fixed from the Gdańsk slides (a study of tiles per slide is running there) and written here before any
  HISTAI score that uses more than 16 tiles is computed.

- **Scale, if the files do not state it** (added 21 December, 09:44, still before any slide is opened; section 14 says a slide whose
  file gives no scale is left out, which would leave nothing if no file gives one). If a slide's file carries no scale, the scale is
  taken from the magnification the collection states: 0.5 um per pixel for its 20x slides and 0.25 for those whose file name says 40x.
  Which slides took their scale from the file and which from the name is reported.

- **The further tiles: the rule** (added 21 December, 10:27, before the further tiles of the Gdańsk slides had finished reading and
  before any figure with more than sixteen tiles was computed on any collection). `tools/portability/tiles_study.py` compares, on
  the Gdańsk slides, 16, 32 and 64 tiles a slide with four summaries of an expert's tile scores (top 30%, top 10%, top 5 tiles,
  highest tile). Its rule: take the pair with the highest mean over the three Gdańsk questions of the combination's AUROC by slide,
  provided that on no question it is more than 0.01 below the frozen pair (16 tiles, top 30%) by case and that its mean by slide is
  at least 0.01 above the frozen pair's; otherwise the frozen pair stays. Whatever pair that rule returns is applied to HISTAI as
  one further analysis of the same run: the combination and version 2 with that pair, by case and by slide, beside the planned
  sixteen-tile figures. It carries no mark of its own; the marks above stay on sixteen tiles. If the rule keeps the frozen pair,
  no further-tile analysis is made.

- **Slides that cannot be read** (added 21 December, 10:31, before any slide is opened). The reader leaves out a slide on which it
  finds fewer than three tissue tiles, whose file it cannot read, or whose requests fail; it retries those on its next run. The
  scoring script refuses to run while any planned slide is missing from the store unless the number missing is given on its command
  line, and it records which slides were left out and of which class. The run is made once the reader, run again, no longer adds a
  slide.

- **The further tiles: what the rule returned, and the analysis it sets** (added 21 December, 13:45, after `tiles_study.py` was run
  once on the Gdańsk slides and still before any HISTAI slide is opened; the figures are in `evidence/tiles_study.json`). All 445
  Gdańsk slides had 64 tiles. The rule returned **64 tiles, highest tile**. Mean over the three Gdańsk questions of the
  combination's AUROC by slide: 0.928, against 0.837 for the frozen pair (16 tiles, top 30%); nine of the twelve pairs met both
  conditions and this one had the highest mean. By question, frozen pair to chosen pair, combination by slide (by case):
  non-tumour slides against carcinoma 0.842 to 0.930 (0.935 to 0.941); benign tumours against carcinoma 0.831 to 0.926 (0.892 to
  0.939); all non-cancer slides against carcinoma 0.837 to 0.927 (0.908 to 0.937). After the frozen self-teaching step, by slide:
  0.898 to 0.967, 0.841 to 0.899 and 0.855 to 0.919. This is development: the Gdańsk slides had been scored before, and the pair is
  the best of twelve on those same slides, so its gain there is flattered by the choosing.

  The further-tile analysis of HISTAI is therefore made, and it is defined here. Every expert scores a slide by the highest of its
  tile scores over all the tiles read from that slide (up to 64; a slide with fewer tissue tiles uses those it has, and the number
  of tiles read is reported by class). The experts' ranked scores are combined by their agreement, as before: *combination, 64
  tiles*. *Version 2, 64 tiles* is `adapt2.safe_adapt` (soft 25) on that combination, a slide's own features being the mean over
  the same tiles, with the same twenty drawings of ten known non-cancer slides as the sixteen-tile figures. Both are reported by
  slide and by case with case-resampled intervals beside the sixteen-tile figures, with their differences from the sixteen-tile
  combination and version 2 by case, and by kind of non-cancer case. No mark is attached. Written down beforehand: I expect both
  to be above their sixteen-tile figures by slide on all three questions, and by case on the two questions that hold benign
  tumours.

What this can settle is as limited as section 14 says: fifteen carcinoma cases. It is still the first test of version 2 on pictures
that had no part in it, and its pools are poor in cancer by themselves, which is the condition version 2 was built for.
