# Supplementary material

*Draft of 21 December 2026, to accompany [`MANUSCRIPT.md`](MANUSCRIPT.md). The tables in section S2 are generated from
the result files in `docs/portability/evidence/` by `tools/portability/supplement_tables.py`.*

## S1. Supplementary methods

### S1.1 Notation and base classifiers

A dataset is a set of images; image *i* is a bag of tile features x_i1 … x_iT (T ≤ 16), one bag per encoder and
resolution ("view"; four views in the final setting), with a binary label y_i in the source datasets only.

For source dataset *d* and view *v*, tile features are standardised by the mean and standard deviation of that
dataset's tiles, and a tile-level logistic regression f(x) = w·x + b is fitted with L2 penalty (C = 0.01) by
L-BFGS. Every tile inherits its image's label; each class carries the same total weight and each image the same
weight within its class. Training runs for four rounds. After each of the first three, the positive tiles are
restricted, in every positive image, to the ceil(0.3·T) tiles with the highest current f; all tiles of negative
images are kept. The image-level score is the mean of the ceil(0.3·T) highest tile scores,

    s_i = mean of the top ceil(0.3·T) values of { f(x_it) : t = 1 … T }.

Tiles of a target image are standardised with the source dataset's statistics before scoring. Classifiers whose
source dataset comes from the same provider as the target are excluded.

### S1.2 Unsupervised spectral ensemble

Let K base classifiers score the n target images. Each score vector is replaced by its ranks, centred and scaled
to unit variance, giving the n × K matrix R. With C the K × K sample covariance of R, the weights v are obtained
by a rank-one fit to the off-diagonal part of C, following the spectral meta-learner: starting from
v_k = 0.5·√C_kk, the diagonal of C is replaced by v_k², the leading eigenpair (λ, u) of the resulting matrix is
computed, and v ← √λ·u, with the sign chosen so that Σ v_k ≥ 0; this is iterated 50 times. The ensemble score is

    e_i = Σ_k v_k · R_ik.

A classifier that disagrees with the consensus receives a weight near zero or a negative weight. No target label
enters.

### S1.3 Self-training (pre-specified method)

For each view, the tiles of the target dataset are standardised by the target's own tile statistics and averaged
per image; the four views are concatenated (4 × 1,024 features) and standardised across images, giving x_i. With
the current score c (initially e): (1) a two-component Gaussian mixture is fitted to c, and image *i* is
pseudo-labelled positive if its posterior probability for the component with the higher mean is at least 0.9,
negative if at most 0.1, and left unlabelled otherwise; if either group has fewer than eight images, the images
above the 90th and below the 10th percentile of c are used instead; (2) a logistic regression (C = 0.01, classes
balanced) is fitted to the pseudo-labelled images within five patient-grouped folds, and every image is scored by
the model that did not see its patient; (3) c ← 0.5·rank(new score) + 0.5·rank(c), ranks standardised as above.
Steps 1 to 3 are run twice.

### S1.4 Decision threshold and anchored self-training

*Threshold.* With s_ref the scores of the ten reference (known non-malignant) target images, an image is called
positive if its score exceeds mean(s_ref) + 1.2816·sd(s_ref), the 90th percentile of a normal distribution fitted
to the reference scores.

*Anchored self-training.* Let z_i = (c_i − mean(c_ref)) / sd(c_ref). The non-malignant density is fixed as the
Student-t predictive density of a new observation given n = 10 reference values,
f0(z) = t_{n−1}(z / √(1 + 1/n)) / √(1 + 1/n). The malignant component is a normal density φ(z; μ, σ) with
proportion π, estimated by expectation–maximisation with responsibilities

    r_i = π·φ(z_i; μ, σ) / ((1 − π)·f0(z_i) + π·φ(z_i; μ, σ)),   r_i = 0 for z_i < 0,

and updates π = mean(r) (clipped to [0.0001, 0.999]), μ = max(Σ r_i z_i / Σ r_i, 1), σ = max(√(Σ r_i (z_i − μ)² /
Σ r_i), 0.5), from π = 0.1, μ = max(3, 90th percentile of z), σ = 1, for at most 300 iterations. Images with
r_i ≥ 0.9 are pseudo-labelled positive and those with r_i ≤ 0.1 negative; the reference images are always
negative; there is no percentile fallback. If fewer than three images are pseudo-labelled positive, the score is
left unchanged. Otherwise the cross-fitted classifier of S1.3 is combined with the current score with weight
w = 0.5·n_pos / (n_pos + 25), where n_pos is the number of pseudo-labelled positive images:
c ← w·rank(new score) + (1 − w)·rank(c). Two rounds.

### S1.5 Estimation of physical resolution

For WSIs the microns per pixel are read from the file. For the Rahman and ORCHID photomicrographs, resolution
was set per acquisition group (magnification and image size) from the median nuclear diameter, resampling so that
nuclei measure about 16 pixels (about 0.40 µm per pixel). For NDB-UFES, Alexandria, SinaiU-OMP and DOLCHID it was
estimated by a nearest-neighbour lookup: nine probe tiles per image (three at each of three resamplings) are
embedded with UNI, each takes the median log-resolution of its 15 most similar tiles in a reference bank of tiles
of known resolution (Rahman tiles resampled by known factors and TCGA tiles), and the image takes the median over
its probes. One value per acquisition group (image size, and magnification where it is known) was used, or one per
image where a group mixes magnifications (SinaiU-OMP, post hoc; NDB-UFES, by its two clusters). Accuracy checks
are in Table S8. A 1.5-fold error in resolution did not change the result on the one dataset where it could be
tested (OCDC, whose stated resolution of 0.5025 µm per pixel was estimated as 0.74).

### S1.6 Benign-aware auxiliary classifier

*First recipe (fixed on SinaiU-OMP, tested once on the Gdańsk catalogue).* A second score M is the mean rank of
classifiers trained, as in S1.1, on a benign-containing dataset alone (all its non-malignant images against its
carcinoma images), using UNI features at both resolutions. With T the score of the pre-specified method, both
scores are pseudo-labelled by the mixture rule of S1.3. An image is pseudo-labelled positive if both scores label
it positive and negative if either labels it negative; an image labelled negative by T and positive by M is left
unlabelled. The cross-fitted classifier of S1.3 is combined by rank, half and half, with min(T, M); a second round
follows as in S1.3.

*Revised recipe.* M is the mean of two rank scores: the one above, and one from a classifier trained on all source
datasets together with the benign-containing datasets, in which normal tissue, benign tumours and carcinoma are
weighted 1 : 1 : 2. It was selected among 28 variants by a rule written beforehand: among variants that keep
SinaiU-OMP's normal-against-OSCC result, Gdańsk's non-neoplastic-against-carcinoma result and the mean of the nine
leave-one-dataset-out sets each within 0.01 of the pre-specified method, the one with the largest smaller gain on
the two benign questions.

### S1.7 Settings, software and hardware

| Setting | Value |
|---|---|
| Tile size; resolutions | 224 pixels; about 0.40 and 0.57 µm per pixel |
| Tiles per image | At most 16 per resolution (photomicrographs); 8 (TCGA, CPTAC) or 16 (Gdańsk) per WSI, at random tissue positions |
| Tissue filter | A tile is kept if at least half of it has summed optical density above 0.25 |
| Encoders | UNI (ViT-L/16) and Phikon-v2 (ViT-L/16), frozen; class-token feature, 1,024 dimensions each |
| Base classifier | Logistic regression, L2, C = 0.01, L-BFGS, at most 2,000 iterations; four rounds; top 30% of tiles |
| Ensemble | Spectral meta-learner on standardised ranks, 50 iterations |
| Self-training | Two-component Gaussian mixture; posterior ≥ 0.9 or ≤ 0.1; fallback to top and bottom deciles below eight images per group; logistic regression C = 0.01, balanced classes; five patient-grouped folds; two rounds |
| Threshold | Mean + 1.2816 standard deviations of ten reference images; reported as the mean over 200 random draws of the reference images |
| Anchored self-training | As in S1.4; constant 25 in the weight; at least three pseudo-labelled positive images |
| In-domain reference | Same base-classifier recipe, five patient-grouped (case-grouped) stratified folds, UNI features, better of the two resolutions |
| Intervals | 400 bootstrap resamples of patients, cases or images for AUROC; 1,000 joint resamples for differences |
| Source datasets (final setting) | Rahman 100×, Rahman 400×, ORCHID (1280×960 images), TCGA, NDB-UFES fine, NDB-UFES coarse, Alexandria 400× (development subset), OCDC |

Software: Python 3.12.16, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0, PyTorch 2.15.0, timm 1.0.27,
transformers 5.12.1, Pillow 13.0.0, tifffile 2026.12.12; figures with matplotlib 3.11.2. All analyses ran on one
desktop computer (Apple M4, 16 GB memory). The scripts whose results depend on the order of floating-point operations fix the numerical
libraries to a single thread, and the result files were reproduced exactly from a clean copy of the repository. On
other hardware or numerical libraries small differences are to be expected, because the selection of tiles between
rounds is discrete: refitting the pooled classifier on the same tiles in double instead of single precision left
the rank correlation of the image scores at 0.9985 or above and changed the AUROC of a single encoder and
resolution by 0.001 on average and 0.004 at most (five test settings) [N363, N364]. Feature extraction takes about 3 seconds per photomicrograph and about 20 seconds per WSI file (64
tiles); scoring a dataset takes under a minute.

### S1.8 Dated record of what was fixed before each test

Times are the commit times recorded in the public repository (Indian Standard Time, December 2026). A commit time
is set by its author; the record is offered as a public, ordered log, not as a registration.

| Time | Commit | What was fixed or run |
|---|---|---|
| 19 Dec, 00:01 | `e954916` | Protocol for CPTAC: settings, success criterion, slide reader |
| 19 Dec, 00:35 | `db6d139` | CPTAC tested |
| 19 Dec, 00:51 | `cf25aa6` | Protocol extended to the remainder of Alexandria and to SinaiU-OMP, before either was downloaded |
| 19 Dec, 02:55 | `a16aee0` | SinaiU-OMP tested |
| 19 Dec, 04:31 | `9165e5c` | Alexandria tested |
| 19 Dec, 10:26 | `cb4626a` | Protocol for the Gdańsk catalogue and DOLCHID (benign tumours) |
| 19 Dec, 12:24 | `0b33ad9` | Gdańsk tested with the pre-specified method |
| 19 Dec, 12:40 | `5676c26` | Auxiliary-classifier recipe fixed (developed on SinaiU-OMP) |
| 19 Dec, 12:43 | `c252f9e` | Auxiliary classifier tested on Gdańsk |
| 19 Dec, 13:02 | `f10a3bd` | Revised recipe and tolerance for its safety test fixed |
| 19 Dec, 13:03 | `0069e1c` | Safety test on CPTAC and Alexandria |
| 19 Dec, 15:08 | `8c04ad7` | Protocol for HISTAI: cases selected from the public case list before any slide could be opened |
| 21 Dec, 09:38 | `c8b88bd` | HISTAI protocol amended (ensemble alone, anchored self-training, criteria), before any slide was opened |
| 21 Dec, 10:27 | `2a051b1` | Rule for the number of tiles per WSI and their aggregation, before the additional Gdańsk tiles were read |
| 21 Dec, 10:31 | `bb6bd7b` | Rule for slides that cannot be read |
| 21 Dec, 13:33 | `4e6da48` | Groups for the analysis by sex and age (S2.11), before it was run |
| 21 Dec, 13:46 | `0323687` | Result of the tile rule recorded; the 64-tile analysis of HISTAI defined, before any of its slides was opened; settings of the published adaptation methods (S1.9), before the comparison was run |

### S1.9 Published label-free adaptation methods, as implemented

The comparison of section 3.6 applies published methods for adapting a classifier to an unlabelled target dataset
(references in the main text). Each starts from the pooled classifier: for each encoder and resolution, one
classifier trained on all source datasets with the recipe of S1.1, an image scored by the mean of its top 30% of
tile scores, and the four rank-transformed image scores averaged. Each method changes only what that method
changes, in every one of the four views. Settings are those of the original publications or, where a publication
is silent, of its authors' code; they were checked against both (repository,
`docs/portability/evidence/reference_checks/verify_refs_D.md`) and recorded in the repository before the
comparison was run (S1.8). No method uses a target label or the reference images. *w*, *b*: weights and intercept
of the pooled classifier of a view; *p*: fraction of training completed.

| Method | Implementation on the frozen tile features | Settings |
|---|---|---|
| Test-time normalisation (AdaBN) | Target tiles standardised by the mean and standard deviation of all target tiles, in place of the source statistics | None |
| CORAL | Source tiles (standardised) whitened and re-coloured with the covariance of the target tiles (standardised by themselves), A = (C_s + I)^(−1/2) (C_t + I)^(1/2); the classifier refitted on the aligned source tiles; target tiles unchanged | Regularisation 1 |
| T3A | Class prototypes built from +*w*/2 and −*w*/2 and from the target tiles pseudo-labelled by the classifier, keeping per class the M of lowest prediction entropy; a tile scored by its inner product with the difference of the two normalised prototypes; all target tiles seen before scoring | M = 20, 100, and no filter |
| Tent | A scale and a shift per feature, after standardisation by target statistics, updated to minimise the entropy of the predictions in one pass. Online: a batch is scored before the update it causes. Offline: all tiles are scored after the pass | Adam, learning rate 0.001, batch 128 |
| SHOT | A linear layer before the fixed classifier, initialised to the identity, trained on target tiles: entropy of the predictions minus entropy of their batch mean, plus β times cross-entropy to centroid-based pseudo-labels renewed every epoch | 15 epochs; batch 64; SGD, Nesterov momentum 0.9, weight decay 0.001; learning rate 0.01 (1 + 10p)^(−0.75); β = 0.3 |
| DANN | One hidden layer (256 units), a label output and a domain classifier (256 units) behind a gradient-reversal layer; trained on the source tiles retained in the pooled classifier's last round, sampled by its weights, and on target tiles | 20 epochs of the source tiles; batches of 64 + 64; SGD, momentum 0.9; learning rate 0.01 / (1 + 10p)^0.75; reversal strength 2 / (1 + e^(−10p)) − 1 |

Tent, SHOT and DANN were designed to adapt a whole network. Here, as for the method under study, only parameters
downstream of the frozen encoder can change; the comparison says nothing about these methods with the encoder
unfrozen. Random elements (batch order, initial weights) use a fixed seed. Before the comparison, the
implementations passed checks that need no target label: Tent with a learning rate of zero and SHOT with no epoch
reproduce test-time normalisation exactly, CORAL reduces the distance between the source and target covariances,
T3A ranks the target images in the same direction as the pooled classifier, and DANN separates its own source
tiles.

## S2. Supplementary results

### S2.1 Contribution of the components, by test setting (Table S1)

AUROC on the images other than ten randomly drawn reference images (mean of five draws; for the 10% rows, five
subsamples with two draws each). ST: self-training. "Single": the base classifiers taken one at a time (mean,
lowest and highest; the highest cannot be identified without labels).

{{ABLATION}}

### S2.2 Prevalence (Table S2)

Each cell: unsupervised ensemble / pre-specified self-training / anchored self-training. Positive images were
subsampled, by patient, to the stated share of the pool; every negative image was kept; empty cells are shares
that a dataset cannot provide with at least five positive images.

{{PREVALENCE}}

### S2.3 Negative images by type (Table S3)

{{BENIGN}}

### S2.4 Encoders and resolutions (Table S4)

AUROC of the method after self-training on the nine leave-one-dataset-out sets.

{{VARIANTS}}

### S2.5 Approaches that did not improve transfer (Table S5)

These were exploratory analyses during development, several on early samples; they are listed so that they need
not be repeated, not as tests.

| Approach | Observation |
|---|---|
| Colour normalisation per image (Reinhard [S1]) | Transfer from Rahman to ORCHID's 1280×960 images fell from 0.85 to 0.64 on the first sample |
| Greyscale input with sharpness and compression equalised | Reduced the encoder's ability to recognise the camera, with some loss of accuracy; not pursued |
| Projecting out up to 30 camera-related feature directions | Did not repair the reversal between ORCHID cameras |
| Pooling the two Rahman magnifications as one source | Worse than the better one alone |
| A single resolution of 0.57 µm per pixel for all datasets | Gained 2 to 3 points on photomicrograph datasets and lost 5 on TCGA |
| Additional base classifiers at about 0.2 µm per pixel | No gain; alone, worse on every dataset |
| Up to 64 tiles per image for low-magnification photomicrographs | Within 0.01 on every set |
| Clustered cross-fitting, or a tile-level target classifier, in self-training | Within 0.03 on every set, in both directions |
| Adding benign-containing datasets to every base classifier | Worse: SinaiU-OMP's benign question 0.881 to 0.804; mean of the nine sets 0.934 to 0.915 |
| One additional base classifier trained with benign tumours | No change: it is outvoted |
| A benign-tumour detector trained on one benign-containing dataset | Did not transfer to the other (0.63 and 0.60) |
| A benign-only dataset (DOLCHID) as additional negatives | Worse or no better in every role |
| Label spreading on the target's nearest-neighbour graph instead of self-training | Largest loss against the ensemble 0.264 |
| Distance of target tiles from source tiles as a novelty flag | Did not single out benign tumours (0.47 against carcinoma images) |

### S2.6 A zero-shot baseline (Table S6)

PLIP [S2], a pathology vision–language model, was prompted with class names ("squamous cell carcinoma" against
"normal squamous epithelium", "connective tissue" and similar) without any training.

{{ZERO_SHOT}}

### S2.7 Label-free statistics and achieved performance (Table S7)

Criterion fixed beforehand: a statistic would be called useful if its Spearman correlation with the ensemble's
AUROC over the test settings were at least 0.7 and every setting with AUROC below 0.90 lay in its lowest third.

{{SELF_CHECK}}

### S2.8 Resolution estimation (Table S8)

{{RESOLUTION}}

### S2.9 Verification of the software tool (Table S9)

{{TOOL}}

### S2.10 Secondary analyses

*ORCHID aggregated by patient (Table S10).*

{{ORCHID_PATIENT}}

*Tumour grade (Table S11).* Poorly against well differentiated carcinoma, by patient, with base classifiers
trained on the other datasets only (UNI features). The resolution used for CPTAC was chosen beforehand as the one
with the highest mean over the three other datasets, and CPTAC was tested once (criterion: 0.70 or more with an
interval excluding 0.5). Grade and tumour site are associated in CPTAC; within one site the result was about 0.8.

{{GRADING}}

### S2.11 Age, sex, tumour site and performance within groups (Tables S12 to S14)

Three datasets publish age and sex per patient or case: TCGA and CPTAC (open-access case records of the Genomic
Data Commons) and the Gdańsk catalogue (its own fields). The analysis was added after all tests and is
descriptive. Groups were fixed before any value was computed: sex as recorded, and age below or from 60 years.
Scores are those of the pre-specified method exactly as tested; the AUROC of a group uses that group's WSIs only,
positive and negative, and a group with fewer than five patients or cases on either side is not reported.

*Table S12. Patients or cases behind the positive and the negative WSIs.* In TCGA and CPTAC the normal tissue
comes from patients who also have a tumour WSI.

{{WHO}}

*Table S13. AUROC [95% interval] of the pre-specified method within each group (patients or cases, negative /
positive).*

{{SUBGROUPS}}

*Table S14. AUROC [95% interval] by site of the tumour (patients, negative / positive).* TCGA and CPTAC cover the
whole head and neck. A patient's normal-tissue WSI is counted with that patient's tumour site. Oral cavity: tongue
other than its base, floor of mouth, gum, cheek and other mouth, lip, palate, and lesions coded as overlapping lip,
oral cavity and pharynx. The grouping for CPTAC is the one used on the day of its test; the same rule was applied
to TCGA afterwards.

{{BY_SITE}}

### S2.12 Published label-free adaptation methods (Table S15)

The methods of S1.9 on the same features, test settings, subsamples and reference-image draws as Table S1, so that
every row can be read beside the rows of this study (repeated at the foot of the table from Table S1). Mean AUROC
over the test settings on the images other than the ten reference images, with the lowest setting in parentheses,
and the number of settings in which the method was above the pooled classifier it starts from; for the datasets at
their own prevalence (14 settings) and with carcinoma subsampled to 10% of each dataset (11 settings).

{{UDA}}

T3A's publication selects the filter M on held-out labelled data of the training domains. The nearest equivalent
here is to choose, for each target, the M with the highest mean AUROC over the test settings of the other
laboratories at their own prevalence: that is "no filter" for all 14 targets, so T3A as its publication would
configure it is the row "T3A, no filter" in both columns.

SHOT fell far below the pooled classifier it starts from. Its publication gives two learning rates, 0.01 for
newly initialised layers and 0.001 for the pre-trained network; the layer adapted here starts as the identity, so
the comparison was repeated with 0.001 after the first result had been seen (row marked "added afterwards"). It did
not help. SHOT's results ranged from the highest of any method in one test setting (ORCHID, OSMF against
carcinoma: 0.958) to an inverted ranking in another (Alexandria 400×, development subset: 0.119, where carcinoma
makes up 11% of the images). Its objective rewards predictions that are balanced between the two classes, which
these targets are not.

### S2.13 Sampling of whole-slide images (Tables S16 to S19)

*Table S16. The twelve combinations of number of tiles and summary of tile scores on the Gdańsk catalogue: AUROC of
the ensemble by WSI / by case.* The rule, recorded before any value with more than 16 tiles was computed: the
combination with the highest mean by WSI over the three questions, provided that it is no more than 0.01 below the
tested setting (16 tiles, mean of the top 30%) by case on any question and at least 0.01 above it in the mean by
WSI. With 16 tiles the top 30% are five tiles, so two rows coincide.

{{TILES_GRID}}

*Table S17. The tested and the selected setting beside an in-domain reference given the same tiles and summary.*
Added after the selection. Mean over twenty draws of ten reference WSIs, on the WSIs not drawn; 95% intervals with
cases resampled; sensitivity and specificity at the threshold set by the ten reference WSIs. In-domain reference:
the base-classifier recipe trained within the catalogue under case-grouped five-fold cross-validation (UNI, the
better resolution), each WSI scored by the same summary.

{{TILES_MORE}}

*Table S18. The same two settings on 48 frozen-section WSI files of TCGA (24 normal, 24 tumour; base classifiers
without TCGA).* Mean over twenty draws of ten reference WSIs.

{{TILES_TCGA}}

*Table S19. The same two settings with carcinoma subsampled to 10% of the WSIs of each Gdańsk question.* Whole
cases were drawn until carcinoma made up a tenth of the pool (five subsamples, two draws of ten reference WSIs in
each), as in S2.2. AUROC by WSI on the WSIs not drawn. The planned further validation has a prevalence of this
order.

{{TILES_RARE}}

All of S2.13 is development on datasets already tested: the selected setting is the best of twelve on the WSIs it
was selected on. It is applied unchanged, once, to the planned further validation.

## S3. TRIPOD+AI checklist

Items follow the TRIPOD+AI checklist (version of 11 January 2024). D: development; E: evaluation. To be
transferred to the journal's form with page numbers.

| Item | Topic | Where reported |
|---|---|---|
| 1 | Title | Title: development and external validation of a detection model for OSCC in histopathology images |
| 2 | Abstract | Structured abstract |
| 3a | Background: context and rationale | Introduction, paragraphs 1 and 2 |
| 3b | Target population, intended purpose and users | Introduction, paragraphs 1 and 4; Discussion, "Intended use" |
| 3c | Health inequalities | Partly: age and sex are published for three datasets only and were analysed descriptively (S2.11); no other sociodemographic data (section 2.2; Limitations) |
| 4 | Objectives | Introduction, last paragraph |
| 5a | Data sources, rationale, representativeness | Section 2.2; Table 1; Limitations |
| 5b | Dates of data collection | Not reported by most dataset providers; see the dataset references |
| 6a | Setting and centres | Table 1 (origin; number of hospitals where known) |
| 6b | Eligibility | Section 2.2 |
| 6c | Treatments | Not applicable (diagnostic study) |
| 7 | Data pre-processing and quality checks | Sections 2.2 and 2.3; S1.5; duplicate and overlap checks in sections 2.2 and 3.1 |
| 8a | Outcome | Section 2.2 (reference standard); no time horizon |
| 8b | Outcome assessors | The dataset providers' pathologists; qualifications not reported (Limitations) |
| 8c | Blinding of outcome assessment | The reference standard was established by the providers independently of this study |
| 9a | Choice of predictors | Section 2.3: features of two frozen encoders; no pre-selection |
| 9b | Definition of predictors | Sections 2.3 and 2.4; S1.1 |
| 9c | Predictor assessors | Not applicable (automated) |
| 10 | Sample size | Section 2.1: fixed by the available datasets; small sets named in the Limitations |
| 11 | Missing data | Section 2.2: images without an estimable resolution or unreadable files were excluded; counts given |
| 12a | Use and partitioning of data | Sections 2.5 and 2.6 |
| 12b | Handling of predictors | Section 2.4; S1.1 to S1.3 (standardisation, ranks) |
| 12c | Model type, building steps, tuning, internal validation | Section 2.4; S1.1 to S1.7; settings chosen on the leave-one-dataset-out sets (section 2.6) |
| 12d | Heterogeneity across clusters | Results by dataset (Tables 2 and 3), by tumour site and lesion type (sections 3.3, 3.4); cluster bootstrap |
| 12e | Performance measures | Section 2.5: AUROC, sensitivity, specificity, predictive values; calibration not assessed because the output is a rank-based score |
| 12f | Model updating | Sections 2.4, 3.4, 3.7: unsupervised updating on the target dataset (self-training; anchored variant) |
| 12g | How predictions were calculated | Section 3.10; code repository |
| 13 | Class imbalance | Section 2.4 (balanced class weights); section 3.7 (prevalence experiments) |
| 14 | Fairness | Performance by sex and by age group in the three datasets that publish them (S2.11, Table S13); not otherwise addressed |
| 15 | Model output and threshold | Section 2.4 ("Decision threshold"); section 3.9 |
| 16 | Differences between development and evaluation data | Section 2.2; Table 1; section 3.3 |
| 17 | Ethical approval | Declarations (public, de-identified data; to be completed by the authors) |
| 18a | Funding | Declarations (to be completed) |
| 18b | Conflicts of interest | Declarations (to be completed) |
| 18c | Protocol | Section 2.6; protocol file in the repository; S1.8 |
| 18d | Registration | Section 2.6: not registered |
| 18e | Data sharing | Declarations |
| 18f | Code sharing | Declarations |
| 19 | Patient and public involvement | None (Declarations) |
| 20a | Flow of participants | Table 1; exclusions in section 2.2; counts in `PAPER_NUMBERS.md` (N287 to N299) |
| 20b | Characteristics | Table 1; age and sex for TCGA, CPTAC and the Gdańsk catalogue in Table S12; unavailable for the other datasets |
| 20c | Comparison of development and evaluation data | Table 1; section 3.3 |
| 21 | Participants and events in each analysis | Tables 1 to 3 |
| 22 | Full model specification | Code repository; S1; section 3.10 |
| 23a | Performance with confidence intervals, subgroups | Tables 2 and 3; sections 3.3 and 3.4; Tables S3 and S13 |
| 23b | Heterogeneity in performance | Tables 2 and 3; Table S1 |
| 24 | Results of model updating | Sections 3.4 and 3.7; Tables S1 and S2 |
| 25 | Interpretation | Discussion |
| 26 | Limitations | Discussion, "Limitations" |
| 27a | Poor quality or unavailable input data | Section 3.10; the tool excludes images without an estimable resolution or outside the tested range and reports them |
| 27b | User interaction and expertise | Sections 3.9 and 3.10: the user supplies ten reference images known to be non-malignant, which requires a pathologist |
| 27c | Next steps | Discussion, "Future work"; section 3.11 |

## S4. Supplementary references

S1. Reinhard E, Ashikhmin M, Gooch B, Shirley P. Color transfer between images. *IEEE Comput Graph Appl.*
2001;21(4):34-41. doi:10.1109/38.946629

S2. Huang Z, Bianchi F, Yuksekgonul M, Montine TJ, Zou J. A visual–language foundation model for pathology image
analysis using medical Twitter. *Nat Med.* 2023;29(9):2307-2316. doi:10.1038/s41591-023-02504-3
