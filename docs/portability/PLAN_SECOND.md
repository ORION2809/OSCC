# Second test of the fix for benign tumors, in its steadier form: plan and marks, fixed before any image was opened

Written 24 December 2026, 12:09 IST. Of the slides and pictures named here, no image, thumbnail, mask or drawing has been opened. Read so
far: COBRA's label, patient and image tables and the Dutch report conclusions; for Addis Ababa, the public description and the size and
checksum of its one archive.

## Why a second test

The first test (PLAN_COBRA.md) missed its mark. That result stands as reported and is not replaced by anything here. Its slides were
then used to find the cause and to choose among repairs (paper/analysis/PLAN_24DEC.md, R34 to R40), so they prove nothing more. Two things
came out:

- most of the uncertainty came from the threshold, which rests on ten known non-neoplastic slides;
- both the label-free method and the first fix lose most of their sensitivity where carcinoma is rare, as it is in practice.

The steadier form of the fix (tools/portability/steady.py) changes three things: the self-teaching is anchored on the ten known slides and its
weight shrinks when few slides surely are carcinoma; scores are averaged as they are, not as ranks; the threshold moves halfway to the
point at which a two-group mixture is even, where that lies higher.

Development figures of the scoring script itself (rehearsal; averages over drawings; carcinoma / benign / non-neoplastic called carcinoma, %):

| Slides, share of carcinoma | Label-free method (A) | First fix (D) | Steadier fix (N) |
|---|---|---|---|
| Gdansk, as collected | 76 / 27 / 13 | 72 / 3 / 15 | 79 / 5 / 12 |
| Gdansk, 10% | 46 / 19 / 10 | 16 / 0 / 7 | 68 / 3 / 10 |
| Gdansk, 5% | 29 / 18 / 10 | 10 / 0 / 8 | 65 / 3 / 10 |
| COBRA first list without adnexal tumors, as collected | 88 / 12 / 15 | 94 / 13 / 13 | 97 / 15 / 13 |
| the same, 10% | 67 / 12 / 15 | 72 / 14 / 13 | 94 / 22 / 14 |
| the same, 5% | 56 / 9 / 12 | 66 / 11 / 11 | 91 / 20 / 11 |

So the steadier fix is not expected to lower false alarms on surface growths of the skin; they are few already. It is expected to find
carcinomas where they are rare. On gland, hair-follicle and jaw tumors, false alarms are expected to fall against A.

## Collection 1: Addis Ababa (a laboratory that had no part in anything here)

Mendeley Data d48b5zybck, version 1, CC BY 4.0: H&E photomicrographs of skin lesions, x40 to x400, 354 patients by its description, one
archive of 3,622,224,292 bytes, SHA-256 59e2bc1930569779cae4dde5933b43b4aaefe0c46ce8b79b97dbd6f2ae8d73a8.

How patients and groups are made. The table features/portability/lists/addis_patients.json is written from folder and file names alone and
committed before a picture is opened, by these rules:

- original pictures only; augmented copies are left out by their folder or file name. If names do not tell them apart, or do not tell which
  patient a picture belongs to, the collection is not scored, because one patient could then stand on both sides of the cross-fitting.
- carcinoma: squamous cell carcinoma.
- benign: tumors and growths of epithelium (such as poroma, trichoblastoma, pilomatrixoma, seborrheic keratosis, viral wart).
- non-neoplastic: cysts, molluscum contagiosum, inflammation and normal skin, whichever are there.
- left out: basal cell carcinoma, melanoma, nevi, dermatofibroma and other tumors that are not of surface or adnexal epithelium or
  that the question does not concern. A patient under two of the groups is left out.

Scale: read from each picture by the scale tool; pictures outside 0.1 to 1.1 um per pixel are left out. A patient's tiles are
put together and at most 64 kept (tools/portability/addis_features.py). Marks: G first, then R.

## Collection 2: COBRA, patients never used before (the laboratory of the first test)

features/portability/lists/cobra2_slides.json, 265 slides of 265 patients, none of whom is in the first list. One slide a patient, by the order of
a hash of the file name, from the tables and report conclusions alone.

| Group | Slides | What |
|---|---|---|
| Carcinoma | 80 | squamous cell carcinoma, biopsies (package ood) |
| Benign | 105 | 89 seborrheic keratosis, 16 viral wart (package bcc) |
| Non-neoplastic | 80 | inflammation, ulcer, scar, eczema, each with a report that excludes malignancy (package bcc) |

The words of the reports were read by software and looked through by the software's operator, not by a pathologist. These are new patients of a laboratory whose
other slides helped to choose the steadier fix. A result here shows that it holds for new patients, not that it holds for a new laboratory, and
is written that way. Carcinomas and the other groups come from different packages of the collection; the control of the first test spoke
to that and is not repeated. Mark: R. Mark G is computed and not used: false alarms of A on these growths are expected to be below 15%.

## Fixed settings

Source classifiers, encoders, scales and code as frozen. Benign teachers: SinaiU-OMP and Gdansk. One scoring run a collection
(tools/portability/second_test.py). Three mixes: as collected; carcinomas drawn at random so that they are 10%, and 5%, of the slides. 400
drawings a mix, each with its own ten known non-neoplastic slides (left out of the counts) and, in the rare mixes, its own carcinomas. All
arms are run again in every rare drawing.

Intervals: patients resampled 5,000 times, each slide standing for the share of drawings in which it was called. They speak of the average over
drawings of the ten known slides. **The first test's interval resampled the ten slides as well and was wider; the same kind is reported beside this
one**, and the spread between drawings (tenth and ninetieth) too, since one laboratory lives with one drawing.

## Marks

**R. Rare carcinoma (N against A).** Met if all hold:
1. at 10% carcinoma, sensitivity rises and the 95% interval of the difference lies above zero;
2. the same at 5%;
3. no more than 25% of benign growths are called carcinoma at any of the three mixes;
4. no more than 20% of non-neoplastic slides are, at any of the three mixes.

**G. Benign tumors (N against A, as collected).** Met if all hold:
1. the share of benign tumors called carcinoma falls and the interval lies below zero;
2. sensitivity falls by no more than 5 points;
3. the share of non-neoplastic slides called carcinoma rises by no more than 5 points.

Either is **not informative** if A stays below an AUROC of 0.80 for carcinoma against non-neoplastic slides; if a model trained inside
the collection stays below 0.90 for carcinoma against benign; if fewer than 25 patients with carcinoma, 25 with benign tumors or 20
non-neoplastic patients can be used; and G also if A calls fewer than 15% of the benign tumors carcinoma.

If Addis Ababa holds fewer than 20 usable non-neoplastic patients, no threshold can be tested there. AUROC of carcinoma over benign
tumors is then reported for the arms that need no known slides, without a mark, and the collection counts as not informative.

Without a mark: N against D, each diagnosis, AUROC, the wider intervals.

## How each outcome is written

Every result goes into the paper, whichever way it falls, beside the first test's miss. Met in Addis Ababa: "in a laboratory that had no part in
development". Met in COBRA: "in new patients of a laboratory used in development". Neither says anything about ameloblastoma or
pleomorphic adenoma, which no open test set holds. Nothing is changed after a run, and no further version is scored on these slides.
