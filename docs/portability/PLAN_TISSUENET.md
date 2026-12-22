# Replacement for the HISTAI test: plan and marks, fixed before any image was opened

Written 22 December 2026, 12:03 IST. No TissueNet image, sample image or annotation has been opened. Only the public description, the label
table and the first rows of the file table (file names, sizes, stated scale) have been read, on data.gouv.fr.

## The collection

TissueNet open data set (Société Française de Pathologie; doi 10.60597/eaqa-k904; Open Licence 2.0 and CC BY 3.0).
Scanned slides of cervical biopsies from French hospitals, each given one of four classes by its most severe lesion and,
according to the providers, reviewed twice by expert pathologists: benign (normal or subnormal), low-grade lesion,
high-grade lesion, invasive squamous carcinoma. The part used is "diagnosed biopsies" (443 slides: 132 benign, 78 invasive).

**Only slides whose file name begins S11 are used.** The prefix is read here as the contributing hospital (an inference
from the names; the page does not say so). S11 has 321 slides: 101 benign, 176 precancerous, 44 invasive. S15 seems to
hold only invasive slides, so pooling sources would let a hospital's look stand in for the diagnosis.
Used: all 101 benign, all 44 invasive, and 60 of the 176 precancerous slides drawn at random (seed 20261222, sorted names).

Overlap: none of these slides was used in this project. The published lists of what the two encoders were trained on do
not name TissueNet; Phikon-v2 did see other cervical slides (TCGA, GTEx), without labels.

## What it can and cannot test

- Can: whether 64 tiles with the highest tile beats 16 tiles with the top 30% on untouched whole slides; whether the
  anchored step avoids the collapse of the frozen self-teaching step when carcinoma is rare.
- Cannot: the repair for benign tumors (there is none here), or anything about the mouth. This is squamous carcinoma of
  another organ. A failure could come from the organ as well as from the method, and a success does not show that the method
  works on oral slides. Patients are not identified, so slides are treated as independent and intervals may be too narrow.

## Fixed settings

Teachers, encoders, scales and code exactly as frozen for the Gdańsk and HISTAI analyses. Up to 64 tissue tiles a slide at
0.486 um per pixel, seeded by the slide's name; scale from the file, else from the collection's own file table. Slides with
fewer than three tissue tiles are left out and listed. Ten known slides are drawn from the benign slides; twenty drawings;
every figure is the mean over drawings on the slides not drawn. 1,000 resamples of slides. One run. Nothing is tuned.

## Marks

- **A. Whole-slide rule** (101 benign against 44 invasive). The agreement-weighted combination with 64 tiles and the highest
  tile has a higher AUROC than with 16 tiles and the top 30%, and the 95% interval of the difference excludes zero. If the
  16-tile figure is already 0.97 or more there is too little room: the result is then "no harm" (not more than 0.01 lower)
  or "harm", and A counts as not informative.
- **B. Rare carcinoma.** All 101 benign slides, and invasive slides drawn to a tenth of the pool (11), with 64 tiles and the
  highest tile. The anchored step has a higher AUROC than the frozen self-teaching step with an interval that excludes
  zero, and is not more than 0.01 below the combination without self-teaching.
- **C. The paper's own criterion** (101 against 44). The anchored version with 64 tiles is within 0.03 of a model trained
  inside this collection on the same tiles.

A and B are read separately, and both are reported whatever they show. Recorded expectation: A and B met, C not met.

Without a mark: A and B with the other tile setting; invasive against low-grade, against high-grade and against all
non-invasive slides; sensitivity and specificity with the threshold set by the ten known slides.

## How each outcome is written in the paper

- A met: "the denser sampling rule also held on slides of cervical biopsies"; never "confirmed for oral slides".
- B met: "the anchored step also held in a second organ when carcinoma was rare".
- Not met: the figure is given, and the repair stays exploratory with that failure named in the abstract.
- The benign-tumor repair stays exploratory in every case.
