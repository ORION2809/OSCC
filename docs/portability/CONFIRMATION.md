# Confirmation on collections kept aside

Written 19 December 2026, 00:20, and committed **before** any result on the collections below was
computed. The git history shows the order: this file and `tools/portability/confirm_cptac.py` first,
the results after.

## Why

The nine held-out sets of `SCOREBOARD.md` were each held out from training, but the method's settings
were chosen while looking at them. The latest choice is an example: the physical scale. A result only
counts as confirmed on pictures that had no part in any choice. Two such collections exist.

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

## Results

To be filled in after the run; see the commit that follows this one.
