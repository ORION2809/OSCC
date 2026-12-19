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
