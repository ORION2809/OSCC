# Test of the two repairs for benign tumors together, on human skin: plan and mark, fixed before any image was opened

Written 23 December 2026, 09:42 IST. No COBRA image, thumbnail, mask or annotation drawing has been opened. Read so far: the
collection's README, licence line, label tables, patient tables, image tables (size, scale, scanner) and the pathology
conclusions of the biopsy package.

## Why this collection

The method calls many benign tumors carcinoma (72% of ameloblastomas, 70% of pleomorphic adenomas, 54% of benign jaw tumors in
Gdańsk). Run together on the two collections they were developed on (R30), the two repairs, 64 tiles with the highest tile and the
benign-aware classifier, lowered the share of benign tumors called carcinoma from 26% to 2% of Gdańsk slides and (benign-aware
classifier alone, on photomicrographs) from 66% to 41% of SinaiU-OMP images. Those are development figures. The plan of 22 December said that no open
collection of human tissue qualified for a test. That was wrong: COBRA does. Its public description does not name its benign tumors; its
label and report files do.

COBRA (Radboud University Medical Center, Nijmegen; registry.opendata.aws/cobra; CC BY-NC-SA 4.0): human skin, one laboratory,
one scanner (3DHISTECH P1000), every slide 0.485 um per pixel, no sign-in. It had no part in building anything here.

## Slides (features/portability/lists/cobra_slides.json, 281 slides of 281 patients)

One slide a patient, chosen from the tables and the Dutch report conclusions alone, in the order of a hash of the file name.
A patient who fits several groups is kept in the rarest one.

| Group | Slides | What |
|---|---|---|
| Carcinoma | 80 | squamous cell carcinoma, biopsies (package ood) |
| Benign, adnexal | 41 | 22 sebaceous adenoma, 8 cylindroma, 6 syringoma, 4 trichilemmoma, 1 trichoepithelioma (29 from package ood, 12 from package bcc) |
| Benign, epidermal | 40 | 28 seborrheic keratosis, 6 inverted follicular keratosis, 6 clear cell acanthoma (package bcc) |
| Non-neoplastic | 80 | inflammation, ulcer, scar, eczema, each with a report that excludes malignancy (package bcc) |
| Control | 40 | basal cell carcinoma, 20 from each package |

Reports with doubt, a second diagnosis, dysplasia, actinic keratosis, a nevus or a merely similar pattern were left out. The
groups of package bcc rest on one reader's (the software's) reading of the reports, not on a pathologist's.

## What it can and cannot show

- Can: whether the repairs, taught on jaw and salivary tumors of two laboratories, lower false alarms on benign epithelial tumors
  of human tissue in a third laboratory, at the threshold a new laboratory could set, and what that costs in missed carcinomas and
  in false alarms on inflamed tissue.
- Cannot: that they do so for ameloblastoma or pleomorphic adenoma. This is skin.
- Carcinomas come from one package and the epidermal tumors and non-neoplastic slides from the other. Laboratory and scanner are the
  same, selection and years may not be. Two checks: basal cell carcinoma of one package against the other, scored by the parts of the method
  that do not adapt (0.5 if the packages do not matter; above 0.65 or below 0.35 is reported as a package effect); and the 29 adnexal tumors that share the carcinomas'
  package, alone.

## Fixed settings

Source classifiers, encoders, scales, code: as frozen. Benign teachers: SinaiU-OMP and Gdańsk. Up to 64 tissue tiles a slide,
0.486 um per pixel, seeded by the slide's name; slides with fewer than three are left out and listed. The control slides are kept out
of the adaptation. Four arms: A label-free method as in the paper; B: A with the benign-aware classifier; C: 64 tiles, highest tile; D: C with
the benign-aware classifier. Threshold: mean + 1.2816 SD of the scores of ten non-neoplastic slides, 1,000 draws. Intervals: patients
and reference slides resampled together, 2,000. One scoring run (tools/portability/confirm_cobra.py). Nothing is tuned.

## Mark

**F. The two repairs together (D against A).** Met if all three hold:
1. the share of benign tumors (81) called carcinoma falls, and the 95% interval of the difference excludes zero;
2. sensitivity falls by no more than 5 points;
3. the share of non-neoplastic slides called carcinoma rises by no more than 5 points.

F counts as **not informative** if
- A calls fewer than 15% of the benign tumors carcinoma (no room), or
- A stays below an AUROC of 0.80 for carcinoma against non-neoplastic tissue, or a model trained inside the collection below 0.90 for
  carcinoma against benign tumors (the detector or the encoders do not carry over to skin).

Without a mark: adnexal and epidermal tumors apart, each diagnosis; C against A, B against A, D against C; AUROC; shares at the
threshold that calls 90% of carcinomas; the versions anchored on the ten references; the model trained inside.

Recorded expectation: condition 1 holds, mostly through the adnexal tumors; condition 2 is close to even, since sensitivity fell by 4.5 points in Gdańsk.

## How each outcome is written

- Met: "in human skin from a laboratory that had no part in development, the two repairs lowered false alarms on benign epithelial
  tumors"; still exploratory for oral tissue, because no oral tumor was tested.
- Not met: which condition failed, with the figures, in the results, the limitations and the abstract's sentence on the repairs.
- Not informative: said so, with the figures.
- The sentence that no open human collection qualified is removed from the paper in every case.
