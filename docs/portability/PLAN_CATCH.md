# Test of the benign-aware classifier outside the mouth: plan and marks, fixed before any image was opened

Written 22 December 2026, 22:19 IST. No CATCH image, preview or annotation has been opened. Read so far: the data
descriptor's abstract and methods, the collection pages of the Imaging Data Commons and Zenodo.

## Why this collection

The revised benign-aware classifier (Supplement S1.6) was developed on the only two open laboratories that hold benign oral or
jaw tumors beside squamous cell carcinoma. A test needs a third laboratory with both, under a licence that allows it, without
an access request. About 45 collections were checked on 22 December. None in human tissue qualified:
HISTAI (access not granted), SPIDER-skin (terms to accept; hand-picked patches; papilloma-like growths, on which the method did
not fail), the Korean AI-Hub skin set (national platform), AI4SkIN (15 carcinomas, all of spindle-cell type; benign tumors of
muscle and fibrous tissue), heiDATA skin tiles (benign nevi only, no benign epithelial tumor), SALV (not public),
DOLCHID (no carcinoma; already used).

CATCH (Freie Universität Berlin; doi 10.7937/TCIA.2M93-FX66; DICOM copy in the Imaging Data Commons, CC BY 4.0) qualifies on
design: 350 whole slides from the skin of 282 dogs, one laboratory, two scanners of one maker, 50 slides for each of seven tumors.
Two of them are used for the mark:
- squamous cell carcinoma, 50 slides;
- trichoblastoma, 50 slides: a benign epithelial tumor of the hair germ, built of basaloid cell nests with palisaded edges. That is the
  growth pattern of ameloblastoma, and benign jaw tumors are where the method failed most (0.673).

## What it can and cannot show

- Can: whether classifiers taught on benign human jaw and salivary tumors reduce false alarms on a benign epithelial tumor in a
  laboratory, organ and species that had no part in building them.
- Cannot: that the classifier works on human oral slides, or on salivary tumors. A failure may come from the species or the organ.
- The half of the rule that protects non-neoplastic tissue can't be tested here (no such slides). It was tested on three human
  sets before.

## Fixed settings

Source classifiers, encoders, scales and code as frozen for HISTAI. Benign teachers: SinaiU-OMP and Gdańsk. The first 16 of up to 64
tissue tiles a slide, top 30%, as in the setting in which the classifier was developed. Tiles at 0.486 um per pixel, seeded by the
slide's name. Slides with fewer than three tissue tiles are left out and listed. Dogs, not slides, are resampled (1,000) and kept
together in cross-fitting. One scoring run. Nothing is tuned. The reader is first checked on one CPTAC slide, a DICOM file of the
same Commons that was used before.

## Mark

**D. Benign tumors** (50 trichoblastoma against 50 squamous cell carcinoma). The revised benign-aware classifier has a higher AUROC than
the pre-specified method without it, and the 95% interval of the difference excludes zero.

D counts as **not informative** if
- the pre-specified method already reaches 0.97 (no room), or
- the pre-specified method stays below 0.60, or a model trained inside the collection below 0.90 (the detector or the encoders do
  not carry over to this tissue, so a change says nothing about the classifier).
In those cases only the figures are given, and "harm" if the classifier is more than 0.01 lower.

Without a mark: the anchored version of the classifier against anchored self-training (20 draws of ten known trichoblastomas); the
second judge alone; trichoblastoma and histiocytoma (50, benign, not epithelial) together against carcinoma, and each alone; the 64-tile
rule; sensitivity and specificity; the model trained inside.

Recorded expectation: D **not met**. A classifier of benign tumors carried between the two human laboratories reached only 0.60 to 0.63.

## How each outcome is written

- Met: "the revised classifier also reduced false alarms on a benign epithelial tumor of canine skin"; the classifier stays
  exploratory for human oral tissue, because dogs can't confirm that.
- Not met: the figure is given in the results and the limitations, and the text says that the repair did not hold outside the material it was
  built on.
- Not informative: said so, with the figures.
- The abstract keeps its sentence that benign mimics are unsolved without local labels in every case.
