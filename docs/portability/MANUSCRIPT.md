# Carrying an oral cancer detector to a laboratory it has never seen, without that laboratory's diagnoses: pre-specified tests, and where it fails

*Draft of 21 December 2026. Authors, affiliations, funding and competing interests: to be completed by the authors.
Every number below is listed with its source file in [`PAPER_NUMBERS.md`](PAPER_NUMBERS.md) (items N1 onwards, given
in square brackets at the end of each paragraph); the figures are drawn by `tools/portability/figures.py` from the
same evidence files. What still has to be done before this can be submitted is in
[`MANUSCRIPT_TODO.md`](MANUSCRIPT_TODO.md).*

## Abstract

**Background.** Histopathology models for oral squamous cell carcinoma (OSCC) published in 2026 either lose most of
their accuracy when moved to another public collection or report near-perfect accuracy on an external one. We asked
what lies behind both, and whether detection can be carried to a laboratory that supplies none of its diagnoses.

**Methods.** We used eleven public collections of haematoxylin-and-eosin pictures and slides from India, Brazil,
Egypt, Poland, China and two multi-centre consortia. Pictures were cut into tiles at two physical scales (about 0.40
and 0.57 µm per pixel) and embedded with two frozen pathology encoders. One classifier ("expert") was trained per
teaching collection, encoder and scale. On a new collection the experts were combined with weights read from how they
agree with each other on its unlabelled pictures, and the combined score then taught a classifier on the collection's
own features. Ten pictures known to hold no cancer set the decision threshold. For four collections kept aside, the
settings and a pass mark (area under the receiver operating characteristic curve, AUROC, within 0.03 of a model
trained inside the collection) were committed to a public repository before any of them was scored, and each was
scored once.

**Results.** Three artefacts explain much of the published picture. In ORCHID, classes were photographed on different
cameras, and image size alone separates normal from cancer with 97.1% accuracy. Whole images differ three- to ten-fold
in physical scale between collections; on one microscope, matching the scale raised transfer between two
magnifications from 0.70–0.72 to 0.86–0.88. And one reported external test set (AUROC 0.9992) is contained, file for
file, in its training set. With each of nine sets held out in turn the method scored 0.84 to 1.00, on average 0.021
below models trained inside them. On the collections kept aside it passed for cancer against normal tissue (CPTAC
0.995 against 1.000 inside; Alexandria 0.975 against 0.998 and 1.000 against 1.000; SinaiU-OMP 0.971 against 1.000)
and failed where benign tumours stood among the non-cancer pictures (SinaiU-OMP 0.867; Gdańsk 0.841 against 0.990) and
on whole surgical slides read from 16 tiles (Gdańsk 0.898 against 0.973). Over 14 scored settings, one model trained
on all teaching collections pooled reached 0.913 on average, the experts' agreement-weighted combination 0.932, and
the full method 0.947 (0.934 for the pooled model given the same last step). The self-teaching step fell below the
combination when cancer was thinned to a tenth of a collection's pictures (0.857 against 0.921); a variant anchored on
the ten known non-cancer pictures held 0.920. A second classifier that had seen benign tumours raised the Gdańsk
benign-tumour result by 0.104 [0.059 to 0.158] in a pre-specified run, lowered the non-tumour result by 0.052 in the
same run, and was not adopted. No label-free reading of the experts' agreement followed the accuracy actually reached.

**Conclusions.** Detection of OSCC against normal and non-tumour tissue can be carried to unseen laboratories without
their diagnoses, to within a few points of a model trained there, once pictures are compared at the same physical
scale. It does not yet carry to benign tumours, to whole slides sampled sparsely, or, with naive self-teaching, to
material in which cancer is rare; and a laboratory cannot tell from the scores alone how well it is served.

## 1. Introduction

Cancers of the lip and oral cavity were estimated at 452,205 new cases and 194,108 deaths worldwide in 2024 [1], and
their diagnosis rests on haematoxylin-and-eosin (H&E) sections read by a pathologist. Deep-learning models that
separate OSCC from normal oral mucosa on such pictures report accuracies near 1.0 inside the collection they were
trained on. Two things make those figures hard to use. The first is that models lose most of their accuracy on
pictures from another laboratory. In work published in 2026, models that reached an AUROC of 0.95 on the most used
public collection fell to 0.50 to 0.58 on a second one [2]; nine encoder configurations that scored 0.95 to 0.99
inside their collections scored 0.34 to 0.72 when one oral collection was held out [3]; a model scored 0.857 on
pictures from its authors' own hospital against 0.980 at home [4]; and another scored 0.71 on a Brazilian collection
until part of it was retrained on 400 of that collection's pictures, which gave 0.93 [5]. The second is that the
benchmarks themselves are fragile: the most used public collection carries no patient identifiers and contains
pictures filed under both labels [2], a widely used re-upload of it appears to mix the originals with augmented copies
[6], and site-specific signatures are known to let a model read the source of a slide instead of the disease [7].

A laboratory that wants to use such a model is therefore asked either to trust accuracy measured elsewhere or to label
its own pictures and train again. We examined a third route: keep one classifier per teaching collection and combine
them on the new laboratory's unlabelled pictures by how far they agree with each other. The combining step is the
spectral meta-learner of Parisi and colleagues [8], which ranks and weights two-class classifiers without labels on
the assumption that they err independently. It has been used to combine one classifier per person on a new person's
unlabelled brain-signal recordings [9], and within a calibration method for the same setting that also asks for a few
labels [10]. We found no use of it in pathology. Our contribution is therefore not the recipe but four things about
its use here: (i) an account of three artefacts that explain much of the reported failure and success in OSCC
histopathology; (ii) a test of the recipe in which nine sets are held out in turn and four further collections were
kept aside, with the settings and a pass mark fixed publicly before they were scored; (iii) a measured account of
where it fails, namely benign tumours, whole slides sampled sparsely and material in which cancer is rare, with a
repair for the last and a partial one for the first; and (iv) the negative finding that the method cannot tell a
laboratory how well it is doing there.

## 2. Methods

### 2.1 Collections

Table 1 lists the collections and what each was used for. All are public. Throughout, "picture" means one photograph
taken through a microscope or one scanned slide, and "non-cancer" means whatever the collection offers beside
carcinoma: normal mucosa, oral submucous fibrosis (OSMF), leukoplakia without dysplasia, tumour-free tissue of the
same slide, non-tumour lesions, or benign tumours, as stated per row.

**Table 1. Collections.**

| Collection | Origin | Material | Non-cancer / cancer used | Role |
|---|---|---|---|---|
| Rahman et al. [11] | India (Assam) | Camera pictures at 100× and 400×, one microscope and camera; 1,224 pictures from 230 patients | 100×: 85 / 436; 400×: 190 / 483 (1,194 of 1,224 pictures after removing duplicates and pictures filed under both labels) | Teaching (two sets); held out in turn |
| ORCHID [12] | India | Camera pictures, four image sizes; normal, OSMF, OSCC in three grades | Tested on a sample of 20 pictures per patient: normal 280, OSMF 579, OSCC 1,964. Taught from its 1280×960 camera only | Teaching (clean camera); held out in turn |
| TCGA-HNSC [13] | Mostly USA; 24 hospitals | Scanned frozen-section slides | 35 normal / 170 tumour slides of 195 patients | Teaching; held out in turn |
| NDB-UFES [14] | Brazil (Vitória) | Camera pictures, two magnifications mixed; the version with 237 pictures of 69 patients | Leukoplakia without dysplasia against OSCC: fine 28 / 46, coarse 29 / 45 | Teaching (two sets); held out in turn |
| OCDC [15] | Brazil (Uberlândia) | 1,020 patches of 640 pixels from 15 scanned slides by its description, with tumour outlines | 569 tumour-free / 314 tumour patches of the same slides (seven slide identifiers) | Teaching; held out in turn |
| Alexandria [16] | Egypt | Camera pictures at 100× and 400×; 1,778 files in its repository (its description gives 1,714 pictures of 115 cases) | Seen before the confirmation: 480 normal (28 cases) and 62 OSCC (4 cases) at 400×. Kept aside: 100× 424 / 421 (102 cases); 400× 391 further OSCC pictures | Teaching (the seen quarter); kept aside (the rest) |
| CPTAC-HNSCC [17] | USA and eastern Europe | Scanned slides | 69 normal / 111 tumour slides of 110 patients | Kept aside |
| SinaiU-OMP [18] | Egypt (Sinai) | Camera pictures, mixed magnifications, one picture per case | 71 normal, 96 OSCC, 124 benign lesions (odontogenic keratocyst, ameloblastoma, pleomorphic adenoma); 291 of 300 pictures had a readable scale | Kept aside; later a teacher for the second classifier |
| Gdańsk slides [19] | Poland | Scanned slides of surgical specimens: mouth, throat, larynx, salivary gland, jaw | By a rule fixed from the catalogue text: 151 squamous cell carcinoma (37 cases), 168 benign tumours (88), 126 cysts and inflammation (59); 121 other malignant tumours left out | Kept aside; later a teacher for the second classifier |
| DOLCHID [20] | China (Wuhan) | Camera pictures of jaw cysts and ameloblastoma, one per patient; no cancer | 262 | Tried as an extra teacher; useful in no role |
| Multi-OSCC [21] | China | Camera pictures at three magnifications | 12 patients | Scale audit only |

The Rahman collection has no patient identifiers; its files are numbered in the order they were taken, and
neighbouring numbers are fields of the same slide (mean feature similarity 0.45 and 0.58 for adjacent numbers at the
two magnifications, against 0.005 and 0.023 for any two pictures). Wherever a model was trained inside it, a fifth of
the numbering was held out at a time [N32, N33, N300]. The counts of pictures, of the patients, cases or slides they
come from, and of tiles per picture are in items N287 to N299. No picture is shared between any two collections
(SHA-256 of every file).

### 2.2 Tiles, scale and encoders

Every picture was resampled to two physical scales, about 0.40 and 0.57 µm per pixel, and cut into 224-pixel tiles;
tiles less than half covered by tissue were dropped, and at most 16 tiles per picture were kept at each scale. Scanned
slides were not downloaded: tiles were read over the network, 8 (TCGA, CPTAC) or 16 (Gdańsk) tissue tiles per slide at
random positions. The scale of scanned slides was taken from the files; for camera pictures it was estimated from the
pictures themselves, either from the size of nuclei or by looking up encoder features of probe tiles in a bank of
tiles of known scale (Rahman tiles resampled by known factors and TCGA tiles). Tiles were embedded with two frozen
encoders, UNI [22] and Phikon-v2 [23], using the class-token feature. Both are vision transformers trained without
labels: UNI on about 100 million tiles of 100,426 slides from two Boston hospitals and the GTEx project, with TCGA and
CPTAC purposely left out; Phikon-v2 on about 460 million tiles of public slides that include TCGA and CPTAC (see
Limits).

### 2.3 The method

Figure 1 gives the method in outline.

*Experts.* For every teaching set, encoder and scale, one tile-level logistic regression (L2, C = 0.01) was trained on
that set alone, each class carrying the same total weight. Training ran four rounds; after the first, only the 30% of
tiles of each cancer picture that the current model scored highest counted as cancer tiles. A picture's score is the
mean of its highest-scoring 30% of tiles. With eight teaching sets, two encoders and two scales a new collection is
scored by 32 experts; when a teaching set's own source was the one held out, its experts were left out.

*Combination without labels.* The experts' scores on the new collection's pictures were converted to ranks. Weights
were read from the covariance matrix of the ranked scores across those pictures: if experts err independently, its
off-diagonal part is close to rank one and its leading vector grows with each expert's accuracy [8]. An expert that
disagrees with the rest receives a weight near zero, or a negative one, with no label involved.

*Self-teaching.* A two-component Gaussian mixture was fitted to the combined score. Pictures with a posterior of 0.9
or more for either component served as provisional cancer and non-cancer examples for a logistic regression (C = 0.01)
on the collection's own features (per encoder and scale, the mean of a picture's tiles after standardising by the
collection's own statistics, side by side). If fewer than eight pictures fell on either side, the tenths of pictures
with the highest and the lowest scores were used instead. Every picture was scored by a model fitted without its
patient (five folds), the new and the previous score were averaged by rank, and the step was run twice.

*Threshold.* Ten pictures of the new collection known to hold no cancer set the threshold at their mean score plus
1.2816 standard deviations, so that about nine in ten such pictures fall below it. Sensitivity and specificity are
means over 200 random choices of the ten, measured on the remaining pictures.

*Anchored self-teaching ("version 2").* Developed after the weakness of section 3.6 was found. The non-cancer
component is not fitted: its centre and spread are those of the ten known non-cancer pictures, with a Student-t
allowance for a sample of ten. Only the share, centre and spread of the cancer component are fitted. The known
non-cancer pictures are used as non-cancer examples, there is no fallback when no cancer group is found, and the
weight of the collection's own classifier is 0.5·n/(n + 25), where n is the number of pictures taken as surely cancer.

*A second classifier for benign tumours.* Developed after the failure of section 3.4. A second score is produced by
classifiers trained on a collection that holds benign tumours beside carcinoma (never the one being tested). Pictures
that both scores place surely among the cancers teach "cancer"; pictures that either places surely among the
non-cancers teach "not cancer"; the collection's own classifier is then fitted as above and mixed with the lower of
the two scores. In the revised recipe the second score is the mean of two: one from the benign-holding collection
alone and one from a model trained on all teaching collections and the benign-holding collections together.

### 2.4 Yardstick, intervals and comparisons

For every tested collection a model of the same recipe was trained inside it with whole patients (or cases) held out,
at the better of the two scales, with UNI features. This is the accuracy a laboratory could reach by labelling its own
pictures, and it is the yardstick for the pass mark. AUROC is reported with 95% intervals from resampling patients,
cases or, where no identifier exists, pictures. Differences between two methods on the same pictures were resampled
jointly.

### 2.5 What was fixed beforehand

The nine sets of section 3.2 were each held out from training, but the settings were chosen while looking at them.
Results count as confirmed only on collections that had no part in any choice. For each of the four collections kept
aside, the settings of section 2.3, the questions, the primary question and the pass mark (AUROC within 0.03 of the
yardstick) were written into `docs/portability/CONFIRMATION.md` and pushed to the project's public repository before
the collection was scored; the repository's history shows the order. Each was then scored once. Analyses added after a
run are labelled as such and do not count towards a pass. The same was done for the second classifier: its recipe was
fixed on SinaiU-OMP before it was run once on the Gdańsk slides, and the revised recipe was run once on the three
kept-aside collections without benign tumours against a stated allowance (a loss of no more than 0.01). We describe
this as pre-specified with a publicly dated record, not as pre-registered: no registry was used, and the date of a
repository entry is set by its author.

## 3. Results

### 3.1 Three artefacts behind the published picture

**The camera gives away the class in ORCHID.** Among its 14,705 images, every normal and OSMF image is 1280×960 or
2048×1536 pixels, no cancer image is 2048×1536, and every 2592×1944 or 2880×2048 image is cancer. A rule that looks
only at image size separates normal from cancer with 97.1% accuracy (88.6% balanced). The paper that describes ORCHID
names one imaging system and its preprint two; neither says which classes were photographed on which [12]. Only the
1280×960 camera holds all classes, with three normal patients on it. A model trained on ORCHID's other cameras, where
class and camera coincide, and tested on that camera scored 0.72 to 0.78, against 0.93 to 0.94 for a model trained on
the one camera. A model from another collection is affected too: at a finer tile scale, a Rahman-trained score for
normal tissue sat 2.7 standard deviations higher on one ORCHID camera than on another, and the model that scored 0.91
on the clean camera scored 0.43 on all cameras together. All teaching from ORCHID in this study therefore uses the
1280×960 camera alone [N1–N7, N276–N281].

**Physical scale.** The Rahman collection photographed the same slides at 100× and 400× on one microscope, so moving a
classifier between its two magnifications changes scale and nothing else. With whole images squashed to the encoder's
input size, as most published pipelines do, a model scoring 0.97 to 0.99 inside one magnification scored 0.70
[0.64–0.77] and 0.72 [0.67–0.76] on the other. With both magnifications resampled to one physical scale and tiled, it
scored 0.86 [0.82–0.89] and 0.88 [0.84–0.91]. Between collections the effect is larger: a model trained on Rahman's
whole images scored 0.50 and 0.51 on ORCHID's 1280×960 camera, and the model trained on its 100× pictures scored 0.87
[0.74–0.95] once both collections were brought to the same scale (three normal patients on that camera, so the
interval understates the uncertainty). Scale is not the whole story: the model trained on the 400× pictures of the
same slides reached 0.68 [0.53–0.83] at that scale. Which fields a collection photographed differs too, and is one
reason for keeping one expert per collection [N8–N19].

**An external test set inside its training set.** One 2026 study reports AUROC 0.9992 on an "independent external
validation cohort" of 528 pictures, the 100× part of the Rahman collection (Mendeley Data `ftmp4cvtmb`), after
training and five-fold validation on a public set of 5,192 pictures (Kaggle `mangalmanan/oscc-normal`) [24]. From the
checksums stored in the two archives, all 1,224 files of the Rahman repository are present in that public set under
the same names, with identical size and CRC-32; its remaining 3,968 files are named `aug_*`. Every picture of the
external cohort was therefore among the training pictures. The paper does not mention augmentation or overlap; an
earlier report had noted that a re-upload of the Rahman collection with the same counts appears to consist of the
originals and augmented copies [6] [N30, N31].

### 3.2 Each collection held out in turn

Table 2 gives the method's AUROC on each of nine sets when everything from that set's source is left out of teaching
(Figure 2, upper block). The method scored 0.84 to 1.00. Models trained inside the same sets scored 0.83 to 1.00; the
difference ranged from 0.009 in the method's favour (Rahman 400×) to 0.056 against it (ORCHID, normal against cancer),
with a mean of 0.021. ORCHID's labels describe the patient, not the picture: read by patient on its clean camera, the
same held-out scores give 0.978 [0.934–1.000] against 0.991 for a model trained inside [N34–N85].

**Table 2. Each set held out in turn. AUROC [95% interval].**

| Held out | Non-cancer / cancer | Method, no label from the set | Trained inside the set | Sensitivity / specificity, ten non-cancer pictures |
|---|---|---|---|---|
| TCGA frozen slides | 35 / 170 | 0.977 [0.952–0.994] | 0.999 | 0.94 / 0.86 |
| OCDC | 569 / 314 | 0.972 [0.933–0.992] | 0.986 | 0.93 / 0.86 |
| NDB-UFES, fine | 28 / 46 | 0.959 [0.915–0.990] | 0.958 | 0.90 / 0.87 |
| NDB-UFES, coarse | 29 / 45 | 0.939 [0.891–0.987] | 0.971 | 0.88 / 0.87 |
| Alexandria 400× (the seen quarter) | 480 / 62 | 1.000 [1.000–1.000] | 1.000 | 0.99 / 0.86 |
| ORCHID, OSMF against cancer | 579 / 1,964 | 0.924 [0.892–0.956] | 0.968 | 0.80 / 0.86 |
| ORCHID, normal against cancer | 280 / 1,964 | 0.899 [0.858–0.931] | 0.955 | 0.78 / 0.85 |
| Rahman 100× | 85 / 436 | 0.893 [0.863–0.924] | 0.928 | 0.77 / 0.85 |
| Rahman 400× | 190 / 483 | 0.841 [0.810–0.868] | 0.832 | 0.66 / 0.84 |

### 3.3 Collections kept aside

Table 3 and the lower block of Figure 2 give the pre-specified runs. For cancer against normal tissue the method
passed on all three collections that pose that question: CPTAC, Alexandria (both sets) and SinaiU-OMP. Two of the
passes are narrow: Alexandria 100× by 0.007 and SinaiU-OMP by 0.001. It failed on the secondary question of
SinaiU-OMP, in which three benign lesions stand among the non-cancer pictures, and on all three questions of the
Gdańsk slides, the primary one included [N86–N157].

**Table 3. Collections kept aside: settings and pass mark fixed beforehand, each run once. AUROC [95% interval].**

| Collection and question | Non-cancer / cancer | Method, no label | Trained inside | Sensitivity / specificity | Within 0.03 |
|---|---|---|---|---|---|
| CPTAC, normal against tumour slides (primary) | 69 / 111 | 0.995 [0.988–1.000] | 1.000 | 0.98 / 0.86 | yes |
| Alexandria 100×, normal against OSCC (primary) | 424 / 421 | 0.975 [0.950–0.993] | 0.998 | 0.92 / 0.86 | yes |
| Alexandria 400×, unseen OSCC pictures against its normal pictures | 480 / 391 | 1.000 [1.000–1.000] | 1.000 | 1.00 / 0.85 | yes |
| SinaiU-OMP, normal against OSCC (primary) | 71 / 96 | 0.971 [0.950–0.990] | 1.000 | 0.92 / 0.85 | yes |
| SinaiU-OMP, normal and benign lesions against OSCC | 195 / 96 | 0.867 [0.818–0.909] | 0.999 | 0.62 / 0.86 | **no** |
| Gdańsk, non-tumour slides against carcinoma (primary) | 126 / 151 | 0.898 [0.845–0.945] | 0.973 | 0.76 / 0.85 | **no** |
| Gdańsk, benign tumours against carcinoma | 168 / 151 | 0.841 [0.770–0.898] | 0.990 | 0.59 / 0.83 | **no** |
| Gdańsk, all non-cancer slides against carcinoma | 294 / 151 | 0.855 [0.799–0.902] | 0.989 | 0.63 / 0.84 | **no** |

Analyses added after the runs, which do not count towards a pass, help to read these results. On CPTAC, experts taught
only by camera pictures from India, Brazil and Egypt (no TCGA, no OCDC) reached 0.976 [0.959–0.992] on its scanned
slides. On Alexandria 100×, the coarsest material in the study at about 1.0 µm per pixel, the setting used before the
two-scale, two-encoder setting was frozen scored 0.926 and would have failed. SinaiU-OMP mixes magnifications within
one image size; with the scale read for each picture instead of once per image size, its primary question scored 0.990
and its secondary one 0.881. The Gdańsk slides are whole surgical specimens whose diagnosis belongs to the case, and
79 of its 151 carcinoma slides come from seven laryngeal cases; read by case, the primary question scored 0.954
against 0.969 for a model trained inside, while benign tumours against carcinoma stayed at 0.896 against 0.994
[N91–N94, N101, N123–N136, N166–N171].

### 3.4 Benign tumours

No teaching collection holds a benign tumour, and the method does not tell carcinoma from one. On the Gdańsk slides,
benign jaw tumours scored 0.673 [0.457–0.869] against carcinoma and 36% of them were called cancer at the ten-picture
threshold; benign salivary tumours scored 0.856 with 16% called cancer; papillomas (0.984) and cysts (0.953) were not
affected. On SinaiU-OMP 31% of the ameloblastoma pictures and 29% of the pleomorphic adenoma pictures were called
cancer, against fewer than 1% of the normal pictures [N159–N165, N282–N285].

A second classifier taught by a collection with benign tumours closes part of the gap (Figure 5). With the recipe
fixed on SinaiU-OMP and then run once on the Gdańsk slides, with SinaiU-OMP as its only benign-holding teacher, benign
tumours against carcinoma rose from 0.841 to 0.945 [0.914–0.974], a gain of 0.104 [0.059 to 0.158], and sensitivity at
the ten-picture threshold rose from 0.59 to 0.84. In the same run the primary question fell from 0.898 to 0.846 (a
change of −0.052 [−0.102 to −0.005]). The recipe therefore missed its "must not break" mark and was not adopted. By
kind of slide, the gain is on the benign tumours (jaw tumours 0.64 to 0.89, salivary tumours 0.84 to 0.94) and the
loss on inflamed tonsil and throat (0.91 to 0.80) [N172–N191].

A revised recipe was then chosen by a rule written beforehand, on both collections with benign tumours and the nine
sets of Table 2. In development it scored 0.939 on SinaiU-OMP's benign question and 0.930 on Gdańsk's, with 0.989 and
0.889 on their questions without benign tumours. Run once on the three kept-aside collections without benign tumours
it kept their results (CPTAC 0.995 to 0.995, Alexandria 100× 0.975 to 0.989, Alexandria 400× 1.000 to 1.000), within
the stated allowance. Its benign-tumour figures come from development on the only two public collections that pair
benign tumours with carcinoma and are not confirmed; a plan for a small confirmation on a further collection is fixed
(section 3.9). A classifier trained to recognise benign tumours as such did not carry between the two collections
(0.63 and 0.60) [N192–N205].

### 3.5 What each part is worth

Figure 3 compares, over the 14 settings scored so far and in the same footing, the usual way to use several
collections (one classifier trained on all of them pooled) with the parts of the method. Experts taken one at a time
average 0.833, ranging from 0.601 for the worst to 0.951 for the best, which cannot be picked without labels. Their
plain average reaches 0.925, weighting by agreement 0.932, and self-teaching 0.947. One pooled model reaches 0.913
(0.909 when every collection is standardised by its own statistics). The combination is thus 0.018 above the pooled
model on average; by collection the difference runs from −0.018 (NDB-UFES fine) to +0.109 (ORCHID), and on the scanned
slides (TCGA, CPTAC, Gdańsk) the pooled model is as good or slightly better. Given the same self-teaching step, the
pooled model reaches 0.934 (0.935 with the anchored step), so that like for like the experts are 0.012 to 0.013 ahead
[N322–N326]. Most of the method's accuracy comes from averaging experts (+0.092 over a single expert); weighting by
agreement adds little on average (+0.006), and self-teaching adds 0.016. Reading the weights from ten unlabelled
pictures instead of all of them changed the combination by 0.001 on average and by at most 0.021 in 19 of 20 drawings
[N206–N233].

The second scale and the second encoder also add little on average over the nine sets of Table 2: 0.921 with UNI at
one scale, 0.930 with UNI at both, 0.917 with Phikon-v2 alone at both, and 0.934 with both encoders at both scales,
single sets moving between −0.005 and +0.029. Where the choice mattered was the coarsest kept-aside set (section 3.3)
[N316–N321].

### 3.6 When cancer is rare

In all results above, cancer made up between a tenth and nine tenths of a collection's pictures. In practice it may be
rarer. We thinned the cancer pictures of every collection to a half, a quarter, a tenth, a twentieth and a fiftieth of
the pool, keeping every non-cancer picture (Figure 4). The experts' combination was unaffected (0.932 as the
collections are, 0.923 at a tenth, 0.944 at a fiftieth). The self-teaching step was not: its mean fell to 0.855 at a
tenth and 0.862 at a fiftieth, and in single collections far further (CPTAC 0.994 to 0.823 at a tenth; SinaiU-OMP
0.989 to 0.798; Gdańsk 0.898 to 0.563). With no cancer group for the mixture to find, the step teaches itself from the
highest-scoring non-cancer pictures [N234–N257].

Among candidates compared by a rule written before the comparison, the anchored variant of section 2.3 was chosen. It
keeps what self-teaching gains where cancer is common (0.947 as the collections are) and stays with the combination
where it is rare (0.922 at a tenth, 0.942 at a fiftieth); its largest loss against the combination in any cell was
0.009, against 0.281 for the step as frozen. This is a result of development on collections already scored, not a
confirmation [N234–N248]. The same anchoring applied to the two-classifier recipe of section 3.4 held the
benign-tumour questions at 0.83 to 0.92 at a tenth and a twentieth, where the unanchored recipe fell to 0.72 to 0.82,
at the price of part of its gain where cancer is common (SinaiU-OMP 0.940 to 0.916; Gdańsk 0.929 to 0.899)
[N258–N265].

### 3.7 The method cannot tell how well it is doing

A laboratory that runs the method receives scores and no accuracy. We tested, with the rule fixed first, whether three
label-free readings of the experts' scores follow the accuracy actually reached: the mean correlation between experts,
the share of their common direction, and the separation of two groups in the combined score. Over 17 settings their
rank correlations with AUROC were +0.40, +0.24 and +0.48, and none placed the weakly served collections among its
lowest third. The readings also moved more with the share of cancer than with accuracy. A distance from the teaching
tiles in feature space, tried earlier, did not single out the benign tumours either (0.47 against the carcinoma
pictures). The method gives no warning where it fails [N266–N271, N286].

### 3.8 One command for a new laboratory

The method is packaged as one command (`tools/portability/new_lab.py`) that takes a folder of pictures and a list of
ten or more known non-cancer pictures, reads the scale from the pictures if it is not given, and writes one row per
picture with the combination, the frozen method's score and the anchored score, and a flag at the ten-picture
threshold. On the stored features of CPTAC its frozen score equals the confirmed method's slide for slide (largest
difference 0). Run from the original pictures of SinaiU-OMP with the stored scale readings it reproduced the stored
results (0.990 for normal against OSCC; 0.881 with the benign lesions in the folder). Run from nothing but the
pictures and ten normal ones, reading every picture's scale itself, it gave 0.989 and 0.889 [N272–N275, N301–N309,
N327–N336].

The run from pictures also showed what the ten known non-cancer pictures do. With only normal and OSCC pictures in the
folder and ten normal pictures handed over, the flag of the anchored score caught 97% of the cancers and spared 92% of
the normal pictures. With the benign lesions added to the folder and the same ten normal pictures, it still caught 97%
of the cancers but spared only 49% of the non-cancer pictures, flagging 61% to 82% of each kind of benign lesion. With
ten pictures drawn from all the non-cancer material instead (six normal, four benign), it spared 94% and caught 44%.
The ten pictures move the threshold; they do not repair the separation of carcinoma from benign tumours [N301–N315].

### 3.9 A further confirmation, planned

One further public collection, HISTAI [25], holds slides of mouth, throat and salivary gland with diagnoses in its
case list: by a rule fixed on the text of the list alone, 15 carcinoma cases, 40 benign-tumour cases and 244
non-tumour cases. Access to its slides was requested on 19 December 2026 and had not been granted when this draft was
written. The plan for its single run is fixed in `CONFIRMATION.md` (sections 14 and 16): the frozen method, the
combination alone, the anchored variant and both two-classifier recipes on the same tiles, by case, with stated marks,
including the prediction that at HISTAI's low share of cancer the frozen self-teaching step scores below its own
combination. [RESULTS TO BE ADDED AFTER THE RUN; NOT YET RUN.]

## 4. Discussion

**What the results add.** Three statements about OSCC histopathology models can be made more firmly than before.
First, much of the reported collapse between public collections comes from comparing pictures at different physical
scales, and some of the reported success from benchmarks that do not test what they appear to: a collection in which
the camera gives away the class, and an external set contained in the training set. The scale explanation was proposed
by Hua and Zhou, who wrote that the binding constraint between these two collections is field-of-view scale rather
than stain; their one scale experiment on the second collection, a centre crop, zooms further in and did not help [2].
Bringing both collections to the same microns per pixel did. Second, once scale is matched, detection of carcinoma
against normal and non-tumour tissue carries to laboratories the model has never seen, without their diagnoses, to
within a few points of a model trained there: on nine sets held out in turn and on three of four collections kept
aside under a pass mark fixed beforehand. Third, the same method fails, by that same pass mark, where diagnosis is
hard: benign tumours of the jaws and salivary glands are called cancer too often, as detectors in other organs have
been shown to do with benign mimics [26, 27].

**What is not new.** The recipe is borrowed [8, 9, 10], and the ablation says plainly where its value lies: in keeping
one expert per collection and averaging them. Weighting by agreement, the step that gives the recipe its name, added
0.006 on average. Against one model trained on the pooled collections the gain was 0.018 on average (0.013 when both
are followed by self-teaching) and concentrated in a few collections, above all ORCHID, where a pooled model does
poorly; on scanned slides the pooled model did as well. A reader who wants the simplest method that carries can take
the experts' plain average, or one pooled model, at matched scale: both stay within about two points of the full
method's combination. What the comparison supports is the matching of scale and the honest test, more than the
particular way of combining.

**Self-teaching and the share of cancer.** The self-teaching step earned 0.016 on average and cost up to 0.28 when
cancer was rare. That self-training reinforces an initial error is well known [28], a change in the share of the
classes between training and use is the label-shift problem [29], and a published normals-only method for a new site
fell from 0.91 to 0.57 when tumour made up 1% of the unlabelled pool, on lymph-node patches [3]; what our measurements
add is the size of the effect for this recipe and a repair that uses only what the laboratory hands over anyway. The
repair has not been confirmed on untouched data. Until it is, the experts' combination, which does not depend on the
share of cancer, is the safe score.

**Whole slides.** The one test on scanned surgical specimens failed by slide and came close by case. Sixteen tiles
drawn at random from a large specimen need not show the tumour, and a slide's label belongs to the case. We did not
repair this, and the method as tested should not be read as a whole-slide method.

**Limits.** The evidence is from public collections, not from a working laboratory: there are no prospective cases, no
patients of our own and no comparison with pathologists. Four kept-aside collections is a small number, and two of the
three passes are narrow; the pass margin of 0.03 was our own choice. Several sets are small (74 pictures in each
NDB-UFES set, 35 normal slides in TCGA, three normal patients on ORCHID's clean camera, seven slide identifiers in
OCDC, cancer pictures from four cases in the seen quarter of Alexandria), and figures this close to 1.0 cannot
separate two good models. The yardstick models are flattered where class and source coincide inside a collection, as
in SinaiU-OMP. The "no labels" of the title needs its qualifier: ten known non-cancer pictures are labels of a kind.
Both encoders were trained on large slide archives; the experts built on them are not independent, which the combining
step assumes and without which it can be far from optimal [30], and we did not compare further encoders. Phikon-v2's
own training set, though unlabelled, includes TCGA and CPTAC slides [23], so those two collections are not equally
unseen by both encoders; UNI's holds neither [22]. With UNI alone at both scales CPTAC scored 0.996 [0.990–1.000] and
TCGA held out 0.968 (0.939 with Phikon-v2 alone), so neither result rests on that exposure [N337–N339]. The scale of
camera pictures is an estimate; two scales a factor of 1.4 apart were used partly to bracket its error. Labels of the
public collections describe the patient or the case, not the picture, and no pathologist has yet reviewed the pictures
on which the method and the labels disagree. Finally, the method cannot tell a laboratory how well it is doing there
(section 3.7): a laboratory must check it against its own diagnoses for a sample of cases before relying on it, as any
such tool requires.

**What would change the picture.** A consecutive series from one laboratory the method has never seen, read by
pathologists and including benign tumours, inflammatory lesions and dysplasia, with the settings frozen beforehand; a
repair for whole slides; and a third collection that pairs benign tumours with carcinoma, so that the second
classifier has two teachers and a clean test.

## 5. Declarations

**Data.** All collections are public and are cited in Table 1. No new patient data were collected. Encoder features of
every picture used, the lists of slides and cases, and all result files are in the project's repository; raw pictures
are fetched from their sources by the scripts named in `RESUME.md`.

**Code.** `https://github.com/ORION2809/OSCC`, directory `tools/portability/`. The frozen method is `portable.py`; the
anchored step `adapt2.py`; the second classifier `benign_aware.py`; the one-command tool `new_lab.py`. The dated
record of what was fixed before each run is `docs/portability/CONFIRMATION.md`.

**Licences.** UNI and several collections (Gdańsk slides, HISTAI) are licensed for non-commercial use.

**Use of AI tools.** The analysis code, the figures and this draft were prepared with an AI coding assistant (Claude,
Anthropic) working under the authors' direction. The authors must verify the analyses and the text and take
responsibility for them before submission; the wording of this statement should follow the target journal's policy.

**Acknowledgements required by the data sources.** Data used in this publication were generated by the National Cancer
Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC). The results shown here are in part based upon data
generated by the TCGA Research Network: https://www.cancer.gov/tcga.

**Ethics, funding, competing interests, author contributions.** To be completed by the authors.

## Figures

**Figure 1.** The method in outline. Grey: what is learned from the teaching collections and what is computed on the
new laboratory's pictures. Blue: what the new laboratory supplies. `figures/fig_method.png`

![Figure 1](figures/fig_method.png)

**Figure 2.** Every collection: the method with no label from the collection (dark; line: 95% interval) beside a model
trained inside it (light). Upper block: each set held out in turn while the method was built. Lower block: collections
kept aside, settings and pass mark fixed beforehand, each run once. `figures/fig_transfer.png`

![Figure 2](figures/fig_transfer.png)

**Figure 3.** What each part is worth. Mean AUROC over the scored settings (blue; figure at right) and each setting
(grey), as the collections are (left, 14 settings) and with cancer thinned to a tenth of each (right, 11).
`figures/fig_ablation.png`

![Figure 3](figures/fig_ablation.png)

**Figure 4.** AUROC gained or lost by self-teaching, relative to the experts' combination, as cancer becomes rarer
among a collection's pictures: the step as frozen and the anchored variant. Means are over the collections that have
enough cancer pictures for each share. `figures/fig_cancer_share.png`

![Figure 4](figures/fig_cancer_share.png)

**Figure 5.** The Gdańsk slides by kind of non-cancer slide, each against the 151 carcinoma slides: the frozen method
and the method with a second classifier that has seen benign tumours (recipe fixed beforehand, run once).
`figures/fig_benign.png`

![Figure 5](figures/fig_benign.png)

## References

Each entry was checked against its primary source on 21 December 2026 (publisher page, PubMed Central, arXiv or the
data repository's record); what was confirmed, what differed and what could not be opened is in
[`MANUSCRIPT_TODO.md`](MANUSCRIPT_TODO.md), section 4.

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
11. Rahman TY, Mahanta LB, Das AK, Sarma JD. Histopathological imaging database for oral cancer analysis. *Data Brief.* 2020;29:105114. doi:10.1016/j.dib.2020.105114. Data: Mendeley Data, ftmp4cvtmb.
12. Chaudhary N, Rai A, Rao AM, et al. High-resolution AI image dataset for diagnosing oral submucous fibrosis and squamous cell carcinoma. *Sci Data.* 2024;11(1):1050. doi:10.1038/s41597-024-03836-6. Preprint: medRxiv 2023.08.14.23294094.
13. The Cancer Genome Atlas Network. Comprehensive genomic characterization of head and neck squamous cell carcinomas. *Nature.* 2015;517(7536):576-582. doi:10.1038/nature14129.
14. Ribeiro-de-Assis MCF, Soares JP, de Lima LM, et al. NDB-UFES: an oral cancer and leukoplakia dataset composed of histopathological images and patient data. *Data Brief.* 2023;48:109128. doi:10.1016/j.dib.2023.109128. Data: Mendeley Data, bbmmm4wgr8 (version 4).
15. dos Santos DFD, Loyola A, Cardoso S, de Faria PR, Travençolo BAN, do Nascimento MZ. H&E-stained oral squamous cell carcinoma histological images dataset. Mendeley Data, V1; 2022. doi:10.17632/9bsc36jyrt.1. Described in: dos Santos DFD, de Faria PR, Travençolo BAN, do Nascimento MZ. *J Digit Imaging.* 2023;36(4):1608-1623. doi:10.1007/s10278-023-00814-z.
16. Bahaa S. A histopathological image dataset for oral squamous cell carcinoma and normal tissue analysis. *Machine Learning for Biomedical Imaging (MELBA).* 2026:758-763. doi:10.59275/j.melba.2026-273d. Data: Mendeley Data, 7m9zkcx539.
17. Huang C, Chen L, Savage SR, et al. Proteogenomic insights into the biology and treatment of HPV-negative head and neck squamous cell carcinoma. *Cancer Cell.* 2021;39(3):361-379.e16. doi:10.1016/j.ccell.2020.12.007. Slides: National Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC). The Clinical Proteomic Tumor Analysis Consortium Head and Neck Squamous Cell Carcinoma Collection (CPTAC-HNSCC) (Version 19) [dataset]. The Cancer Imaging Archive; 2018. doi:10.7937/k9/tcia.2018.uw45nh81.
18. Hammad M, Ghoneim MM, Shaker WM, Meshoul S, Arafa MM. SinaiU-OMP dataset: a curated histopathological image dataset for oral and maxillofacial pathology to support AI research. *Sci Rep.* 2026;16(1):31147. doi:10.1038/s41598-026-70053-z. Data: Mendeley Data, y9cjhmf8rz.
19. Gdański Uniwersytet Medyczny. Tissue images deposited in ZMDL-GUMED [datasets, one per slide; DOI prefix 10.34808]. Open research data catalogue of the Bridge of Knowledge portal, Gdańsk University of Technology; 2021-2022. https://mostwiedzy.pl/en/open-research-data.
20. Huang Z, Xia T, Wu T, et al. Dental odontogenic lesion CBCT and histopathology integrated dataset for benchmarking deep learning algorithms. *Sci Data.* 2026;13:758. doi:10.1038/s41597-026-07112-7. Data: figshare. doi:10.6084/m9.figshare.30156622.
21. Guan J, Guo J, Chen Q, et al. A high magnifications histopathology image dataset for oral squamous cell carcinoma diagnosis and prognosis. *Sci Data.* 2026;13(1):371. doi:10.1038/s41597-026-06736-z.
22. Chen RJ, Ding T, Lu MY, et al. Towards a general-purpose foundation model for computational pathology. *Nat Med.* 2024;30(3):850-862. doi:10.1038/s41591-024-02857-3.
23. Filiot A, Jacob P, Mac Kain A, Saillard C. Phikon-v2, a large and public feature extractor for biomarker prediction. arXiv:2409.09173; 2024.
24. Yan J, Sun L, Wang S. A weakly supervised deep learning model for OSCC diagnosis and lesion highlighting in histopathology images. *Transl Cancer Res.* 2026;15(7):531. doi:10.21037/tcr-2026-0470.
25. Nechaev D, Pchelnikov A, Ivanova E. HISTAI: an open-source, large-scale whole slide image dataset for computational pathology. arXiv:2505.12120; 2025.
26. Olsson H, Kartasalo K, Mulliqi N, et al. Estimating diagnostic uncertainty in artificial intelligence assisted pathology using conformal prediction. *Nat Commun.* 2022;13:7761. doi:10.1038/s41467-022-34945-8.
27. Kanavati F, Tsuneki M. Breast invasive ductal carcinoma classification on whole slide images with weakly-supervised and transfer learning. *Cancers (Basel).* 2021;13(21):5368. doi:10.3390/cancers13215368.
28. Arazo E, Ortego D, Albert P, O'Connor NE, McGuinness K. Pseudo-labeling and confirmation bias in deep semi-supervised learning. In: *2020 International Joint Conference on Neural Networks (IJCNN)*; 2020. p. 1-8. doi:10.1109/IJCNN48605.2020.9207304.
29. Lipton ZC, Wang Y-X, Smola A. Detecting and correcting for label shift with black box predictors. In: *Proceedings of the 35th International Conference on Machine Learning (ICML)*. PMLR 80; 2018. p. 3122-3130.
30. Jaffe A, Fetaya E, Nadler B, Jiang T, Kluger Y. Unsupervised ensemble learning with dependent classifiers. In: *Proceedings of the 19th International Conference on Artificial Intelligence and Statistics (AISTATS)*. PMLR 51; 2016. p. 351-360.
