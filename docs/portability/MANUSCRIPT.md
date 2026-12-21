# Label-free transfer of oral squamous cell carcinoma detection to unseen laboratories: development, pre-specified external validation and failure analysis

*Draft of 21 December 2026. Authors, affiliations, funding and competing interests: to be completed by the authors.
Square brackets with "N" (for example [N87]) point to the item of [`PAPER_NUMBERS.md`](PAPER_NUMBERS.md) that gives
the number and its result file; they are removed for submission. Supplementary material: [`SUPPLEMENT.md`](SUPPLEMENT.md).
What remains to be done before submission: [`MANUSCRIPT_TODO.md`](MANUSCRIPT_TODO.md).*

## Abstract

**Background.** Deep-learning models that detect oral squamous cell carcinoma (OSCC) in haematoxylin-and-eosin
images often fail outside their training dataset, and some reports of near-perfect external accuracy rest on flawed
benchmarks. We tested whether detection can be transferred to a laboratory that provides no labels.

**Methods.** Eleven public datasets were used. Images were tiled at two physical resolutions and embedded with two
frozen pathology foundation models. One classifier was trained per source
dataset, encoder and resolution; on a target dataset these were combined by an unsupervised spectral ensemble
followed by self-training, and ten target images known to be non-malignant set the decision threshold. For four
held-out datasets the analysis plan and a success criterion (area under the ROC curve, AUROC, within 0.03 of an
in-domain model) were fixed publicly before testing; each was tested once.

**Results.** Three benchmark artefacts emerged: class–camera confounding (image size alone gave 97.1% accuracy),
up to ten-fold differences in physical resolution, and a published external test set contained in its training
set. In leave-one-dataset-out validation AUROC was 0.84 to 1.00, on average
0.021 below in-domain models. On held-out datasets the criterion was met for carcinoma against normal tissue
(0.995, 0.975, 1.000, 0.971) and not met with benign tumours among the negatives (0.867, 0.841) or on whole
surgical slides (0.898). A single classifier trained on pooled source datasets averaged 0.913, the ensemble 0.932
and the full method 0.947; the best of six published adaptation methods reached 0.937. At 10% prevalence
self-training fell to 0.857 (ensemble 0.921); a variant anchored on the reference images did not (0.920). In
development, 64 tiles per whole slide scored by their maximum raised the whole-slide results from 0.84–0.88 to
0.94–0.96. No label-free statistic predicted target performance.

**Conclusions.** With matched physical resolution, OSCC detection against normal tissue transfers to unseen
laboratories without labels, within a few points of in-domain models. Benign tumours remain unsolved; the repairs
for low prevalence and for whole slides are development results awaiting confirmation.

## 1. Introduction

Cancers of the lip and oral cavity were estimated at 452,205 new cases and 194,108 deaths worldwide in 2024
[1]. Diagnosis rests on histopathological examination of haematoxylin-and-eosin (H&E) sections.
Deep-learning classifiers that separate oral squamous cell carcinoma (OSCC) from normal mucosa in such images
report accuracies near 1.0 on internal test sets, and a classifier of this kind could serve a pathology laboratory
as a triage or second-reader aid, provided its accuracy holds in that laboratory.

Two observations undermine that proviso. First, performance does not transfer. In studies published in 2026,
models with an AUROC of 0.95 on the most widely used public dataset fell to 0.50 to 0.58 on a second one
[2]; nine encoder configurations that scored 0.95 to 0.99 internally scored 0.34 to 0.72 when one oral dataset
was held out [3]; a model scored 0.857 on images from its authors' own hospital against 0.980 internally
[4]; and another scored 0.71 on a Brazilian dataset until part of the network was fine-tuned on 400 of that
dataset's images, which gave 0.93 [5]. Second, the benchmarks are fragile: the most widely used dataset has no
patient identifiers and contains images filed under both labels [2], a popular re-upload of it appears to mix
the originals with augmented copies [6], and site-specific signatures are known to let a model recognise
the source of a slide instead of the disease [7].

A laboratory is therefore left to trust accuracy measured elsewhere, or to label its own images and retrain.
Unsupervised ensemble learning offers a third route. The spectral meta-learner ranks and weights binary
classifiers from their mutual agreement on unlabelled data, assuming conditionally independent errors [8].
It has been used to combine one classifier per subject on a new subject's unlabelled brain-signal recordings
[9] and within a calibration method for the same setting that also queries a few labels [10]. We found
no application to pathology.

This study had four objectives: (i) to identify dataset artefacts that explain reported failures and successes of
cross-dataset OSCC detection; (ii) to develop a label-free transfer method built on dataset-specific classifiers
and to validate it externally with the analysis plan and success criterion fixed before testing; (iii) to
characterise its failure modes; and (iv) to test whether its performance in a new laboratory can be estimated
without labels. The intended users are pathology laboratories and researchers assessing an OSCC detection aid on
their own images; the model output is a per-image score for research use, not a diagnosis.

## 2. Methods

### 2.1 Study design

This is a retrospective model development and external validation study on publicly available, de-identified
image datasets. It is reported following TRIPOD+AI [11]; the completed checklist is in the Supplement
(section S3). No new patient data were collected. Sample sizes were fixed by the datasets available; no sample
size calculation was made.

### 2.2 Datasets, eligibility and reference standard

Table 1 lists the eleven datasets and their roles. The positive class was OSCC of any grade. The negative class
was what each dataset offers beside carcinoma: normal mucosa, oral submucous fibrosis (OSMF), leukoplakia without
dysplasia, tumour-free tissue of the same slides, non-neoplastic lesions, or benign tumours, as stated per row.
All H&E images of those classes were eligible. Excluded were duplicate images and images filed under both labels
in the Rahman dataset (30 of 1,224), images whose physical resolution could not be estimated (9 of 300 in
SinaiU-OMP), malignancies other than squamous cell carcinoma in the Gdańsk catalogue (analysed descriptively
only), and, to bound computation, all but 20 randomly drawn images per patient in ORCHID.

The reference standard was the histopathological diagnosis recorded by each dataset's providers: per patient or
case in Rahman, ORCHID, NDB-UFES, Alexandria, SinaiU-OMP and the Gdańsk catalogue; per slide (tumour or normal
tissue sample) in TCGA and CPTAC; and per patch in OCDC, where a patch was positive if at least a quarter of it
lay inside the providers' tumour annotation and negative if it came from the annotated tumour-free regions of the
same slides. Where the label is assigned per patient or case, it does not guarantee that carcinoma is visible in
every image (section 4). Age and sex are published per patient or case for TCGA, CPTAC and the Gdańsk catalogue
only; for these three, performance was also computed by sex and by age below or from 60 years, a descriptive
analysis added after the tests (Supplement, S2.11). No other demographic or clinical characteristic was analysed.

**Table 1. Datasets.** WSI: whole-slide image.

| Dataset | Origin | Material | Negative / positive images used | Role |
|---|---|---|---|---|
| Rahman et al. [12] | India (Assam) | Photomicrographs at 100× and 400×, one microscope and camera; 1,224 images of 230 patients | 100×: 85 / 436; 400×: 190 / 483 | Source (two sets); leave-one-dataset-out |
| ORCHID [13] | India | Photomicrographs in four image sizes; normal, OSMF, OSCC in three grades | Test: normal 280, OSMF 579, OSCC 1,964. Source: its 1280×960 images only | Source (one camera); leave-one-dataset-out |
| TCGA-HNSC [14] | Mostly USA; 24 hospitals | Frozen-section WSIs | 35 normal / 170 tumour WSIs of 195 patients | Source; leave-one-dataset-out |
| NDB-UFES [15] | Brazil (Vitória) | Photomicrographs at two unlabelled magnifications; version with 237 images of 69 patients | Leukoplakia without dysplasia against OSCC: fine 28 / 46, coarse 29 / 45 | Source (two sets); leave-one-dataset-out |
| OCDC [16] | Brazil (Uberlândia) | 1,020 patches of 640 pixels from 15 WSIs by its description, with tumour annotations | 569 tumour-free / 314 tumour patches of the same slides (seven slide identifiers) | Source; leave-one-dataset-out |
| Alexandria [17] | Egypt | Photomicrographs at 100× and 400×; 1,778 files (described as 1,714 images of 115 cases) | Used before the confirmation: 480 normal (28 cases) and 62 OSCC (4 cases) at 400×. Held out: 100× 424 / 421 (102 cases); 400× 391 further OSCC images | Source (the subset used earlier); held-out external test (the remainder) |
| CPTAC-HNSCC [18] | USA and eastern Europe | WSIs | 69 normal / 111 tumour WSIs of 110 patients | Held-out external test |
| SinaiU-OMP [19] | Egypt (Sinai) | Photomicrographs at mixed magnifications, one image per case | 71 normal, 96 OSCC, 124 benign lesions (odontogenic keratocyst, ameloblastoma, pleomorphic adenoma) | Held-out external test; later a source for the auxiliary classifier |
| Gdańsk slide catalogue [20] | Poland | WSIs of surgical specimens: mouth, throat, larynx, salivary gland, jaw | By a rule fixed on the catalogue text: 151 squamous cell carcinoma (37 cases), 168 benign tumours (88), 126 non-neoplastic lesions (59) | Held-out external test; later a source for the auxiliary classifier |
| DOLCHID [21] | China (Wuhan) | Photomicrographs of jaw cysts and ameloblastoma, one per patient; no carcinoma | 262 | Evaluated as an additional source; not retained |
| Multi-OSCC [22] | China | Photomicrographs at three magnifications | 12 patients | Resolution audit only |

The Rahman dataset has no patient identifiers. Its files are numbered in acquisition order and consecutive files
are fields of the same slide (mean feature similarity 0.45 and 0.58 for adjacent numbers at the two
magnifications, against 0.005 and 0.023 for random pairs), so in-domain models for it were validated by holding
out contiguous fifths of the numbering [N32, N33, N300]. No image file is shared between any two datasets (SHA-256
of every file). Counts of images, of patients, cases or slides, and of tiles per image are given in items N287 to
N299.

### 2.3 Image preparation and feature extraction

Every image was resampled to two physical resolutions, about 0.40 and 0.57 µm per pixel, and divided into
224-pixel tiles. Tiles with less than half tissue were discarded and at most 16 tiles per image were kept at each
resolution. WSIs were not downloaded: 8 (TCGA, CPTAC) or 16 (Gdańsk) tissue tiles per slide were read remotely at
random positions. The resolution of WSIs was taken from the files. For photomicrographs it was estimated from the
images, either from nuclear size or by a nearest-neighbour lookup of encoder features in a bank of tiles of known
resolution (Supplement, S1.5). Tiles were embedded with two frozen foundation models, UNI [23] and Phikon-v2
[24], using the class-token feature. Both are vision transformers pre-trained without labels: UNI on about
100 million tiles of 100,426 slides from two Boston hospitals and GTEx, with TCGA and CPTAC deliberately excluded;
Phikon-v2 on about 460 million tiles of public slides that include TCGA and CPTAC (section 4).

### 2.4 Model

Figure 1 outlines the method; the formal specification, all hyperparameters and software versions are in the
Supplement (S1).

*Base classifiers.* For every source dataset, encoder and resolution, a tile-level L2-regularised logistic
regression (C = 0.01) was trained on that dataset alone with classes weighted equally. Training ran for four
rounds; after the first, only the 30% of tiles of each positive image with the highest current score were kept
as positive tiles, in the manner of multiple-instance learning. The image-level score is the mean of the highest
30% of its tile scores. Eight source sets, two encoders and two resolutions give 32 base classifiers; classifiers
from the same source as the test dataset were excluded.

*Unsupervised ensemble.* On the target dataset, each base classifier's image scores were converted to ranks.
Weights were obtained from the covariance matrix of the ranked scores with the spectral meta-learner: under
conditionally independent errors the off-diagonal part of that matrix is approximately rank one and its leading
eigenvector increases with each classifier's balanced accuracy [8]. No target label is used.

*Self-training.* A two-component Gaussian mixture was fitted to the ensemble score. Images with posterior
probability of at least 0.9 for either component served as pseudo-labelled examples for a logistic regression
(C = 0.01) on the target dataset's own features (tile means standardised within the target, both encoders and
resolutions concatenated). If either group held fewer than eight images, the top and bottom deciles of the score
were used instead. Predictions were cross-fitted in five patient-grouped folds, averaged by rank with the previous
score, and the step was repeated once.

*Decision threshold.* Ten target images known to be non-malignant ("reference images") set the threshold at their
mean score plus 1.2816 standard deviations, corresponding to an expected specificity of about 0.9. Sensitivity and
specificity are means over 200 random draws of the reference images, evaluated on the remaining images.

*Anchored self-training.* Developed after the low-prevalence failure was found (section 3.7). The non-malignant
component is not fitted but fixed by the mean and standard deviation of the reference images, with a Student-t
predictive distribution to allow for a sample of ten; only the proportion, mean and spread of the malignant
component are estimated. The reference images are used as negative examples, there is no decile fallback, and the
weight of the target-specific classifier is 0.5·n/(n + 25), where n is the number of images pseudo-labelled
positive.

*Benign-aware auxiliary classifier.* Developed after the benign-tumour failure was found (section 3.4). A second
score is produced by classifiers trained on a dataset that contains benign tumours as negatives (never the test
dataset). Images confidently positive by both scores are pseudo-labelled positive, images confidently negative by
either are pseudo-labelled negative, and the target-specific classifier is fitted as above and averaged with the
minimum of the two scores. In the revised recipe the second score is the mean of a classifier trained on the
benign-containing dataset alone and one trained on all source datasets together with the benign-containing ones.

### 2.5 Evaluation

*Leave-one-dataset-out validation.* Each of nine test sets was scored with all classifiers from its own source
excluded.

*In-domain reference.* For every test dataset, a model of the same recipe was trained within it under
patient-grouped (or case-grouped) five-fold cross-validation, at the better of the two resolutions, with UNI
features. It estimates what a laboratory could reach by labelling its own images and defines the success
criterion.

*Held-out external validation.* Four datasets were held out of all development and tested once each under the
criterion that the method's AUROC be within 0.03 of the in-domain reference.

*Metrics and uncertainty.* The primary metric was AUROC. Sensitivity and specificity were computed at the
threshold defined above, and positive and negative predictive values were derived for stated prevalences.
Intervals are 95% bootstrap intervals with patients, cases or, where no identifier exists, images resampled;
differences between two methods on the same images were resampled jointly. Calibration was not assessed because
the output is a rank-based score.

*Component and stress analyses.* The contribution of each component was measured on 14 test settings, against a
single classifier trained on all source datasets pooled. Sensitivity to prevalence was measured by subsampling the
positive images of each dataset to a half, a quarter, a tenth, a twentieth and a fiftieth of the pool while
keeping every negative image. Three label-free statistics of the base classifiers' scores were tested as
predictors of the achieved AUROC, with the criterion fixed beforehand (Supplement, S2.7).

*Comparison with published adaptation methods.* Six published methods for adapting a classifier to an unlabelled
target dataset were applied to the pooled classifier on the same features, test settings and images: test-time
normalisation (AdaBN) [25], correlation alignment (CORAL) [26], test-time classifier adjustment (T3A)
[27], entropy minimisation (Tent) [28], source hypothesis transfer (SHOT) [29] and
domain-adversarial training (DANN) [30]. Their settings were taken from the original publications and the
authors' code and recorded before the comparison was run; without target labels none of them can be tuned. As for
the method under study, only parameters downstream of the frozen encoders were adapted (Supplement, S1.9).

*Sampling of whole-slide images.* After the held-out test on the Gdańsk catalogue, up to 64 tiles were extracted
from each of its WSIs, and three numbers of tiles (16, 32, 64) were crossed with four summaries of a base
classifier's tile scores (mean of the top 30%, mean of the top 10%, mean of the top five, maximum). The selection
rule was recorded before any result with more than 16 tiles was computed: the pair with the highest mean AUROC of
the ensemble by WSI over the three Gdańsk questions, provided that it lost no more than 0.01 by case on any
question and gained at least 0.01 on average. This is a development analysis on a dataset already tested.

### 2.6 Pre-specification

The nine leave-one-dataset-out sets were held out of training, but settings were chosen with their results in
view; they are development results. For each of the four held-out datasets, the settings of section 2.4, the
questions, the primary question and the success criterion were written into a protocol file in the project's
public repository and pushed before the dataset was scored; the commit history documents the order (Supplement,
S1.8). Analyses added after a test are labelled post hoc and do not count towards the criterion. The same
procedure was applied to the auxiliary classifier, whose recipe was fixed on SinaiU-OMP before a single test on
the Gdańsk catalogue, and to its revised recipe, tested once on the three held-out datasets without benign tumours
against a pre-stated tolerance of 0.01. The study was not registered; we describe it as pre-specified with a
publicly dated record.

## 3. Results

### 3.1 Dataset artefacts behind reported failures and successes

*Class–camera confounding in ORCHID.* Among its 14,705 images, every normal and OSMF image is 1280×960 or
2048×1536 pixels, no carcinoma image is 2048×1536, and every 2592×1944 or 2880×2048 image is carcinoma. A rule
that uses image size alone separates normal from carcinoma with 97.1% accuracy (88.6% balanced accuracy). The
dataset's descriptor names one imaging system and its preprint two; neither states which classes were acquired on
which [13]. Only the 1280×960 images cover all classes, with three normal patients. A model trained on the
other image sizes, where class and camera coincide, and tested on the 1280×960 images scored 0.72 to 0.78, against
0.93 to 0.94 for a model trained on that camera alone. An external model is affected as well: at a finer tile
resolution, a Rahman-trained score for normal tissue was 2.7 standard deviations higher on one ORCHID camera than
on another, and a model scoring 0.91 on the 1280×960 images scored 0.43 on all images. All training from ORCHID in
this study therefore uses its 1280×960 images only [N1–N7, N276–N281].

*Physical resolution.* The Rahman dataset contains the same slides at 100× and 400× on one microscope, so
transfer between its magnifications isolates resolution. With whole images resized to the encoder input, as in
most published pipelines, a model scoring 0.97 to 0.99 within one magnification scored 0.70 [0.64–0.77] and 0.72
[0.67–0.76] on the other; with both resampled to one physical resolution and tiled, 0.86 [0.82–0.89] and 0.88
[0.84–0.91]. Between datasets, a model trained on whole Rahman images scored 0.50 and 0.51 on ORCHID's 1280×960
images, and the model trained on its 100× images scored 0.87 [0.74–0.95] once both datasets were brought to the
same resolution. Resolution is not the only factor: the model trained on the 400× images of the same slides
reached 0.68 [0.53–0.83] at that resolution, consistent with differences in which fields each dataset
photographed [N8–N19].

*An external test set contained in its training set.* One 2026 study reports AUROC 0.9992 on an "independent
external validation cohort" of 528 images, the 100× subset of the Rahman dataset (Mendeley Data `ftmp4cvtmb`),
after training and five-fold validation on a public set of 5,192 images (Kaggle `mangalmanan/oscc-normal`)
[31]. According to the checksums stored in the two archives, all 1,224 files of the Rahman repository are
present in that set under the same names, with identical size and CRC-32; its remaining 3,968 files are named
`aug_*`. Every image of the external cohort was therefore among the training images. The paper does not mention
augmentation or overlap; an earlier report had noted that a re-upload of the Rahman dataset with the same counts
appears to consist of the originals and augmented copies [6] [N30, N31].

### 3.2 Leave-one-dataset-out validation

The method's AUROC ranged from 0.84 to 1.00 over the nine test sets (Table 2; Figure 2, upper block). In-domain
models scored 0.83 to 1.00; the difference ranged from 0.009 in the method's favour (Rahman 400×) to 0.056
against it (ORCHID, normal against carcinoma), with a mean of 0.021. ORCHID's labels are assigned per patient:
aggregated by patient on its 1280×960 images, the same scores gave 0.978 [0.934–1.000] against 0.991 in-domain
[N34–N85].

**Table 2. Leave-one-dataset-out validation. AUROC [95% interval]; sensitivity and specificity at the
ten-reference-image threshold.**

| Test set | Negative / positive | Method, no target label | In-domain reference | Sensitivity / specificity |
|---|---|---|---|---|
| TCGA frozen-section WSIs | 35 / 170 | 0.977 [0.952–0.994] | 0.999 | 0.94 / 0.86 |
| OCDC | 569 / 314 | 0.972 [0.933–0.992] | 0.986 | 0.93 / 0.86 |
| NDB-UFES, fine | 28 / 46 | 0.959 [0.915–0.990] | 0.958 | 0.90 / 0.87 |
| NDB-UFES, coarse | 29 / 45 | 0.939 [0.891–0.987] | 0.971 | 0.88 / 0.87 |
| Alexandria 400× (subset used in development) | 480 / 62 | 1.000 [1.000–1.000] | 1.000 | 0.99 / 0.86 |
| ORCHID, OSMF against carcinoma | 579 / 1,964 | 0.924 [0.892–0.956] | 0.968 | 0.80 / 0.86 |
| ORCHID, normal against carcinoma | 280 / 1,964 | 0.899 [0.858–0.931] | 0.955 | 0.78 / 0.85 |
| Rahman 100× | 85 / 436 | 0.893 [0.863–0.924] | 0.928 | 0.77 / 0.85 |
| Rahman 400× | 190 / 483 | 0.841 [0.810–0.868] | 0.832 | 0.66 / 0.84 |

### 3.3 Held-out external validation

For carcinoma against normal tissue the success criterion was met on all three datasets that pose that question:
CPTAC, Alexandria (both subsets) and SinaiU-OMP (Table 3; Figure 2, lower block). Two margins were narrow:
Alexandria 100× by 0.007 and SinaiU-OMP by 0.001. The criterion was not met on the secondary question of
SinaiU-OMP, in which three benign lesions are among the negatives, nor on any of the three questions of the Gdańsk
catalogue, including its primary one [N86–N157].

**Table 3. Held-out external validation: analysis plan and success criterion fixed before testing; each dataset
tested once. AUROC [95% interval].**

| Dataset and question | Negative / positive | Method, no target label | In-domain reference | Sensitivity / specificity | Within 0.03 |
|---|---|---|---|---|---|
| CPTAC, normal against tumour WSIs (primary) | 69 / 111 | 0.995 [0.988–1.000] | 1.000 | 0.98 / 0.86 | yes |
| Alexandria 100×, normal against OSCC (primary) | 424 / 421 | 0.975 [0.950–0.993] | 0.998 | 0.92 / 0.86 | yes |
| Alexandria 400×, unseen OSCC images against its normal images | 480 / 391 | 1.000 [1.000–1.000] | 1.000 | 1.00 / 0.85 | yes |
| SinaiU-OMP, normal against OSCC (primary) | 71 / 96 | 0.971 [0.950–0.990] | 1.000 | 0.92 / 0.85 | yes |
| SinaiU-OMP, normal and benign lesions against OSCC | 195 / 96 | 0.867 [0.818–0.909] | 0.999 | 0.62 / 0.86 | **no** |
| Gdańsk, non-neoplastic WSIs against carcinoma (primary) | 126 / 151 | 0.898 [0.845–0.945] | 0.973 | 0.76 / 0.85 | **no** |
| Gdańsk, benign tumours against carcinoma | 168 / 151 | 0.841 [0.770–0.898] | 0.990 | 0.59 / 0.83 | **no** |
| Gdańsk, all non-malignant WSIs against carcinoma | 294 / 151 | 0.855 [0.799–0.902] | 0.989 | 0.63 / 0.84 | **no** |

Post hoc analyses help to interpret these results. On CPTAC, base classifiers trained only on photomicrographs
from India, Brazil and Egypt (no TCGA, no OCDC) reached 0.976 [0.959–0.992] on its WSIs, and by tumour site the
method scored 0.985 [0.959–0.999] for oral cavity and 1.000 for larynx. On Alexandria 100×, the coarsest material
in the study at about 1.0 µm per pixel, the single-encoder, single-resolution setting used before the final
setting was fixed scored 0.926 and would have failed. SinaiU-OMP mixes magnifications within one image size; with
resolution estimated per image instead of per image size, its primary question scored 0.990 and its secondary one
0.881. The Gdańsk material consists of whole surgical specimens whose diagnosis belongs to the case, and 79 of its
151 carcinoma WSIs come from seven laryngeal cases; aggregated by case, the primary question scored 0.954 against
0.969 in-domain, while benign tumours against carcinoma remained at 0.896 against 0.994 [N91–N94, N101, N123–N136,
N166–N171].

By sex and by age group the AUROC stayed between 0.972 and 1.000 in TCGA and in CPTAC. In the Gdańsk catalogue,
by case, it was 0.978 [0.938–1.000] in men and 0.852 [0.663–0.983] in women, who contributed seven of the 37
carcinoma cases, and 0.960 and 0.957 below and from 60 years (Tables S12 and S13) [N365–N390]. TCGA, like CPTAC,
covers the whole head and neck: restricted to patients with a tumour of the oral cavity its AUROC was 0.967
[0.932–0.994], against 0.977 for all its patients (Table S14) [N367, N391–N396].

### 3.4 Benign tumours

No source dataset contains a benign tumour, and the method does not separate carcinoma from one. In the Gdańsk
catalogue, benign odontogenic and jaw tumours scored 0.673 [0.457–0.869] against carcinoma and 36% were called
positive at the reference threshold; benign salivary gland tumours scored 0.856 with 16% called positive;
papillomas (0.984) and cysts (0.953) were unaffected. In SinaiU-OMP, 31% of ameloblastoma images and 29% of
pleomorphic adenoma images were called positive, against fewer than 1% of normal images [N159–N165, N282–N285].

The benign-aware auxiliary classifier closed part of the gap (Figure 3). With its recipe fixed on SinaiU-OMP and
tested once on the Gdańsk catalogue, with SinaiU-OMP as its only benign-containing source, benign tumours against
carcinoma rose from 0.841 to 0.945 [0.914–0.974], a gain of 0.104 [0.059 to 0.158], and sensitivity at the
reference threshold from 0.59 to 0.84. In the same test the primary question fell from 0.898 to 0.846 (difference
−0.052 [−0.102 to −0.005]); the recipe failed its pre-stated safety condition and was not adopted. By lesion type,
the gain was on benign tumours (jaw tumours 0.64 to 0.89, salivary tumours 0.84 to 0.94) and the loss on inflamed
tonsil and pharynx (0.91 to 0.80) [N172–N191].

A revised recipe was then selected by a rule written beforehand, on both benign-containing datasets and the nine
sets of Table 2. In development it scored 0.939 and 0.930 on the benign questions of SinaiU-OMP and Gdańsk, with
0.989 and 0.889 on their questions without benign tumours. Tested once on the three held-out datasets without
benign tumours, it preserved their results (CPTAC 0.995 to 0.995, Alexandria 100× 0.975 to 0.989, Alexandria 400×
1.000 to 1.000), within the pre-stated tolerance. Its benign-tumour results derive from development on the only
two public datasets that pair benign tumours with carcinoma and are unconfirmed. A classifier trained to recognise
benign tumours as such did not transfer between the two datasets (0.63 and 0.60) [N192–N205].

### 3.5 Sampling of whole-slide images

The Gdańsk catalogue is the only dataset of whole surgical specimens, and the pre-specified method failed on it by
WSI (Table 3). Sixteen tiles at random tissue positions need not contain the tumour, and the mean of the top 30%
of tile scores dilutes a small focus further as tiles are added. Among twelve combinations of the number of tiles
and the summary of their scores, the rule fixed beforehand selected 64 tiles summarised by their maximum (Figure 4;
Table S16). The ensemble's AUROC by WSI rose from 0.842 to 0.930 for non-neoplastic WSIs against carcinoma, from 0.831
to 0.926 for benign tumours and from 0.837 to 0.927 for all non-malignant WSIs. With anchored self-training it
reached 0.963, 0.942 and 0.939, and sensitivity at the reference threshold rose from 0.74 to 0.90, from 0.64 to
0.84 and from 0.65 to 0.84, at specificities of 0.86 to 0.87 (Table S17) [N444–N476].

An in-domain reference given the same tiles and summary improved as well, to 0.989, 0.988 and 0.992 by WSI, and
the method stayed below it: on the primary question by 0.026 [0.010–0.043] by WSI and 0.032 [0.005–0.070] by
case, for benign tumours by 0.038 [0.015–0.072] by case (0.089 with 16 tiles) and for all non-malignant WSIs by
0.048 [0.020–0.085]. With carcinoma subsampled to 10% of the WSIs, the selected setting kept its advantage for the
ensemble and for anchored self-training (0.886 to 0.900, against 0.793 to 0.801 with the tested setting), while
the original self-training step collapsed under both (Table S19). On 48 frozen-section WSI files of TCGA, where
the original setting already sufficed, the selected one changed the AUROC by 0.010 at most (Table S18). These are
development results: the catalogue had been tested before, and the selected pair is the best of twelve on the same
WSIs. It is applied once, unchanged, in the planned further validation (section 3.11) [N453–N478, N481–N486].

### 3.6 Contribution of the components and comparison with published adaptation methods

Over 14 test settings (Figure 5), single base classifiers averaged 0.833, from 0.601 for the worst to 0.951 for
the best, which cannot be identified without labels. Their unweighted average reached 0.925, the spectral ensemble
0.932 and self-training 0.947. A single classifier trained on all source datasets pooled reached 0.913 (0.909 with
per-dataset feature standardisation). The ensemble was thus 0.018 above the pooled classifier on average; by
dataset the difference ranged from −0.018 (NDB-UFES fine) to +0.109 (ORCHID), and on WSIs (TCGA, CPTAC, Gdańsk)
the pooled classifier was as good or slightly better. Given the same self-training step, the pooled classifier
reached 0.934 (0.935 with anchored self-training), 0.012 to 0.013 below the ensemble-based method. Most of the
accuracy therefore comes from averaging dataset-specific classifiers (+0.092 over a single classifier); spectral
weighting adds little on average (+0.006) and self-training 0.016. Estimating the ensemble weights from ten
unlabelled target images instead of all changed the ensemble's AUROC by 0.001 on average and by at most 0.021 in 19
of 20 draws [N206–N233, N322–N326].

A second resolution and a second encoder also added little on average over the nine sets of Table 2: 0.921 with
UNI at one resolution, 0.930 with UNI at both, 0.917 with Phikon-v2 at both, and 0.934 with both encoders at both
resolutions (differences by set from −0.005 to +0.029); the choice mattered for the coarsest held-out set
(section 3.3) [N316–N321]. Approaches that did not improve transfer, including colour normalisation and a
zero-shot vision-language model (0.67 to 0.87), are listed in the Supplement (S2.5, S2.6) [N345].

Published adaptation methods, applied to the pooled classifier with their published settings, did not improve on
the method at both prevalences (Table S15). At the datasets' own prevalence, test-time normalisation and Tent left
the pooled classifier's mean AUROC essentially unchanged (0.909 to 0.912, against 0.913), DANN raised it to 0.919,
CORAL lowered it to 0.863 and SHOT to 0.806 (0.766 with the lower of its two published learning rates, tried
afterwards), inverting the ranking in one test setting. T3A raised it to 0.917,
0.929 or 0.937 as its filter was relaxed (20 supports per class, 100, none); the last is 0.010 below the method
(0.947) and exceeded it in four of the 14 settings. With carcinoma subsampled to 10%, T3A without a filter fell to
0.891, below the unadapted classifier (0.909), whereas with 20 supports it reached 0.921, level with the ensemble
(0.921) and with anchored self-training (0.920). No published setting was best in both conditions. Chosen as its
publication prescribes, on labelled data other than the target (here the test settings of the other
laboratories), T3A's filter would be none for all 14 targets: 0.937 at the datasets' own prevalence and 0.891 at
10%, where it was 0.028 below anchored self-training on average, by up to 0.18 in single settings, while exceeding
it by up to 0.05 in others. Anchored self-training, with one setting, was first or level in both conditions
[N397–N443, N479, N480, N487–N489].

### 3.7 Low prevalence

In all results above, carcinoma made up between a tenth and nine tenths of each dataset. With positives subsampled
(Figure 6), the ensemble was unaffected (mean AUROC 0.932 at the datasets' own prevalence, 0.923 at a tenth, 0.944
at a fiftieth), whereas self-training fell to 0.855 at a tenth and 0.862 at a fiftieth, and further in single
datasets (CPTAC 0.994 to 0.823 at a tenth; SinaiU-OMP 0.989 to 0.798; Gdańsk 0.898 to 0.563). With no malignant
mode for the mixture to find, the step pseudo-labels the highest-scoring negatives as positive [N234–N257].

Among six candidate repairs compared under a rule written beforehand, anchored self-training was selected. It
retained the gain of self-training where carcinoma is common (0.947) and matched the ensemble where it is rare
(0.922 at a tenth, 0.942 at a fiftieth); its largest loss against the ensemble in any dataset and prevalence was
0.009, against 0.281 for the original step. This is a development result on datasets already scored. Applied to
the auxiliary-classifier recipe, anchoring held the benign questions at 0.83 to 0.92 at a tenth and a twentieth,
where the unanchored recipe fell to 0.72 to 0.82, at the cost of part of its gain at the datasets' own prevalence
(SinaiU-OMP 0.940 to 0.916; Gdańsk 0.929 to 0.899) [N234–N248, N258–N265].

### 3.8 Label-free estimation of performance

Three label-free statistics of the base classifiers' scores on a target dataset were tested as predictors of the
AUROC achieved there: the mean pairwise correlation between classifiers, the share of variance of their leading
common component, and the separation of the two components of a mixture fitted to the ensemble score. Over 17
test settings their rank correlations with AUROC were +0.40, +0.24 and +0.48; none met the pre-stated criterion,
and all three varied more with prevalence than with accuracy. A feature-space distance from the source tiles,
tested earlier, did not single out benign tumours either (0.47 against carcinoma images). The method therefore
gives no warning where it fails [N266–N271, N286].

### 3.9 Operating point and the role of the reference images

At the reference threshold, specificity was close to its design value (0.83 to 0.87 in Tables 2 and 3) and
sensitivity ranged from 0.59 to 1.00. Predictive values follow from these and from prevalence (Table 4): at a
prevalence of 10%, a positive call corresponded to carcinoma in 33% to 44% of cases and a negative call excluded
it in 95% to 99.8% [N340–N344].

**Table 4. Predictive values implied by the sensitivity and specificity of the held-out tests, at three assumed
prevalences.** PPV: positive predictive value; NPV: negative predictive value.

| Held-out test (sensitivity / specificity) | PPV / NPV at 5% | PPV / NPV at 10% | PPV / NPV at 30% |
|---|---|---|---|
| CPTAC, normal against tumour (0.98 / 0.86) | 0.27 / 0.999 | 0.44 / 0.998 | 0.75 / 0.991 |
| Alexandria 100×, normal against OSCC (0.92 / 0.86) | 0.26 / 0.995 | 0.42 / 0.990 | 0.74 / 0.962 |
| SinaiU-OMP, normal against OSCC (0.92 / 0.85) | 0.25 / 0.995 | 0.41 / 0.989 | 0.73 / 0.959 |
| Gdańsk, non-neoplastic against carcinoma (0.76 / 0.85) | 0.21 / 0.986 | 0.36 / 0.970 | 0.69 / 0.893 |
| SinaiU-OMP, normal and benign against OSCC (0.62 / 0.86) | 0.19 / 0.978 | 0.33 / 0.954 | 0.66 / 0.842 |

The composition of the reference images determines what the threshold means. In SinaiU-OMP, processed from the
original image files with the software tool of section 3.10, ten normal reference images gave sensitivity 0.97
and specificity 0.92 (anchored score) when the folder held only normal and OSCC images. With the benign lesions added and the same
ten normal reference images, sensitivity remained 0.97 but specificity fell to 0.49, with 61% to 82% of each
benign lesion type called positive. With ten reference images drawn from all negatives (six normal, four benign),
specificity was 0.94 and sensitivity 0.44. The reference images move the threshold; they do not repair the
separation of carcinoma from benign tumours [N301–N315].

### 3.10 Software

The method is released as a command-line tool that takes a folder of images or WSI files and a list of ten or more
reference images, estimates the resolution if it is not given, and writes the ensemble score, the original
method's score, the anchored score and a positive call for every image. On the stored CPTAC features its output
equals the pre-specified method's score for every slide (maximum difference 0). Run on the original SinaiU-OMP
image files it reproduced the stored results (0.990 for normal against OSCC; 0.881 with benign lesions), and 0.989
and 0.889 when it estimated every image's resolution itself. Run on 48 TCGA frozen-section WSI files stored
locally, with all TCGA classifiers excluded, it gave 0.977, the value obtained in leave-one-dataset-out validation.
The whole-slide setting of section 3.5 is available as an option and is not the default [N272–N275, N301–N309,
N327–N336, N359–N362].

### 3.11 Planned further validation

One further public dataset, HISTAI [32], contains WSIs of mouth, throat and salivary gland lesions with
diagnoses in its case list: by a rule fixed on that text alone, 15 carcinoma, 40 benign-tumour and 244
non-neoplastic cases. Access to its slides was requested on 19 December 2026 and had not been granted at the time
of writing. The plan for a single test is fixed in the protocol file: the original method, the ensemble alone,
anchored self-training and both auxiliary-classifier recipes on the same tiles, aggregated by case, with stated
criteria, including the prediction that at this dataset's low prevalence the original self-training step scores
below its own ensemble. The whole-slide setting of section 3.5 (64 tiles, maximum) is applied in the same run to
the ensemble and to anchored self-training, as one further analysis without a criterion of its own, defined in the
protocol file before any slide was opened. [RESULTS TO BE ADDED AFTER THE TEST; NOT YET RUN.]

## 4. Discussion

**Principal findings.** Much of the reported failure of OSCC classifiers between public datasets is explained by
comparing images at different physical resolutions, and some of the reported success by benchmarks that do not
test what they appear to: a dataset in which acquisition device and class are confounded, and an external test
set contained in the training set. Once resolution is matched, detection of carcinoma against normal and
non-neoplastic tissue transfers to laboratories never seen, without their labels, to within a few points of an
in-domain model: in nine leave-one-dataset-out tests and in three of four held-out datasets under a criterion
fixed beforehand. By the same criterion the method fails where diagnosis is difficult: benign tumours of the jaws
and salivary glands are frequently called positive. Part of the failure on whole surgical slides was a matter of
sampling: in development, 64 tiles per slide scored by their maximum closed most of the gap to an in-domain model
by WSI on the primary question, and more than half of it for benign tumours.

**Relation to previous work.** The resolution explanation was proposed by Hua and Zhou, who wrote that the binding
constraint between the two datasets is field-of-view scale rather than stain; their one resolution experiment on
the second dataset, a centre crop, increases magnification further and did not help [2]. Resampling both
datasets to the same microns per pixel did. That frozen pathology encoders are sensitive to magnification has
since been shown directly: the three most robust of eight foundation models lost 0.08 to 0.22 in balanced accuracy
when a linear probe trained at one magnification was tested at another [33]. A recent leave-one-domain-out
benchmark across 15 public histopathology datasets compared supervised domain-generalisation methods and found
low-rank fine-tuning most effective [34]; such methods do not use the target's unlabelled images, which
is what the present approach adds. The ensemble recipe is not new [8, 9, 10], and the
component analysis shows where its value lies: in training one classifier per dataset and averaging them. Spectral
weighting, the step that defines the recipe, added 0.006 on average, and a single pooled classifier at matched
resolution was within about two points. What the comparison supports is resolution matching and rigorous external
testing more than a particular way of combining classifiers. Of six published label-free adaptation methods
applied to the pooled classifier, only T3A [27] approached the ensemble-based method, and its best setting
differed between high and low prevalence; test-time normalisation, entropy minimisation, covariance alignment,
adversarial training and hypothesis transfer [25, 26, 28, 29, 30] gained little or lost accuracy
on these frozen features. That self-training reinforces an initial error is
well known [35], a change in class proportions between training and deployment is the label-shift problem
[36], and a published normals-only adaptation method fell from 0.91 to 0.57 when tumour made up 1% of the
unlabelled pool, on lymph-node patches [3]; our measurements add the size of the effect for this recipe and
a repair that uses only what the laboratory already provides. Misclassification of benign mimics by cancer
detectors has been documented in prostate and breast [37, 38]; to our knowledge it had not been
measured for oral and salivary lesions.

**Intended use and clinical implications.** The method is a research tool for assessing whether an OSCC detection
aid would hold in a given laboratory. It is not a diagnostic device. Separating carcinoma from normal mucosa is
the task on which the method succeeds and also the one pathologists find least difficult; the clinically harder
distinctions (benign tumours, dysplasia, grade) are where it is weakest or untested. At a prevalence of 10% and
the reference threshold, about four in ten positive calls would be carcinoma, so a positive call is a prompt for
review and not a result; the high negative predictive values apply only to material like that tested, without
benign tumours. Any laboratory would have to verify the method against its own diagnoses before relying on it,
the more so because no label-free statistic indicated where it fails.

**Strengths.** Eleven datasets from five countries and two multi-centre consortia; an in-domain reference for every test; an
analysis plan and success criterion fixed publicly before each held-out test, with failures reported; a like-for-
like comparison with a pooled classifier; and code, features and result files from which every number and figure
is regenerated.

**Limitations.** The evidence comes from public datasets, not from a working laboratory: there are no
prospective cases and no comparison with pathologists. Four held-out datasets is a small number, two of the three
successes are narrow, and the margin of 0.03 was our own choice. Several test sets are small (74 images in each
NDB-UFES set, 35 normal WSIs in TCGA, three normal patients among ORCHID's 1280×960 images, seven slide
identifiers in OCDC, positive images from four cases in the Alexandria subset used in development), and values
this close to 1.0 cannot separate two good models. In-domain references are flattered where class and source
coincide within a dataset, as in SinaiU-OMP. "Label-free" needs its qualifier: ten reference images are labels of
a kind. Labels assigned per patient or case do not guarantee that carcinoma is visible in every image, and no
pathologist has yet reviewed the images on which the method and the labels disagree; a recent study that had
pathologists re-read carcinoma-labelled images of an external public dataset attributed part of its loss of
external performance to label quality [39]. Age and sex were available for three datasets only and were
analysed after the tests; the lower AUROC in women in the Gdańsk catalogue rests on seven carcinoma cases and can
neither be confirmed nor dismissed. Ethnicity and other patient characteristics could not be assessed. The base classifiers share two
encoders and are not independent, which the spectral ensemble assumes and without which it can be far from optimal
[40]; no further encoder was compared. Phikon-v2's pre-training set, though unlabelled, includes TCGA and
CPTAC slides [24], whereas UNI's excludes both [23]; with UNI alone at both resolutions CPTAC scored 0.996
[0.990–1.000] and TCGA 0.968 (0.939 with Phikon-v2 alone), so neither result depends on that exposure [N337–N339].
The resolution of photomicrographs is an estimate; two resolutions a factor of 1.4 apart were used partly to
bracket its error. The single test on surgical WSIs failed by slide and came close by case; the denser sampling
that repaired much of this was selected on the same WSIs and is unconfirmed, as are anchored self-training and the
revised auxiliary classifier. The published adaptation methods were run with their published settings on frozen
features; with other settings, or with the encoder itself adapted, they might do better, SHOT in particular, whose
objective favours predictions balanced between the classes.

**Future work.** A consecutive series from a laboratory the method has never seen, read by pathologists and
including benign tumours, inflammatory lesions and dysplasia, with settings frozen beforehand; confirmation of
the whole-slide sampling on a further dataset; and a third dataset that pairs benign tumours with carcinoma, so that the
auxiliary classifier has two sources and an independent test.

## 5. Conclusions

OSCC detection against normal tissue can be transferred to unseen laboratories without their labels, within a few
points of an in-domain model, once images are compared at the same physical resolution. It does not yet transfer
to benign tumours, whole slides need dense sampling whose benefit awaits confirmation, self-training must be
anchored or omitted when carcinoma is rare, and a laboratory cannot infer the method's accuracy from its scores
alone.

## Declarations

**Data availability.** All datasets are public and cited in Table 1. Encoder features of every image used, the
lists of slides and cases, and all result files are in the project repository; original images are retrieved from
their sources by the scripts named in `RESUME.md`.

**Code availability.** `https://github.com/ORION2809/OSCC`, directory `tools/portability/`, under the Apache 2.0
licence. The pre-specified method is `portable.py`, anchored self-training `adapt2.py`, the auxiliary classifier
`benign_aware.py`, the command-line tool `new_lab.py`. The protocol file with the dated record of what was fixed
before each test is `docs/portability/CONFIRMATION.md`.

**Licences of third-party material.** UNI and several datasets (the Gdańsk catalogue, HISTAI) are licensed for
non-commercial use.

**Use of AI tools.** The analysis code, the figures and this draft were prepared with an AI coding assistant
(Claude, Anthropic) under the authors' direction. The authors must verify the analyses and the text and take
responsibility for them before submission; the wording of this statement should follow the target journal's
policy.

**Acknowledgements required by data sources.** Data used in this publication were generated by the National
Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC). The results shown here are in part based
upon data generated by the TCGA Research Network: https://www.cancer.gov/tcga.

**Patient and public involvement.** None.

**Ethics, funding, competing interests, author contributions.** To be completed by the authors. The study used
only public, de-identified data.

## Figure legends

**Figure 1.** Outline of the method. Grey: components learned from the source datasets or computed on the target
dataset's images. Blue: what the target laboratory provides.

![Figure 1](figures/fig_method.png)

**Figure 2.** AUROC of the method without target labels (dark; line: 95% interval) and of an in-domain reference
model (light) for every test. Upper block: leave-one-dataset-out validation. Lower block: held-out external
validation, with the analysis plan and success criterion fixed beforehand and each dataset tested once.

![Figure 2](figures/fig_transfer.png)

**Figure 3.** Gdańsk catalogue, by type of non-malignant slide, each against the 151 carcinoma slides: the
pre-specified method and the method with the benign-aware auxiliary classifier (recipe fixed beforehand, tested
once).

![Figure 3](figures/fig_benign.png)

**Figure 4.** Whole-slide images of the Gdańsk catalogue: AUROC of the ensemble by WSI against the number of tiles
read per WSI, for three summaries of a base classifier's tile scores. Values are printed for the tested setting (16
tiles, mean of the top 30%) and for the setting selected by the rule fixed beforehand (64 tiles, maximum). Grey
bars: in-domain reference given the same tiles and summary, at those two settings. A development analysis on WSIs
that had already been tested.

![Figure 4](figures/fig_tiles.png)

**Figure 5.** Contribution of the components. Mean AUROC over the test settings (blue; value at right) and each
setting (grey), at the datasets' own prevalence (left, 14 settings) and with carcinoma subsampled to a tenth
(right, 11 settings).

![Figure 5](figures/fig_ablation.png)

**Figure 6.** Change in AUROC produced by self-training, relative to the unsupervised ensemble, as the prevalence
of carcinoma in the target dataset decreases: the original step and anchored self-training. Means are over the
datasets with enough positive images for each prevalence.

![Figure 6](figures/fig_cancer_share.png)

## References

1. Sung H, Filho AM, Laversanne M, Ferlay J, Siegel RL, Soerjomataram I, Jemal A, Bray F. Global cancer statistics 2024: GLOBOCAN estimates of incidence and mortality worldwide for 34 cancers in 186 countries. *CA Cancer J Clin.* 2026;76(4):e70090. doi:10.3322/caac.70090.
2. Hua Z, Zhou Y. Domain-generalizable oral cancer classification: bridging multi-center histopathological datasets. *Front Med.* 2026;13:1951350. doi:10.3389/fmed.2026.1951350.
3. Sumon RI, Akter S, Mozumder AQ, Ali Al-Onaizan MH, Chelloug SA, Muthanna M. Few-shot prototype adaptation of frozen pathology foundation models for cross-tissue and cross-cancer transfer: from oral squamous cell carcinoma to breast cancer lymph node metastases. *Cancers (Basel).* 2026;18(22):3624. doi:10.3390/cancers18223624.
4. Ren Y, Li R, Chen D. A histopathology image-based computer-aided classification study for oral squamous cell carcinoma. *Front Oncol.* 2026;16:1806332. doi:10.3389/fonc.2026.1806332.
5. Cui Y, Gao X, Guo W, et al. Oral squamous cell carcinoma diagnosis: an interpretable deep learning approach using multi-scale pathological images. *BMC Oral Health.* 2026;26(1):1690. doi:10.1186/s12903-026-08945-9.
6. Nogueira M, Gomes EF. Data leakage concerns in training and evaluation protocols for oral cancer image classification. *SN Comput Sci.* 2026;7(5):530. doi:10.1007/s42979-026-05141-y.
7. Howard FM, Dolezal J, Kochanny S, et al. The impact of site-specific digital histology signatures on deep learning model accuracy and bias. *Nat Commun.* 2021;12:4423. doi:10.1038/s41467-021-24698-1.
8. Parisi F, Strino F, Nadler B, Kluger Y. Ranking and combining multiple predictors without labeled data. *Proc Natl Acad Sci USA.* 2014;111(4):1253-1258. doi:10.1073/pnas.1219097111.
9. Waytowich NR, Lawhern VJ, Bohannon AW, Ball KR, Lance BJ. Spectral transfer learning using information geometry for a user-independent brain-computer interface. *Front Neurosci.* 2016;10:430. doi:10.3389/fnins.2016.00430.
10. Wu D. Active semi-supervised transfer learning (ASTL) for offline BCI calibration. In: *2017 IEEE International Conference on Systems, Man, and Cybernetics (SMC)*; 2017. p. 246-251. doi:10.1109/SMC.2017.8122610.
11. Collins GS, Moons KGM, Dhiman P, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ.* 2024;385:e078378. doi:10.1136/bmj-2023-078378.
12. Rahman TY, Mahanta LB, Das AK, Sarma JD. Histopathological imaging database for oral cancer analysis. *Data Brief.* 2020;29:105114. doi:10.1016/j.dib.2020.105114. Data: Mendeley Data, ftmp4cvtmb.
13. Chaudhary N, Rai A, Rao AM, et al. High-resolution AI image dataset for diagnosing oral submucous fibrosis and squamous cell carcinoma. *Sci Data.* 2024;11(1):1050. doi:10.1038/s41597-024-03836-6. Preprint: medRxiv 2023.08.14.23294094.
14. The Cancer Genome Atlas Network. Comprehensive genomic characterization of head and neck squamous cell carcinomas. *Nature.* 2015;517(7536):576-582. doi:10.1038/nature14129.
15. Ribeiro-de-Assis MCF, Soares JP, de Lima LM, et al. NDB-UFES: an oral cancer and leukoplakia dataset composed of histopathological images and patient data. *Data Brief.* 2023;48:109128. doi:10.1016/j.dib.2023.109128. Data: Mendeley Data, bbmmm4wgr8 (version 4).
16. dos Santos DFD, Loyola A, Cardoso S, de Faria PR, Travençolo BAN, do Nascimento MZ. H&E-stained oral squamous cell carcinoma histological images dataset. Mendeley Data, V1; 2022. doi:10.17632/9bsc36jyrt.1. Described in: dos Santos DFD, de Faria PR, Travençolo BAN, do Nascimento MZ. *J Digit Imaging.* 2023;36(4):1608-1623. doi:10.1007/s10278-023-00814-z.
17. Bahaa S. A histopathological image dataset for oral squamous cell carcinoma and normal tissue analysis. *Machine Learning for Biomedical Imaging (MELBA).* 2026:758-763. doi:10.59275/j.melba.2026-273d. Data: Mendeley Data, 7m9zkcx539.
18. Huang C, Chen L, Savage SR, et al. Proteogenomic insights into the biology and treatment of HPV-negative head and neck squamous cell carcinoma. *Cancer Cell.* 2021;39(3):361-379.e16. doi:10.1016/j.ccell.2020.12.007. Slides: National Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC). The Clinical Proteomic Tumor Analysis Consortium Head and Neck Squamous Cell Carcinoma Collection (CPTAC-HNSCC) (Version 19) [dataset]. The Cancer Imaging Archive; 2018. doi:10.7937/k9/tcia.2018.uw45nh81.
19. Hammad M, Ghoneim MM, Shaker WM, Meshoul S, Arafa MM. SinaiU-OMP dataset: a curated histopathological image dataset for oral and maxillofacial pathology to support AI research. *Sci Rep.* 2026;16(1):31147. doi:10.1038/s41598-026-70053-z. Data: Mendeley Data, y9cjhmf8rz.
20. Gdański Uniwersytet Medyczny. Tissue images deposited in ZMDL-GUMED [datasets, one per slide; DOI prefix 10.34808]. Open research data catalogue of the Bridge of Knowledge portal, Gdańsk University of Technology; 2021-2022. https://mostwiedzy.pl/en/open-research-data.
21. Huang Z, Xia T, Wu T, et al. Dental odontogenic lesion CBCT and histopathology integrated dataset for benchmarking deep learning algorithms. *Sci Data.* 2026;13:758. doi:10.1038/s41597-026-07112-7. Data: figshare. doi:10.6084/m9.figshare.30156622.
22. Guan J, Guo J, Chen Q, et al. A high magnifications histopathology image dataset for oral squamous cell carcinoma diagnosis and prognosis. *Sci Data.* 2026;13(1):371. doi:10.1038/s41597-026-06736-z.
23. Chen RJ, Ding T, Lu MY, et al. Towards a general-purpose foundation model for computational pathology. *Nat Med.* 2024;30(3):850-862. doi:10.1038/s41591-024-02857-3.
24. Filiot A, Jacob P, Mac Kain A, Saillard C. Phikon-v2, a large and public feature extractor for biomarker prediction. arXiv:2409.09173; 2024.
25. Li Y, Wang N, Shi J, Hou X, Liu J. Adaptive batch normalization for practical domain adaptation. *Pattern Recognit.* 2018;80:109-117. doi:10.1016/j.patcog.2018.03.005.
26. Sun B, Feng J, Saenko K. Return of frustratingly easy domain adaptation. In: *Proceedings of the Thirtieth AAAI Conference on Artificial Intelligence*. 2016;30(1):2058-2065. doi:10.1609/aaai.v30i1.10306.
27. Iwasawa Y, Matsuo Y. Test-time classifier adjustment module for model-agnostic domain generalization. In: *Advances in Neural Information Processing Systems 34 (NeurIPS 2021)*. 2021. p. 2427-2440.
28. Wang D, Shelhamer E, Liu S, Olshausen B, Darrell T. Tent: fully test-time adaptation by entropy minimization. In: *International Conference on Learning Representations (ICLR)*. 2021. https://openreview.net/forum?id=uXl3bZLkr3c.
29. Liang J, Hu D, Feng J. Do we really need to access the source data? Source hypothesis transfer for unsupervised domain adaptation. In: *Proceedings of the 37th International Conference on Machine Learning (ICML)*. PMLR 119; 2020. p. 6028-6039.
30. Ganin Y, Ustinova E, Ajakan H, Germain P, Larochelle H, Laviolette F, Marchand M, Lempitsky V. Domain-adversarial training of neural networks. *J Mach Learn Res.* 2016;17(59):1-35.
31. Yan J, Sun L, Wang S. A weakly supervised deep learning model for OSCC diagnosis and lesion highlighting in histopathology images. *Transl Cancer Res.* 2026;15(7):531. doi:10.21037/tcr-2026-0470.
32. Nechaev D, Pchelnikov A, Ivanova E. HISTAI: an open-source, large-scale whole slide image dataset for computational pathology. arXiv:2505.12120; 2025.
33. Su F. PathScaleBench: a multidimensional benchmark of cross-scale representation behavior and magnification-shift robustness in pathology foundation models. *J Imaging Inform Med.* 2026. doi:10.1007/s10278-026-02354-8.
34. Fernández-Romero J, Pachón-Alvarez R, Bhushan M, Domínguez-Mayo FJ, García-Gutiérrez J, Macías-García L. Domain generalization in computational pathology: analyzing shifts and benchmarking methods. *J Imaging Inform Med.* 2026. doi:10.1007/s10278-026-02583-x.
35. Arazo E, Ortego D, Albert P, O'Connor NE, McGuinness K. Pseudo-labeling and confirmation bias in deep semi-supervised learning. In: *2020 International Joint Conference on Neural Networks (IJCNN)*; 2020. p. 1-8. doi:10.1109/IJCNN48605.2020.9207304.
36. Lipton ZC, Wang Y-X, Smola A. Detecting and correcting for label shift with black box predictors. In: *Proceedings of the 35th International Conference on Machine Learning (ICML)*. PMLR 80; 2018. p. 3122-3130.
37. Olsson H, Kartasalo K, Mulliqi N, et al. Estimating diagnostic uncertainty in artificial intelligence assisted pathology using conformal prediction. *Nat Commun.* 2022;13:7761. doi:10.1038/s41467-022-34945-8.
38. Kanavati F, Tsuneki M. Breast invasive ductal carcinoma classification on whole slide images with weakly-supervised and transfer learning. *Cancers (Basel).* 2021;13(21):5368. doi:10.3390/cancers13215368.
39. Beryl Rachel J, Maraimalai N, Sood A, et al. Generalizability of deep learning architectures for oral squamous cell carcinoma classification in histopathology: a comparative CNN-vision transformer study with external validation and label-quality analysis. *J Imaging Inform Med.* 2026. doi:10.1007/s10278-026-02355-7.
40. Jaffe A, Fetaya E, Nadler B, Jiang T, Kluger Y. Unsupervised ensemble learning with dependent classifiers. In: *Proceedings of the 19th International Conference on Artificial Intelligence and Statistics (AISTATS)*. PMLR 51; 2016. p. 351-360.
