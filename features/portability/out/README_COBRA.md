# COBRA features: source and license

`store_cobra/` (UNI) and `store_cobra__phikon/` (Phikon-v2) hold encoder features of 280 of the 281 planned slides of the COBRA
collection (Radboud University Medical Center, Nijmegen; Geijs et al., Medical Image Analysis 2024). One control slide is an empty
image and has no features. The slide list is `features/portability/lists/cobra_slides.json`; it holds one sebaceous adenoma twice.

COBRA is published under CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/). These features and
`docs/portability/evidence/confirm_cobra_scores.npz` are derived from it and are shared under the same license: name the source,
non-commercial use only, share alike. Changes made: tissue tiles were read at two resolutions and turned into feature vectors; no
image is included. The terms of the two encoders apply as well.

Plan: `docs/portability/PLAN_COBRA.md`. Result: `docs/portability/evidence/confirm_cobra.json` (criterion not met).
