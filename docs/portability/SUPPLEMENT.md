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

*At the datasets' own prevalence.*

| Test setting | Pooled | Pooled + ST | Single, mean | Single, low | Single, high | Average | Ensemble | Ensemble + ST | Ensemble + anchored ST |
|---|---|---|---|---|---|---|---|---|---|
| Rahman 100× | 0.884 | 0.894 | 0.796 | 0.664 | 0.938 | 0.881 | 0.883 | 0.894 | 0.899 |
| Rahman 400× | 0.840 | 0.861 | 0.758 | 0.529 | 0.875 | 0.836 | 0.841 | 0.840 | 0.845 |
| ORCHID, normal against carcinoma | 0.769 | 0.817 | 0.743 | 0.447 | 0.909 | 0.867 | 0.878 | 0.899 | 0.911 |
| TCGA | 0.983 | 0.973 | 0.848 | 0.627 | 0.990 | 0.979 | 0.983 | 0.981 | 0.995 |
| NDB-UFES, fine | 0.966 | 0.960 | 0.912 | 0.802 | 0.958 | 0.948 | 0.949 | 0.956 | 0.953 |
| NDB-UFES, coarse | 0.881 | 0.903 | 0.826 | 0.471 | 0.945 | 0.906 | 0.917 | 0.939 | 0.934 |
| Alexandria 400× (development subset) | 1.000 | 0.984 | 0.979 | 0.879 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| OCDC | 0.921 | 0.964 | 0.832 | 0.535 | 0.966 | 0.935 | 0.942 | 0.972 | 0.963 |
| ORCHID, OSMF against carcinoma | 0.809 | 0.856 | 0.764 | 0.448 | 0.912 | 0.886 | 0.901 | 0.924 | 0.924 |
| CPTAC | 0.993 | 0.999 | 0.885 | 0.678 | 0.992 | 0.988 | 0.990 | 0.994 | 0.997 |
| Alexandria 100× (held out) | 0.966 | 0.981 | 0.853 | 0.407 | 0.972 | 0.958 | 0.965 | 0.975 | 0.975 |
| Alexandria 400×, unseen OSCC images (held out) | 1.000 | 1.000 | 0.978 | 0.924 | 0.999 | 1.000 | 1.000 | 1.000 | 1.000 |
| SinaiU-OMP, normal against OSCC | 0.915 | 0.977 | 0.787 | 0.493 | 0.983 | 0.941 | 0.952 | 0.989 | 0.985 |
| Gdańsk, non-neoplastic against carcinoma | 0.857 | 0.912 | 0.703 | 0.501 | 0.872 | 0.831 | 0.843 | 0.898 | 0.879 |
| **Mean** | **0.913** | **0.934** | **0.833** | **0.601** | **0.951** | **0.925** | **0.932** | **0.947** | **0.947** |

*Carcinoma subsampled to 10%.*

| Test setting | Pooled | Pooled + ST | Single, mean | Single, low | Single, high | Average | Ensemble | Ensemble + ST | Ensemble + anchored ST |
|---|---|---|---|---|---|---|---|---|---|
| Rahman 100× | 0.890 | 0.778 | 0.780 | 0.591 | 0.962 | 0.869 | 0.874 | 0.778 | 0.874 |
| Rahman 400× | 0.826 | 0.790 | 0.744 | 0.507 | 0.883 | 0.829 | 0.837 | 0.824 | 0.837 |
| ORCHID, normal against carcinoma | 0.808 | 0.809 | 0.756 | 0.478 | 0.939 | 0.868 | 0.874 | 0.864 | 0.874 |
| Alexandria 400× (development subset) | 1.000 | 0.973 | 0.977 | 0.864 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| OCDC | 0.934 | 0.888 | 0.849 | 0.540 | 0.995 | 0.957 | 0.964 | 0.976 | 0.962 |
| ORCHID, OSMF against carcinoma | 0.829 | 0.826 | 0.776 | 0.491 | 0.936 | 0.884 | 0.889 | 0.851 | 0.886 |
| CPTAC | 0.989 | 0.869 | 0.887 | 0.615 | 1.000 | 0.985 | 0.981 | 0.838 | 0.975 |
| Alexandria 100× (held out) | 0.980 | 0.973 | 0.877 | 0.451 | 0.987 | 0.973 | 0.978 | 0.969 | 0.977 |
| Alexandria 400×, unseen OSCC images (held out) | 1.000 | 0.988 | 0.981 | 0.912 | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 |
| SinaiU-OMP, normal against OSCC | 0.911 | 0.865 | 0.794 | 0.449 | 0.994 | 0.951 | 0.943 | 0.789 | 0.944 |
| Gdańsk, non-neoplastic against carcinoma | 0.831 | 0.624 | 0.684 | 0.435 | 0.886 | 0.802 | 0.790 | 0.542 | 0.789 |
| **Mean** | **0.909** | **0.853** | **0.828** | **0.576** | **0.962** | **0.920** | **0.921** | **0.857** | **0.920** |

### S2.2 Prevalence (Table S2)

Each cell: unsupervised ensemble / pre-specified self-training / anchored self-training. Positive images were
subsampled, by patient, to the stated share of the pool; every negative image was kept; empty cells are shares
that a dataset cannot provide with at least five positive images.

| Test setting (own prevalence) | own | 1/2 | 1/4 | 1/10 | 1/20 | 1/50 |
|---|---|---|---|---|---|---|
| Rahman 100× (0.84) | 0.883 / 0.894 / 0.899 | 0.874 / 0.899 / 0.883 | 0.862 / 0.829 / 0.859 | 0.885 / 0.774 / 0.883 |  |  |
| Rahman 400× (0.72) | 0.841 / 0.840 / 0.845 | 0.847 / 0.846 / 0.849 | 0.840 / 0.836 / 0.840 | 0.838 / 0.831 / 0.837 | 0.897 / 0.881 / 0.896 |  |
| ORCHID, normal against carcinoma (0.88) | 0.878 / 0.899 / 0.911 | 0.893 / 0.952 / 0.929 | 0.780 / 0.809 / 0.780 | 0.869 / 0.885 / 0.869 | 0.888 / 0.858 / 0.888 | 0.850 / 0.845 / 0.849 |
| TCGA (0.83) | 0.983 / 0.981 / 0.995 | 0.970 / 0.984 / 0.984 | 0.969 / 0.976 / 0.971 |  |  |  |
| NDB-UFES, fine (0.62) | 0.949 / 0.956 / 0.953 | 0.942 / 0.957 / 0.948 | 0.942 / 0.949 / 0.941 |  |  |  |
| NDB-UFES, coarse (0.61) | 0.917 / 0.939 / 0.934 | 0.906 / 0.938 / 0.921 | 0.885 / 0.866 / 0.885 |  |  |  |
| Alexandria 400× (development subset) (0.11) | 1.000 / 1.000 / 1.000 |  |  | 1.000 / 1.000 / 1.000 | 1.000 / 0.954 / 1.000 | 1.000 / 0.874 / 1.000 |
| OCDC (0.36) | 0.942 / 0.972 / 0.963 |  | 0.942 / 0.965 / 0.948 | 0.957 / 0.956 / 0.957 | 0.976 / 0.925 / 0.975 | 0.959 / 0.811 / 0.959 |
| ORCHID, OSMF against carcinoma (0.77) | 0.901 / 0.924 / 0.924 | 0.905 / 0.929 / 0.927 | 0.838 / 0.830 / 0.838 | 0.862 / 0.849 / 0.862 | 0.892 / 0.835 / 0.892 | 0.896 / 0.781 / 0.887 |
| CPTAC (0.62) | 0.990 / 0.994 / 0.997 | 0.994 / 0.994 / 0.998 | 0.995 / 0.978 / 0.990 | 0.995 / 0.823 / 0.995 |  |  |
| Alexandria 100× (held out) (0.50) | 0.965 / 0.975 / 0.975 |  | 0.967 / 0.962 / 0.968 | 0.960 / 0.929 / 0.960 | 0.956 / 0.890 / 0.954 | 0.958 / 0.948 / 0.958 |
| Alexandria 400×, unseen OSCC images (held out) (0.45) | 1.000 / 1.000 / 1.000 |  | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 1.000 / 0.979 / 0.999 | 1.000 / 0.914 / 1.000 |
| SinaiU-OMP, normal against OSCC (0.57) | 0.952 / 0.989 / 0.985 | 0.958 / 0.993 / 0.987 | 0.976 / 0.971 / 0.980 | 0.943 / 0.798 / 0.943 |  |  |
| Gdańsk, non-neoplastic against carcinoma (0.55) | 0.843 / 0.898 / 0.879 | 0.835 / 0.902 / 0.883 | 0.846 / 0.779 / 0.842 | 0.844 / 0.563 / 0.840 | 0.790 / 0.526 / 0.790 |  |
| **Mean** | **0.932 / 0.947 / 0.947** | **0.912 / 0.939 / 0.931** | **0.911 / 0.904 / 0.911** | **0.923 / 0.855 / 0.922** | **0.925 / 0.856 / 0.924** | **0.944 / 0.862 / 0.942** |

### S2.3 Negative images by type (Table S3)

| Type of negative image | Images | AUROC against carcinoma, pre-specified method | Proportion called positive | With auxiliary classifier (run on all negatives) |
|---|---|---|---|---|
| Gdańsk: Benign odontogenic or jaw tumour | 36 (12 cases) | 0.673 [0.457–0.869] | 0.35 | 0.643 to 0.889 |
| Gdańsk: Benign salivary gland tumour | 95 (47 cases) | 0.856 [0.781–0.919] | 0.15 | 0.842 to 0.935 |
| Gdańsk: Other benign tumour | 20 (14 cases) | 0.951 [0.892–0.990] | 0.03 | 0.954 to 0.984 |
| Gdańsk: Papilloma | 17 (15 cases) | 0.984 [0.963–0.999] | 0.00 | 0.980 to 0.986 |
| Gdańsk: Cyst | 16 (8 cases) | 0.953 [0.910–0.988] | 0.02 | 0.937 to 0.995 |
| Gdańsk: Inflamed tonsil or pharynx | 72 (26 cases) | 0.925 [0.886–0.967] | 0.08 | 0.906 to 0.803 |
| Gdańsk: Other non-neoplastic lesion | 38 (25 cases) | 0.824 [0.727–0.942] | 0.33 | 0.846 to 0.834 |
| SinaiU-OMP: ameloblastoma (plexiform) | 22 | 0.752 [0.649–0.848] | 0.31 |  |
| SinaiU-OMP: normal | 71 | 0.973 [0.952–0.990] | 0.01 |  |
| SinaiU-OMP: odontogenic keratocyst | 52 | 0.874 [0.815–0.922] | 0.11 |  |
| SinaiU-OMP: pleomorphic adenoma | 50 | 0.761 [0.683–0.837] | 0.29 |  |

### S2.4 Encoders and resolutions (Table S4)

AUROC of the method after self-training on the nine leave-one-dataset-out sets.

| Test set | UNI, 0.40 | UNI, 0.40 + 0.57 | Phikon-v2, 0.40 + 0.57 | Both encoders, 0.40 | Both encoders, 0.40 + 0.57 (final) |
|---|---|---|---|---|---|
| Rahman 100× | 0.875 | 0.895 | 0.870 | 0.879 | 0.893 |
| Rahman 400× | 0.819 | 0.833 | 0.840 | 0.824 | 0.841 |
| ORCHID, normal against carcinoma | 0.877 | 0.897 | 0.862 | 0.879 | 0.899 |
| TCGA | 0.982 | 0.968 | 0.939 | 0.992 | 0.977 |
| NDB-UFES, fine | 0.950 | 0.955 | 0.960 | 0.952 | 0.959 |
| NDB-UFES, coarse | 0.910 | 0.926 | 0.943 | 0.923 | 0.939 |
| Alexandria 400× (development subset) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| OCDC | 0.972 | 0.971 | 0.957 | 0.970 | 0.972 |
| ORCHID, OSMF against carcinoma | 0.903 | 0.922 | 0.882 | 0.900 | 0.924 |
| **Mean** | **0.921** | **0.930** | **0.917** | **0.924** | **0.934** |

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

| Test set | Short prompts | Sentence prompts |
|---|---|---|
| Rahman 100× | 0.672 | 0.724 |
| Rahman 400× | 0.696 | 0.713 |
| ORCHID, normal against carcinoma | 0.797 | 0.755 |
| NDB-UFES, coarse | 0.759 | 0.737 |
| NDB-UFES, coarse (dysplasia vs OSCC) | 0.691 | 0.657 |
| NDB-UFES, fine | 0.873 | 0.874 |
| NDB-UFES, fine (dysplasia vs OSCC) | 0.796 | 0.778 |

### S2.7 Label-free statistics and achieved performance (Table S7)

Criterion fixed beforehand: a statistic would be called useful if its Spearman correlation with the ensemble's
AUROC over the test settings were at least 0.7 and every setting with AUROC below 0.90 lay in its lowest third.

| Test setting | AUROC of the ensemble | Mean pairwise correlation | Leading-component share | Mixture separation (Ashman's D) | Prevalence |
|---|---|---|---|---|---|
| Gdańsk, benign tumours against carcinoma | 0.831 | 0.397 | 0.469 | 3.51 | 0.47 |
| Gdańsk, all non-malignant against carcinoma | 0.837 | 0.364 | 0.424 | 2.85 | 0.34 |
| Rahman 400× | 0.841 | 0.583 | 0.612 | 3.56 | 0.72 |
| Gdańsk, non-neoplastic against carcinoma | 0.842 | 0.370 | 0.431 | 2.81 | 0.55 |
| SinaiU-OMP, normal and benign against OSCC | 0.860 | 0.382 | 0.423 | 2.63 | 0.33 |
| ORCHID, normal against carcinoma | 0.878 | 0.402 | 0.442 | 2.68 | 0.88 |
| Rahman 100× | 0.883 | 0.554 | 0.580 | 3.08 | 0.84 |
| ORCHID, OSMF against carcinoma | 0.901 | 0.438 | 0.482 | 2.83 | 0.77 |
| NDB-UFES, coarse | 0.912 | 0.596 | 0.645 | 4.08 | 0.61 |
| OCDC | 0.942 | 0.544 | 0.574 | 3.63 | 0.36 |
| NDB-UFES, fine | 0.950 | 0.738 | 0.751 | 5.16 | 0.62 |
| SinaiU-OMP, normal against OSCC | 0.954 | 0.416 | 0.468 | 3.10 | 0.57 |
| Alexandria 100× (held out) | 0.965 | 0.572 | 0.617 | 3.47 | 0.50 |
| TCGA | 0.978 | 0.377 | 0.416 | 2.66 | 0.83 |
| CPTAC | 0.990 | 0.580 | 0.611 | 3.82 | 0.62 |
| Alexandria 400×, unseen OSCC images (held out) | 1.000 | 0.738 | 0.749 | 6.26 | 0.45 |
| Alexandria 400× (development subset) | 1.000 | 0.400 | 0.427 | 5.47 | 0.11 |
| **Spearman correlation with AUROC** |  | **+0.40** | **+0.24** | **+0.48** |  |
| Same, carcinoma subsampled to 10% |  | +0.09 | +0.12 | +0.50 |  |

### S2.8 Resolution estimation (Table S8)

| Check | True | Estimated | Note |
|---|---|---|---|
| Multi-OSCC, ratio middle : lowest magnification | 2.52 | 2.32 | 50% / 82% of sections within 10% / 25% |
| Multi-OSCC, ratio highest : middle magnification | 2.00 | 2.04 | 53% / 94% of sections within 10% / 25% |
| Multi-OSCC, ratio highest : lowest magnification | 5.10 | 4.71 | 35% / 85% of sections within 10% / 25% |
| Rahman 100×, no Rahman tile in the bank (µm per pixel) | 0.64 | 0.715 |  |
| Rahman 400×, no Rahman tile in the bank (µm per pixel) | 0.16 | 0.421 | the bank then holds nothing finer than 0.25 µm per pixel |
| TCGA tiles from hospitals held out of the bank | stated in the file | typical error factor 1.05 | 75% of single tiles within 25% |

### S2.9 Verification of the software tool (Table S9)

| Run from original image files | AUROC: ensemble / + self-training / + anchored | Sensitivity | Specificity |
|---|---|---|---|
| CPTAC, stored features: maximum difference from the pre-specified method, per slide | 0 |  |  |
| SinaiU-OMP, normal and OSCC; resolution as stored; ten normal reference images | 0.954 / 0.990 / 0.985 | 0.85 / 0.97 / 0.97 | 0.95 / 0.87 / 0.92 |
| SinaiU-OMP, all images; resolution as stored; ten normal reference images | 0.860 / 0.881 / 0.870 | 0.86 / 0.97 / 0.97 | 0.66 / 0.50 / 0.49 |
| SinaiU-OMP, all images; resolution as stored; ten reference images from all negatives | 0.860 / 0.881 / 0.860 | 0.42 / 0.61 / 0.44 | 0.95 / 0.90 / 0.94 |
| SinaiU-OMP, normal and OSCC; resolution estimated by the tool | 0.954 / 0.989 / 0.983 | 0.88 / 0.97 / 0.96 | 0.92 / 0.80 / 0.83 |
| SinaiU-OMP, all images; resolution estimated by the tool | 0.864 / 0.889 / 0.871 | 0.92 / 0.97 / 0.96 | 0.61 / 0.48 / 0.50 |
| tcga slide files ten normal 16 tiles | 0.981 / 0.977 / 0.988 | 0.96 / 1.00 / 1.00 | 0.86 / 0.93 / 0.93 |

### S2.10 Secondary analyses

*ORCHID aggregated by patient (Table S10).*

| Question (1280×960 images) | Patients, negative / positive | Method, by image | Method, by patient | In-domain, by patient |
|---|---|---|---|---|
| Normal against cancer | 3 / 75 | 0.903 | 0.978 [0.934–1.000] | 0.991 [0.961–1.000] |
| OSMF against cancer | 13 / 75 | 0.906 | 0.972 [0.929–0.997] | 0.986 [0.963–1.000] |
| Normal and OSMF against cancer | 16 / 75 | 0.908 | 0.972 [0.933–0.997] | 0.959 [0.912–0.993] |

*Tumour grade (Table S11).* Poorly against well differentiated carcinoma, by patient, with base classifiers
trained on the other datasets only (UNI features). The resolution used for CPTAC was chosen beforehand as the one
with the highest mean over the three other datasets, and CPTAC was tested once (criterion: 0.70 or more with an
interval excluding 0.5). Grade and tumour site are associated in CPTAC; within one site the result was about 0.8.

| Dataset held out | Other datasets only | In-domain reference |
|---|---|---|
| ORCHID, 1280×960 images (India) | 0.79 [0.56–0.99] | 0.92 [0.79–1.00] |
| TCGA (mostly USA) | 0.81 [0.71–0.89] | 0.81 [0.73–0.89] |
| Multi-OSCC (China) | 0.79 [0.75–0.82] | 0.92 [0.90–0.95] |
| CPTAC, held out; resolution chosen beforehand (0.57 µm per pixel) | 0.88 [0.73–0.98] |  |

### S2.11 Age, sex, tumour site and performance within groups (Tables S12 to S14)

Three datasets publish age and sex per patient or case: TCGA and CPTAC (open-access case records of the Genomic
Data Commons) and the Gdańsk catalogue (its own fields). The analysis was added after all tests and is
descriptive. Groups were fixed before any value was computed: sex as recorded, and age below or from 60 years.
Scores are those of the pre-specified method exactly as tested; the AUROC of a group uses that group's WSIs only,
positive and negative, and a group with fewer than five patients or cases on either side is not reported.

*Table S12. Patients or cases behind the positive and the negative WSIs.* In TCGA and CPTAC the normal tissue
comes from patients who also have a tumour WSI.

| Dataset and class | WSIs | Patients or cases | Age in years, median (range) | Female / male |
|---|---|---|---|---|
| TCGA-HNSC, carcinoma | 170 | 170 | 61 (24–89) | 39 / 131 |
| TCGA-HNSC, normal tissue | 35 | 35 | 64 (32–87) | 12 / 23 |
| CPTAC-HNSCC, carcinoma | 111 | 110 | 62 (23–81) | 14 / 96 |
| CPTAC-HNSCC, normal tissue | 69 | 67 | 62 (23–81) | 7 / 60 |
| Gdańsk, carcinoma | 151 | 37 | 65 (23–82) | 7 / 28; 2 not stated |
| Gdańsk, non-neoplastic | 126 | 59 | 45 (3–94) | 28 / 30; 1 not stated |

*Table S13. AUROC [95% interval] of the pre-specified method within each group (patients or cases, negative /
positive).*

| Dataset and unit | All | Female | Male | Under 60 years | 60 years or over |
|---|---|---|---|---|---|
| TCGA-HNSC, by WSI (leave-one-dataset-out) | 0.977 [0.952–0.994] (35 / 170) | 0.991 [0.968–1.000] (12 / 39) | 0.972 [0.944–0.993] (23 / 131) | 0.981 [0.949–1.000] (14 / 74) | 0.974 [0.938–1.000] (21 / 96) |
| CPTAC-HNSCC, by WSI (held out) | 0.995 [0.988–1.000] (67 / 110) | 1.000 [1.000–1.000] (7 / 14) | 0.995 [0.988–1.000] (60 / 96) | 0.996 [0.988–1.000] (26 / 44) | 0.995 [0.986–1.000] (41 / 66) |
| Gdańsk, non-neoplastic against carcinoma, by WSI (held out) | 0.898 [0.845–0.945] (59 / 37) | 0.842 [0.636–0.968] (28 / 7) | 0.913 [0.875–0.954] (30 / 28) | 0.915 [0.861–0.985] (42 / 11) | 0.919 [0.861–0.968] (17 / 26) |
| Gdańsk, non-neoplastic against carcinoma, by case (held out) | 0.954 [0.910–0.987] (57 / 37) | 0.852 [0.663–0.983] (28 / 7) | 0.978 [0.938–1.000] (29 / 28) | 0.960 [0.893–1.000] (41 / 11) | 0.957 [0.881–1.000] (16 / 26) |

*Table S14. AUROC [95% interval] by site of the tumour (patients, negative / positive).* TCGA and CPTAC cover the
whole head and neck. A patient's normal-tissue WSI is counted with that patient's tumour site. Oral cavity: tongue
other than its base, floor of mouth, gum, cheek and other mouth, lip, palate, and lesions coded as overlapping lip,
oral cavity and pharynx. The grouping for CPTAC is the one used on the day of its test; the same rule was applied
to TCGA afterwards.

| Dataset | Oral cavity | Larynx | Oropharynx or hypopharynx |
|---|---|---|---|
| TCGA-HNSC (leave-one-dataset-out) | 0.967 [0.932–0.994] (25 / 74) | 0.975 [0.917–1.000] (9 / 48) | too few (1 / 47) |
| CPTAC-HNSCC (held out) | 0.985 [0.959–0.999] (24 / 53) | 1.000 [1.000–1.000] (37 / 49) | too few (4 / 6) |

### S2.12 Published label-free adaptation methods (Table S15)

The methods of S1.9 on the same features, test settings, subsamples and reference-image draws as Table S1, so that
every row can be read beside the rows of this study (repeated at the foot of the table from Table S1). Mean AUROC
over the test settings on the images other than the ten reference images, with the lowest setting in parentheses,
and the number of settings in which the method was above the pooled classifier it starts from; for the datasets at
their own prevalence (14 settings) and with carcinoma subsampled to 10% of each dataset (11 settings).

| Method | Own prevalence: mean (lowest) | Above pooled | Carcinoma 10%: mean (lowest) | Above pooled |
|---|---|---|---|---|
| Pooled classifier, no adaptation | 0.913 (0.769) |  | 0.909 (0.808) |  |
| Test-time normalisation (AdaBN) | 0.909 (0.768) | 2 of 14 | 0.906 (0.803) | 2 of 11 |
| CORAL | 0.863 (0.641) | 1 of 14 | 0.888 (0.718) | 2 of 11 |
| T3A, M = 20 | 0.917 (0.813) | 6 of 14 | 0.921 (0.786) | 6 of 11 |
| T3A, M = 100 | 0.929 (0.835) | 8 of 14 | 0.901 (0.761) | 6 of 11 |
| T3A, no filter | 0.937 (0.806) | 10 of 14 | 0.891 (0.607) | 5 of 11 |
| Tent, online | 0.910 (0.771) | 3 of 14 | 0.906 (0.803) | 2 of 11 |
| Tent, offline | 0.912 (0.774) | 4 of 14 | 0.907 (0.804) | 2 of 11 |
| SHOT | 0.806 (0.119) | 4 of 14 | 0.546 (0.104) | 1 of 11 |
| SHOT, learning rate 0.001 (added afterwards) | 0.766 (0.114) | 4 of 14 | 0.570 (0.109) | 1 of 11 |
| DANN | 0.919 (0.858) | 6 of 14 | 0.903 (0.805) | 4 of 11 |
| Pooled classifier + self-training (this study's step) | 0.934 (0.817) | 11 of 14 | 0.853 (0.624) | 1 of 11 |
| Ensemble (this study) | 0.932 (0.841) | 7 of 14 | 0.921 (0.790) | 6 of 11 |
| Ensemble + self-training (this study, pre-specified) | 0.947 (0.840) | 11 of 14 | 0.857 (0.542) | 4 of 11 |
| Ensemble + anchored self-training (this study) | 0.947 (0.845) | 12 of 14 | 0.920 (0.789) | 5 of 11 |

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

| Tiles | Summary of tile scores | Non-neoplastic: by WSI / by case | Benign tumours: by WSI / by case | All non-malignant: by WSI / by case | Mean by WSI | Meets the rule |
|---|---|---|---|---|---|---|
| 16 | mean of top 30% | 0.842 / 0.935 | 0.831 / 0.892 | 0.837 / 0.908 | 0.837 | tested setting |
| 16 | mean of top 10% | 0.875 / 0.947 | 0.868 / 0.912 | 0.870 / 0.923 | 0.871 | yes |
| 16 | mean of top 5 | 0.842 / 0.935 | 0.831 / 0.892 | 0.837 / 0.908 | 0.837 | no |
| 16 | maximum | 0.885 / 0.943 | 0.878 / 0.917 | 0.880 / 0.924 | 0.881 | yes |
| 32 | mean of top 30% | 0.851 / 0.940 | 0.841 / 0.900 | 0.846 / 0.913 | 0.846 | no |
| 32 | mean of top 10% | 0.890 / 0.944 | 0.883 / 0.916 | 0.886 / 0.923 | 0.886 | yes |
| 32 | mean of top 5 | 0.881 / 0.944 | 0.876 / 0.913 | 0.878 / 0.921 | 0.878 | yes |
| 32 | maximum | 0.915 / 0.938 | 0.907 / 0.927 | 0.910 / 0.927 | 0.911 | yes |
| 64 | mean of top 30% | 0.862 / 0.943 | 0.849 / 0.912 | 0.857 / 0.922 | 0.856 | yes |
| 64 | mean of top 10% | 0.902 / 0.951 | 0.897 / 0.934 | 0.900 / 0.938 | 0.900 | yes |
| 64 | mean of top 5 | 0.911 / 0.951 | 0.907 / 0.939 | 0.909 / 0.941 | 0.909 | yes |
| **64** | **maximum** | **0.930 / 0.941** | **0.926 / 0.939** | **0.927 / 0.937** | **0.928** | **yes: selected** |

*Table S17. The tested and the selected setting beside an in-domain reference given the same tiles and summary.*
Added after the selection. Mean over twenty draws of ten reference WSIs, on the WSIs not drawn; 95% intervals with
cases resampled; sensitivity and specificity at the threshold set by the ten reference WSIs. In-domain reference:
the base-classifier recipe trained within the catalogue under case-grouped five-fold cross-validation (UNI, the
better resolution), each WSI scored by the same summary.

*Non-neoplastic WSIs against carcinoma (126 / 151 WSIs; 59 / 37 cases).*

| Setting and method | AUROC by WSI | AUROC by case | Difference from in-domain, by case | Sens. / spec. |
|---|---|---|---|---|
| 16 tiles, top 30%: ensemble | 0.842 [0.790–0.902] | 0.934 [0.872–0.982] | −0.035 [−0.089 to +0.013] | 0.70 / 0.91 |
| 16 tiles, top 30%: + self-training | 0.898 [0.845–0.946] | 0.953 [0.909–0.987] | −0.016 [−0.046 to +0.009] | 0.75 / 0.88 |
| 16 tiles, top 30%: + anchored self-training | 0.880 [0.834–0.930] | 0.953 [0.909–0.986] | −0.016 [−0.050 to +0.016] | 0.74 / 0.88 |
| 16 tiles, top 30%: in-domain reference | 0.973 [0.941–0.992] | 0.969 [0.933–0.994] |  | 0.92 / 0.89 |
| 64 tiles, maximum: ensemble | 0.930 [0.901–0.958] | 0.940 [0.883–0.981] | −0.057 [−0.113 to −0.016] | 0.84 / 0.89 |
| 64 tiles, maximum: + self-training | 0.967 [0.939–0.988] | 0.967 [0.929–0.991] | −0.030 [−0.066 to −0.006] | 0.90 / 0.86 |
| 64 tiles, maximum: + anchored self-training | 0.963 [0.940–0.983] | 0.964 [0.925–0.992] | −0.032 [−0.070 to −0.005] | 0.90 / 0.87 |
| 64 tiles, maximum: in-domain reference | 0.989 [0.970–0.999] | 0.996 [0.987–1.000] |  | 0.96 / 0.88 |

*Benign-tumour WSIs against carcinoma (168 / 151 WSIs; 88 / 37 cases).*

| Setting and method | AUROC by WSI | AUROC by case | Difference from in-domain, by case | Sens. / spec. |
|---|---|---|---|---|
| 16 tiles, top 30%: ensemble | 0.831 [0.769–0.889] | 0.891 [0.823–0.941] | −0.103 [−0.169 to −0.052] | 0.65 / 0.82 |
| 16 tiles, top 30%: + self-training | 0.841 [0.774–0.899] | 0.893 [0.832–0.941] | −0.100 [−0.163 to −0.052] | 0.56 / 0.83 |
| 16 tiles, top 30%: + anchored self-training | 0.844 [0.787–0.898] | 0.905 [0.847–0.948] | −0.089 [−0.147 to −0.046] | 0.64 / 0.83 |
| 16 tiles, top 30%: in-domain reference | 0.990 [0.975–0.999] | 0.993 [0.982–0.999] |  | 0.97 / 0.86 |
| 64 tiles, maximum: ensemble | 0.926 [0.890–0.957] | 0.938 [0.889–0.974] | −0.059 [−0.109 to −0.022] | 0.84 / 0.82 |
| 64 tiles, maximum: + self-training | 0.899 [0.839–0.942] | 0.919 [0.862–0.960] | −0.078 [−0.134 to −0.039] | 0.68 / 0.85 |
| 64 tiles, maximum: + anchored self-training | 0.942 [0.912–0.966] | 0.959 [0.925–0.982] | −0.038 [−0.072 to −0.015] | 0.84 / 0.87 |
| 64 tiles, maximum: in-domain reference | 0.988 [0.967–0.999] | 0.997 [0.991–1.000] |  | 0.96 / 0.85 |

*All non-malignant WSIs against carcinoma (294 / 151 WSIs; 146 / 37 cases).*

| Setting and method | AUROC by WSI | AUROC by case | Difference from in-domain, by case | Sens. / spec. |
|---|---|---|---|---|
| 16 tiles, top 30%: ensemble | 0.837 [0.790–0.889] | 0.908 [0.850–0.952] | −0.083 [−0.137 to −0.037] | 0.64 / 0.88 |
| 16 tiles, top 30%: + self-training | 0.855 [0.804–0.902] | 0.894 [0.843–0.939] | −0.096 [−0.146 to −0.053] | 0.62 / 0.85 |
| 16 tiles, top 30%: + anchored self-training | 0.837 [0.790–0.887] | 0.902 [0.846–0.947] | −0.088 [−0.141 to −0.042] | 0.65 / 0.87 |
| 16 tiles, top 30%: in-domain reference | 0.989 [0.975–0.997] | 0.990 [0.979–0.998] |  | 0.95 / 0.90 |
| 64 tiles, maximum: ensemble | 0.928 [0.902–0.954] | 0.937 [0.890–0.973] | −0.060 [−0.108 to −0.024] | 0.83 / 0.88 |
| 64 tiles, maximum: + self-training | 0.919 [0.882–0.950] | 0.927 [0.887–0.964] | −0.071 [−0.111 to −0.034] | 0.77 / 0.86 |
| 64 tiles, maximum: + anchored self-training | 0.939 [0.916–0.961] | 0.949 [0.913–0.977] | −0.048 [−0.085 to −0.020] | 0.84 / 0.86 |
| 64 tiles, maximum: in-domain reference | 0.992 [0.980–0.999] | 0.997 [0.993–1.000] |  | 0.96 / 0.89 |

*Table S18. The same two settings on 48 frozen-section WSI files of TCGA (24 normal, 24 tumour; base classifiers
without TCGA).* Mean over twenty draws of ten reference WSIs.

| Tiles, summary | Method | AUROC by WSI | Sensitivity / specificity |
|---|---|---|---|
| 16, mean of top 30% | Ensemble | 0.978 | 0.97 / 0.86 |
| 16, mean of top 30% | Ensemble + self-training | 0.973 | 0.95 / 0.86 |
| 16, mean of top 30% | Ensemble + anchored self-training | 0.982 | 0.98 / 0.87 |
| 64, maximum | Ensemble | 0.968 | 0.96 / 0.89 |
| 64, maximum | Ensemble + self-training | 0.977 | 0.99 / 0.86 |
| 64, maximum | Ensemble + anchored self-training | 0.975 | 0.94 / 0.88 |

*Table S19. The same two settings with carcinoma subsampled to 10% of the WSIs of each Gdańsk question.* Whole
cases were drawn until carcinoma made up a tenth of the pool (five subsamples, two draws of ten reference WSIs in
each), as in S2.2. AUROC by WSI on the WSIs not drawn. The planned further validation has a prevalence of this
order.

| Negative WSIs (negative / positive WSIs per subsample) | Setting | Ensemble | Ensemble + self-training | Ensemble + anchored self-training | Sens. / spec., anchored |
|---|---|---|---|---|---|
| Non-neoplastic (126 / 14) | 16 tiles, top 30% | 0.793 | 0.548 | 0.793 | 0.66 / 0.83 |
| Non-neoplastic (126 / 14) | 64 tiles, maximum | 0.886 | 0.575 | 0.886 | 0.75 / 0.87 |
| Benign tumours (168 / 19) | 16 tiles, top 30% | 0.801 | 0.705 | 0.801 | 0.47 / 0.88 |
| Benign tumours (168 / 19) | 64 tiles, maximum | 0.900 | 0.728 | 0.900 | 0.74 / 0.86 |
| All non-malignant (294 / 33) | 16 tiles, top 30% | 0.799 | 0.722 | 0.799 | 0.56 / 0.88 |
| All non-malignant (294 / 33) | 64 tiles, maximum | 0.890 | 0.727 | 0.890 | 0.72 / 0.88 |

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
