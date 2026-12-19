# Detecting oral squamous cell carcinoma in a laboratory the model has never seen, without that laboratory's diagnoses: matched physical scale, single-collection experts, and an adaptation step that survives a change in the share of cancer

*Draft of 19 December 2026, written from the repository's records. Not submitted. Figures attributed to other papers were machine-read
during the literature check (`docs/portability/LITERATURE_CHECK.md`) and must be checked against the PDFs before submission. The
bracketed items in the author and declaration sections are for the project owner.*

Authors: [to be decided by the project owner]

---

## Abstract

**Background.** Published classifiers for oral squamous cell carcinoma (OSCC) in H&E images lose 8 to 55 AUROC points when moved, unaided,
to an image collection from another laboratory. Few have been tested on a laboratory held out completely, and none with settings fixed in advance.

**Methods.** We assembled twelve public collections from India, Brazil, the United States, Egypt, Poland and China: microscope-camera photographs and whole-slide scans, with normal mucosa,
pre-malignant lesions, benign tumours and carcinoma. Every image is tiled at two matched physical scales (about 0.40 and 0.57 µm per pixel) and embedded
with two frozen pathology encoders (UNI, Phikon-v2). For a laboratory held out, one logistic classifier ("expert") is trained per other collection,
encoder and scale. The experts are combined without labels and then adapted to the new laboratory's unlabelled images. Ten known non-cancer images
set the decision threshold. Nine collections were used to build the method, leaving each one out in turn. Settings and a pass mark (AUROC within 0.03 of a
model trained inside the collection) were committed to a public repository before four further collections were opened, and each was run once.

**Results.** On the nine development collections the method lands within 0 to 4 points of a model trained inside each. On the kept-aside collections it
reached 0.995 (CPTAC-HNSCC scanned slides, 180 slides), 0.975 and 1.000 (Alexandria, Egypt, camera), and 0.971 (SinaiU-OMP, Egypt), all passing. It failed
on a fourth, the Gdańsk whole-slide collection: 0.898 against 0.973 inside, by slide (0.954 against 0.969 by case). Benign oral tumours are the main
weakness: against carcinoma, 0.84 to 0.87 where in-collection models reach 0.99. An ablation shows that pooling many single-collection experts carries the
result (+0.085 over the median expert), while label-free agreement weighting adds little over a plain average (+0.004). When the share of cancer among the
new laboratory's unlabelled images was varied from 5 to 95 %, the self-training step collapsed at low shares (CPTAC 0.86 and Gdańsk 0.61 at 5 to 10 % cancer).
Anchoring that step on the ten known non-cancer images the threshold already requires was chosen on the development collections and run once on the kept-aside ones.
It raised the mean worst-case AUROC from 0.82 to 0.92 with no loss at the natural share, though only three of five sets met its pre-specified robustness mark.

**Conclusions.** Matching physical scale and pooling single-collection experts makes label-free cross-laboratory OSCC detection come close to in-laboratory
performance on public data. Benign tumours, whole surgical slides, and a low share of cancer in the new laboratory are where it is weakest, and they should be
reported by any method making this claim. Pre-specified, single-run confirmation exposed failures that development alone did not.

---

## 1. Introduction

Oral cancer caused about 452,000 new cases and 194,000 deaths worldwide in the latest GLOBOCAN estimates. Nearly half of the cases are in India, where much
of the public image data for this disease originates. Deep-learning classifiers for OSCC in H&E images routinely report in-collection AUROCs above 0.95.
When the same models are tested on another collection, published results fall to between 0.34 and 0.86 [Hua & Zhou 2026; Sumon et al. 2026; Ren et al. 2026].
The highest "external" figure we found, 0.9992 [Yan et al. 2026], was obtained on a test set that is contained in its training set (Section 3.1).

Three things that are not disease differ between these collections, and published work controls none of them: the physical scale of the pixels, the camera,
and what tissue the photographer chose to frame. We measure each and build a method that works across laboratories without any diagnosis from the target
laboratory. Its design question is practical. A laboratory with a microscope camera and a set of past cases, but no budget to label them, needs to know whether
a model trained elsewhere will work on its images, and what to supply to set it up.

The contributions are:

1. **Dataset findings** that change how the benchmarks should be read: in ORCHID the class can be predicted from image size alone (camera confound); a
   published external validation set lies inside its own training data; Multi-OSCC's stated magnifications do not match its images.
2. **A demonstration that matching physical scale repairs a published cross-collection failure**: 0.49–0.51 to 0.87–0.91. The explanation was proposed
   earlier [Hua & Zhou 2026]; the repair was not tested.
3. **A label-free cross-laboratory detector** evaluated by leaving one collection out across nine collections, then confirmed once on four kept-aside collections
   with settings and a pass mark committed beforehand, one failure included.
4. **The failure modes, measured**: benign oral tumours, whole surgical slides, and a change in the share of cancer in the new laboratory. For the last, a repair
   that needs no labels beyond those the deployment already requires.

## 2. Methods

### 2.1 Collections

| Collection | Country | Material | Classes used | Role |
|---|---|---|---|---|
| ORCHID | India, five hospitals | Camera, 14,705 images | Normal, OSMF, OSCC (three grades) | Development (clean camera only as teacher) |
| Rahman et al. 2020 | India (Assam) | Camera, 100× and 400× | Normal, OSCC | Development |
| NDB-UFES | Brazil | Camera, two magnifications | Leukoplakia, OSCC | Development |
| OCDC | Brazil | Patches of scanned slides | Tumour and tumour-free regions of the same slides | Development |
| TCGA-HNSC frozen slides | Mostly USA | Whole-slide scans, 27 hospitals | Normal, tumour | Development |
| Alexandria (quarter, 400×) | Egypt | Camera | Normal, OSCC | Development |
| CPTAC-HNSCC | Mostly Poland, Ukraine | Whole-slide scans, 110 patients | Normal, tumour | Kept aside |
| Alexandria (rest; 100× and unseen 400×) | Egypt | Camera, 102 cases | Normal, OSCC | Kept aside |
| SinaiU-OMP | Egypt | Camera, 300 images | Normal, OSCC, keratocyst, ameloblastoma, pleomorphic adenoma | Kept aside |
| Gdańsk (Medical University of Gdańsk) | Poland | Whole-slide scans; 445 slides of 184 cases in the three classes used | SCC, benign tumours, cysts and inflammation | Kept aside |
| DOLCHID | China | Camera, 262 images | Jaw cysts, ameloblastoma | Benign-only; tried as a teacher |
| Multi-OSCC | China | Camera | OSCC grades | Grading only |

Before any collection counted as external, its lineage was checked: archive checksums against the official listing, then image fingerprints against every other
collection. No image is shared between any two collections.

### 2.2 Physical scale and tiling

Each collection's microns per pixel was taken from its documentation where reliable, and otherwise measured from the images. A learned scale regressor is
trained on whole-slide tiles with known scale, and nucleus size is checked against known magnification ratios (supplement). Every image is resampled to about 0.40
and 0.57 µm per pixel and cut into up to 16 tissue tiles of 224 pixels. Whole slides contribute 8 (CPTAC) or 16 (Gdańsk) tissue tiles, read remotely by byte-range
or IIIF requests.

### 2.3 Encoders and experts

Tiles are embedded with UNI and Phikon-v2, used frozen. For each teaching collection, encoder and scale, one tile-level logistic regression is trained
(L2, C = 0.01). In cancer images only the most cancer-like 30 % of tiles count as positive, in four rounds. An image scores as the mean of its top 30 % of tiles.
Features are standardised with the teaching collection's own statistics, so an expert does not depend on the target.

### 2.4 Label-free combination and adaptation

On the target's unlabelled images, each expert's scores are converted to standardised ranks. They are combined with weights from the leading eigenvector of the
experts' covariance matrix, with its diagonal re-estimated, following the spectral meta-learner [Parisi et al. 2014]. Adaptation then trains a logistic classifier
on the target's own features. The original step takes pseudo-labels from a two-group Gaussian mixture fitted to the combined score, with posterior ≥ 0.9, cross-fitted
over five folds by patient in two rounds, and averages the result with the combined score in ranks. This construction (one model per source, agreement weighting, then
self-training) was used for brain-signal data by Wu [2017]. We know of no use in pathology.

**Anchored adaptation** (Section 3.5). The ten known non-cancer images that set the threshold also (i) estimate the share of cancer, π̂ = (f − 0.1)/0.9,
where f is the fraction of the other images above their threshold (mean + 1.28 SD), and (ii) serve as known negatives. The teaching set is the ten known images
plus the lowest-scored half of the estimated non-cancer images as non-cancer, and the highest-scored half of the estimated cancer images, above the threshold, as cancer.
Adaptation is skipped when π̂ is below 0.10 or above 0.90. This is a positive-unlabelled-style class-prior estimate used to anchor pseudo-labels [Elkan & Noto 2008].

### 2.5 Decision threshold

Ten non-cancer images of the target, drawn at random, set the threshold at their mean + 1.2816 SD (about the 90th percentile). Sensitivity and specificity are
averaged over 200 such draws.

### 2.6 Yardstick and pass mark

"Trained inside" is the same recipe trained on the target's own labels, with patients (or, for Rahman, runs of consecutive images) held out, at the better scale.
The pass mark for a kept-aside collection was an AUROC within 0.03 of that yardstick. It was committed, with every setting, before the collection was opened.
We call this "pre-specified with a publicly dated commit", not "pre-registered": a commit date can be set by its author.

### 2.7 Statistics

AUROC with 95 % intervals from 400 bootstrap resamples of patients or cases. Analyses run single-threaded for exact reproducibility. Every result file is regenerated
from features stored in the repository: a fresh clone reproduces the confirmation figures.

## 3. Results

### 3.1 The public benchmarks

**ORCHID.** Of its four image sizes, one (2048×1536) holds only normal and OSMF images, and two (2592×1944, 2880×2048) hold only carcinoma. A rule that reads image size alone
reaches 97.1 % accuracy for normal against cancer. The encoder recognises the camera within a single diagnosis (AUROC 0.88 to 1.00, patients held out). Trained on all cameras,
ORCHID is the worst teacher for other collections (0.46 to 0.79). Trained on its one camera that holds every class, it is a good one (0.79 to 0.92).

**A published external validation inside its training set.** Yan, Sun and Wang [2026] trained on the Kaggle set `oscc-normal` (5,192 images) and report 0.9992 on the 100×
part of Rahman's repository (528 images). All 1,224 Rahman images are in `oscc-normal` under the same names, byte sizes and CRC-32 values. The remaining 3,968 files are
augmented copies. Rahman's repository also holds 14 pairs of byte-identical images filed under both classes [as also reported by Hua & Zhou 2026].

**Multi-OSCC.** Its three magnifications, stated as ×200, ×400 and ×1000, stand in measured ratios of 2.5 and 2.0 rather than 2 and 2.5. Nucleus size suggests the absolute
level is four to six times lower than stated.

### 3.2 Physical scale

On one microscope, moving a classifier between Rahman's 100× and 400× images loses 0.26 to 0.28 AUROC when whole images are resized, and 0.10 to 0.12 when both are tiled at
matched scale. From Rahman to ORCHID's clean camera, whole-image pipelines score 0.49 to 0.51. Matched scale scores 0.87 [0.74–0.95] (100× teacher, 16-pixel nuclei) and
0.91 [0.86–0.97] (400× teacher, 32-pixel nuclei).

### 3.3 Leave one collection out (development)

| Held out | Not cancer / cancer | Method, no label from it | Trained inside |
|---|---|---|---|
| TCGA frozen slides | 35 / 170 | 0.98 [0.95–0.99] | 1.00 |
| OCDC | 569 / 314 | 0.97 [0.93–0.99] | 0.99 |
| NDB-UFES fine | 28 / 46 | 0.96 [0.92–0.99] | 0.96 |
| NDB-UFES coarse | 29 / 45 | 0.94 [0.89–0.99] | 0.97 |
| Alexandria 400× (quarter) | 480 / 62 | 1.00 | 1.00 |
| ORCHID, OSMF against cancer | 579 / 1964 | 0.92 [0.89–0.96] | 0.97 (one camera) |
| ORCHID, normal against cancer | 280 / 1964 | 0.90 [0.86–0.93] | 0.95 (one camera) |
| Rahman 100× | 85 / 436 | 0.89 [0.86–0.92] | 0.93 |
| Rahman 400× | 190 / 483 | 0.84 [0.81–0.87] | 0.83 |

Read by patient, as ORCHID's labels are assigned, ORCHID's clean camera gives 0.98 for all three questions, against 0.97 to 1.00 trained inside. Every development set is within
0 to 4 points of its in-collection yardstick. These figures were used to choose the settings and are not a confirmation.

### 3.4 Confirmation on collections kept aside

| Kept aside, run once | Not cancer / cancer | Method | Trained inside | Within 0.03 | Sensitivity / specificity |
|---|---|---|---|---|---|
| CPTAC-HNSCC slides | 69 / 111 | 0.995 [0.99–1.00] | 1.000 | yes | 0.98 / 0.86 |
| Alexandria 100× | 424 / 421 | 0.975 [0.95–0.99] | 0.998 | yes | 0.92 / 0.86 |
| Alexandria 400×, unseen cancer | 480 / 391 | 1.000 | 1.000 | yes | 1.00 / 0.85 |
| SinaiU-OMP, normal against OSCC | 71 / 96 | 0.971 [0.95–0.99] | 1.000 | yes (by 0.001) | 0.92 / 0.85 |
| Gdańsk, non-tumour against SCC | 126 / 151 slides | 0.898 [0.84–0.94] | 0.973 | **no** | |
| SinaiU-OMP, normal and benign lesions against OSCC | 195 / 96 | 0.867 [0.82–0.91] | 0.999 | **no** | 0.62 / 0.86 |
| Gdańsk, benign tumours against SCC | 168 / 151 slides | 0.841 [0.77–0.90] | 0.990 | **no** | |

Experts trained only on microscope-camera collections from India, Brazil and Egypt reach 0.976 on CPTAC's scanned slides (added after the run). On Gdańsk, read by case, the
primary question is 0.954 against 0.969 inside (added after the run, not counted). Gdańsk's slides are whole surgical specimens, and 16 random tiles need not show the tumour.

### 3.5 What each step buys

| Over 13 primary sets | Median | Range | Positive on |
|---|---|---|---|
| Method minus median single expert | +0.085 | +0.007 to +0.197 | 13 |
| Method minus best single expert (picked with labels) | +0.001 | −0.047 to +0.028 | 7 |
| Agreement weighting minus plain average | +0.004 | 0.000 to +0.023 | 10 |
| Adaptation (method minus agreement alone) | +0.010 | −0.001 to +0.057 | 9 |
| Method minus one pooled classifier | +0.009 | −0.010 to +0.129 | 10 |
| Method minus plain average then adaptation | +0.001 | −0.001 to +0.012 | 8 |

Without labels, the method matches the best expert, which could only be identified with labels. The agreement weighting is not what carries it: a plain average of the
experts followed by adaptation does as well. One classifier trained on all collections pooled is close on most sets but falls 13 points short on ORCHID, where camera and
class coincide in part of the data.

### 3.6 The share of cancer in the new laboratory

A screening service sees mostly non-cancer biopsies; a cancer centre mostly cancer. We redrew each set's unlabelled pool at shares of cancer from 2 to 95 % (20 drawings per share).
The combination before adaptation is stable across shares, for example CPTAC 0.98 to 0.99 at every share. The original adaptation step is not. At 10 % cancer, CPTAC falls to
0.86, SinaiU-OMP to 0.79, Gdańsk non-tumour to 0.71. At 95 %, CPTAC falls to 0.82. Only 2 of 13 sets stayed within 0.03 of their own-share AUROC at every share (mark fixed
beforehand: not met). The two-group mixture that chooses the pseudo-labels assumes both groups are large.

The anchored adaptation (Section 2.4) was chosen from five candidates on the nine development collections alone. It was committed, then run once on the kept-aside sets (Figure 1):

| Kept aside | Original, own share | Original, worst share | Anchored, own share | Anchored, worst share |
|---|---|---|---|---|
| CPTAC-HNSCC | 0.995 | 0.856 | 0.986 | 0.972 |
| Alexandria 100× | 0.975 | 0.910 | 0.977 | 0.948 |
| Alexandria 400× unseen | 1.000 | 0.986 | 1.000 | 0.998 |
| SinaiU-OMP normal | 0.972 | 0.758 | 0.970 | 0.899 |
| Gdańsk non-tumour | 0.900 | 0.611 | 0.891 | 0.783 |

The mean worst-share AUROC rose from 0.824 to 0.920, with no loss above 0.01 at the natural share (mark met). Three of five sets stayed within 0.03 at every share from 5 to 95 %,
against four required (mark not met). Where it falls short, the floor sits at the level of the combination itself (SinaiU-OMP 0.86, Gdańsk 0.79 at 10 %): anchoring removes the
harm the adaptation did and does not repair the experts. Not planned: on the benign-tumour questions, where the ten known non-cancer images include benign tumours, anchoring
raised the natural-share AUROC from 0.843 to 0.898 (Gdańsk) and from 0.868 to 0.917 (SinaiU-OMP).

![Figure 1](fig_prevalence.png)

*Figure 1. Kept-aside collections: AUROC as the share of cancer among the new laboratory's unlabelled images is varied (mean of 10 drawings; AUROC on the images other than the
ten known non-cancer ones). Red: original adaptation. Grey: combination without adaptation. Blue: anchored adaptation, chosen on the development collections before this run.
The bottom-centre and bottom-right panels are descriptive.*

### 3.7 Benign tumours

No teaching collection holds a benign tumour. By kind, against carcinoma, Gdańsk gives 0.67 for jaw tumours, 0.86 for salivary tumours, 0.93 for inflamed tonsil and 0.95 for cysts.
On SinaiU-OMP about three in ten ameloblastomas and pleomorphic adenomas are called cancer at the ten-image threshold, against one in a hundred normal images. A second model taught
by one benign-tumour collection, beside the frozen ensemble, raised Gdańsk benign tumours against carcinoma from 0.841 to 0.945 (gain 0.104 [0.059–0.158], recipe fixed on SinaiU-OMP,
run once). That first version harmed the primary question (0.898 to 0.846). A repaired version harmed none of three kept-aside sets without benign tumours, but its benign-tumour figures
(0.93 and 0.94) come from development. Details are in the supplement.

### 3.8 What did not work

- Adding benign-tumour images to every expert. The experts became alike and the combination lost its gain.
- A benign-only collection (DOLCHID) as a teacher, in every role tried.
- A label-free flag for unfamiliar tissue (0.47 against OSCC images).
- Label-free estimates of the method's own AUROC. A soft-label estimate from the mixture read 0.97 to 1.00 on every set (Spearman 0.47 with the truth) and warned on none of the
  four failing sets (pre-specified mark: not met).
- Colour stripping, stain and sharpness equalisation, and several other adaptation variants (supplement).

## 4. Discussion

On public data, a frozen-encoder ensemble of single-collection experts at matched physical scale comes within a few AUROC points of in-laboratory training, in a laboratory whose
diagnoses it never sees. That held on nine development collections and on three of four collections opened only after the settings were committed. The ablation says where the
result comes from: many experts that err differently, brought to a common scale. The ablation does not support the agreement weighting from the brain-signal literature, the
part that looks most novel: a plain average does nearly as well. We report it as used, because it was frozen before the confirmations.

The method's weaknesses fall where clinical difficulty lies. Carcinoma against benign tumours, and whole surgical slides sampled by a few random tiles, are where it fails its
own pass mark. They are also where diagnoses are disputed and pathologists refer cases. Telling carcinoma from normal mucosa, where it does best, is the call pathologists
already agree on (κ 0.975 in one 2026 study).

The share-of-cancer result is a general warning for label-free adaptation in pathology. Self-training on an unlabelled target is known to break under label shift
[Liu et al. 2021; Jiang et al. 2019], and imbalance re-emerging during test-time adaptation was recently reported for scanner shift in histopathology [AAC-TTA 2026]. We found no
cross-laboratory pathology study that varies the target's share of cancer. Here the original step lost up to 29 points at shares a screening service would see, while the
combination it started from did not move. The repair costs nothing new: the ten known non-cancer images a laboratory supplies for the threshold are enough to estimate the share
of cancer and to anchor the pseudo-labels. Its unplanned gain on benign tumours suggests that a laboratory's known non-cancer images, if they include its benign lesions, may teach
more than a second model would. That needs a collection not yet seen.

### Limitations

- All collections are public, many are small (28 to 35 non-cancer items in three of them), and in-collection yardsticks near 1.0 cannot separate good models.
- Several collections have no patient identifiers (Rahman, SinaiU-OMP, NDB-UFES), so their intervals are too narrow.
- The kept-aside collections had all been scored once before the fourth and fifth analyses (ablation, share of cancer). Those analyses were pre-specified, but they are not confirmations
  on unseen data; the anchored recipe was chosen on development sets and run once on the kept-aside sets.
- The share of cancer is simulated by subsampling public collections, not observed in a clinic.
- There is no pathologist reader study, no prospective series, and no dysplasia grading.
- The yardstick and pass margin (0.03) are our own choices, and no published standard exists to set them against.
- Whether any CPTAC hospital is shared with TCGA is not established for its Polish patients. The result without the TCGA teacher is 0.991.

## 5. Conclusion

Matched physical scale and a pool of single-collection experts make label-free cross-laboratory OSCC detection work on public data, close to in-laboratory performance, in a
protocol that was fixed before testing and that reported its failures. The remaining gaps are benign tumours, whole surgical slides, and a new laboratory where cancer is rare.
For the last, the few known-normal images any deployment already requires are a sufficient anchor.

## Data and code availability

All collections are public: ORCHID (Zenodo 12636426, 12646943), Rahman (Mendeley ftmp4cvtmb), NDB-UFES (Mendeley bbmmm4wgr8), OCDC (Mendeley 9bsc36jyrt), TCGA-HNSC and
CPTAC-HNSCC (NCI GDC and Imaging Data Commons), Alexandria (Mendeley 7m9zkcx539), SinaiU-OMP (Mendeley y9cjhmf8rz), the Gdańsk slides (mostwiedzy.pl, CC BY-NC-SA 4.0),
DOLCHID (Figshare 30156622), Multi-OSCC (Zenodo 16842637). Code, the computed features of every collection, the dated plans and every result file:
`github.com/ORION2809/OSCC` (`tools/portability/`, `features/portability/`, `docs/portability/`). [Repository visibility and licence to be set by the project owner.]

## Declarations

[Funding, competing interests, author contributions: to be completed by the project owner.] No new patient data were collected. All images come from published, de-identified
collections under their stated licences.

## References (to be checked against the sources before submission)

- Bahaa 2026, Alexandria OSCC dataset, MELBA; Mendeley Data 7m9zkcx539.
- Chaudhary et al. 2024, ORCHID, Scientific Data, doi 10.1038/s41597-024-03836-6.
- Elkan C, Noto K. Learning classifiers from only positive and unlabeled data. KDD 2008.
- Guan et al. 2026, Multi-OSCC.
- Hammad et al. 2026, SinaiU-OMP, Scientific Reports 16:31147.
- Hua & Zhou 2026, Frontiers in Medicine (Rahman to ORCHID; duplicate images).
- Jiang X et al. 2019, Class-imbalanced domain adaptation: an empirical odyssey, arXiv 1910.10320.
- Liu H et al. 2021, Cycle self-training for domain adaptation, NeurIPS.
- Nogueira & Gomes 2026, SN Computer Science 7:530 (composition of the Kaggle copy of Rahman).
- Parisi F, Strino F, Nadler B, Kluger Y. Ranking and combining multiple predictors without labeled data. PNAS 2014.
- Rahman et al. 2020, Data in Brief (histopathological imaging database for oral cancer).
- Ren et al. 2026, Frontiers in Oncology.
- Sumon et al. 2026, Cancers 18(22):3624.
- Wu D. 2017, arXiv 1805.05781 (online and offline domain adaptation for brain-computer interfaces).
- Yan, Sun, Wang 2026, Translational Cancer Research 15(7), doi 10.21037/tcr-2026-0470.
- AAC-TTA 2026, Computers in Biology and Medicine (PubMed 42854390).
- Further references: `docs/portability/LITERATURE_CHECK.md`.
