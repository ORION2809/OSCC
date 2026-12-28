# Detectors of oral squamous cell carcinoma carried to a new laboratory mistake benign tumors for carcinoma: a study of public histology datasets

*[Authors, affiliations and corresponding author: to be completed by the authors.]*

## Abstract

Deep-learning models that detect oral squamous cell carcinoma (OSCC) often fail outside their training dataset. We asked how far detection transfers to a laboratory that supplies no carcinoma labels, only ten images known to be non-malignant, and where it fails. Classifiers trained per source laboratory on features of two frozen pathology models were combined by agreement on the target's unlabeled images and refined by self-training. The method was developed on six public datasets and scored once on four under a criterion written beforehand (AUROC within 0.03 of a model trained in the target dataset). Against normal tissue it scored 0.995 in CPTAC (head and neck; mouth alone 0.985), whose files alone revealed nothing about the diagnosis. It also met the criterion in Alexandria (0.975), whose patients had partly been seen, and in SinaiU-OMP (0.971), where image size alone separates the classes (0.96). In the Gdańsk slides it missed the criterion (0.898), though not when scored by case. Benign tumors were the clear failure: AUROC was 0.841 in Gdańsk, and at a threshold set on normal tissue 72% of 22 ameloblastomas and 70% of 50 pleomorphic adenomas in SinaiU-OMP were called carcinoma. A pooled classifier shared this failure. Ten to forty labeled target images usually matched the method. When carcinoma was rare, self-training lost 0.06; anchoring it on the ten images avoided the loss, also in a planned cervical test (0.985 against 0.917), chiefly by withholding it. On human skin, two repairs lowered benign false alarms from 23% to 12% but missed their criterion; a steadier form met one for rare carcinoma, though reading more tiles alone did as well. No label-free statistic was shown to reveal failure. Benign tumors remain unsolved without local labels. Detectors should be tested against them, and test sets checked for what their files reveal.

**Keywords:** oral squamous cell carcinoma; computational pathology; digital pathology; foundation models; domain shift; external validation

## Introduction

Cancers of the lip and oral cavity were estimated at 452,205 new cases and 194,108 deaths worldwide in 2024 [R-GLOBOCAN]. Diagnosis rests on histology, and deep-learning classifiers that separate OSCC from normal mucosa report accuracies near 1.0 on internal test sets. Such a classifier could triage or double-read slides, provided its accuracy holds in the laboratory that uses it.

Two observations undermine that proviso. First, performance does not transfer. In studies published in 2026, models with an AUROC of 0.95 on the most widely used public dataset fell to 0.50 to 0.58 on a second one [R-Hua]; nine encoder configurations that scored 0.95 to 0.99 internally scored 0.34 to 0.72 when one oral dataset was held out [R-Sumon]; and a model scored 0.857 on images from its authors' own hospital against 0.980 internally [R-Ren]. Second, the benchmarks are fragile: the most widely used dataset has no patient identifiers and contains images filed under both labels [R-Hua], a popular re-upload of it appears to mix originals with augmented copies [R-Nogueira], and site-specific signatures let a model recognize the source of a slide instead of the disease [R-Howard].

A laboratory is left to trust accuracy measured elsewhere, or to label its own images and retrain. Methods that use only the new laboratory's unlabeled images offer a third route. In pathology they have been studied mostly on lymph-node metastases, where classifiers trained per hospital on frozen encoders have been merged by averaging [R-Khan], normal target tissue has been used for adaptation, with performance falling as tumor became rare [R-Sumon], and a new hospital has been set up from ten unlabeled slides [R-Vanchhay]. A related idea weights classifiers by their agreement on unlabeled data [R-Parisi, R-Ahsen] and has been used to combine per-subject classifiers of brain signals [R-Waytowich]. We found no study that combines laboratory-specific pathology classifiers by their agreement on an unlabeled target laboratory, and none that measures how a carcinoma detector developed on normal tissue behaves on benign tumors of the jaws and salivary glands.

We aimed (i) to test, with the plan and success criterion written beforehand, how close a method that needs no carcinoma labels comes to a model trained in the target laboratory; (ii) to establish where it fails, benign tumors above all; (iii) to express its value in the unit that matters to a laboratory, the number of its own images it would otherwise have to label; and (iv) to identify dataset artifacts that explain reported failures and successes in this field, our own test sets included.

We call the method label-free because it uses no carcinoma label and no diagnosis of any image to be classified. It does need ten images known to be non-malignant, for the call and for one of its two forms of self-training.

## Materials and Methods

### Study design

This is a retrospective development and external validation study on public, de-identified image datasets, reported according to TRIPOD+AI [R-TRIPOD] (checklist in the Supplement). No new patient data were collected. Sample sizes were those of the datasets.

### Datasets and reference standard

Table 1 lists the datasets. Transfer was tested on nine: six used in development, each left out of training in turn, and four scored under a plan written beforehand, one of which (Alexandria) had been used in part during development and is counted in both groups. Six further datasets served one purpose each: TissueNet [R-TissueNet] (biopsies of the uterine cervix), CATCH [R-CATCH] (skin tumors of dogs), COBRA [R-COBRA] (human skin) and DermpathNet [R-DermpathNet] (figures from articles) for planned tests, described below; DOLCHID [R-DOLCHID] (262 images of jaw cysts and ameloblastoma, no carcinoma) as an additional source that was tried and not retained; and 12 patients of Multi-OSCC [R-MultiOSCC], in whom the measured steps between its three magnifications were 2.5 and 2.0, not 2.0 and 2.5 as stated.

The positive class was squamous cell carcinoma of any grade; the negative class was what each dataset offers beside carcinoma. The photomicrograph datasets and OCDC are oral. The three other WSI datasets cover the head and neck: 74 of the 170 carcinoma slides in TCGA, 53 of 111 in CPTAC and 27 of 151 (eight of 37 cases) in the Gdańsk catalog come from the mouth, most others from the larynx and tonsil. Results for tumors of the mouth alone are therefore given as well. The CPTAC cohort was assembled as negative for human papillomavirus [R-CPTAC]; for the others its status was not available to us.

Excluded were duplicate images and images filed under both labels in the Rahman dataset (30 of 1,224), images whose resolution could not be estimated (9 of 300 in SinaiU-OMP) and malignancies other than squamous cell carcinoma in the Gdańsk catalog (121 slides). In OCDC a patch counted as carcinoma if its annotation covered at least a quarter of it; 137 patches with less were set aside, and scored in a sensitivity analysis. In CPTAC only slides marked as tumor or normal were eligible (181 of 390), and one had too little tissue. At most 20 random images per patient were taken from ORCHID, and one carcinoma slide per patient and at most 25 per hospital from TCGA, by a rule that preferred tumors of the mouth and slides with more tumor nuclei. Leukoplakia with dysplasia in NDB-UFES (89 images) was kept out of the main tests and examined separately (Supplementary Figure S1). The reference standard was the diagnosis recorded by the providers: per patient or case, except per slide in TCGA and CPTAC and per annotated region in OCDC. A label assigned per case does not guarantee that carcinoma is visible in every image.

Three properties of the test material matter for interpretation. In SinaiU-OMP the class called normal includes salivary gland, bone, tooth and muscle as well as mucosa, some of its images carry printed arrows or letters, and image size differs between the classes (see Results). In Alexandria, 28 normal and four carcinoma cases seen in development at 400× carry case numbers that recur among the 100× images; the dataset's authors separated its classes with simple texture features, often without error [R-Bahaa], so it is an easy test. Case numbers were read as patients. The Rahman dataset has no patient identifiers; its files are numbered in acquisition order, so in-domain models for it were validated on contiguous fifths of the numbering [N32, N33, N300]. No image file is shared between datasets (SHA-256 of every file). Six pairs of near-identical images inside SinaiU-OMP and four inside Alexandria, there under different case numbers, were kept; leaving one of each pair out changes no verdict (Supplement S2.33) [A22].

**Table 1. Datasets on which transfer was tested.** WSI: whole-slide image; OSMF: oral submucous fibrosis.

| Dataset | Origin; material | Negative / positive images | Role |
|---|---|---|---|
| Rahman [R-Rahman] | India; photomicrographs, 230 patients | 100×: 85 / 436; 400×: 190 / 483 | Development |
| ORCHID [R-ORCHID] | India; photomicrographs in four image sizes | Normal 280 or OSMF 579 / 1,964 | Development |
| TCGA-HNSC [R-TCGA] | Mostly USA; frozen-section WSIs of the head and neck, 195 patients | 35 / 170 | Development |
| NDB-UFES [R-NDB] | Brazil; photomicrographs, 69 patients | Leukoplakia without dysplasia: fine 28 / 46, coarse 29 / 45 | Development |
| OCDC [R-OCDC] | Brazil; patches of annotated WSIs, seven slide identifiers | 569 / 314 | Development |
| Alexandria [R-Alexandria] | Egypt; photomicrographs, 115 cases | 400×, first part: 480 / 62 | Development |
| | | 100×: 424 / 421; 400×, further carcinomas: 480 / 391 | Pre-specified test, partly seen patients |
| CPTAC-HNSCC [R-CPTAC] | USA, eastern Europe; WSIs of the head and neck, 110 patients | 69 / 111 | Pre-specified test |
| SinaiU-OMP [R-Sinai] | Egypt; photomicrographs, one per case | Normal 71, benign lesions 124 / 96 | Pre-specified test |
| Gdańsk catalog [R-Gdansk] | Poland; surgical WSIs of the head and neck, 184 cases | Non-neoplastic 126, benign tumors 168 / 151 | Pre-specified test |

### Image preparation and features

Images were resampled to two physical resolutions, about 0.40 and 0.57 µm per pixel, and divided into 224-pixel tiles; at most 16 tissue tiles per image and resolution were kept. From WSIs, 8 (TCGA, CPTAC) or 16 (Gdańsk) tiles were read at random tissue positions. The resolution of WSIs was read from the files; that of photomicrographs was estimated from nuclear size or by comparison with tiles of known resolution (Supplement S1.5). Tiles were embedded with two frozen foundation models, UNI [R-UNI] and Phikon-v2 [R-Phikon]. UNI's training excluded TCGA and CPTAC; Phikon-v2's included unlabeled slides of both.

### Model

Figure 1 outlines the method; the full specification is in the Supplement (S1).

![](figures/fig_method.png)

**Figure 1.** Outline of the method. Gray: components learned from the source datasets or computed on the target dataset's images. Blue: what the target laboratory provides.

*Source classifiers.* For every source dataset, encoder and resolution, an L2-regularized logistic regression was trained on tiles of that dataset alone, keeping after the first round only the 30% highest-scoring tiles of each positive image. The image score is the mean of its highest 30% of tile scores. Classifiers from the same provider as the test dataset were always excluded.

*Unsupervised ensemble.* On the target dataset, each classifier's image scores were converted to ranks and weighted by how well they agreed with the others' (the leading eigenvector of the off-diagonal part of their covariance matrix). If classifiers err independently, those that agree most are the most accurate; this was shown for binary predictions by Parisi et al. [R-Parisi] and for ranks and the AUROC by Ahsen et al. [R-Ahsen]. No target label is used.

*Self-training.* A two-component Gaussian mixture was fitted to the ensemble score. Images assigned to either component with probability of at least 0.9 trained a logistic regression on the target dataset's own features, cross-fitted by patient; its score was averaged with the previous one, and the step repeated once.

*Decision threshold.* Ten target images known to be non-malignant ("reference images") set the threshold at their mean score plus 1.2816 standard deviations, for a nominal specificity of 0.9 (0.87 is expected with only ten images). In the pre-specified tests these ten were drawn from all non-malignant images of a question, benign tumors included where it had them; post hoc they were also drawn from normal or non-neoplastic images alone. The images of Figure 3 were chosen by a rule on their scores, fixed before any was viewed.

*Anchored self-training.* Developed after the failure at low prevalence was found. The non-malignant component is fixed by the reference images, with a Student-t distribution that allows for a sample of ten; only the malignant component is estimated, and the target-specific classifier is given less weight the fewer images are confidently positive. Unlike in positive-unlabeled learning [R-Elkan] the known class is the negative one, and unlike in an earlier normals-only adaptation [R-Sumon] the same ten images serve the threshold and the adaptation.

*Benign-aware auxiliary classifier.* Developed after the failure on benign tumors was found: a second score from classifiers trained on a dataset that contains benign tumors, never the test dataset, combined with the first during self-training (S1.6).

### Evaluation

*In-domain reference and success criterion.* For every test dataset a model of the same recipe was trained within it under patient-grouped five-fold cross-validation, at the better of the two resolutions with UNI features. The criterion was an AUROC no more than 0.03 below this reference. As the criterion concerns the point estimate, we also computed the paired bootstrap interval of the difference (2,000 resamples of cases); a loss of 0.03 is excluded only where the lower limit lies above −0.03.

*Pre-specification.* The settings, questions and criterion for each of the four datasets were committed to the project's repository before that dataset was scored, and each was scored once. The commit record gives intervals of 34 minutes (CPTAC) to just under four hours between plan and test, all on 19 December 2026 (Supplement S1.8). Commit times are set by the author's computer and no registry was used; we therefore call the plan recorded beforehand, not registered. Settings were chosen with the development datasets in view. Analyses added after a test are labeled post hoc.

*Comparison of methods.* The components were compared over 14 test settings from nine laboratories, with a single classifier trained on all sources pooled as the baseline, and with six published label-free adaptation methods applied to that classifier: test-time normalization [R-Li], CORAL [R-Sun], T3A [R-Iwasawa], Tent [R-Wang], SHOT [R-Liang] and DANN [R-Ganin]. Post hoc, test-time normalization and T3A were also applied to every source classifier of the ensemble. For SinaiU-OMP these comparisons, the prevalence analysis and the label budgets used a resolution estimated per image after its test (AUROC 0.989 instead of 0.971); where only the pre-specified tests are compared, the version tested first is used. Intervals for mean differences were obtained by resampling laboratories (10,000 draws) and P values by exact sign-flip tests on laboratory means.

*Prevalence.* Positive images were subsampled to a half, a quarter, a tenth, a twentieth and a fiftieth of each dataset, keeping every negative image.

*Number of labeled images replaced.* Post hoc, models of the same recipe, with all four combinations of encoder and resolution, were trained on 10, 20, 40, 80 or 160 labeled images of the target dataset, half of them carcinoma, drawn at random from cases outside the evaluation fold, and scored on the same images as the label-free method. Their score was also averaged by rank with that of the label-free ensemble.

*Acquisition data.* Post hoc, the audit first applied to ORCHID was applied to every test set. A random forest was given only data on how an image was acquired and never the tissue: width and height of photomicrographs, and scan resolution with hospital, patient-number prefix or scanner for WSIs. An AUROC near 0.5, cross-validated by case, means that they reveal nothing (Supplement S2.27).

*Label-free estimates of performance.* Three statistics of the source classifiers' scores were tested as predictors of the AUROC of the ensemble over 17 settings under a criterion fixed beforehand: rank correlation of at least 0.7, with every setting below 0.90 in the lowest third. Post hoc, seven published estimators were held to the same criterion: average confidence, difference of confidences [R-Guillory], average thresholded confidence [R-Garg], an AUROC expected from calibrated probabilities, agreement between the ensembles of the two encoders, MaNo [R-Xie] and the AUROC estimated from the covariance of ranked predictions [R-Ahsen]. Probabilities were calibrated on the source datasets, each scored by classifiers of other laboratories.

*Tiles per whole slide.* After the test on the Gdańsk catalog, up to 64 tiles per WSI and four ways to summarize them were compared under a rule written before any result with more than 16 tiles was computed.

*Planned tests of later changes.* No open oral dataset was left for testing the changes developed later, so they were tested once each on other material. Plans and criteria were fixed before any image was opened, but, except for the last test, only in local commits that were not public at the time (Supplement S2.26, S2.35, S2.38 to S2.40).

TissueNet (cervical biopsies; one source with 101 benign, 44 invasive and 60 randomly drawn precancerous slides) tested the first two: (A) 64 tiles and their maximum against 16 tiles and the top 30%, for the ensemble, to be read as not informative if the latter already reached 0.97; (B) anchored against original self-training with carcinoma at a tenth, at most 0.01 below the ensemble; and (C) an AUROC within 0.03 of the in-domain model. A and B required an interval excluding zero.

CATCH (skin tumors of dogs, one laboratory) tested the revised benign-aware classifier, taught on the benign tumors of SinaiU-OMP and Gdańsk: (D) a higher AUROC than the pre-specified method for 50 trichoblastomas against 50 squamous cell carcinomas, with an interval excluding zero. Trichoblastoma was chosen for its likeness to ameloblastoma. Fifty histiocytomas (not epithelial) were scored without a criterion. 

COBRA (human skin, one laboratory, one scanner model) tested the two repairs for benign tumors together, the revised classifier on 64 tiles with their maximum, against the label-free method: (F) the share of 81 benign epithelial tumors called carcinoma falls, with an interval excluding zero, while sensitivity for 80 squamous cell carcinomas falls, and the share of 80 non-neoplastic slides called rises, by no more than 5 points. Ten non-neoplastic slides set the threshold. Of the tumors, chosen from label tables and pathology reports, 41 were adnexal and 40 epidermal, mostly seborrheic keratoses.

A steadier form of the two repairs (anchored self-training, scores averaged instead of ranks, a more cautious threshold) was developed on slides already scored, those of COBRA included, and tested once on 265 further COBRA patients (80 carcinomas, 105 seborrheic keratoses or viral warts, 80 non-neoplastic): (R) with carcinoma at 10% and at 5%, sensitivity above the label-free method's, with intervals excluding zero, and at most 25% of benign and 20% of non-neoplastic slides called. These intervals resample patients only, averaging over 400 draws of the reference slides.

DermpathNet (figures of open-access articles) tested the benign-aware classifier without self-training or threshold: (S) for squamous cell carcinoma against benign adnexal tumors, the ensemble's AUROC is higher with it, by at least 0.03 and with an interval excluding zero. Fewer than 80 articles with carcinoma or 60 with benign tumors were to be read as not informative. Software chose the articles by label and caption; three of its rules were corrected after a first list, before any image was downloaded.

*Metrics.* AUROC was the primary metric. Sensitivity and specificity are given at the reference threshold as means over random draws of the reference images, with the range between the 5th and 95th percentiles of 1,000 draws. Intervals are 95% bootstrap intervals with patients, cases or, without identifiers, images resampled.

## Results

### Transfer without labels

*Development datasets.* With each laboratory left out in turn, AUROC ranged from 0.84 to 1.00 over nine test sets, with differences from the in-domain reference of 0.023 on average (Supplement, Table S46) [N34–N85].

*Pre-specified tests.* Table 2 gives the results. Against normal tissue the point criterion was met in CPTAC, in SinaiU-OMP by 0.001, and in Alexandria as a whole. It was missed on the surgical slides of the Gdańsk catalog and wherever benign lesions were among the negatives [N86–N157]. Only in CPTAC, and in Alexandria at 400× where both models scored 1.000, did the interval of the difference exclude a loss of 0.03.

*How far each result can be trusted.* The datasets are not equally good tests, and we checked what their files reveal without the tissue (Table 2) [A16].

CPTAC is the soundest: scan resolution and the prefix of the patient number, the only such data recorded, revealed nothing (0.54). For its patients with a tumor of the mouth the point criterion was met as well (0.985 against 1.000), but the interval of the difference reached −0.036 [A15].

SinaiU-OMP can't serve as evidence of transfer. Of its 96 carcinoma images 54 measure 1920×1080 pixels and no other image does; size alone separates carcinoma from normal tissue with an AUROC of 0.96. The in-domain model scored 1.000 even within the one size that all classes share, where the mean blue value of an image separates the classes almost as well (0.999), so the yardstick is flawed too (Supplement S2.28) [A17].

Alexandria's files reveal nothing (0.50), but patients recur. Restricted to the 70 cases whose numbers did not occur in development, AUROC at 100× was 0.967 [0.928–0.992] against 0.999 in-domain, 0.002 outside the criterion [A1, A2].

In the Gdańsk catalog the diagnosis is recorded per case, while the criterion was applied per slide, and a slide of a carcinoma case need not show tumor. By case the label-free method scored 0.954 against 0.969 in-domain, inside the margin (post hoc; difference −0.014 [−0.045 to 0.010]). Organ and diagnosis are linked as well: among tonsil slides alone it scored 0.977 against 0.994 (26 and 14 cases) [A18]. The planned verdict stands, but the shortfall on non-neoplastic tissue is smaller than it looks.

**Table 2. Pre-specified tests: AUROC [95% interval] of the label-free method and paired difference from a model trained in the target dataset.** Files alone: AUROC reached from acquisition data, without the tissue (0.5: they reveal nothing). Sensitivity and specificity: means over 1,000 draws of the ten reference images, taken from all negatives of the row (Supplement, Table S27). Post hoc rows are marked.

| Test set | Negative / positive | Label-free method | In-domain | Difference [95% interval] | Within 0.03 | Files alone | Sensitivity / specificity, % |
|-------------------|-----------|---------------|----------|----------------|---------------|------------|------------|
| CPTAC, normal (primary) | 69 / 111 | 0.995 [0.988–1.000] | 1.000 | −0.005 [−0.012 to 0.000] | yes; loss of 0.03 excluded | 0.54 | 98 / 85 |
| CPTAC, tumors of the mouth alone (post hoc) | 25 / 53 | 0.985 [0.964–0.999] | 1.000 | −0.015 [−0.036 to −0.001] | yes; loss of 0.03 not excluded | – | – |
| SinaiU-OMP, normal (primary) | 71 / 96 | 0.971 [0.950–0.990] | 1.000 | −0.029 [−0.052 to −0.010] | yes, by 0.001; confounded | **0.96** | 92 / 85 |
| Alexandria 100×, all (primary) | 424 / 421 | 0.975 [0.950–0.993] | 0.998 | −0.022 [−0.046 to −0.007] | yes; patients partly seen | 0.50 | 93 / 86 |
| Alexandria 100×, unseen patients (post hoc) | 236 / 377 | 0.967 [0.928–0.992] | 0.999 | −0.032 [−0.070 to −0.008] | no, by 0.002 | – | – |
| Alexandria 400×, further carcinomas | 480 / 391 | 1.000 | 1.000 | 0.000 | yes; normals seen | 0.50 | 100 / 86 |
| Gdańsk, non-neoplastic, by slide (primary) | 126 / 151 | 0.898 [0.845–0.945] | 0.973 | −0.073 [−0.117 to −0.028] | **no** | 0.51 | 76 / 85 |
| Gdańsk, non-neoplastic, by case (post hoc) | 57 / 37 | 0.954 [0.910–0.987] | 0.969 | −0.014 [−0.045 to 0.010] | yes; loss of 0.03 not excluded | – | – |
| Gdańsk, benign tumors | 168 / 151 | 0.841 [0.770–0.898] | 0.990 | −0.148 [−0.213 to −0.086] | **no** | 0.45 | 57 / 84 |
| Gdańsk, all non-malignant | 294 / 151 | 0.855 [0.799–0.902] | 0.989 | −0.133 [−0.183 to −0.089] | **no** | 0.51 | 61 / 85 |
| SinaiU-OMP, normal and benign | 195 / 96 | 0.867 [0.818–0.909] | 0.999 | −0.131 [−0.174 to −0.093] | **no** | **0.84** | 64 / 85 |

*Further readings.* The margin decided only the close cases: at 0.02 instead of 0.03, CPTAC alone among the primary questions on normal tissue would have met the criterion; at 0.05, Gdańsk by slide and every question with benign lesions would still have failed (Supplement S2.22) [A13]. Classifiers trained only on photomicrographs from India, Brazil and Egypt reached 0.976 [0.959–0.992] on the CPTAC slides. The 27 Gdańsk carcinoma slides from the mouth (eight cases) scored 0.933 [0.845–0.992] against non-neoplastic tissue and those from elsewhere 0.892 (Supplement S2.23) [A15]. By sex and age group AUROC stayed between 0.972 and 1.000 in TCGA and CPTAC; in Gdańsk it was 0.913 in men and 0.842 [0.636–0.968] in women, who contributed seven of the 37 carcinoma cases (Supplement S2.11) [N91–N94, N101, N123–N136, N166–N171, N365–N396].

### Benign tumors

No development dataset contains a benign tumor, and the method does not reliably separate carcinoma from one (Figure 2). In the Gdańsk catalog, benign odontogenic and jaw tumors scored 0.673 [0.457–0.869] against carcinoma and benign salivary gland tumors 0.856, whereas papillomas (0.984) and cysts (0.953) were little affected. In SinaiU-OMP, within the one image size shared by its lesions and carcinomas, ameloblastoma scored 0.707, pleomorphic adenoma 0.736 and odontogenic keratocyst 0.844 [N159–N165, N282–N285] [A17].

How often a benign tumor is called carcinoma depends on the ten reference images. With the threshold set on normal tissue, 72% of ameloblastomas and 70% of pleomorphic adenomas were called carcinoma in SinaiU-OMP, against 14% of normal images, and 54% of benign jaw tumors in Gdańsk (Figure 2) [A20, A27]. Image size does not explain this: in the one size that all classes share, 72% of ameloblastomas but 10% of normal images were called, although only six normal images have that size (Supplement S2.36) [A26]. With references drawn from all non-malignant images, benign tumors included, these shares fall to 33%, 30% and 43%, but sensitivity falls too, from 93% to 65% in SinaiU-OMP and from 76% to 62% in Gdańsk.

The pooled classifier with the same self-training called 46% of ameloblastomas, 66% of pleomorphic adenomas and 60% of benign jaw tumors carcinoma; it spared only the keratocysts. Models trained inside each dataset, with benign lesions among their negatives, called at most 16% of any benign group. Ten labeled images sufficed to lower the false alarms, but at a sensitivity of 77% and 45% [A25].

![](figures/fig_calls.png)

**Figure 2.** Share of images called carcinoma at the threshold set by ten normal (SinaiU-OMP) or non-neoplastic (Gdańsk) reference images, by diagnosis (post hoc). Circles and figures on the right: label-free method, mean, with the 95% interval from resampled cases and reference images. After each diagnosis, the number of images and, for Gdańsk, of cases; SinaiU-OMP does not identify patients. The in-domain model had benign lesions of the same dataset among its training images. Values are in the Supplement, Tables S50 and S51.

Figure 3 shows the median-scoring image of each class. The carcinoma with the lowest score (F) had been read at the wrong resolution: the estimate made later for this image alone is 4.6 times coarser. Such errors explain some missed carcinomas (sensitivity 87% where the later estimate was more than 1.5 times coarser, 95% where the two agreed), but not the false alarms on pleomorphic adenoma and keratocyst (Supplement S2.36) [A33].

![](figures/fig_histology.png)

**Figure 3.** SinaiU-OMP images as the pre-specified method saw them. A to E: for each diagnosis, the image with the median score of its class. F: the carcinoma with the lowest score. Below each panel, how often the image was called carcinoma over 1,000 draws of ten normal reference images. Central field, 300 to 400 µm wide at the resolution assumed in the test. No scale bar is given, because the dataset does not record magnification and that resolution was wrong for some images (F, and possibly A). The images were chosen by score before any was viewed, not for their appearance, and none was exchanged. Hematoxylin and eosin. From Hammad et al. [R-Sinai], CC BY 4.0; cropped and resized.

The benign-aware classifier, fixed on SinaiU-OMP and tested once on Gdańsk, raised the AUROC for benign tumors from 0.841 to 0.945 [0.914–0.974] but lowered that for non-neoplastic tissue from 0.898 to 0.846 and so failed its safety condition (Supplement, Figure S3). A revised recipe reached 0.93 to 0.94 on the benign questions in development and, tested once, did no harm on three test sets without benign tumors [N172–N205]. Combined with 64 tiles per slide (see below) it lowered the share of benign tumors called carcinoma in Gdańsk from 26% to 2%, at a sensitivity of 70% instead of 74%; alone, on the photomicrographs of SinaiU-OMP, from 66% to 41%, but not for ameloblastoma (73% and 71%). These are development results (Supplement S2.37) [A30].

In both datasets benign tumors and carcinomas differ in more than the diagnosis. In Gdańsk the name of the organ alone separates them (0.96), because most benign tumors lie in the parotid or the jaws and most carcinomas in the larynx or tonsil [A18]. The in-domain values of 0.99 to 1.00 are therefore too high a yardstick, and the size of the gap is uncertain; by case it was 0.098 (0.896 against 0.994). The false alarms need no yardstick, but differences in stain and organ may contribute to them.

### Dysplasia

Oral leukoplakia with epithelial dysplasia was ranked below carcinoma almost as well by the label-free method as by a model trained in NDB-UFES: 0.896 [0.815–0.960] against 0.885 at the finer and 0.893 [0.821–0.955] against 0.915 at the coarser magnification. The call depended on the reference images. With ten leukoplakias without dysplasia, 44% and 46% of the images with dysplasia were called positive by the anchored variant; with ten dysplastic images as reference, 7% and 10%, while sensitivity for carcinoma fell from 0.91 and 0.88 to 0.78 and 0.70. These figures are post hoc and rest on at most 46 images per class (Supplement S2.21) [A12].

### How many labeled images does the method replace?

Over the 14 settings without benign tumors, models trained on 10, 20 and 40 labeled images of the target laboratory averaged 0.909, 0.940 and 0.955, against 0.947 for the label-free method (Figure 4). The difference was −0.037 [−0.068 to −0.014] with ten images, −0.007 [−0.024 to 0.008] with 20 and 0.008 [−0.003 to 0.021] with 40 [A5]. Leaving aside the two Alexandria settings in which every model scored 1.00, 10 to 40 images sufficed to match the method in nine of 12 settings and 80 in Gdańsk; it was not matched with the largest number that could be drawn in NDB-UFES fine (40 images) and Rahman 400× (160). On the questions that include benign tumors, ten labeled images did better than the label-free method in SinaiU-OMP (0.959 against 0.865, where they can also teach image size and color) and against Gdańsk's benign tumors (0.886 against 0.844), and 20 did on all of Gdańsk's non-malignant slides (0.867 against 0.856).

![](figures/fig_labels.png)

**Figure 4.** AUROC of a model trained on a given number of labeled images of the target laboratory (orange line; band: 5th to 95th percentile of draws and folds) and of the same model averaged by rank with the label-free ensemble (blue line), against the label-free method on the same images (dashed line), by test set.

Transfer and labels can be combined, but without benign tumors ten labels added nothing to the label-free method. Averaging the label-free ensemble with a model trained on ten labeled images gave a mean of 0.945, against 0.947 for the label-free method (difference −0.002 [−0.011 to 0.009], higher in five of 14 settings) [A11]. The combination did exceed the ten labels alone (0.909; difference 0.035 [0.015–0.060], higher in all 14 settings). A gain over the label-free method became reliable only with 40 labels (0.960; 0.013 [0.004–0.027]), when the labels alone did about as well (0.955). On the three questions with benign tumors, which come from two laboratories, the combination with ten labels averaged 0.919, against 0.855 for the label-free method (higher in all three) and 0.885 for labels alone (higher in two).

### Artifacts in public benchmarks

*Class and camera in ORCHID.* Every normal and OSMF image is 1280×960 or 2048×1536 pixels, no carcinoma image is 2048×1536, and every 2592×1944 or 2880×2048 image is carcinoma. A rule that reads image size alone separates normal tissue from carcinoma with a balanced accuracy of 88.6% (accuracy 97.1%, where calling every image carcinoma gives 87.2%). Only the 1280×960 images cover all classes. A model trained on the other sizes scored 0.72 to 0.78 on these images, against 0.93 to 0.94 for one trained on that size alone. ORCHID therefore served as a source through its 1280×960 images only [N1–N7, N276–N281].

*The same check on our own test sets.* Image size, or scan resolution with origin, gave an AUROC between 0.45 and 0.54 in 12 of the 15 questions that remain when ORCHID is set aside (Table 2; Supplement S2.27) [A16]. The exceptions were SinaiU-OMP, described above, and TCGA (0.92), where 30 of the 35 normal slides come from one hospital; within that hospital the method scored 0.957 [0.878–1.000].

*An external test set inside its training set.* One 2026 study reports an AUROC of 0.9992 on an "independent external validation cohort" of 528 images, the 100× part of the Rahman repository, after training on a public set of 5,192 images [R-Yan]. According to the checksums stored in the two archives, all 1,224 files of the Rahman repository are in that set under the same names, with identical size and CRC-32; its other 3,968 files are named `aug_*`. The paper does not mention augmentation or overlap [N30, N31].

*Physical resolution.* The Rahman dataset holds the same slides at 100× and 400× from one microscope. With whole images resized to the encoder input, a model scoring 0.97 to 0.99 within one magnification scored 0.70 [0.64–0.77] and 0.72 [0.67–0.76] on the other; resampled to one resolution and tiled, 0.86 [0.82–0.89] and 0.88 [0.84–0.91]. The model trained on Rahman's 100× images rose from 0.59 to 0.85 on all ORCHID images once nuclei were matched at 16 pixels, whereas the model trained on its 400× images did not improve reliably (Supplement, Table S29). [N8–N19].

### Components and published adaptation methods

Over 14 settings, single source classifiers averaged 0.833, their unweighted average 0.925, the weighted ensemble 0.932 and the full method 0.947 [N206–N233]. The full method exceeded a single classifier trained on all sources pooled (0.913) by 0.034 [0.010–0.069] (P = 0.01, nine laboratories), but this advantage has two sources. Most of it is self-training, which helps a pooled classifier as well: given the same step, the pooled classifier came within 0.013 [−0.002 to 0.035] (P = 0.25) [A3]. The rest comes from the development settings. On the five pre-specified tests alone the pooled classifier with self-training averaged 0.967 and the full method 0.968 (difference 0.001 [−0.010 to 0.018], better in one of five; at 10% carcinoma 0.861 and 0.844), and the ensemble alone exceeded the pooled classifier by 0.006 [−0.010 to 0.034] (Supplement S2.36) [A19, A29]. The ensemble is thus one adequate way to use several sources, not a better one. Weighting by agreement added 0.006 [0.004–0.009] to a plain average.

Of the published adaptation methods applied to the pooled classifier, T3A, in its best setting, came closest (0.937; difference from the full method 0.011 [−0.002 to 0.030]); the others gave 0.806 to 0.919. Applied to the ensemble, neither T3A nor test-time normalization improved on it. With carcinoma at 10%, T3A fell to between 0.51 and 0.68 in its worst setting [A7] [N397–N443].

### When carcinoma is rare

With positives subsampled (Figure 5), the ensemble was unaffected (0.932 at the datasets' own prevalence, 0.921 at 10%), whereas self-training lost 0.064 [0.021–0.135] against it at 10%, and more in single datasets (CPTAC 0.994 to 0.823; SinaiU-OMP as first tested 0.970 to 0.873; Gdańsk 0.898 to 0.563). With no malignant group to find, the step labels the highest-scoring negatives as positive [N234–N257] [A3].

![](figures/fig_cancer_share.png)

**Figure 5.** Change in AUROC produced by self-training, relative to the unsupervised ensemble, as the prevalence of carcinoma in the target dataset decreases: the original step and anchored self-training. The mean covers fewer datasets at lower prevalence (14 at their own, 11 at 10%, five at 2%), because small datasets then hold too few carcinomas. SinaiU-OMP with its resolution estimated per image.

Anchored self-training kept the gain where carcinoma is common (0.947) and matched the ensemble where it is rare (0.920 at 10%). When carcinoma is rare it works by standing aside: at 10% it found too few confident positives and did no self-training in 85% to 100% of runs (Supplement S2.32) [A21]. It prevents a harm, and simply omitting self-training would do the same. A second version missed its own criterion (Supplement S2.18).

### Whole surgical slides

Sixteen random tiles need not contain the tumor, and averaging the top 30% dilutes a small focus. Taking the maximum over all tiles is the standard rule for slide-level detection [R-Campanella]. In development on the Gdańsk catalog, 64 tiles summarized by their maximum, with anchored self-training, raised AUROC by WSI from 0.898 to 0.963 for non-neoplastic tissue and from 0.841 to 0.942 for benign tumors, against 0.989 and 0.988 for an in-domain model given the same tiles (Supplement, Figure S2). As the best of twelve settings on slides already tested, this is exploratory [N444–N478].

### Planned tests in other organs

*Cervix (TissueNet).* Of the 205 planned slides 192 were scored (92 benign, 44 invasive); 13 had fewer than three tissue tiles.

*Rare carcinoma (B): met.* With 10 invasive among 102 slides, anchored self-training scored 0.985 [0.966–0.998] and the original step 0.917 [0.866–0.961], a difference of 0.068 [0.035–0.106]. At the reference threshold sensitivity was 0.93 against 0.72, at similar specificity (0.86 and 0.87). In 19 of the 20 runs the anchored step did no self-training, and it was level with the ensemble (difference 0.000) [A21].

*Denser sampling (A): not informative.* The ensemble already scored 0.979 with 16 tiles, above the limit set beforehand, and 0.989 with 64 tiles and their maximum (difference 0.010 [0.000–0.027]).

*In-domain criterion (C): met.* The anchored method scored 0.992 against 0.996 in-domain (difference −0.004 [−0.012 to 0.001]).

*Skin of dogs (CATCH), benign tumors (D): met.* For trichoblastoma against squamous cell carcinoma the revised benign-aware classifier reached 0.998 [0.992–1.000] and the pre-specified method 0.956 [0.919–0.986], a difference of 0.042 [0.013–0.077]; the in-domain model scored 1.000. It held on one scanner alone (Supplement S2.35) [A24].

Histiocytoma was not separated from carcinoma by the revised classifier (0.549; pre-specified method 0.274). The ensemble with 64 tiles and their maximum did better on both benign tumors together (0.923 against 0.774 [0.698–0.843]; no criterion; Supplement S2.35).

*Human skin (COBRA), both repairs together (F): not met.* The share of benign tumors called carcinoma fell from 23% to 12%, but the interval of the difference included zero (−11 points [−29 to 2]). The other conditions held: sensitivity was 94% against 89%, and 15% of non-neoplastic slides were called either way. The fall lay in the adnexal tumors (31% to 8%; −22 points [−46 to −3]); epidermal tumors were called as often as before (15% and 16%). It came from the classifier; more tiles alone left the share at 23%. One benign slide was listed twice by mistake (Supplement S2.38) [A32].

*Further COBRA patients, steadier form (R): met.* With carcinoma at 10% sensitivity was 94% against 53% (difference 40 points [34 to 47]), at 5% 91% against 21% (69 [65 to 75]). When the reference slides were resampled as well, both intervals reached zero. The price was false alarms: 13% to 18% of the benign growths were called, against 2% to 5%. The ensemble on 64 tiles and their maximum, without self-training or benign-aware classifier, did as well (92% and 89%; 15% and 14% of growths called; post hoc). The gain thus came from more tiles and from not self-training (Supplement S2.39) [A34].

*Published figures (DermpathNet), benign-aware classifier (S): not informative.* Of 561 image panels, 468 lay outside the range of resolution fixed beforehand, leaving 25 articles with carcinoma and 18 with benign tumors. The AUROC was 0.813 with the classifier and 0.778 without (difference 0.036 [−0.040 to 0.122]; Supplement S2.40) [A35].

None of these tests included benign oral tumors, and they support no claim about oral slides.

### Can a laboratory tell whether the method works?

Not from the scores alone. Over 17 settings, the three statistics of the source classifiers' scores had rank correlations with the AUROC of the ensemble of 0.24 to 0.48, and the seven published estimators of 0.06 to 0.54; none met the criterion, at the datasets' own prevalence or with carcinoma at 10% (Supplement S2.17) [N266–N271] [A6]. The intervals are wide (−0.19 to 0.83 for the highest), so a useful association is not excluded. On lymph-node slides such estimators have been informative [R-Kiyasseh, R-Khan].

At the reference threshold, mean specificity in the pre-specified tests was 0.84 to 0.86, somewhat below the nominal 0.9, and any single laboratory draws its ten reference images once. Over random draws, specificity ranged from about 0.66 to 1.00 and, on the questions with benign tumors, sensitivity from 0.28 to 0.87. With 50 reference images they still were 0.77–0.92 and 0.44–0.70 for Gdańsk's benign tumors [A4]. At a prevalence of 10%, the mean operating points of the tests imply that a positive call is carcinoma in 28% to 44% of cases, the lowest value where benign tumors are among the negatives (Supplement, Table S20) [N340–N344].

## Discussion

**Principal findings.** A detector taught to tell carcinoma from normal tissue can carry this distinction to another laboratory without carcinoma labels, once physical resolution is matched. The sound evidence for this is one unseen dataset, CPTAC, which covers the whole head and neck; the result for its tumors of the mouth alone is compatible with a somewhat larger loss. A second dataset met the criterion but turned out to reveal the diagnosis by image size, a third had been partly seen, and a fourth met it by case and not by slide. Benign tumors are another matter. With a threshold set on normal tissue, about seven in ten ameloblastomas and pleomorphic adenomas in one dataset and half of the benign jaw tumors in the other were called carcinoma, and a conventional pooled classifier did much the same. Local labels may be the remedy: ten to twenty labeled images did better than the label-free method on these questions, and adding ten to the transferred ensemble raised the mean AUROC from 0.855 to 0.919. Both datasets flatter local models, however, and with ten labels alone more than half of the Gdańsk carcinomas were missed.

**Relation to previous work.** Hua and Zhou attributed the failure between the two Indian datasets to field-of-view scale and not stain, without testing the repair [R-Hua]. Resampling to a common resolution restored transfer from low-magnification images, but not reliably from high-magnification ones; resolution is one cause among several. That frozen encoders are sensitive to magnification has been shown directly [R-Su], and Phikon-v2 is among those most affected by differences between centers [R-Komen].

The ingredients of the method are known [R-Parisi, R-Ahsen, R-Waytowich]. On the pre-specified tests the ensemble had no advantage over one pooled classifier with the same self-training, and agreement weighting added little; it assumes independent errors, but our classifiers share their encoders [R-Jaffe]. That self-training reinforces its first errors [R-Arazo] and that adaptation deteriorates when class proportions change [R-RLSbench, R-Lipton] are known in general; the second had been shown for one set of lymph-node patches, where a normals-only method fell from 0.91 to 0.73 at 10% tumor [R-Sumon]. We add its size across several held-out laboratories and a safeguard that needs only the threshold images and held in one planned test by withholding self-training. That few labels go far with pathology encoders agrees with a recent study in which ten labeled cases gave a patient-level AUROC of 0.90 for head and neck carcinoma [R-Nicke].

False alarms on benign lesions are documented for detectors of prostate and breast cancer [R-Olsson, R-Kanavati]. To our knowledge they had not been measured for a carcinoma detector on benign jaw and salivary tumors. Datasets that pair carcinoma with normal mucosa may teach the difference between neoplastic and non-neoplastic tissue, not between malignant and benign. Papillomas were spared, so this is not the whole explanation. Two repairs look possible: teaching with benign tumors, and reading more of each slide. Together they worked on the slides on which they had been developed. In human skin they halved the false alarms, clearly only for adnexal tumors, and missed their criterion. Among epidermal growths, seldom mistaken for carcinoma, reading more tiles was enough. Neither has been tested on new oral specimens, which would take some 50 to 75 cases of each benign diagnosis from one department (Supplement S2.37) [A31].

That a file can reveal its class without the tissue is known from TCGA, where the source hospital can be recognized [R-Howard]. We found the same in ORCHID and, only after scoring, in one of our own test sets. Checking image size, scanner and origin takes minutes and should precede any claim of external validity.

**Implications.** Carcinoma against normal mucosa is the distinction pathologists find least difficult. A detector validated only on it should not be said to detect oral cancer in general, and test sets should include the site's benign lesions. Such a detector could prompt a second look at slides from a source known to hold mucosa and carcinoma. On unsorted oral and maxillofacial specimens it would send ameloblastomas and salivary adenomas to the pathologist as carcinoma, and at a prevalence of 10% fewer than half of its positive calls would be correct even without them. We suggest this order: compare resolution first; if benign tumors are among its cases, label a few of them together with carcinomas and combine these labels with transferred classifiers; otherwise use the label-free method, but omit self-training or anchor it when carcinoma is expected to be rare, and read more than 16 tiles of a whole slide; and verify against its own diagnoses in every case, since no score computed without labels was shown to reveal a failure. A positive call would prompt review, not make a diagnosis, and does not separate carcinoma from dysplasia unless dysplastic images are among the references.

**Public data as test data.** Recommendations for pathology advise against public challenge datasets as test sets and ask that a test set be used once [R-Homeyer]. We could follow the first only in part. One encoder had seen unlabeled TCGA and CPTAC slides; with UNI alone, which had not, CPTAC scored 0.996 and TCGA 0.968 [N337–N339].

**Limitations.** Only one unseen dataset gives clean evidence of transfer against normal tissue. That SinaiU-OMP is confounded was found after it had been scored, and it also weakens the results drawn from it on benign tumors, label budgets and self-training; the Gdańsk catalog, where organ and diagnosis are linked, is the only other source on benign tumors. True mimics of carcinoma, such as pseudoepitheliomatous hyperplasia and necrotizing sialometaplasia, are not labeled in any dataset. Fewer than half of the carcinoma slides in the three head and neck datasets come from the mouth. For oral tumors alone no pre-specified test excluded a loss of 0.03, except in the partly seen Alexandria set at 400×, and the result in the Gdańsk catalog rests on eight cases.

There are no prospective cases and no comparison with pathologists, and [until the reading in progress is added] no pathologist has reviewed the images on which method and label disagree; an external validation of oral carcinoma classifiers pointed to label quality as part of the loss [R-Rachel]. The margin of 0.03 was our choice, and one dataset met it by 0.001. No plan was registered. Four datasets are too few to estimate how often transfer succeeds. In-domain references, and models trained on few labels, are flattered where class and source coincide within a dataset, as they do in SinaiU-OMP and, for benign tumors, in Gdańsk. The label budget assumes that a laboratory can find carcinomas to label, which is harder where they are rare. Probabilities carried over from the source datasets were not calibrated in new ones (Supplement S2.19).

Anchored self-training, the revised auxiliary classifier and the denser sampling were developed on data already scored. The first has since passed one planned test in the cervix, on ten carcinomas at a time; the second passed one in the skin of dogs, for one benign tumor chosen for its likeness to ameloblastoma, and failed on another; the third is undecided, and the last two together missed their criterion in human skin. Their steadier form was tested on new patients of that same laboratory, not in a new one. There, software read the reports, and carcinomas and most other slides came from different parts of the collection. All remain exploratory for oral tissue. A test on published figures left too few usable images to decide. All plans but that one were recorded only in local commits that were not public, and patients are not identified in TissueNet. We found no further open dataset with OSCC and benign oral tumors from one laboratory. Ethnicity and other patient characteristics could not be assessed.

**Conclusion.** Without carcinoma labels, detection of squamous cell carcinoma of the head and neck, the mouth included, against normal tissue transferred to one unseen public dataset at an accuracy that ten to forty local labels usually reach. Evidence for the mouth alone is weaker. Transferred detectors called many benign tumors carcinoma, and no score computed without labels was shown to warn of it. Studies of oral cancer detection should test against the benign tumors of the region, match resolution, and check what each dataset's files reveal before reporting transfer.

## Data availability

All datasets are public and cited in Table 1 or in the text. Encoder features, lists of slides and cases, and result files are in the project repository [address withheld for review where the journal requires it]. The plans, features and result files of the TissueNet, CATCH, COBRA and DermpathNet tests are there as well.

## Code availability

[Repository address], Apache 2.0 license. The command-line tool takes a folder of images or slides and ten reference images and returns the ensemble score, the original and the anchored score, and a call for every image.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

[TO BE WRITTEN BY THE AUTHORS IN THE JOURNAL'S WORDING. The facts to state: the analysis code, the figures and drafts of the text were produced with an AI assistant (Claude, Anthropic) under the authors' direction. The authors must have checked every analysis and statement and take responsibility for them.]

## Acknowledgements

Data used in this publication were generated by the National Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC). The results shown here are in part based upon data generated by the TCGA Research Network: https://www.cancer.gov/tcga.

## Ethics, funding, competing interests, author contributions

[To be completed by the authors, in the journal's forms:]

**Ethics approval and consent.** The study used only public, de-identified data. [State whether an ethics committee waived review, with date and number, or why none was needed.]

**Funding.** [If true: The author(s) received no specific funding for this work.]

**Declarations of interest.** [Each author's employer and role, and any financial or personal interest; or: none.]

**Author contributions.** [Initials and tasks of every author. Each must have designed the work, acquired data or helped interpret the results; drafted or revised the text; approved the final version; and agreed to answer for it.]

## References
