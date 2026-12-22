# Plan: an oral cancer model that works on another lab's microscope

Written 18 December 2026 after a day of tests on real images, updated 19 December. The first version
said that magnification does not matter. That came from 60 training images and a test
set that mixed cameras, and the full samples overturned it (section 2.3). Section 0 is the state now;
sections 1 and 2 are how it was reached.

Numbers are AUROC unless stated: 0.5 is a coin flip, 1.0 is perfect, below 0.5 means the model is
systematically the wrong way round. Square brackets are 95% intervals. "Patient" means a case folder
in ORCHID. "Nuclei at 16 px" means the image was resampled until its nuclei are about 16 pixels
across, then cut into 224-pixel tiles.

## 0. Where it stands (21 December)

**Added 21 December, in short** (details in the paragraphs marked 21 December below and in `CONFIRMATION.md` 15 and 16).
The frozen method has a third weakness beside benign tumours and whole slides: its self-teaching step breaks when
cancer is rare among a lab's pictures. An anchored step repairs that in development ("version 2"). An ablation says
what each part is worth, a check shows that the method cannot tell a lab how well it is doing, the whole method runs
as one command on a new lab's folder ([`NEW_LAB.md`](NEW_LAB.md)), and a manuscript draft exists
([`MANUSCRIPT.md`](MANUSCRIPT.md), numbers in [`PAPER_NUMBERS.md`](PAPER_NUMBERS.md)). Nothing new was confirmed on
untouched data: HISTAI's slides were still awaiting their owners' approval.

**Added 21 December, afternoon** (all development or description; nothing confirmed on untouched data).

- *Whole slides* (`tiles_study.py`, `tiles_more.py`; `CONFIRMATION.md` 16). The failure on the Gdańsk slides was
  largely a matter of how little of a slide was looked at. Up to 64 tiles were read from every slide, and a rule
  written before any of those figures existed chose 64 tiles with a slide scored by its highest tile. The
  combination by slide went from 0.84 to 0.93 on all three questions, benign tumours included; version 2 reaches
  0.96, 0.94 and 0.94 by slide, and at the ten-slide threshold it finds 84 to 90 in 100 cancers where it found 64
  to 74. A model trained inside Gdańsk gains from the same tiles too (0.99), so the method is still 0.03 to 0.05
  below it by case; for benign tumours that gap was 0.09. On 48 TCGA frozen-section slide files, where sixteen tiles
  already worked, the new setting changes nothing that matters (within 0.01). With carcinoma thinned to a tenth of
  the Gdańsk slides (`tiles_rare.py`), which is about what HISTAI holds, the setting keeps its gain for the
  combination and for version 2 (0.89 to 0.90 against 0.79 to 0.80) and the frozen self-teaching step collapses
  either way. The setting was chosen on the Gdańsk
  slides themselves, so it counts as development until HISTAI: the same setting is written into HISTAI's plan as one
  further analysis, defined before any of its slides is opened. The tool offers it as an option
  (`--tiles 64 --slide-summary highest`), not as its default.
- *Against published methods* (`uda_baselines.py`; settings checked against the papers and pushed before the run).
  Five published ways of adapting a model to a new lab without labels (CORAL, T3A, Tent, SHOT, DANN) and test-time
  normalisation, each applied to the one pooled model on the same pictures as the ablation. With every collection
  as it is: pooled model 0.913; the best of them, T3A with no filter, 0.937; version 2 0.947. With cancer a tenth:
  T3A with no filter falls to 0.891, T3A keeping twenty pictures a class reaches 0.921, version 2 0.920. So none of
  them is ahead of version 2 in either case, one comes close in each, and it is a different setting each time.
  Chosen the way T3A's paper chooses it (on labelled collections other than the new lab), the setting would be "no
  filter" for every collection, which is the one that falls to 0.891 when cancer is rare; even so it beats version 2
  in some single collections (by up to 0.05) and loses badly in others (by up to 0.18). CORAL (0.863) and SHOT (0.806; 0.766 with its paper's lower learning
  rate, tried afterwards) do worse than no adapting at all on these features.
- *Who the patients are* (`subgroups.py`, `fetch_demographics.py`). Age and sex are published for TCGA, CPTAC and the
  Gdańsk slides. The frozen method scores the same for women and men and under and over 60 in TCGA and CPTAC (0.97
  to 1.00), and 0.967 on TCGA's mouth tumours alone. In Gdańsk it is lower for women (0.85 by case, men 0.98), on
  seven carcinoma cases: a question for the pathologist, not a finding.
- *How much depends on the computer* (`precision_check.py`). The tile-choosing step is all-or-nothing, so another
  machine's arithmetic can move a few tiles. Fitting the pooled model on 64-bit instead of 32-bit numbers moved a
  view's AUROC by 0.001 on average and 0.004 at most.


**The method.** Every picture is cut into 224-pixel tiles at two physical scales, about 0.40 and 0.57
um per pixel. Then, for a lab the model has never seen and without any label from it:

1. one classifier per training lab, per encoder (UNI, Phikon-v2) and per scale, each trained on that
   lab alone;
2. the classifiers are combined with weights read from how they agree with each other on the new
   lab's unlabelled pictures (a bad teacher gets a weight near zero without a label being involved);
3. the combined model adapts to the new lab, taught by the pictures it is surest about.

`tools/portability/portable.py`. Ten unlabelled pictures of the new lab are enough for step 2: with
weights read from ten pictures drawn at random, the combined score is on average within 1 point of
the one with all pictures on every held-out set, CPTAC included, and at most 2 points lower in 19 of
20 drawings; with twenty it is about 1 point at worst (`few_pictures.py`). Step 3 uses whatever
unlabelled pictures there are. Ten known non-cancer pictures set the decision threshold.

**Confirmed on a collection kept aside** (`CONFIRMATION.md`, 2.17). The settings above and a pass
mark were committed to git first. Then the method was run once on CPTAC-HNSCC, 180 scanned slides of
110 patients from a consortium that had no part in building it (nearly all of them born in Poland,
Ukraine, Bulgaria, China or Russia; one Polish hospital is also among TCGA's, see 2.17):

| CPTAC-HNSCC, 69 normal / 111 tumour slides | AUROC | Sensitivity / specificity, ten normal slides |
|---|---|---|
| The frozen method, no label from CPTAC | 0.995 [0.99-1.00] | 0.98 / 0.86 |
| Trained inside CPTAC, patients held out | 1.000 [1.00-1.00] | |
| The frozen method without the TCGA teacher (added after the run) | 0.991 [0.98-1.00] | 0.97 / 0.87 |
| The frozen method with microscope-camera teachers only (added after the run) | 0.976 [0.96-0.99] | 0.94 / 0.86 |

The last row: experts taught only on photographs taken through microscopes in India, Brazil and
Egypt reach 0.98 on scanned slides of a consortium they never saw. About half of CPTAC's patients
have a tumour of the larynx; on the patients with a tumour of the mouth alone the frozen method
scores 0.985 [0.96-1.00] (2.17).

**And on two microscope-camera collections kept aside** (`CONFIRMATION.md`, 2.18). Both are from
Egypt, both were fetched only after their plan was committed, and each was run once:

| Kept aside, frozen method, no label from it | Not cancer / cancer | AUROC | Trained inside | Sensitivity / specificity, ten non-cancer pictures | Within 0.03 |
|---|---|---|---|---|---|
| Alexandria 100x set, normal against OSCC (primary) | 424 / 421, 102 cases | 0.975 [0.95-0.99] | 0.998 | 0.92 / 0.86 | yes |
| Alexandria 400x, the cancer pictures not seen before against its normal pictures | 480 / 391 | 1.000 [1.00-1.00] | 1.000 | 1.00 / 0.85 | yes |
| SinaiU-OMP, normal against OSCC (primary) | 71 / 96 | 0.971 [0.95-0.99] | 1.000 | 0.92 / 0.85 | yes, by 0.001 |
| SinaiU-OMP, normal and three benign lesions against OSCC | 195 / 96 | 0.867 [0.82-0.91] | 0.999 | 0.62 / 0.86 | **no** |

Three things these two add. The 100x set is the coarsest material so far (about 1.0 um per pixel;
the coarsest teacher, NDB-UFES coarse, is 0.82), and the setting used before 19 December (one
encoder, one scale) scores 0.926 there and would have failed; so this is the first kept-aside
evidence for two scales and two encoders over one of each. SinaiU-OMP's
narrow pass is a scale matter: with a scale read for each picture instead of one per image size
(added after the run) it scores 0.990. And the method tells carcinoma from normal tissue, not from
other tumours: about three in ten pictures of ameloblastoma and pleomorphic adenoma are called
cancer, against one in a hundred normal pictures. No teacher holds a benign tumour.

**A fourth collection kept aside, with benign tumours in it** (`CONFIRMATION.md` sections 7 to 12, 2.19). A second
search, through the registries of published datasets, found what the first missed: the open slide catalogue of the
Medical University of Gdańsk (Poland). By a rule fixed from its catalogue text, 566 H&E slides of mouth, throat,
salivary gland, larynx and jaw: 151 squamous cell carcinoma, 168 benign tumours, 126 cysts and inflammation, 121
other malignant tumours. No slide is labelled normal. The frozen method, run once:

| Gdańsk slides, frozen method, no label from it | Slides, not cancer / cancer | AUROC | Trained inside | Within 0.03 |
|---|---|---|---|---|
| Non-tumour slides against squamous cell carcinoma (primary) | 126 / 151 | 0.898 [0.84-0.94] | 0.973 | **no** |
| Benign tumours against squamous cell carcinoma | 168 / 151 | 0.841 [0.77-0.90] | 0.990 | **no** |
| All non-cancer slides against squamous cell carcinoma | 294 / 151 | 0.855 [0.80-0.90] | 0.989 | **no** |

So the benign-tumour gap repeats in a second lab (jaw tumours 0.67 against carcinoma, more than a third of them called
cancer), and this collection is harder on the main question too. Its slides are whole surgical specimens and its
diagnosis belongs to the case: read by case (added after the run) the main question is 0.954 against 0.969 for a
model trained inside, while benign tumours against carcinoma stays at 0.896 against 0.994.

**A second judge for benign tumours** (`tools/portability/benign_aware.py`). The frozen ensemble stays exactly as it
is. Beside it sits a second judge that has seen benign tumours, taught by a collection that holds them (never the
one being tested). Pictures both judges are sure are cancer, and pictures either is sure are not, teach the new
lab's own classifier.

| Benign question (and the question without benign tumours beside it) | Frozen method | Second judge with one teacher (round 2) | Second judge = own-teacher and pooled judges averaged (round 3) | Trained inside |
|---|---|---|---|---|
| Gdańsk, benign tumours against carcinoma | 0.841 | **0.945 [0.91-0.97], run once with the recipe fixed beforehand; gain 0.104 [0.059-0.158]** | 0.930 (development) | 0.990 |
| Gdańsk, non-tumour slides against carcinoma | 0.898 | **0.846, the same run** | 0.889 (development) | 0.973 |
| SinaiU-OMP, normal and benign lesions against OSCC | 0.881 | 0.974 (development) | 0.939 (development) | 0.998 |
| SinaiU-OMP, normal against OSCC | 0.990 | 0.983 (development) | 0.989 (development) | 0.999 |
| CPTAC / Alexandria 100x / Alexandria 400x, kept aside, no benign tumour | 0.995 / 0.975 / 1.000 | | **0.995 / 0.989 / 1.000, run once, mark fixed beforehand** | 1.000 / 0.998 / 1.000 |

What is clean in this table and what is not. Clean: the gap itself, twice; the gain from a second judge on Gdańsk
(0.104 with an interval that excludes zero, recipe fixed on another collection); the harm that same recipe did to
Gdańsk's main question, which is why it was not adopted; and that the repaired recipe does no harm on the two
kept-aside collections without benign tumours (Alexandria 100x even gains 0.014). Not clean: the repaired recipe's
benign figures, 0.930 and 0.939, which come from development on both collections. By case on Gdańsk (added after
the runs) benign tumours against carcinoma read 0.969 with the repaired recipe against 0.994 inside.

**What each step buys, and the share of cancer** (`ROBUSTNESS.md`, fourth and fifth plans, 19 December). Pooling many single-lab experts
is what carries the result (+0.085 over the median expert on 13 primary sets; level with the best expert, which needs labels to pick). The
agreement weighting adds only +0.004 over a plain average, and adaptation +0.010. **The adaptation step collapsed when cancer was rare or
common** in the new lab's unlabelled pictures. At 10 % cancer: CPTAC 0.995 to 0.86, SinaiU-OMP 0.97 to 0.76, Gdańsk 0.90 to 0.64. The combination
before it did not. A repaired step uses the ten known non-cancer pictures the threshold already needs, to estimate the share of cancer and anchor the
teaching (`prevalence_guard.py`). It was chosen on the scoreboard rows and run once on the kept-aside sets: the mean worst-share AUROC rose from 0.824 to 0.920,
with no loss at the own share, but only 3 of 5 sets stayed within 0.03 at every share (mark 1 not met). Unplanned: it also lifts the benign-tumour
questions at their own share (Gdańsk 0.84 to 0.90, SinaiU-OMP 0.87 to 0.92). A label-free estimate of the method's own AUROC did not work.

**The score** (`SCOREBOARD.md`, generated by `tools/portability/scoreboard.py`). Each row is a
collection held out completely. Draw 2 is a separate sample of ORCHID pictures and TCGA slides. The
column in bold is the frozen setting; the one after it is the setting used until 18 December (one
encoder, one scale). "Trained inside" is the fair yardstick: the same recipe trained on that
collection's own labels with whole patients held out, at the better of the two scales.

| Held out | Where | Not cancer / cancer | Draw 1, UNI | Draw 2, UNI | Draw 2, UNI + Phikon-v2 | Draw 2, UNI at 0.40 only | Trained inside that collection | Sensitivity / specificity, threshold from ten of its non-cancer pictures |
|---|---|---|---|---|---|---|---|---|
| TCGA frozen slides, 27 hospitals | Mostly USA; also Canada, Poland, Brazil | 35 / 170 | 0.94 [0.89-0.97] | 0.97 [0.94-0.99] | **0.98 [0.95-0.99]** | 0.99 [0.97-1.00] | 1.00 [1.00-1.00] | 0.94 / 0.86 |
| OCDC, tumour and tumour-free patches of the same slides | Brazil (Uberlandia) | 569 / 314 | 0.97 [0.93-0.99] | 0.97 [0.93-0.99] | **0.97 [0.93-0.99]** | 0.97 [0.94-0.99] | 0.99 [0.96-1.00] | 0.93 / 0.86 |
| NDB-UFES, fine pictures | Brazil (Vitoria) | 28 / 46 | 0.95 [0.90-0.99] | 0.95 [0.90-0.99] | **0.96 [0.92-0.99]** | 0.95 [0.90-0.99] | 0.96 [0.92-1.00] (no patient numbers) | 0.90 / 0.87 |
| NDB-UFES, coarse pictures | Brazil (Vitoria) | 29 / 45 | 0.93 [0.87-0.98] | 0.93 [0.87-0.98] | **0.94 [0.89-0.99]** | 0.91 [0.83-0.97] | 0.97 [0.93-1.00] (no patient numbers) | 0.88 / 0.87 |
| Alexandria 400x (a quarter of it) | Egypt | 480 / 62 | 1.00 [1.00-1.00] | 1.00 [1.00-1.00] | **1.00 [1.00-1.00]** | 1.00 [1.00-1.00] | 1.00 [1.00-1.00] | 0.99 / 0.86 |
| ORCHID, OSMF against cancer | India | 579 / 1964 | 0.92 [0.89-0.95]; one camera 0.91 | 0.92 [0.89-0.95]; one camera 0.91 | **0.92 [0.89-0.96]; one camera 0.90** | 0.90 [0.87-0.94]; one camera 0.88 | 0.97 [0.94-0.99] (one camera) | 0.80 / 0.86 |
| ORCHID, normal against cancer | India | 280 / 1964 | 0.86 [0.82-0.90]; one camera 0.89 | 0.90 [0.86-0.93]; one camera 0.90 | **0.90 [0.86-0.93]; one camera 0.90** | 0.88 [0.84-0.91]; one camera 0.90 | 0.95 [0.86-1.00] (one camera) | 0.78 / 0.85 |
| Rahman 100x | India (Assam) | 85 / 436 | 0.90 [0.86-0.92] | 0.90 [0.86-0.92] | **0.89 [0.86-0.92]** | 0.88 [0.84-0.91] | 0.93 [0.90-0.96] (runs of consecutive pictures held out) | 0.77 / 0.85 |
| Rahman 400x | India (Assam) | 190 / 483 | 0.83 [0.80-0.86] | 0.83 [0.80-0.86] | **0.84 [0.81-0.87]** | 0.82 [0.79-0.85] | 0.83 [0.76-0.89] (runs of consecutive pictures held out) | 0.66 / 0.84 |

Pass marks: 0.90 or more with the interval's lower end near 0.85, and balanced accuracy of 0.85 or
more for the decision. **Six sets from five sources pass both, CPTAC included, each within 0 to 3 points of
a model trained inside that lab.** OCDC is the cleanest of them: its tumour
and tumour-free patches come from the same slides, so camera and stain cannot differ between the
classes. ORCHID now meets the 0.90 mark by picture (0.90 and 0.92) but not the decision mark (balanced
accuracy 0.82 to 0.83).

**ORCHID and Rahman, measured the way their labels allow.**

- *ORCHID by patient.* ORCHID's label is the patient's diagnosis, whatever the single picture shows
  (2.11). Read by patient (mean of the patient's pictures), the same held-out scores give 0.98 on the
  clean camera for all three questions, and a model trained inside ORCHID gives 0.97 to 1.00 (2.13).
  Five pictures of a patient are enough for 0.96.
- *Rahman with slides held out.* Rahman has no patient numbers, and its files are numbered in the
  order they were taken, so neighbours are fields of the same slide (2.14). With runs of consecutive
  pictures held out, a model trained inside Rahman reaches 0.93 [0.90-0.96] at 100x and 0.83
  [0.76-0.89] at 400x. The held-out method scores 0.89 and 0.84: level at 400x, 4 points short at 100x.

| ORCHID by patient, clean camera | Held out completely | Trained inside ORCHID | Patients, not cancer / cancer |
|---|---|---|---|
| Normal against cancer | 0.98 [0.95-1.00] | 1.00 [0.97-1.00] | 3 / 79 |
| OSMF against cancer | 0.98 [0.94-1.00] | 0.99 [0.98-1.00] | 14 / 79 |
| Normal and OSMF against cancer | 0.98 [0.94-1.00] | 0.97 [0.93-0.99] | 17 / 79 |

**So every held-out set is within 0 to 4 points of a model trained inside that lab**: 0 to 2 on
TCGA, OCDC, NDB fine, Alexandria, Rahman 400x, CPTAC and ORCHID by patient; 3 on NDB coarse; 4 on
Rahman 100x. On Rahman 400x no model reaches 0.90, its own included.

**What changed on 19 December: two scales and two encoders instead of one of each** (2.16). At 0.57
um per pixel alone the microscope-camera labs gain 2 to 3 points and TCGA loses 5. With experts at
both scales and from both encoders, six of the nine sets gain 1 to 3 points and none loses more than
half a point (second draw). With UNI alone at both scales TCGA loses 1 to 2 points (0.96 to 0.94 on
the first draw, 0.98 to 0.97 on the second). This choice was made after seeing the nine sets, which
is why the confirmation on CPTAC was set up before anything else was done with it.

No picture is shared between any two collections (SHA-256 of every file).

A harder question on NDB-UFES, pre-cancer (leukoplakia with dysplasia) against OSCC, lab held out:
0.90 [0.82-0.96] on the fine pictures and 0.88 [0.80-0.95] on the coarse ones (first setting).

**One finding closes a loop.** Trained on all its cameras, where class and camera coincide, ORCHID
is the worst teacher for other labs (0.46 to 0.79). Trained on its one clean camera alone it is a
good one (0.79 to 0.92). The camera link of section 2.1 is what was wrong with it.

**How exact the scale has to be.** Whole images, which differ three- to tenfold in scale between
collections, carry nothing across (2.3). A 1.5-fold error costs nothing: OCDC scored 0.99 both at its
documented scale and at the scale the tool misread (2.7). Two scales a factor 1.4 apart bracket the
error of the scale estimate, which is one reason to expect the two-scale setting to be the sturdier.

**When cancer is rare (21 December; `CONFIRMATION.md` 15).** Every result above was read on a collection as it is,
a tenth to nine tenths of it cancer. With cancer thinned to a tenth of each collection (every non-cancer picture
kept), the experts' combination is unchanged (0.932 as the collections are, 0.923 at a tenth) and the frozen
self-teaching step falls below it (0.855; CPTAC 0.994 to 0.823, SinaiU-OMP 0.989 to 0.798, Gdańsk 0.898 to 0.563):
with no cancer group for the mixture to find, it teaches itself from the highest-scoring non-cancer pictures
(`prevalence.py`). An anchored step (`adapt2.py`) fixes the non-cancer group by the ten known non-cancer pictures,
fits only the cancer group, and lets the lab's own classifier speak in proportion to the pictures it is sure of.
Chosen by a rule written first among six candidates (`prevalence_dev.py`): 0.947 as the collections are, 0.922 at a
tenth, 0.942 at a fiftieth, never more than 0.009 below the combination in any cell (the frozen step: 0.281). The
same anchor on the two-judge recipe holds the benign questions at 0.83 to 0.92 at a tenth and a twentieth, where
round 3 falls to 0.72 to 0.82, and gives up part of the gain where cancer is common (`prevalence_dev2.py`). All of
this is development on collections already scored. A separate cloud session reached the same weakness and the same
kind of repair on its own on 19 December; its files never reached GitHub.

**What each part is worth (21 December; `ablation.py`, 14 scored settings).** One classifier on all teaching
collections pooled 0.913 (0.909 with every collection standardised by itself); one expert alone 0.833 on average
(0.601 for the worst, 0.951 for the best, which cannot be picked without labels); the experts' plain average 0.925;
weighted by agreement 0.932; with the frozen self-teaching 0.947; with the anchored step 0.947. So keeping one expert
per collection and averaging them is what carries (+0.092 over a single expert, +0.018 over the pooled model,
between -0.018 on NDB fine and +0.109 on ORCHID); the agreement weights add 0.006 and self-teaching 0.016. With
cancer at a tenth: pooled 0.909, combination 0.921, frozen 0.857, anchored 0.920. Like for like, the pooled model
followed by the same self-teaching step reaches 0.934 (frozen step) and 0.935 (anchored), 0.012 to 0.013 below the
experts; on the scanned slides (TCGA, CPTAC, Gdańsk) the pooled model is as good or slightly better, on ORCHID far
worse (0.77 against 0.88). So what carries is matched scale and several labs; one expert per lab is a modest gain.

**The method cannot tell how well it is doing (21 December; `self_check.py`).** Three label-free readings of the
experts' scores (their mean correlation, the share of their common direction, the separation of two groups in the
combined score) against the AUROC actually reached on 17 scored settings, rule fixed first: rank correlations +0.40,
+0.24 and +0.48, none useful, and all three move more with the share of cancer than with accuracy. A lab has to
check the scores against its own diagnoses (`new_lab_check.py evaluate`).

**One command for a new lab (21 December; `new_lab.py`, [`NEW_LAB.md`](NEW_LAB.md)).** A folder of pictures and ten
known non-cancer pictures in; one row per picture out, with the combination, the frozen score, the anchored score
and a flag. Its scoring equals the frozen method slide for slide on CPTAC; run from SinaiU-OMP's original pictures
it gives the stored 0.990 and 0.881. That run also showed what the ten pictures do when benign lesions are in the
folder: ten normal pictures give a flag that catches 97% of the cancers and 61% to 82% of each benign lesion; ten
drawn from all non-cancer pictures give one that spares 94% of non-cancer pictures and catches 44% of the cancers.

**What still separates this from "solved".**

- **Cancer rare among a lab's pictures: repaired in development, not confirmed.** The plan for HISTAI
  (`CONFIRMATION.md` 16) tests the anchored step once, with the prediction written down that the frozen step scores
  below its own combination there (HISTAI's cases are about one in twenty carcinoma).
- **No warning where it fails** (the paragraph above). Nothing label-free was found; the tool says so instead of
  showing a confidence.

- **Carcinoma against benign tumours: more than half closed, not solved.** The frozen method is 12 to 15 points below
  a model trained inside (SinaiU-OMP 0.881, Gdańsk 0.841). With a second judge the gap is about 6 points in both
  (0.939 and 0.930; by case on Gdańsk 2 to 3 points). The gain is confirmed once on a collection that had no part in
  the recipe; the repaired recipe's own figures are not, and no public collection with benign tumours is left
  untouched to confirm them on. The second judge has one teacher in each direction; a third collection with benign
  tumours beside carcinoma would give each judge two teachers and a clean test. HISTAI (Hugging Face) is the one
  candidate: access to its slides was requested on 19 December and awaits its owners' review. Its public case list
  holds, by a fixed rule, 15 carcinoma cases, 40 benign-tumour cases (21 of them papillomas) and 244 non-tumour cases
  of mouth, throat and salivary gland with H&E slides: enough for one small confirmation, whose plan is written
  (`CONFIRMATION.md` 14), not enough to settle it.
- **Whole surgical slides: mostly repaired in development, not confirmed** (21 December, afternoon; the paragraph near
  the top of this section). On Gdańsk the frozen method reaches 0.90 by slide on the main question, where the three
  earlier kept-aside collections gave 0.97 to 0.995; by case it is 0.954 against 0.969. With 64 tiles and the highest
  tile it reaches 0.967 by slide (version 2: 0.963), and a model trained inside with the same tiles 0.989. The setting
  was chosen on those slides; HISTAI's plan applies it once. The second judge for benign tumours has not been tried
  with 64 tiles.
- **A benign-only collection cannot teach this method.** DOLCHID (262 pictures of jaw cysts and ameloblastoma, no
  cancer) helped in none of the roles tried.
- Two of the three kept-aside passes of the frozen method are narrow. Alexandria 100x passes by 0.007 and SinaiU-OMP by
  0.001, and in both the interval's lower end (0.95) is below the pass line. CPTAC's pass is clear.
  The inside bars of both camera collections are flattered where class and source coincide
  (SinaiU-OMP's normal and cancer pictures come from different sources). With one teaching lab
  taken away, either can fall just under its pass line (2.18); CPTAC cannot.
- No public human collection that can be opened without a request is left untouched: the Gdańsk slides and DOLCHID
  were the last two found (19 December, second search). A further confirmation needs HISTAI, requested and awaiting
  review, or pictures from a lab outside this list (OralEpitheliumDB, mouse tongue, was seen and not opened).
- Rahman 100x is 4 points below its own model and NDB coarse 3. Other ways of adapting did not close
  it (2.8).
- No pathologist has looked at the disputed pictures yet (2.11). The by-patient result is what the
  label reading predicts, but it does not prove it. Two blinded sheets are ready, with no labels
  shown: `docs/portability/rahman_review.pdf` (120 pictures) and `docs/portability/orchid_review.pdf`
  (60 pictures). Answers go into `rahman_review_answers.csv` and `orchid_review_answers.csv`; the keys
  are the `*_review_key.csv` files, not for the reviewer. A third sheet (21 December): the field that decided each of
  57 Gdańsk slides under the whole-slide setting, in five groups (carcinoma called and not called, benign tumours and
  non-tumour lesions called cancer, non-cancer not called), every tile checked against its stored features
  (`gumed_tile_sheet.py`; its PDF stays off GitHub, see `MANUSCRIPT_TODO.md` 1a). `score_review.py` scores all three.
- By picture, a model trained inside ORCHID is still 5 points better than the held-out one.
- Small sets: 74 pictures per NDB set, 35 normal TCGA slides, 15 OCDC patients, 17 non-cancer
  patients on ORCHID's clean camera, 167 pictures without patient numbers in SinaiU-OMP. Figures this close to 1.0 cannot
  tell two good models apart.
- In Rahman, runs of consecutive pictures stand in for patients; only its authors know where one
  patient ends.
- Tumour grade carries over only in part: at the scale the three labs chose (0.57), 0.75 to 0.86
  held out against 0.84 to 0.93 inside, and about 0.8 on CPTAC, kept aside, once its link between
  grade and tumour site is taken out (0.88 as planned; 2.15).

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
   - Rahman's pictures are consecutive fields of the same slides, and the collection has no patient
     numbers, so every split of it by picture puts the test slide in training. A model's own-lab
     level falls from 0.99 to 0.93 (100x) and from 0.96 to 0.81 (400x) when runs of consecutive
     pictures are held out instead (2.14).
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

### 2.7 The scale tool: two failures, then one that nearly passes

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
change that.

**Third attempt, nearly passing (`scale_tool.py`).** No fitted model: a tile takes the median scale
of its 15 most similar reference tiles of known scale. The reference bank is Rahman tiles resampled
by known factors plus tiles from 220 TCGA slides (25 hospitals), whose files state their scale.

| Check | True | Read |
|---|---|---|
| Multi-OSCC highest to lowest | 5.10 | 5.19 |
| Multi-OSCC middle to lowest | 2.52 | 2.23 |
| Multi-OSCC highest to middle | 2.00 | 2.17 |
| Rahman 100x, with no Rahman tile in the bank | 0.64 um/px (camera data sheet) | 0.667 |
| TCGA tiles from hospitals not in the bank | stated in the file | typical error 0%; 80% of single tiles within 25% |

A later check went wrong. OCDC states its scale (Aperio scanner, 0.5025 um per pixel); the tool read
0.741, and 0.769 after 100 diagnostic paraffin slides were added to the bank: a factor of 1.5 off,
its worst miss. The method did not suffer (OCDC scored 0.99 at either scale), which sets the real
requirement: within about 1.5-fold, not 10%. The tool meets that on every known answer so far.

Limits: the bank must cover the scale being read (with TCGA alone nothing finer than 0.25 um per
pixel can be read, so Rahman 400x and ORCHID need the Rahman tiles), and the reading shifts by about
20% with what is in the picture (Alexandria's cancer folder reads 0.17, its normal folder 0.21), so
a scale is set per acquisition set, never per class or per picture.

### 2.10 NDB-UFES is two magnifications mixed without labels

Read picture by picture, NDB-UFES's 237 images fall into two clean groups: 119 at about 0.19 um per
pixel and 118 at about 0.80 (ratio 4.2), with every diagnosis split evenly between them. The dataset
does not say so. Squashing all of them to one size, as its users do, mixes two scales four times
apart. Here each picture is resampled by its own group's scale.

### 2.11 Rahman's labels describe the patient, not the picture

Five classifiers trained on five other labs agree on which Rahman pictures are "wrong". Looking at
them (`work/portability/out/rahman_disagreements_rahman400.png`, `..._rahman100.png`):

- labelled normal, scored as cancer by all: fields with concentric keratin whorls (keratin pearls,
  a hallmark of well-differentiated carcinoma), and mucosa with dense inflammation;
- labelled cancer, scored as benign by all: one slide's series of orderly, heavily keratinised
  epithelium in a magenta stain, intact thin epithelium over loose connective tissue, and grey
  out-of-focus pictures.

ORCHID's clean camera shows the same pattern (`work/portability/out/orchid_disagreements.png`): the
carcinoma-labelled pictures that score lowest are fields of pale, keratinised cells with small dark
nuclei, indistinguishable to this eye from the non-cancer reference pictures, and the OSMF pictures
that score highest have large nuclei with coarse chromatin. In both collections the label is the
slide's diagnosis; whether carcinoma is visible in the photographed field is a different question,
and it is the one a field-level model answers.

This is a reading by a model and a non-pathologist and needs a pathologist. If it holds, it explains
three things at once: why outside models stop at 0.82 to 0.87 on Rahman, why a model trained inside
Rahman reaches 0.98 (it can learn each slide's stain), and why Rahman's 400x pictures teach so badly.

Two later checks fit this reading without a pathologist. Scored by patient, ORCHID's gap to its own
model closes (2.13). And with whole runs of consecutive pictures held out, so that a model cannot
learn the test slide's stain, Rahman's own model falls to 0.93 and 0.81 (2.14).

### 2.12 A baseline that is trained on nothing

PLIP, an open pathology vision-language model, asked in plain words ("squamous cell carcinoma"
against "normal squamous epithelium", "connective tissue" and so on), scores 0.67 to 0.87 on every
collection (`zero_shot.py`). It never collapses and never excels: the floor any trained method has
to beat.

### 2.13 ORCHID by patient

*Figures in this section are with the first setting (UNI at 0.40 um per pixel alone). With the frozen
setting they are in section 0 and `SCOREBOARD.md`.*

If the label is the patient's and some fields of a cancer slide show no cancer (2.11), a model that
reads fields correctly must lose points by picture and none by patient. That is what happens.
`patient_level.py`: ORCHID held out completely, both draws together (40 pictures a patient), clean
camera; "inside" is the same recipe trained on ORCHID's clean camera with whole patients held out.

| Question | By picture, held out | By picture, inside | By patient, held out | By patient, inside | Patients, not cancer / cancer |
|---|---|---|---|---|---|
| Normal against cancer | 0.90 [0.84-0.96] | 0.97 [0.92-1.00] | 1.00 [0.97-1.00] | 1.00 [0.97-1.00] | 3 / 79 |
| OSMF against cancer | 0.88 [0.82-0.93] | 0.97 [0.95-0.99] | 0.97 [0.92-1.00] | 0.99 [0.97-1.00] | 14 / 79 |
| Normal and OSMF against cancer | 0.88 [0.84-0.92] | 0.93 [0.88-0.97] | 0.96 [0.92-0.99] | 0.96 [0.93-0.99] | 17 / 79 |

On all cameras, by patient, held out: 0.97 to 0.98 (45 non-cancer and 105 cancer patients).

How many pictures of a patient it takes (normal and OSMF against cancer, pictures drawn at random,
held out / inside): 1 picture 0.88 / 0.93, 2 pictures 0.92 / 0.95, 5 pictures 0.95 / 0.96, 10 pictures
0.95 / 0.96, 20 or more 0.96 / 0.96.

Limits: 17 non-cancer patients on the clean camera, and figures this close to 1.0 cannot tell two
good models apart. By picture the inside model stays ahead. It has seen the same hospitals' slides,
and it may also have learnt which bland-looking fields come with a cancer diagnosis there; which of
the two it is needs the pathologist's sheet.

### 2.14 Rahman's own yardstick was inflated

*Figures in this section are with the first setting (UNI at 0.40 um per pixel alone). With the frozen
setting they are in section 0 and `SCOREBOARD.md`.*

Rahman's files are numbered 1 to N inside each class and magnification, and the collection carries
no patient numbers. Two pictures of one class with neighbouring numbers are far more alike than two
taken apart (cosine similarity of their features after centring):

| Distance in the numbering | 1 | 2 | 5 | 20 | any two |
|---|---|---|---|---|---|
| 100x | 0.45 | 0.34 | 0.19 | 0.04 | 0.01 |
| 400x | 0.58 | 0.44 | 0.25 | 0.07 | 0.02 |

The numbering is the order of capture, and one slide spans roughly 5 to 20 consecutive pictures. So
holding out single pictures, the only split the collection offers, tests a model on slides it was
trained on. `rahman_yardstick.py`, same recipe as the scoreboard's "trained inside":

| Held out inside Rahman | 100x | 400x |
|---|---|---|
| Single pictures | 0.99 [0.98-0.99] | 0.96 [0.94-0.98] |
| Runs of 10 consecutive numbers | 0.95 [0.91-0.98] | 0.90 [0.86-0.94] |
| A fifth of the numbering at a time | 0.93 [0.89-0.96] | 0.81 [0.73-0.88] |
| For comparison: the method, Rahman held out completely | 0.88 [0.84-0.91] | 0.82 [0.79-0.85] |

Runs of ten still share slides with their neighbours; a fifth of the numbering shares at most four.
The last split is the nearest thing to holding out patients. It may also include drift over the
months of collection, which a new patient brings as well. Any result on this collection from a split
by picture carries this inflation.

### 2.15 Tumour grade between three labs

*Computed at 0.40 um per pixel with UNI alone; not repeated with the frozen setting.*

Multi-OSCC (China, 1,325 patients) was streamed from Zenodo for this: the two "4X" pictures of every
patient, 2,650 pictures, features only. Poorly against well differentiated carcinoma, by patient,
each lab held out completely (`grading.py`):

| Held out | Patients, well / poor | Each other lab alone (by picture) | The method | Trained inside |
|---|---|---|---|---|
| ORCHID, clean camera | 36 / 11 | TCGA 0.68, Multi-OSCC 0.82 | 0.79 [0.56-0.99] | 0.92 [0.79-1.00] |
| TCGA frozen slides | 44 / 76 | ORCHID 0.59, Multi-OSCC 0.73 | 0.81 [0.71-0.89] | 0.81 [0.73-0.89] |
| Multi-OSCC | 450 / 183 | ORCHID 0.68, TCGA 0.73 | 0.79 [0.75-0.82] | 0.92 [0.90-0.95] |

Grade carries between labs in part: 0.79 to 0.81 everywhere, level with the inside model on TCGA and
13 points short on the other two. The largest lab is the best teacher, and on ORCHID it is better
alone (0.82) than after combination. With two teachers the agreement step has nothing to weigh; it
needs more graded labs. Moderately differentiated tumours were left out. Not solved.

**Added 19 December: the scale, and a fourth lab** (`CONFIRMATION.md`, grade plan and result 4). The
plan was committed before the three-lab result at other scales existed. By patient, held out:

| UNI experts at | ORCHID clean camera | TCGA | Multi-OSCC | Mean | CPTAC-HNSCC, kept aside (20 / 11 patients) |
|---|---|---|---|---|---|
| 0.40 | 0.790 | 0.805 | 0.787 | 0.794 | 0.845 [0.70-0.96] |
| **0.57** | 0.836 | 0.857 | 0.751 | **0.815** | **0.882 [0.73-0.98]** |
| 0.40 and 0.57 | 0.813 | 0.831 | 0.774 | 0.806 | 0.882 [0.74-0.99] |
| Trained inside (at 0.40 / 0.57) | 0.919 / 0.909 | 0.814 / 0.844 | 0.924 / 0.932 | | 0.768 / 0.764 |

- The rule fixed beforehand (highest mean over the three labs) picks 0.57, by two points: ORCHID and
  TCGA gain five each, Multi-OSCC loses four. At 0.80, which ORCHID cannot be tiled at, TCGA 0.793
  and Multi-OSCC 0.828.
- On CPTAC, never used for grade, the chosen candidate scores 0.882 by patient; the mark was 0.70
  with an interval that excludes 0.5. Supported, and all three candidates clear it.
- Added after the run: in CPTAC grade and site are tied (poorly differentiated: 8 of 11 larynx; well:
  13 of 20 mouth). Inside one site the score gives 0.81 (mouth, 13 / 2 patients) and 0.79 (larynx,
  7 / 8), neither interval excluding 0.5; at equal grade it leans towards the larynx (0.69). So grade
  carries to a fourth lab at about 0.8, as between the first three, and 0.88 flatters it.
- Still 7 points below a model trained inside ORCHID and 18 below one trained inside Multi-OSCC. Not solved.

### 2.16 Two scales instead of one

The first standard scale, 0.40 um per pixel ("nuclei at 16 px"), was a convenience. Both encoders were
trained at about 0.5. Every collection was recomputed at 0.57 ("nuclei at 11 px"; ORCHID and TCGA
again over the network, the others from re-fetched pictures), and the microscope-camera collections
also at 0.80 (`scale_choice.py`). Held out as always, after adaptation, UNI:

| Held out | 0.40, draw 1 / draw 2 | 0.57, draw 1 / draw 2 | Both scales, draw 1 / draw 2 | Both scales and both encoders, draw 2 |
|---|---|---|---|---|
| Rahman 100x | 0.880 / 0.875 | 0.907 / 0.907 | 0.896 / 0.895 | 0.893 |
| Rahman 400x | 0.816 / 0.819 | 0.837 / 0.840 | 0.831 / 0.833 | 0.841 |
| ORCHID, normal against cancer | 0.846 / 0.877 | 0.874 / 0.901 | 0.863 / 0.897 | 0.899 |
| ORCHID, OSMF against cancer | 0.902 / 0.903 | 0.926 / 0.928 | 0.922 / 0.922 | 0.924 |
| TCGA | 0.963 / 0.982 | 0.939 / 0.933 | 0.939 / 0.968 | 0.977 |
| NDB-UFES fine | 0.952 / 0.950 | 0.957 / 0.954 | 0.954 / 0.955 | 0.959 |
| NDB-UFES coarse | 0.910 / 0.910 | 0.939 / 0.940 | 0.927 / 0.926 | 0.939 |
| Alexandria 400x | 0.998 / 1.000 | 0.991 / 0.998 | 1.000 / 1.000 | 1.000 |
| OCDC | 0.975 / 0.972 | 0.970 / 0.972 | 0.973 / 0.971 | 0.972 |

- The microscope-camera labs do better at the coarser scale: 2 to 3 points on Rahman, ORCHID and NDB
  coarse. 0.80 gives the same as 0.57 on them (Rahman 100x 0.917 and 0.915 with the four teachers
  available at all three scales).
- TCGA does worse at 0.57: 2 points before adaptation, and adaptation then costs 2 to 3 more instead
  of helping. Its experts agree more with each other at 0.57 (higher weights) while being no more
  accurate, so "pick the scale where the experts agree most" would choose wrongly for TCGA. No
  label-free rule for picking one scale per lab was found.
- Experts at both scales, weighed by the agreement step, keep most of the gain of the camera labs and
  most of TCGA's level. Adding Phikon-v2's experts at both scales recovers the rest of TCGA (0.977
  against 0.982 at 0.40 alone) and is the best setting on average (0.934 against 0.921).
- The rule set before the comparison was: best on average, and no set losing more than 0.01 against
  the setting until then. 0.57 alone fails it. UNI at both scales fails it on TCGA (0.014 on the
  second draw, 0.024 on the first). Both encoders at both scales passes on the second draw, the only
  one that has Phikon-v2 features.
- The inside-lab yardstick moves with scale too: NDB coarse rises from 0.93 to 0.97 at 0.57, so that
  set is now 3 points from its own model although its held-out score went up.
- A caution on the draws at 0.57: the tiles of TCGA's normal slides are the same in both draws there
  (they are seeded by the slide), so the two draws are less independent for TCGA than at 0.40.

This choice was made on the nine held-out sets. It is the reason for 2.17.

### 2.17 Confirmation on a collection kept aside

CPTAC-HNSCC had never been opened in this project. The frozen settings, what would be reported and
the pass mark (within 0.03 of a model trained inside CPTAC) were committed and pushed (commit e954916)
before any figure was computed; the run is the next commit. `CONFIRMATION.md` has the plan and the
result, `evidence/confirm_cptac.json` the figures.

- 390 scanned slides of 112 patients in the NCI Imaging Data Commons, 20x, 0.49 um per pixel, CC BY
  4.0; 111 marked tumour, 70 marked normal, the rest unmarked and left out. 180 were read (one normal
  slide had too little tissue): eight tiles a slide, about 1 GB of range requests in all instead of
  the slides' 45 GB (`idc_slide.py`, `cptac_features.py`).
- The frozen method, no label from CPTAC: 0.990 before adaptation, **0.995 [0.99-1.00]** after;
  sensitivity 0.98 at specificity 0.86 with ten normal slides. Trained inside CPTAC: 1.000. Passed.
- UNI at both scales 0.996 and UNI at 0.40 alone 0.995: the settings cannot be told apart here.
- Added after the run: without the TCGA teacher 0.991 [0.98-1.00]; with only the microscope-camera
  collections as teachers 0.976 [0.96-0.99]. The result does not rest on TCGA being similar material.
- These files carry no table of tile positions, so tiles come from random places in the file, which
  favours dense tissue. It is the same for both classes and uses no label.
- Where CPTAC's patients come from: the GDC names no hospital for them, only a country of birth,
  which is Poland for 61 of the 110, Ukraine 26, Bulgaria 7, China 7, Russia 3, Armenia 1, the United
  States 2, not given 3 (GDC API, 19 December). The TCGA slides used here come from 27 hospitals,
  mostly in the United States and Canada, but one of them is the Greater Poland Cancer Center (19 of
  375 patients). So "other hospitals than TCGA", as the plan put it, is likely for most of CPTAC and
  not established for its Polish patients. The run without the TCGA teacher (0.991) covers that case.
- CPTAC's "head and neck" is about half larynx (49 of 110 patients; 53 mouth, 8 elsewhere; all squamous
  cell carcinoma). Read by site, the same scores give 0.985 [0.96-1.00] on the patients with a tumour
  of the mouth (25 normal and 53 tumour slides) and 1.000 on the larynx (added after the run).

### 2.18 Two microscope-camera collections kept aside

CPTAC is scanned slides. The method is meant for pictures taken through a microscope, so the same
frozen setting was run once on each of the two camera collections that had not been used. Mendeley
Data refuses scripted downloads; both have a public copy on Kaggle, and every file was matched to the
SHA-256 that Mendeley lists for it (Alexandria 1,778 of 1,778, SinaiU-OMP 303 of 303). The notes on
what each collection is were committed before its scores. `CONFIRMATION.md` sections 2 and 3,
`confirm_kept_aside.py`, `evidence/confirm_alexandria.json`, `confirm_sinai.json`, `confirm_sinai_each.json`.

**Alexandria** (Egypt). 542 of its 1,778 pictures were a teacher and a scoreboard row; that teacher is
pinned to those 542 (`lists/alexandria_seen_before_confirmation.json`) and left out here.

- Primary, the 100x set, of which nothing had been seen (424 normal, 421 OSCC pictures, 102 cases,
  about 0.99 um per pixel, so every tile is an enlargement): 0.965 before adaptation, **0.975
  [0.95-0.99]** after; sensitivity 0.92 at specificity 0.86. Trained inside, cases held out: 0.998.
  Passed, by 0.007.
- UNI at both scales 0.969; UNI at 0.40 alone 0.926 [0.88-0.96], which would not have passed. The
  single experts range from 0.41 to 0.97, and the agreement step gave the 0.41 one a weight of zero.
- The 391 cancer pictures of the 400x set not seen before, against its 480 normal pictures: 1.000
  against 1.000. The classes of that set are easy to tell apart, perhaps in part by how the two
  folders were photographed.
- No Alexandria picture is a re-saved copy of a Rahman or NDB-UFES picture (thumbnails of all 1,778
  against every picture of the two; closest pair 0.88, a copy would be near 1; `shared_content.py
  alexandria`). Inside Alexandria four pictures are filed under two cases each, all OSCC; that
  touches only the inside bar.

**SinaiU-OMP** (Sinai University, Egypt, January 2026). 300 pictures, no patient numbers: 71 normal,
100 OSCC, 52 odontogenic keratocyst, 22 ameloblastoma, 55 pleomorphic adenoma. About 35 image sizes
and several-fold different magnifications inside one size; the normal class is normal tissue of many
kinds (gland, bone, tooth, muscle), some with arrows drawn on. 291 pictures could be tiled.

- Primary, normal against OSCC: 0.921 before adaptation, **0.971 [0.95-0.99]** after; 0.92 / 0.85.
  Trained inside: 1.000. Passed by 0.001.
- Also planned, normal and the three benign lesions against OSCC: **0.867 [0.82-0.91]**; 0.62 / 0.86.
  Trained inside: 0.999. Not passed.
- Added after the run, by kind of non-cancer picture (AUROC against OSCC, share called cancer):
  normal 0.973, 0.01; odontogenic keratocyst 0.874, 0.11; pleomorphic adenoma 0.761, 0.29;
  ameloblastoma 0.752, 0.31.
- Added after the run, a scale read for each picture instead of one per image size (a quarter of the
  pictures lie more than twofold from their size's value): normal against OSCC 0.990 [0.98-1.00],
  0.97 / 0.87; with the benign lesions 0.881 [0.84-0.92]. The scale explains the narrow pass, not
  the benign tumours.
- No SinaiU-OMP picture is a copy of a teacher's: no file has the same bytes, and thumbnails compared
  with every picture of Rahman, NDB-UFES and Alexandria correlate 0.84 at most (`shared_content.py`).

**One teacher taken away at a time** (added after the runs; `teacher_dependence.py`, `CONFIRMATION.md`
result 5). No result rests on one teaching lab: the largest fall is 0.7 points on CPTAC (0.988 to
0.999 across the six removals), 1.2 on Alexandria 100x (0.963 to 0.983) and 2.6 on SinaiU-OMP (0.945
to 0.974), and SinaiU-OMP does not lean on the other Egyptian lab in particular. The two narrow passes
have no room, though: Alexandria 100x is just under its pass line without NDB-UFES, SinaiU-OMP without
any of Rahman, TCGA, Alexandria or OCDC.

### 2.19 A second search, the Gdańsk slides, and a second judge

**The search.** The first search for benign oral tumours went through Kaggle and the web and found SinaiU-OMP only.
The second queried the registries directly: DataCite (which indexes Zenodo, Figshare, Mendeley Data, Dryad,
university repositories), Zenodo, Figshare, Hugging Face, Kaggle, Dataverse, BioStudies. DataCite returned records
titled "Ameloblastoma, NOS - Female, 17 - Tissue image" from Gdańsk University of Technology: the "Bridge of Data"
catalogue (mostwiedzy.pl), in which the Medical University of Gdańsk has published about 19,800 scanned slides one
by one, each with a DOI, an ICD-O diagnosis, organ, stain, age and sex; CC BY-NC-SA 4.0. A wider sweep of registries
and papers added DOLCHID (Wuhan University, Figshare, CC BY 4.0: 262 pictures of four benign jaw lesions, one
per patient, inside a 42.6 GB archive of CBCT scans). Also looked at and set aside: HISTAI (gated), case-report
figures (MultiCaRe: 416 H&E figures by article title, labels too loose, two Warthin tumours), teaching slide
collections that may be viewed but not reused, and a dozen papers whose data are "on request".

**Reading the Gdańsk slides** (`gumed_features.py`). The slide files are 0.5 to 13 GB each. The catalogue's viewer
serves any region of a slide through a standard image interface (IIIF) and a small record per slide, so nothing was
downloaded: 16 tissue tiles per slide, 1.2 GB for all 566 slides. Three things worth knowing:

- The scale is not what the catalogue says. Every record says "20x"; the viewer's record gives each slide's width
  in millimetres, and with its width in pixels that is 0.24 um per pixel for 498 of the 566 slides, 0.27 for 17,
  0.39 for 29 and 0.50 for 22. Tiles were fetched at 0.486 for all, the layout used for CPTAC.
- There are no patient numbers. The viewer lists, for each slide, the other slides of the same case; those links
  give 37 carcinoma cases, 88 benign-tumour cases, 59 non-tumour cases.
- The slide file's download address must be left alone. It sends the whole archive as a stream, and a request cut
  short after the header kept the catalogue's server busy for minutes. Found on the first trial, not repeated.

The selection is by rule from the catalogue text, fixed before any slide was read: H&E, FFPE, the sites of mouth,
throat, salivary glands, larynx and jaw; class from the diagnosis (the lists are in the script).

**The frozen method on it** (`confirm_gumed.py`, `CONFIRMATION.md` 7): section 0. By kind, against the carcinoma
slides: benign jaw tumours 0.67, benign salivary tumours 0.86, inflamed tonsil 0.93, cysts 0.95, papillomas 0.98.
The detector is one for squamous cell carcinoma: it calls about six in ten carcinoma slides cancer at the
ten-slide threshold, a quarter of the salivary carcinomas, one in seven lymphomas.

**Teaching benign tumours** (`benign_aware.py`, `CONFIRMATION.md` 8 to 11).

- *Round 1, the plan's three candidates, on SinaiU-OMP: none adopted.* Adding the benign teachers' pictures to
  every expert made things worse (0.881 to 0.804 and 0.855). The experts become alike (agreement weights rise from
  0.62 to 0.78 on average) and combining them gains much less (0.73 alone to 0.79 combined, where the frozen experts
  go from 0.72 to 0.86). The method lives on experts that err independently.
- *Round 2, "two judges teach".* One expert trained on Gdańsk alone scored 0.92 on SinaiU-OMP's benign question,
  above the whole frozen ensemble. So the ensemble is kept as the first judge and that expert becomes a second
  one; their sure pictures teach the new lab's own classifier, mixed with min(T, M): cancer only if both say so.
  On SinaiU-OMP 0.881 to 0.974. Frozen, then run once on Gdańsk with SinaiU-OMP as the second judge's teacher:
  benign tumours against carcinoma 0.841 to 0.945, gain 0.104 [0.059 to 0.158]; ameloblastoma 0.51 to 0.88;
  myoepithelioma, which the teacher does not hold, 0.70 to 0.93. But non-tumour slides against carcinoma fell
  from 0.898 to 0.846: 43 of the 130 pictures that taught "not cancer" on that question were carcinoma slides. By
  diagnosis (`gumed_by_cancer.py`, added after the run) the harm is concentrated: one mouth carcinoma that
  infiltrates the jaw (12 slides of one case, 0.93 to 0.62), verrucous carcinoma (0.98 to 0.83) and the larynx
  carcinomas (0.88 to 0.84); HPV-positive tonsil carcinoma gains (0.94 to 0.96). One judge with one teacher was
  allowed to say, alone, what is not cancer.
- *Round 3, the repair, development on both collections.* The second judge becomes the mean of that own-teacher
  judge and a pooled judge (one model on every teaching collection and the benign teacher, with normal tissue,
  benign tumours and carcinoma weighing 1 : 1 : 2), which knows every lab's carcinomas. Chosen by a rule written
  before the run among 28 variants: section 0's table.
- *The repair does no harm* on CPTAC and the rest of Alexandria, run once with the mark fixed beforehand
  (`benign_aware.py safety`): 0.995 to 0.995, 0.975 to 0.989, 1.000 to 1.000.

**By case** (`gumed_by_case.py`, added after the runs). Non-tumour against carcinoma: frozen 0.954, repaired recipe
0.945, trained inside 0.969. Benign tumours against carcinoma: frozen 0.896, first recipe 0.979, repaired recipe
0.969, trained inside 0.994.

### 2.8 What did not help

| Tried | Result |
|---|---|
| Colour normalisation per image (Reinhard) | Harmful on the first sample: Rahman → clean camera fell from 0.85 to 0.64 |
| Removing colour and equalising sharpness and compression | Camera recognition on cancer images fell from 0.95 to 0.52 and class = camera training improved from 0.67 to 0.82 (first sample, 333 images), with some loss of accuracy. Worth repeating on the full sample |
| Subtracting up to 30 camera directions from the features | Did not repair the reversal |
| Training on tiles, or only on tiles similar to the target's | No gain |
| Pooling Rahman's two magnifications | Worse than the better one alone |
| Pooling all training labs into one classifier | Worse than the best single lab on most held-out sets (for example 0.70 against 0.86 on ORCHID); what works is one classifier per lab, combined afterwards (section 0) |
| Scale-band training (tiles from 0.25 to 0.6 um per pixel mixed) | Helps Rahman 100x as a teacher (0.89 on ORCHID), does not rescue Rahman 400x |
| Extra experts at a finer scale (0.2 um per pixel) | No gain on ORCHID (0.87 to 0.90 either way); alone they are worse everywhere and fail across cameras (0.58) |
| Treating ORCHID's clean camera as a microscope of its own | No gain (0.88) |
| Grading experts trained on all three grades (two cuts, summed) instead of on the two ends | Worse or equal on every lab (poor against well by patient: 0.78 / 0.75 / 0.75 against 0.79 / 0.76 / 0.79) |
| A classifier on mean colour and sharpness alone, as a check for a stain link like ORCHID's camera link | Nothing special in Rahman: 0.64 to 0.69 with runs of pictures held out, the same range as the other collections (0.58 to 0.75) |
| Tiles from the whole field (up to 64 a picture) for the two low-magnification sets, where 16 tiles cover a tenth of the picture (`whole_field_check.py`) | Rahman 100x 0.88 to 0.89, its own model 0.93 to 0.94; NDB coarse unchanged; the other sets within 0.01 either way. Not adopted |
| One scale of 0.57 um per pixel for every lab, or a label-free rule to pick one scale per lab (the scale at which the experts agree most) | 0.57 alone costs TCGA 5 points; the agreement rule picks the wrong scale for TCGA (2.16). Experts at both scales side by side are used instead |
| Other ways to adapt: cross-fitting by clusters of similar pictures so that near-duplicates stay together; a tile-level classifier with tile selection as the adapted model | No consistent gain on draw 1 (within 0.03 on every held-out set, both directions); Rahman and ORCHID move by less than 0.01 |
| Benign tumours taught by adding the benign teachers' pictures to every expert (`benign_aware.py develop`, 2.19) | Worse: SinaiU-OMP's benign question 0.881 to 0.804 and 0.855, the nine held-out sets 0.934 to 0.915 and 0.895. The experts stop being independent |
| One more expert that knows benign tumours, among the frozen ones | No change (0.881): four experts are outvoted by thirty-two |
| A benign-tumour detector (a teacher's benign tumours against everything else in it), so that a picture leaves the cancer list only when recognised as benign (`benign_aware.py develop3`) | Does not carry between labs: 0.63 and 0.60 for benign tumours against the rest; recognises 31% and 15% of them |
| DOLCHID, a collection with benign jaw lesions and no cancer, as extra non-cancer pictures for the second judge or among the pooled judge's benign tumours | Worse or no better in every role (for example the second judge alone 0.914 to 0.885 on SinaiU-OMP) |
| A label-free check of whether the second judge can be trusted in a new lab (does it rank the pictures the ensemble scores highest above those the ensemble is sure are not cancer) | Reads 0.98 on Rahman 400x, where the second judge is at its worst (0.66 alone) |
| When the two judges flatly contradict each other, let the picture teach nothing | Safer on Gdańsk's main question, smaller benign gain (0.905 against 0.930); not chosen by the rule |
| Reading how well the method does on a lab from the experts' agreement alone (`self_check.py`, 21 December, rule fixed first) | Rank correlation with the AUROC actually reached over 17 scored settings: +0.40 (mean correlation between experts), +0.24 (share of their common direction), +0.48 (separation of two groups in the combined score); none places the weakly served collections in its lowest third, and all fall when cancer is thinned |
| A label-free flag for tissue the teachers have not seen: distance of a picture's tiles to the nearest teacher tiles in UNI's features (`unfamiliar.py`; tried once on SinaiU-OMP after its confirmation, design fixed first) | Does not single out the benign tumours: against the OSCC pictures 0.50 (ameloblastoma), 0.63 (pleomorphic adenoma), 0.30 (odontogenic keratocyst), 0.47 together. In every lab held out the cancer pictures are the less familiar ones, and SinaiU-OMP as a whole is no less familiar than any other new lab |

### 2.9 What this says about the groups ahead of us

| Published result | What our checks say |
|---|---|
| ORCHID three classes, patient-level split, macro-F1 0.94 (Frontiers in Oncology, Nov 2026) | A patient-level split leaves the camera link in place. For cancer detection the inflation we measure is small; for anything trained mostly on one-class cameras, and for grading, it is not |
| UNI-2, external AUC 0.9992 (Transl Cancer Res, 2026) | Test images are in the training set |
| Rahman → ORCHID 0.50–0.58, "the dominant factor is scale" (Frontiers in Medicine, Sep 2026) | Reproduced with whole images (0.49–0.63). They named scale but did not test it; matched scale gives 0.87–0.91 on a clean camera |
| Oral-to-oral leave-one-dataset-out 0.34–0.72, rescued by 50 labels per class (Cancers, 2026) | Whole images at unmatched scales, tested on mixed cameras |
| Multi-OSCC baselines, 1,325 patients (2025) | One hospital, never tested elsewhere; magnification labels unreliable; images resized to 512 px |
| Our own version 1 | Whole images inside ORCHID: carries the camera effect and no scale control |

### 2.20 What is new and what is not, against the literature to 19 December 2026

A literature check was run on 19 December 2026 (`LITERATURE_CHECK.md`: seven search threads, the nine closest papers read in
full, and every preprint server swept from 1 September). Its figures from other papers were machine-read and need checking
against the PDFs before they are quoted; "not found" means not found by search.

| Piece of this study | Status | Closest published work |
|---|---|---|
| Detection in an unseen lab with no labels, within 0 to 4 points of a model trained there | Not found in print | Best unaided result 0.857 against 0.980 at home (Ren et al., Front Oncol 2026); chance level in Hua & Zhou and in Sumon et al. (Cancers 2026) |
| Settings and pass mark fixed in advance, one run, failure reported | Rare; the device has precedents | Several 2026 oral papers assert one untuned run; a plan fixed as a dated commit in Thakur 2026 (arXiv 2612.08458) |
| ORCHID's class can be read off the camera (2.1) | Not found in print | The kind of flaw is known (Howard et al. 2021); Ganie et al. 2026 re-split ORCHID without looking at cameras |
| The "external" test set of Yan, Sun, Wang 2026 sits inside its training set (2.5) | Not found in print | The Kaggle copy's make-up is published (Nogueira & Gomes, SN Comput Sci 2026); no comment or correction on the paper |
| Matched physical scale turns Rahman to ORCHID from 0.5-0.6 into 0.87-0.91 (2.3) | The explanation is in print, the repair is not | Hua & Zhou name scale and could not fix it; three published or posted attempts failed (centre crop, re-cropping, random zoom); none resampled to a common um per pixel |
| Rahman's labels describe the patient (2.11) | Published | The dataset's own descriptor; duplicate and conflicting-label audits by Hua & Zhou and by Amien et al. (Zenodo, November 2026) |
| Multi-OSCC's magnifications (2.6) | Not found in print | None |
| The method: one expert per lab, combined by agreement, then self-training | Borrowed | Parisi et al. 2014; one classifier per person combined by agreement for brain-signal data in Waytowich et al. 2016 and Wu 2017 (corrected 21 December after reading the papers: Wu's method asks the new subject for labels, so "the same three steps without labels" was wrong); Li et al., IEEE CIM 2026. First use in pathology |
| The detector takes benign tumours for carcinoma (2.19) | Known in other organs, first measured in the mouth | Prostate (Olsson et al. 2022), breast (Kanavati & Tsuneki 2021) |
| A second judge that has seen benign tumours (2.19) | A combination of published ingredients | The usual cure is one model with a benign class |
| Tumour grade between labs (2.15) | Published | Xu et al. 2022; Shao et al. 2025 |

What it is worth, by the same check. The scientific gap is real: published oral models lose 8 to 55 points when moved
unaided to another collection. The clinical worth is narrow and untested: cancer against normal tissue is the call
pathologists already agree on (kappa 0.975 in one 2026 study), the delays measured in oral cancer happen before the biopsy,
and the hard calls are dysplasia, benign look-alikes and grade, which is where this study's numbers are weakest. It has no
comparison with pathologists, no cases collected going forward and no patients of its own, and its one test on whole slides
failed by slide.

Others hold the same files. Audits of the same public datasets appeared from June to December 2026 (Hua & Zhou; Nogueira &
Gomes; Ganie et al.; Sumon et al.; Amien et al.; a pre-specified leakage study in a public repository, stated as submitted
to a journal; a registered systematic review of leakage in oral histopathology AI). The authors of SinaiU-OMP have announced
a modelling study of their own. The unreported findings above can be found again from public files, so the lead is a matter
of months.

What follows for how this work is written up:

- Claim what is new (the cross-lab result, the three dataset flaws, the scale repair, the benign-tumour measurement, first
  use of the method in pathology) and credit the rest: Hua & Zhou for the scale explanation, Parisi and Wu for the recipe.
- Say "pre-specified, with a publicly dated commit", not "pre-registered": a commit date can be set by its author. Future
  plans should also be lodged with a registry that freezes them (OSF or Zenodo).
- Show beside every adjusted figure the unadjusted ones (each expert alone, a plain average, one pooled classifier), and how
  the result moves with the share of cancer among the new lab's unlabelled pictures: a published normals-only method fell
  from 0.91 to 0.57 when cancer was rare in that pool (Sumon et al. 2026).
- Worth, as distinct from novelty, needs pathologist-read cases at the hard end: a consecutive series from one new lab with
  benign tumours, inflammatory lesions and dysplasia in it, settings frozen beforehand.

Three facts the check turned up about collections used here, taken from their descriptor papers and not re-verified: SinaiU-OMP
is one picture per case (Hammad et al., Sci Rep 2026;16:31147), so resampling its pictures is resampling its cases; Alexandria's
descriptor (Bahaa, MELBA 2026) counts 1,714 pictures of 115 patients and defines a patient-wise split, where the Mendeley listing
used here has 1,778 files; and a 2025 preprint from ORCHID's authors already calls a system "OralPatho", close to this app's name.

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
| Alexandria 2026 (Mendeley `7m9zkcx539`) | Egypt | Normal and OSCC at 100× and 400×, one Olympus microscope, 1,778 files, 115 cases, **file names carry the case number** | All 1,778 files fetched from a Kaggle copy and matched to the official checksums (19 December); 542 of them are the teacher and scoreboard row, the rest was kept aside (2.18). Features only on disk |
| Multi-OSCC 2025 | China | 1,325 OSCC patients, three magnifications, grade and outcome labels | 12 patients here; rest to be streamed |
| TCGA-HNSC frozen tissue slides | Mostly USA; also Canada, Poland, Brazil | Tumour and normal tissue from the same hospitals and patients; scale stated in every file | 220 slides read remotely, features only |
| NDB-UFES 2023 | Brazil | OSCC against leukoplakia with and without dysplasia, 237 pictures, two unlabelled magnifications | All here (Kaggle copy `avijit0001/ndb-ufes`) |
| OCDC 2023 | Brazil (Uberlandia) | 1,020 patches from 15 patients' scanned slides, with tumour outlines: tumour and tumour-free patches of the same slides | All here (Kaggle copy `baivabmukherjee/ocdc-oral-cancer`) |
| CPTAC-HNSCC | Patients born mostly in Poland and Ukraine | 180 scanned slides of 110 patients, tumour and normal, with grade and site | Kept aside until 19 December; read remotely, features only (2.17) |
| SinaiU-OMP 2026 (Mendeley `y9cjhmf8rz`) | Egypt (Sinai) | 300 pictures: normal tissue, OSCC and three benign lesions; no patient numbers, mixed magnifications | Kept aside until 19 December; fetched from a Kaggle copy and matched to the official checksums; features only (2.18). Since then also the development set and a teacher for the second judge (2.19) |
| Gdańsk slides (Medical University of Gdańsk, mostwiedzy.pl open research data, CC BY-NC-SA 4.0) | Poland | Scanned slides with ICD-O diagnosis: by rule 151 squamous cell carcinoma (37 cases), 168 benign tumours (88), 126 cysts and inflammation (59), 121 other malignant tumours (52); scale differs by slide | Kept aside until 19 December; read through the catalogue's viewer, 16 tiles a slide, features only (2.19) |
| DOLCHID 2026 (Figshare 30156622, CC BY 4.0) | China (Wuhan) | 262 pictures, one per patient: keratocyst 92, ameloblastoma 72, radicular cyst 54, dentigerous cyst 44; no cancer, no normal tissue | Fetched out of its 42.6 GB archive (1.2 GB), features only; useful in no role tried (2.19) |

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

A new lab supplies ten to twenty unlabelled pictures of its usual material. The scale tool measures
that microscope and the pictures set the combination weights (tested: with 10 pictures the result is
the same as with all of them, on every held-out collection). Normal fields are still needed to fix
the decision threshold, and the app refuses to answer if the measurements fall outside the range the
model was proven on. No cancer labels are needed.

Built on 21 December as a command, not yet in the app: `tools/portability/new_lab.py`, described in
[`NEW_LAB.md`](NEW_LAB.md). It refuses a folder with fewer than twenty pictures, fewer than ten known
non-cancer pictures, or a middle scale outside 0.05 to 1.1 um per pixel. It cannot refuse on the ground
that the material is unfamiliar: no label-free reading does that (2.8).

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
| 5b. Confirmation on collections kept aside | Settings and pass mark committed first (`CONFIRMATION.md`) | CPTAC-HNSCC: passed, 0.995 against 1.000 (2.17). Alexandria 100x: passed, 0.975 against 0.998. SinaiU-OMP, cancer against normal: passed at the edge, 0.971 against 1.000; with benign lesions among the non-cancer pictures: not passed, 0.867 against 0.999 (2.18). Gdańsk slides: not passed, 0.898 against 0.973 on non-tumour tissue against carcinoma and 0.841 against 0.990 on benign tumours against carcinoma (2.19) |
| 5c. Benign tumours | A second judge that has seen benign tumours, beside the frozen ensemble (2.19). Recipe fixed on one collection, run once on the other | Gain on Gdańsk 0.104 [0.059-0.158]: met. Within 0.03 of a model trained inside (0.960): missed by 0.015. Main question unharmed: not met by that recipe (0.898 to 0.846); the repaired recipe is unconfirmed on benign tumours (0.930 and 0.939 in development) and passes the no-harm check on CPTAC and Alexandria |
| 6. Grading (2–3 weeks) | Same protocol for well/moderate/poor between ORCHID's clean camera, Multi-OSCC, TCGA and Alexandria | Reported whatever it is. Three labs, poorly against well differentiated, by patient, at 0.57: 0.75 to 0.86 held out against 0.84 to 0.93 inside; level on TCGA, 7 points short on ORCHID, 18 on Multi-OSCC. Kept aside (CPTAC, 31 patients): 0.88, mark 0.70, supported; about 0.8 inside one tumour site (2.15) |
| 7. App version 2 and the paper | The stage 4 model and the stage 5 set-up screen in the Android app. Preprint after stage 3, full paper after stage 5 | — |

If stage 4 stops short, stages 1 to 3 are still new: the faults in the benchmarks, the first fair
measurement, and the size of the scale effect.

## 5. Risks

- **Three normal patients on ORCHID's clean camera.** Normal against cancer has to rest on Rahman
  and Alexandria; ORCHID's clean camera carries OSMF against cancer and grading.
- **"Camera" may be "hospital".** Image size marks a set-up; stain and tissue handling may differ
  with it. For the test that changes nothing. For the model it means input stripping will not remove
  everything.
- **Rahman has no patient numbers.** Its intervals are too narrow, and its inside-collection numbers
  were optimistic by 6 to 15 points (2.14). Runs of consecutive pictures stand in for patients.
- **Results moved with sample size once already, and settings were chosen on the held-out sets.**
  CPTAC confirms the method on scanned slides (2.17). For microscope-camera pictures the rest of
  Alexandria is the only untouched material.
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
python tools/portability/scale_regressor.py features          # 2.7, the learned scale tool (also builds the Rahman reference tiles)
python tools/portability/scale_regressor.py report

python tools/portability/tcga_features.py 200 10              # 220 TCGA slides read remotely: tiles at 0.4 um/px and reference tiles
python tools/portability/scale_tool.py check                  # 2.7, third attempt
python tools/portability/fetch_parallel.py ndb                # NDB-UFES, 1.7 GB
python tools/portability/scale_tool.py measure ndb all        # 2.10
python tools/portability/stream_features.py ndb dense
python tools/portability/fetch_parallel.py alexandria         # from its Kaggle copy, every file matched to Mendeley's SHA-256
python tools/portability/scale_tool.py measure alexandria
python tools/portability/stream_features.py alexandria dense
python tools/portability/fetch_parallel.py ocdc               # OCDC patches and masks, 0.7 GB
python tools/portability/stream_features.py ocdc std
python tools/portability/tcga_features.py dx 100 10           # reference tiles from diagnostic slides, for the scale tool
python tools/portability/tcga_features.py 200 10 2            # second draw of TCGA; ORALPATH_ENCODERS=uni,phikon adds the second encoder
python tools/portability/stream_features.py orchid 20 2 std   # second draw of ORCHID
python tools/portability/leave_one_out.py                     # every pair of labs, plain recipes
python tools/portability/patient_level.py                     # 2.13: ORCHID by patient
python tools/portability/rahman_yardstick.py                  # 2.14: Rahman with runs of consecutive pictures held out
python tools/portability/stream_features.py multioscc std     # Multi-OSCC's two 4X pictures per patient from Zenodo, about 3 hours
python tools/portability/grading.py                           # 2.15: tumour grade between three labs
python tools/portability/tcga_features.py at um57 0.566 1 10  # 2.16: TCGA at 0.57 um per pixel (then draw 2 with ORALPATH_ENCODERS=uni,phikon)
python tools/portability/stream_features.py orchid 20 1 um57  # ORCHID at 0.57 (then draw 2); the other collections: stream_features.py <name> um57
python tools/portability/scale_choice.py                      # 2.16: every held-out set at 0.40, 0.57 and both
python tools/portability/cptac_features.py list               # 2.17: the CPTAC slide list (needs the idc-index package)
ORALPATH_ENCODERS=uni,phikon python tools/portability/cptac_features.py   # eight tiles of each marked CPTAC slide, read remotely
python tools/portability/confirm_cptac.py                     # 2.17: the frozen method on CPTAC
python tools/portability/few_pictures.py                      # section 0: how many unlabelled pictures the combination needs
python tools/portability/fetch_parallel.py sinai              # 2.18: SinaiU-OMP from its Kaggle copy, checked against Mendeley's SHA-256
python tools/portability/scale_tool.py measure sinai
ORALPATH_ENCODERS=uni,phikon python tools/portability/stream_features.py sinai dense       # and sinai_each: a scale read per picture
python tools/portability/shared_content.py sinai              # is any picture a re-saved copy of a teacher's picture? (also: alexandria)
python tools/portability/confirm_kept_aside.py sinai          # 2.18: the frozen method on SinaiU-OMP (sinai_each: the extra)
ORALPATH_ENCODERS=uni,phikon python tools/portability/stream_features.py alexandria dense  # the whole collection, both encoders
python tools/portability/confirm_kept_aside.py alexandria     # 2.18: the same on the rest of Alexandria
python tools/portability/teacher_dependence.py                # 2.18: the kept-aside sets with one teaching lab taken away at a time
python tools/portability/unfamiliar.py                        # 2.8: a flag for tissue no teacher has seen (does not work)
python tools/portability/stream_features.py multioscc grade   # 2.15: Multi-OSCC at 0.57 and 0.80, about 3.5 hours
python tools/portability/tcga_features.py at um80 0.80 1 10   # TCGA at 0.80 (then draw 2)
python tools/portability/grading.py                           # 2.15: every scale and pair of scales
python tools/portability/confirm_grade_cptac.py               # 2.15: tumour grade on CPTAC, kept aside
python tools/portability/gumed_features.py list               # 2.19: the Gdańsk slide list from the public catalogue (a quarter of an hour)
ORALPATH_ENCODERS=uni,phikon python tools/portability/gumed_features.py   # 16 tiles of each slide through the catalogue's viewer, about 1.5 hours
python tools/portability/confirm_gumed.py                     # 2.19: the frozen method on the Gdańsk slides
python tools/portability/fetch_parallel.py dolchid            # DOLCHID's 262 pictures out of its archive on Figshare, 1.2 GB
python tools/portability/scale_tool.py measure dolchid all
ORALPATH_ENCODERS=uni,phikon python tools/portability/stream_features.py dolchid dense
python tools/portability/benign_aware.py develop              # 2.19: round 1 on SinaiU-OMP (also develop2, develop3)
python tools/portability/benign_aware.py confirm              # 2.19: the round 2 recipe on the Gdańsk slides
python tools/portability/benign_aware.py safety               # 2.19: the round 3 recipe on CPTAC and the rest of Alexandria
python tools/portability/gumed_by_case.py                     # 2.19: the Gdańsk scores read by case
python tools/portability/prevalence.py                        # section 0: every collection with cancer thinned
python tools/portability/prevalence_dev.py                    # section 0: which self-teaching step holds up (prevalence_dev2.py: with two judges)
python tools/portability/ablation.py                          # section 0: what each part is worth
python tools/portability/uda_baselines.py check               # section 0: published adaptation methods; the code's checks first
python tools/portability/uda_baselines.py                     # ... then the comparison (about 20 minutes); "extra" adds the second SHOT row
python tools/portability/gumed_features.py more 4             # up to 48 further tiles of every Gdańsk slide (hours; light on their server)
python tools/portability/tiles_study.py                       # section 0: whole slides, the rule's choice of tiles and summary
python tools/portability/tiles_more.py                        # ... beside a model trained inside on the same tiles; TCGA slide files
python tools/portability/tiles_rare.py                        # ... and with carcinoma thinned to a tenth of the Gdańsk slides
python tools/portability/fetch_demographics.py                # age and sex of the TCGA and CPTAC patients (public case records)
python tools/portability/subgroups.py                         # section 0: by sex, age and site of the tumour
python tools/portability/precision_check.py                   # section 0: what another computer's arithmetic can move
python tools/portability/self_check.py                        # section 0 and 2.8: can the method tell how well it does?
python tools/portability/new_lab_check.py scores              # 3.5: new_lab.py computes the frozen method
python tools/portability/fetch_parallel.py sinai              # 3.5: then new_lab.py on work/portability/sinai (NEW_LAB.md) and new_lab_check.py evaluate
python tools/portability/paper_numbers.py                     # the manuscript's numbers from the evidence files
python tools/portability/figures.py                           # the manuscript's figures from the evidence files
python tools/portability/scoreboard.py                        # section 0: writes SCOREBOARD.md (includes all of the above)
python tools/portability/portable.py                          # section 0: the method on every held-out collection
python tools/portability/zero_shot.py                         # 2.12

python tools/portability/features.py orchid rahman400         # first-day tests on small samples
python tools/portability/transfer.py rahman400 orchid
python tools/portability/harmonise_test.py features           # input treatments of 2.8
python tools/portability/harmonise_test.py report
```

## 8. To verify before anything is said in public

- The hospitals behind CPTAC-HNSCC's slides: only the patients' countries of birth are public
  (2.17). TCGA includes one Polish centre, and 61 of CPTAC's patients were born in Poland; whether
  any hospital is shared is not known.
- Rahman's and ORCHID's disputed pictures, by a pathologist (2.11); the two review sheets.
- Where one patient ends and the next begins in Rahman's numbering (2.14); its authors know.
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
- OCDC: arXiv 2303.10172. NDB-UFES: Mendeley Data `bbmmm4wgr8`; Kaggle copy `avijit0001/ndb-ufes`.
- TCGA-HNSC slides: NCI Genomic Data Commons, read with byte-range requests.
- PLIP: Huang et al., Nature Medicine 2023, `vinid/plip`.
- Combining predictors without labels: Parisi, Strino, Nadler, Kluger, PNAS 2014.
- Yan, Sun, Wang: Translational Cancer Research 15(7), 2026, doi 10.21037/tcr-2026-0470; Kaggle
  `mangalmanan/oscc-normal`.
- Hua and Zhou, Frontiers in Medicine, September 2026 (Rahman → ORCHID, duplicate images).
- Ganie, Turkmen, Pacal, Frontiers in Oncology, November 2026 (ORCHID with a patient-level split).
- Howard et al., Nature Communications 2021 (hospital signatures in digital histology), for the
  method of checking.
- The literature check of 19 December 2026 and its references: `LITERATURE_CHECK.md`. Among them: Sumon et al., Cancers
  2026;18(22):3624; Ren et al., Frontiers in Oncology 2026; Nogueira & Gomes, SN Computer Science 2026;7:530; Waytowich et al.,
  Frontiers in Neuroscience 2016; Wu, arXiv 1805.05781 (2017); Li et al., IEEE Computational Intelligence Magazine 2026;
  Olsson et al., Nature Communications 2022; Hammad et al., Scientific Reports 2026;16:31147 (SinaiU-OMP); Bahaa, MELBA 2026
  (Alexandria); Xu et al., Frontiers in Oncology 2022.
