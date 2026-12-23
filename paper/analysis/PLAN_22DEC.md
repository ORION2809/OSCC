# Further analyses requested by the referee-style review: plan

Written 22 December 2026 before any of these figures was computed. All use the stored features of ORION2809/OSCC at commit 786540f; no dataset is
opened that was not scored before, so everything here is descriptive or a sensitivity analysis and none of it is a confirmation.

R1  Alexandria without patients seen in development. File case numbers are read as patients within class. The 100x test is rescored (same scores, no
    refit) on images whose case number does not occur among the 542 images used earlier, for normal and for OSCC separately. Whatever it gives is reported.
R2  Uncertainty of the pass criterion. Paired bootstrap by case (2,000) of method minus in-domain reference on every held-out question. "Shown to be
    within 0.03" is said only where the lower 95% limit is above -0.03.
R3  Uncertainty of the comparisons between methods. Mean difference over the 14 settings with an interval from resampling LABORATORIES (not settings),
    10,000 draws; exact sign-flip test over laboratory means. Comparisons: ensemble - pooled; full method - pooled; full method - ensemble;
    weighted - unweighted average; full method - T3A (no filter); full method - pooled with the same self-training.
R4  Spread of the operating point. 5th to 95th percentile of sensitivity and specificity over 1,000 draws of 10, 20 and 50 reference images.
R5  How many labelled images does the label-free method save? In-domain model (same recipe, all four encoder/resolution views averaged) trained on
    n = 10, 20, 40, 80, 160 labelled images of the target (half per class, 20 draws, cases of the evaluation fold never used for training), scored on
    the same held-out folds as the method. Reported: AUROC by n, and the smallest n whose mean reaches the method.
R6  Standard label-free performance estimators as predictors of AUROC over the test settings: average confidence, difference of confidences, average
    thresholded confidence (ATC, max-confidence and negative entropy), confidence-based expected AUROC, agreement between the two encoders' ensembles,
    SUMMA's estimated AUROC, MaNo. Source calibration on the pooled classifier by leave-one-source-out temperature scaling. Same mark as the original
    self-check (Spearman 0.7 or more, and every set below 0.90 in the lowest third), plus bootstrap intervals over laboratories.
R7  Adaptation methods applied to the ENSEMBLE as well as to the pooled classifier (test-time normalisation; T3A with 20, 100 and no filter), at the
    natural share and at 10%.
R8  A stronger in-domain reference: all four views instead of UNI at the better resolution.
R9  Selection of the anchored recipe by nesting: for each laboratory, the candidate the written rule would choose with that laboratory's sets removed,
    scored on them. Uses the stored candidate table (evidence/prevalence_dev.json).
R10 Calibration and decision curve: probability from the anchored mixture (posterior), calibration slope and intercept, Brier score and net benefit at
    thresholds 0.05 to 0.5 against treat-all / treat-none, on the held-out questions, at the natural share and 10%.

Added 22 December after R1 to R4, R6, R7, R9, R10 and the first four rows of R5 had been seen:
R11 The same labelled draws as R5, with the in-domain model's score averaged by rank with the label-free ensemble's score (weight one half, fixed
    beforehand). Question: is transfer still worth having once a laboratory has labelled 10 to 160 images?

Added 22 December, 16:37 IST, before either was computed (NDB-UFES has been scored before in other questions, so both are descriptive):
R12 Pre-cancer against carcinoma. NDB-UFES, leukoplakia WITH dysplasia against OSCC, at each of its two magnifications, teachers from other laboratories
    only, settings as frozen: combination, frozen self-training, anchored step (20 draws of 10 known images, once from leukoplakia without
    dysplasia and once from leukoplakia with dysplasia), against the in-domain model (UNI, better scale). Cases resampled (1,000). Share of
    dysplasia images called positive when ten leukoplakias without dysplasia set the threshold. Reported whatever it shows. An early setting gave 0.90 and 0.88.
R13 The margin. For every pre-specified test, the smallest loss margin that the point estimate would have met and the smallest that the lower 95%
    limit would have met; the verdict at margins 0.01, 0.02, 0.03, 0.05. No new scoring: read from Table 2 of the draft.

Added 22 December, 16:58 IST, before it was computed. Drawing the flow of images showed three selections that the draft did not state (OCDC patches less
than a quarter tumour left out, 137; TCGA slides chosen, one per patient, mouth and high share of tumour nuclei first; CPTAC slides without a mark for
tumour or normal left out, 209). All three were made before scoring, by rules in the code. They are now stated. The first can be tested:
R14 OCDC with the 137 patches of 1% to 25% tumour. Frozen method, teachers from other laboratories. The method is run on all 1,020 patches (they are
    all unlabeled to it). AUROC of (a) the 314 against the 569, (b) the 137 against the 569, (c) all 451 against the 569, slides resampled; share of the 137
    called positive at the threshold of ten reference patches (20 draws). Reported whatever it shows.

Added 22 December, 17:10 IST, before it was computed. The same check showed that the draft no longer says that TCGA, CPTAC and the Gdańsk catalog hold
squamous cell carcinomas of the whole head and neck (larynx and tonsil included), as the project's first manuscript did. It is restored.
R15 Tumors of the mouth alone, by the site rule already fixed in subgroups.py (Gdańsk: the same site names in its catalog). TCGA, CPTAC: patients with a
    mouth tumor, their carcinoma and normal slides. Gdańsk: carcinomas of the mouth against all non-neoplastic slides, and against those of the mouth
    alone; the same for benign tumors (all; mouth alone) where there are at least five cases a side. Label-free method, in-domain model, paired
    difference with interval, cases resampled (2,000). Same scores as in the paper, no refit. Stated against 0.03 for each.

Added 22 December, 22:50 IST, on the branch work/after-22-dec. Two fresh referee-style readings of the draft raised the points below. The readings had already
computed some figures (marked *), so for those the answer was known when this was written; everything else was not computed before. All of it is post hoc.
No method is refitted unless said, no new data set is opened, and every figure is reported whatever it shows.
R16 The ORCHID audit applied to every test set of this paper. How well do acquisition data alone separate the classes? Two classifiers that never see tissue:
    (a) image size only (width and height for photographs; for slides the scanned width and height in micrometers are tissue, so instead scanner, scale and source
    site where recorded); (b) (a) plus estimated scale and sharpness. Random forest (500 trees, at least 3 per leaf), five-fold by case, five repeats, AUROC.
    *SinaiU-OMP, normal against carcinoma: about 0.96 from size alone.
R17 SinaiU-OMP within its one shared image size (2048x1536: 6 normal, 118 benign, 31 carcinoma images). Label-free method and combination, scores as in the
    paper and with the method run on these images alone; in-domain model refitted within the size. Label budget of 10 and 20 for benign against carcinoma
    within the size. *The method falls from 0.867 to 0.788 on that size with scores as in the paper.
R18 Gdansk. (a) AUROC from the organ name alone, leaving cases out, for each question (*0.954 for benign tumors). (b) Within organ, and site-matched: only
    organs holding both classes, pairs within the same organ. (c) By slide and by case side by side, with the paired difference from the in-domain model.
R19 The comparison of methods split: the nine development settings and the five pre-specified test settings apart, laboratories resampled as in R3.
R20 False-positive share by diagnosis at one threshold, with sensitivity at the same threshold, for both ways of drawing the ten reference images: ten images
    of normal or non-neoplastic tissue; ten of all non-malignant images. SinaiU-OMP and Gdansk, label-free method, 1,000 draws. *73% and 74% in SinaiU-OMP
    for ameloblastoma and pleomorphic adenoma with normal references, against the 31% and 29% in the draft.
R21 The anchored step: share of runs in which no self-training took place, by share of carcinoma, for every set of the comparison and for TissueNet test B.
R22 Near-duplicate images (shared_content_*.json) removed from SinaiU-OMP and Alexandria: verdict with and without.
R23 The means over 14 settings recomputed with SinaiU-OMP as pre-specified instead of with resolution estimated per image.

Added 23 December, 02:35 IST, after the CATCH result had been read and before this was computed:
R24 The acquisition audit of R16 applied to the two planned tests on new slides, CATCH and TissueNet: AUROC from scan resolution alone, and from resolution with
    the scanned width and height (which also depend on the size of the specimen). Reported whatever it shows.
    Result: resolution alone 0.59 for trichoblastoma against carcinoma, because 49 of 50 carcinomas but only 35 of 50 trichoblastomas come from one of the two
    scanners. Added before it was computed: the figures of mark D on the slides of that scanner alone (35 against 49), scores refitted by the unchanged code of
    confirm_catch.py on all slides and only the evaluation restricted. The verdict of the single run stands in any case.

Added 23 December, 02:50 IST, before any image was fetched or looked at for it:
F1  A figure with histology. SinaiU-OMP only (data record CC BY 4.0; the Gdansk slides are CC BY-NC-SA and are not reproduced). Chosen by score and not by eye, from the
    run on all 291 images: for each of the five classes the image with the median label-free score (lower middle one if even), and the carcinoma with the lowest score.
    Central field of 400 um, at the resolution estimated for the image; the whole image if it is smaller. Each panel gives the diagnosis of the provider, the score as a percentile
    of all 291 images, and how often it was called carcinoma in the 1,000 draws of ten normal references. No panel is exchanged after viewing, unless a printed mark hides
    the tissue, which would be said.

Added 23 December, 03:00 IST, after a fresh cold reading of the rewritten draft, before any of these was computed. Known already (*): the 14-setting means move by at most 0.003 (R23).
All post hoc; every figure is reported whatever it shows.
R25 Is it this method, or any detector? Shares called carcinoma by diagnosis as in R20 (ten normal or non-neoplastic references, 1,000 draws) for: the ensemble, the pooled
    classifier, the pooled classifier with self-training, the in-domain model (out-of-fold scores), and models trained on ten labeled images (five carcinomas, five drawn from
    all non-malignant images; 40 draws, cases of the training and reference images left out of the scoring).
R26 SinaiU-OMP: do size and camera explain the false alarms? AUROC of image size alone for benign against normal; shares called carcinoma by diagnosis and image size, the six
    normal images of the shared size included.
R27 Intervals for the shares of Table 3 that include the sampling of cases: cases resampled within each diagnosis and ten references drawn anew, 2,000 times. Number of cases a diagnosis.
R28 The label-free statistics and estimators held against the AUROC of the full method, not only of the ensemble (17 settings; 10% prevalence as in R6).
R29 R19 with SinaiU-OMP in the version that was tested first, at its own prevalence and at 10%.

Added 23 December, 09:24 IST, after the author asked how the false alarms on benign tumors can be fixed. Checked first: no result file holds the revised benign-aware classifier
together with the 64-tile rule, nor the shares called carcinoma by diagnosis after any of the three repairs; only AUROCs were reported (benign-aware 0.93 to 0.94, 64 tiles 0.942,
ten labels added to the ensemble 0.919, on overlapping data). Nothing below was computed before this was committed. Exploratory: both collections have been scored many times and
the repairs were developed on them. Reported whichever way it falls.
R30 The repairs together. Gdansk (445 slides; benign teacher SinaiU-OMP) and SinaiU-OMP (291 images; benign teacher Gdansk), each run once on all its images, as in R20.
    Arms. A: label-free method as in the paper. B: A with the revised benign-aware classifier (round 3, two_judges). C: 64 tiles and their maximum, then self-training (Gdansk only;
    photomicrographs hold too few tiles). D: C with the revised benign-aware classifier, its judges also reading 64 tiles and their maximum (Gdansk only). **D in Gdansk and B in
    SinaiU-OMP are the combination under test.** Beside them, without a criterion: C and D anchored on the ten references; each of A to D averaged by rank with a model trained on
    ten labeled images (five carcinomas, five drawn from all non-malignant images; 40 draws); the in-domain model on the same tiles.
    Threshold: ten normal (SinaiU-OMP) or non-neoplastic (Gdansk) references, 1,000 draws, as in R20.
    Read-outs. Share called carcinoma by diagnosis, sensitivity, share of normal or non-neoplastic images called; AUROC for each question; the same shares at the threshold that
    calls 90% of carcinomas (needs labels; shows whether a change is more than a shift of the threshold). Paired differences from A with cases and references resampled (2,000).
    Called a repair only if, in both collections, the share of benign tumors called carcinoma falls and the interval excludes zero, sensitivity falls by no more than 5 points, and
    the share of normal or non-neoplastic images called rises by no more than 5 points. Otherwise the paper says which of these failed.
R31 Case numbers for a confirmation in human tissue from one department: exact binomial for the share of benign tumors called carcinoma (all, and by diagnosis) and for sensitivity,
    at the rates found in R30 and at worse ones; simulation from the scores of R30 for the AUROC difference. Power 0.8 and 0.9, two-sided 5%.

Added 23 December, 18:50 IST, after the six panels of F1 had been seen. No panel was exchanged. Changes to F1: no scale bar is drawn, because in panel F the nuclei are far too small for the
resolution assumed, so the bar would be wrong; the caption gives the reason. This led to one more look, post hoc and prompted by the picture:
R33 Was the lowest-scoring carcinoma read at the wrong resolution, and are missed carcinomas or false alarms in SinaiU-OMP explained by this? Resolution used in the test (one value per
    image size) against the value estimated image by image after it; share called carcinoma (1,000 draws, as R20) where the second is more than 1.5 times coarser, within 1.5, or finer.
