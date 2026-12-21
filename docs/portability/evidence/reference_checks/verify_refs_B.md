# Reference check B: 20 citations verified against their primary sources

Checked on 21 December 2026. Every item was opened at its publisher page, PubMed Central full text, arXiv listing and PDF, or conference proceedings page. Text inside double quotation marks is always copied from a source; the only repairs are line-break hyphens and PDF ligatures (fi, ff). Claims being tested are written without quotation marks. Bibliographic lines come from publisher-deposited records (Crossref, PubMed, the PMLR / NeurIPS / CVF proceedings pages, arXiv listings).

Verdict words: **CONFIRMED**, **DIFFERS** (the source says something else), **COULD NOT CHECK**, **NOT FOUND**.

No item was NOT FOUND: all 20 papers exist.

## Changes the manuscript needs

| Item | Problem | What to do |
|---|---|---|
| 1 (Parisi) | Confirmed. The eigenvector entries are proportional to (2π − 1), balanced accuracy measured from chance, and the result holds for two-class classifiers that err independently. | Minor: keep the independence and two-class conditions in the sentence. |
| 3 (Wu) | The method is not zero-label. It is an active-learning calibration method that asks for labels from the new subject, 5 per round. Zero labels is only its starting point. Pseudo-labelling is applied to unlabelled *source* subjects, not as a self-training stage on the target. Conference year is 2017; the arXiv copy is 2018. | Reword, or cite only for the part that holds: one classifier per source subject, combined by the spectral meta-learner. |
| 4 (Li) | Text experiments combine ten language models, not one model per training source. Datasets are text, time series, EEG and image. Whether each source was held out in turn could not be read in the paper. | Reword to what the abstract supports. |
| 5 (Jaffe) | Two different papers were merged. arXiv 1510.05830 is the 2016 five-author paper, and that is where "severely sub-optimal" is. | Cite Jaffe, Fetaya, Nadler, Jiang, Kluger 2016 for that phrase. |
| 9 (Kömen) | The arXiv preprint is 2025; the 2026 version is in Nature Communications. One of the three per-dataset tables changed between versions. | Cite the journal version and take numbers from it. |
| 10 (Koyun) | Number confirmed, but 0.994 is a patch-level average over 20 hospital pairs and six label fractions, on patches sampled half tumour and half normal. Single-author workshop paper. | Say patch-level and averaged. |
| 11 (Khan) | "The two most accurate" models are CONCH and UNI2-h. For Phikon-v2 the same benchmark reports a gain of +5.1 points from one method. | Keep the quote, but do not imply it covers Phikon-v2. |
| 12 (Su) | Numbers are 0.082, 0.181 and 0.224 in balanced accuracy, for the three most robust of eight models, on an eight-class cancer-type task. Neither Phikon-v2 nor a number for UNI is given. | Say: 8 to 22 points of balanced accuracy, for the three most robust of eight encoders. |
| 13 (Moutselos) | The study is about artifact detection for slide quality control. The second scale is a resampled copy, the fix lowered accuracy at the original scale, and the authors say the benefit under real scanner differences "remains to be shown". | Narrow the claim. |
| 14 (Guichemerre) | The phrase "the initial bias is reinforced" exists only in version 1 of the preprint, which had a different title. Versions 2 and 3 removed it. | Cite Arazo 2020 for confirmation bias; use this one only as a pathology example and quote the current wording. |
| 17 (Zhou) | The official proceedings give year 2003, volume 16, pages 321–328. The 2004 imprint year could not be opened at a primary page. | Minor. |
| 18 (Vongkulbhisal) | Two page ranges exist: 3175–3184 (open-access version) and 3170–3179 (IEEE version). | Pick one and match it to the DOI. |
| 19 (Gao) | Article is in press: no volume or article number yet. | Cite by DOI. |
| 20 (Vanchhay) | The paper's own headline is a negative result about aggregator complexity. The label-free set-up is subtraction of each hospital's mean feature vector, and its accuracy gain was "small and inconsistent". | Describe it that way. |

Items 2, 6, 7, 8, 15 and 16 are confirmed as given and need no change.

## Pages that could not be read directly

- **IEEE Xplore** (item 4) returns a bot-check page to automated readers. Bibliographic details are from the publisher's Crossref record. The abstract is the copy held by OpenAlex and Semantic Scholar (identical in both). Method and dataset details are from the authors' public code repository, which reproduces Fig. 1 and Tables IV and V of the paper. The paper's full text was not read.
- **Springer Link** (item 12) blocks direct download. The open-access article page was read three times through the page-reading tool, with consistent answers. Those quotes are short and should be looked at once by eye before being printed. The abstract was also read directly from PubMed and Crossref.
- Europe PMC's full-text service was returning errors for some papers, so the publisher page (nature.com) or the PubMed Central page was used instead. DBLP and the Max Planck publication page refused automated reads and were not used.

---

## 1. Parisi et al. 2014: spectral meta-learner

**Reference.** Parisi F, Strino F, Nadler B, Kluger Y. Ranking and combining multiple predictors without labeled data. *Proceedings of the National Academy of Sciences of the USA* 2014; 111(4): 1253–1258. DOI 10.1073/pnas.1219097111. PMID 24474744, PMCID PMC3910607. Published online 13 January 2014, print issue 28 January 2014. Preprint arXiv:1303.3257 (v1 13 March 2013, v3 24 November 2013).

**Sources read.** PubMed Central full text (https://pmc.ncbi.nlm.nih.gov/articles/PMC3910607/), arXiv v3 PDF, Crossref record, Europe PMC record.

**(a) Bibliographic details: CONFIRMED.** Volume 111, issue 4, pages 1253–1258 (Crossref and PubMed agree; the arXiv listing gives "Proc. Natl. Acad. Sci. U.S.A. 111 (2014) 1253-1258").

**(b) Method: CONFIRMED.**

- Abstract (published version): "First, assuming conditional independence between classifiers, we show that the off-diagonal entries of their covariance matrix correspond to a rank-one matrix. Moreover, the classifiers can be ranked using the leading eigenvector of this covariance matrix, because its entries are proportional to their balanced accuracies. Second, via a linear approximation to the maximum likelihood estimator, we derive the Spectral Meta-Learner (SML), an unsupervised ensemble classifier whose weights are equal to these eigenvector entries."
- Section "Ranking of Classifiers", after Lemma 1, three consecutive statements with a formula after each of the first two:
  - "The key insight from this lemma is that the off-diagonal entries of Q are identical to those of a rank-one matrix with unit-norm eigenvector v and eigenvalue" (formula for the eigenvalue follows).
  - "Importantly, up to a sign ambiguity, the entries of v are proportional to the balanced accuracies of the M classifiers," followed by Eq. 8, which in the arXiv v3 PDF reads "vi ∝ (2πi − 1)".
  - "Hence, the M classifiers can be ranked according to their balanced accuracies by sorting the entries of the eigenvector v."
- Assumption (section "Assumptions"): "(ii) the M classifiers are conditionally independent, in the sense that prediction errors made by one classifier are independent of those made by any other classifier."
- Binary setting (section "Problem Setup"): "For simplicity, we consider the case of questions with yes/no answers."

**Wording cautions.**

- The exact proportionality is to (2π − 1), where π is balanced accuracy. That is balanced accuracy measured from chance, not balanced accuracy itself. The paper's own prose says "proportional to their balanced accuracies".
- The result is stated "up to a sign ambiguity" and "in the limit of an infinite test set".
- The paper states its own limits (section "Summary and Discussion"): "our proposed spectral-based SML has inherent limitations: It may be suboptimal for finite samples, in particular when one classifier is significantly better than all others. Furthermore, most of our analysis was asymptotic in the limit of an infinitely large unlabeled test set, and assuming perfect conditional independence between classifier errors."

## 2. Waytowich et al. 2016: spectral transfer for brain-computer interfaces

**Reference.** Waytowich NR, Lawhern VJ, Bohannon AW, Ball KR, Lance BJ. Spectral Transfer Learning Using Information Geometry for a User-Independent Brain-Computer Interface. *Frontiers in Neuroscience* 2016; 10: 430. DOI 10.3389/fnins.2016.00430. PMID 27713685, PMCID PMC5032911. Published 22 September 2016.

**Sources read.** Full text of PMC5032911 (Europe PMC copy of the PubMed Central article), Crossref record.

**Title, authors, journal: CONFIRMED.**

**Description (one classifier per subject, combined on a new subject without labels using the spectral meta-learner): CONFIRMED.**

- Abstract: "In this paper, we present an unsupervised transfer method (spectral transfer using information geometry, STIG), which ranks and combines unlabeled predictions from an ensemble of information geometry classifiers built on data from individual training subjects."
- Introduction: "The STIG method uses an ensemble of subjects trained with Minimum Distance to Riemannian Mean classifiers (MDRM) to make predictions on the test data of a new subject which are linearly combined with spectral meta-learning."
- Section 2.2.1: "an ensemble of m conditionally independent classifiers trained on m different training subjects".
- Experiment 1 methods: "Off-line analysis of the transfer method was conducted by leave-one-subject-out cross-validation. First, a subject-specific MDRM classifier was trained on each of the 32 subjects. For a test subject, all 31 other subject-specific MDRM classifiers comprised the STIG ensemble."
- Section 2.2 credits the combiner: "As introduced in Parisi et al. (2014), SML provides an unsupervised method to combine the classification decisions of independent models to classify a previously collected and un-labeled data set."

**Note.** The task is single-trial detection of event-related potentials in a rapid serial visual presentation task. The paper calls its setting "zero-calibration".

## 3. Wu 2017: active semi-supervised transfer learning (ASTL)

**Reference.** Wu D. Active semi-supervised transfer learning (ASTL) for offline BCI calibration. In: *2017 IEEE International Conference on Systems, Man, and Cybernetics (SMC)*, Banff, Canada, 5–8 October 2017, pp. 246–251. DOI 10.1109/SMC.2017.8122610. Preprint arXiv:1805.05781 (posted 12 May 2018). Sole author: Dongrui Wu.

**Sources read.** arXiv v1 PDF in full, arXiv listing, Crossref record.

**Title, author, year, venue: CONFIRMED, with a correction.** Sole author Dongrui Wu. The paper is a 2017 conference paper; 2018 is only the date the arXiv copy was posted. The arXiv comment reads "IEEE Int'l. Conf. on Systems, Man and Cybernetics, Banff, Canada, 2017".

**One classifier per source subject: CONFIRMED, with a caveat.** "When there are Z source domains, we perform domain adaptation TL for each of them separately and then aggregate the Z classifiers." Each of these classifiers is a domain-adaptation classifier (weighted adaptation regularization) fitted on one source subject's data *together with* the target subject's data, not a classifier trained on the source subject alone.

**Combined by the spectral meta-learner on unlabelled target data: CONFIRMED.** Algorithm 2 ("The SML algorithm [16]") takes "mu unlabeled samples" and "Z binary classifiers", computes the covariance matrix and its "first leading eigenvector", and the estimated balanced accuracies become the weights: "the following weighted average is used to aggregate the M base binary classifiers". Reference [16] is Parisi et al. 2014.

**Followed by self-training / pseudo-labelling on the target: DIFFERS.** There is no self-training stage after the combination.

- Pseudo-labels from the combination are made for unlabelled *source* subjects: "Based on the Zl labeled source domains, it first uses wAR and SML to estimate the pseudo labels separately for each of the Zu unlabeled source domains."
- Pseudo-labels for the target's unlabelled samples are an input used inside each per-source classifier: "pseudo labels for the unlabeled target domain samples, i.e., labels estimated using available sample information in both source and target domains."
- The step that follows the combination is active learning, which asks for true labels.

**With zero target labels: DIFFERS.** The method queries labels from the new subject.

- "Then, with the help of a few labeled target domain samples (selected by AL), ASTL uses wAR and SML on the Z = Zl + Zu source domains to estimate the labels for the remaining target domain samples."
- "Because of individual differences, the source domain samples are usually not completely consistent with the target domain samples, and must be integrated with some labeled target domain samples to train an accurate target domain classifier."
- "we want to add p (p = 5 was used in this paper) labeled epochs in each iteration, starting from zero. In the first iteration, ASTL (see Fig. 1) uses the m unlabeled epochs from the 14th subject and epochs from the other 13 subjects to build an SML classifier and computes its BCA. It also uses AL to select the p epochs that should be labeled next, and queries their labels."

The zero-label starting point is reported as one point on the curve: "Moreover, without any labeled subject-specific samples, ASTL can build a classifier with a BCA of 69.31% for BioSemi, 60.48% for ABM, and 65.12% for Emotiv, much better than random guess."

**What the method does, precisely.** Fourteen subjects, visual evoked potential oddball task, three EEG headsets. Seven source subjects are labelled and six are unlabelled. The six unlabelled source subjects are pseudo-labelled using the seven labelled ones. One adaptation classifier is then built per source subject, the 13 classifiers are weighted by the spectral meta-learner, and the new subject's most uncertain epochs are sent for labelling, five per round.

**Pointer, not checked.** The paper's reference list includes [25] "Spectral meta-learner for regression (SMLR) model aggregation: Towards calibrationless brain-computer interface (BCI)" (Wu, Lawhern, Gordon, Lance, Lin; IEEE SMC 2016, pp. 743–749). By its title it may be closer to a zero-label use of the spectral meta-learner, but it is a regression method and was not opened.

## 4. Li et al. 2026: black-box test-time ensemble

**Reference.** Li S, Wang Z, Liu C, Wu D. Black-Box Test-Time Ensemble. *IEEE Computational Intelligence Magazine* 2026; 21(1): 57–68 (February 2026). DOI 10.1109/MCI.2025.3624194. IEEE Xplore document 11353100. Authors: Siyang Li, Ziwei Wang, Chenhao Liu, Dongrui Wu.

**Sources read.** Crossref record (links DOI to ieeexplore.ieee.org/document/11353100); abstract as held by OpenAlex and Semantic Scholar; the authors' repository https://github.com/sylyoung/TestEnsemble (README, and the images it posts of the paper's Fig. 1, Table IV and Table V). The IEEE page and the paper's full text were not readable.

**Title, authors, venue: CONFIRMED.**

**Claim, an extension of the spectral meta-learner: CONFIRMED from the authors' repository.** README: "SML-OVR extends the **Spectral Meta-Learner** (SML) from binary to multi-class classification." and "For `K > 2` classes, SML-OVR solves one **one-vs-rest** binary subtask per class, takes the leading eigenvector `vₖ` of each, normalizes it, and averages across classes into a single reliability score per model".

**Combined without target labels: CONFIRMED from the abstract.** "This paper proposes an unsupervised combination method for black-box test-time ensemble. By utilizing only the models’ predictions on unlabeled test data, the proposed approach estimates the reliability of individual base classifiers and constructs a weighted ensemble that favors more accurate ones."

**Claim, one model per training source: DIFFERS in part.**

- The abstract does not say this. It says the method "is compatible with both traditional machine learning classifiers and modern large language models".
- For the text datasets the base models are ten language models, not one model per source. README: "the four text-classification datasets (`data/MOSI`, `data/TUSAS`, `data/TweetEval`, `data/WOS`) ship together with the predictions of all ten base LLMs".
- A one-model-per-source setting is one of three scenarios drawn in the paper's Fig. 1, as captioned in the README: "(a) large models exposed only through APIs; (b) privacy-restricted data and encapsulated models; and (c) domain-specific models collected and deployed over time." Panel (b) shows one model per person combined on a new person's EEG; panel (c) shows one model per collection period combined on a new domain.

**Claim, evaluated with each source held out in turn: COULD NOT CHECK.** The experimental protocol is in the paywalled full text. The EEG and image datasets used are ones normally run that way, but the paper's own statement was not read.

**Claim, on text, EEG and image data: DIFFERS slightly.** The abstract says "Extensive experiments on 13 real-world text, image, and time series datasets". The tables posted by the authors list:

- Table IV, "text and time series classification datasets": MOSI, TUSAS, TweetEval, WOS, HANDWRITING.
- Table V, "EEG and image classification datasets": BNCI2014001, HighGamma, SEED, VLCS, PACS, OfficeHome, TerraIncognita, DomainNet.

So: 4 text, 1 time series, 3 EEG, 5 image.

**What the tables show (read from the posted images).** The proposed method has the best average rank in both tables. Its average balanced accuracy is 57.69 against 53.41 for majority voting in Table IV, and 60.22 against 58.68 in Table V. Dawid–Skene has a higher average balanced accuracy in both tables (58.26 and 61.01) but a worse average rank.

**Other properties stated in the abstract.** "accommodates a wide range of scenarios, including binary and multi-class classification, hard and soft outputs, and both offline and online settings" and "hyperparameter-free and computationally efficient".

## 5. Jaffe et al.: which paper says "severely sub-optimal"

These are two different papers.

**Reference A (this is arXiv 1510.05830).** Jaffe A, Fetaya E, Nadler B, Jiang T, Kluger Y. Unsupervised Ensemble Learning with Dependent Classifiers. *Proceedings of the 19th International Conference on Artificial Intelligence and Statistics (AISTATS)*, PMLR 51: 351–360, 2016. arXiv:1510.05830 (v1 20 October 2015, v2 23 February 2016).

**Reference B.** Jaffe A, Nadler B, Kluger Y. Estimating the accuracies of multiple classifiers without labeled data. *Proceedings of the Eighteenth International Conference on Artificial Intelligence and Statistics (AISTATS)*, PMLR 38: 407–415, 2015. arXiv:1407.7644.

**Sources read.** Both PMLR pages, both arXiv listings, both arXiv PDFs in full text.

**Which paper is arXiv 1510.05830: it is Reference A, the 2016 five-author paper.** A citation that pairs the three-author 2015 paper with that arXiv id is a mismatch.

**The claim: CONFIRMED, in Reference A.** Abstract (identical on PMLR and arXiv): "Most works to date assumed perfect diversity between the different sources, a property known as conditional independence. In realistic scenarios, however, this assumption is often violated, and ensemble learners based on it can be severely sub-optimal."

- The sentence is about "ensemble learners based on" conditional independence in general. The spectral meta-learner is the one the paper tests: "SML+EM - a spectral meta-learner based on the independence assumption [9] which provides an initial guess, followed by EM iterations".
- About the spectral meta-learner by name (appendix F.1 of the arXiv version): "It can be seen that the performance of the SML degrades very fast when the conditional independence assumption is violated."
- Introduction: "neglecting classifier dependencies may yield quite sub-optimal predictions."

**Reference B does not contain "severely sub-optimal".** Its nearest sentence is about a different weakness of Parisi et al.: "their unsupervised learner assumes that all classifiers have balanced accuracies close to 1/2 (random). Hence, their ensemble learner may be suboptimal, for example, when few classifiers are significantly more accurate than all others."

## 6. Howard et al. 2021: site signatures in TCGA

**Reference.** Howard FM, Dolezal J, Kochanny S, et al. (13 authors; last author Pearson AT). The impact of site-specific digital histology signatures on deep learning model accuracy and bias. *Nature Communications* 2021; 12: 4423. DOI 10.1038/s41467-021-24698-1. PMID 34285218, PMCID PMC8292530. Published 20 July 2021.

**Sources read.** Publisher page with full text (https://www.nature.com/articles/s41467-021-24698-1), Crossref record, Europe PMC record.

**Submitting site can be identified from the images: CONFIRMED.**

- Abstract: "Additionally, we show that histologic image differences between submitting sites can easily be identified with DL. Site detection remains possible despite commonly used color normalization and augmentation methods".
- Results, "Deep-learning algorithms accurately identify tissue submitting site": "Site discrimination was highly accurate at baseline, with an average one-versus- (OVR) area under the receiver-operating characteristic curve (AUROC) ranging from 0.998 for clear cell renal cancer (TCGA-KIRC, n = 508) to 0.964 for TCGA-LUSC (n = 463)."

**This can bias accuracy estimates: CONFIRMED.** Abstract: "We demonstrate that these site-specific signatures lead to biased accuracy for prediction of features including survival, genomic mutations, and tumor stage." and "These site-specific signatures can lead to overoptimistic estimates of model performance, and we propose a quadratic programming method that abrogates this bias by ensuring models are not trained and validated on samples from the same site."

## 7. Chen et al. 2024: UNI

**Reference.** Chen RJ, Ding T, Lu MY, et al. (20 authors; last author Mahmood F). Towards a general-purpose foundation model for computational pathology. *Nature Medicine* 2024; 30(3): 850–862. DOI 10.1038/s41591-024-02857-3. PMID 38504018, PMCID PMC11403354. Published online 19 March 2024.

**Sources read.** Publisher page (abstract and record; the body is paywalled), author manuscript full text at https://pmc.ncbi.nlm.nih.gov/articles/PMC11403354/, Crossref record.

**DOI, volume, pages: CONFIRMED.** Volume 30, issue 3, pages 850–862.

**ViT-Large/16: CONFIRMED.** "UNI, a large vision transformer (ViT-Large or ViT-L) […] pretrained on one of the largest histology slide collections created for self-supervised learning, termed ‘Mass-100K’." (the omission is a reference number). Methods: "our ViT-Large architecture in UNI that has a patch token size of 16 × 16".

**Trained with DINOv2: CONFIRMED.** "In the pretraining stage, we use a self-supervised learning approach called DINOv2". Fig. 1 legend: "UNI is pretrained on Mass-100K using the DINOv2 self-supervised training algorithm".

**More than 100 million tiles from more than 100,000 H&E slides (Mass-100K): CONFIRMED.**

- Abstract: "pretrained using more than 100 million images from over 100,000 diagnostic H&E-stained WSIs (>77 TB of data) across 20 major tissue types."
- Body: "Mass-100K is a pretraining dataset that consists of more than 100 million tissue patches from 100,426 diagnostic H&E WSIs across 20 major tissue types collected from Massachusetts General Hospital (MGH) and Brigham and Women’s Hospital (BWH), as well as the Genotype–Tissue Expression (GTEx) consortium".
- Methods, exact count: "which altogether yielded 100,130,900 images for pretraining in Mass-100K."

**Useful for an independence argument.** Methods: "We purposefully excluded other public histology slide collections such as TCGA, CPTAC and PAIP for the external evaluation of UNI."

## 8. Filiot et al. 2024: Phikon-v2

**Reference.** Filiot A, Jacob P, Mac Kain A, Saillard C. Phikon-v2, A large and public feature extractor for biomarker prediction. arXiv:2409.09173 (v1, 13 September 2024). Preprint; the arXiv listing shows no journal reference.

**Sources read.** arXiv listing and v1 PDF in full text; the public model listing for owkin/phikon-v2 on Hugging Face.

**arXiv id: found, 2409.09173.**

**ViT-Large trained with DINOv2: CONFIRMED.** "Phikon-v2 is a Vision Transformer Large (ViT-L) pre-trained with DINOv2 on 460 million histology tiles extracted from more than 55 thousand publicly available slides, covering healthy tissues and more than 30 cancer sites." Table 1 row: "Phikon-v2 (Ours) DINOv2 ViT-L/16 (307M) 58.4k (456M) TCGA, CPTAC, GTEx [...]".

**About 460 million tiles from more than 58,000 slides (PANCAN-XL): CONFIRMED.** Section 3.1: "Our pre-training set is composed of 132 datasets of digital pathology WSIs publicly available along with 4 internal datasets, covering more than 30 cancer sites and normal tissues for a total of 58,359 WSIs." and "PANCAN-XL is composed of 456,060,584 tiles at magnification 20x extracted from the initial 58,359 WSIs."

**Weights public as owkin/phikon-v2: CONFIRMED.** "Our model is publicly available on Hugging Face at https://huggingface.co/owkin/phikon-v2." The listing is public and not gated; its licence field reads "other", with a LICENSE.pdf in the repository that was not read.

**Details worth having right.**

- The collection is not purely public: "along with 4 internal datasets".
- The released weights are an intermediate checkpoint: "Phikon-v2 is taken at iteration 100,000, which implies that this model has seen 400M tiles (93% of PANCAN-XL)."
- Main sources: "CPTAC (6,193 slides) and TCGA (29,502 slides) for malignant tissue, and GTEx (13,302 slides) for normal tissue". Phikon-v2 was therefore trained on TCGA and CPTAC slides, which matters wherever those collections are used as test data.

## 9. Kömen et al.: robustness benchmark (PathoROB)

**Reference, journal version.** Kömen J, de Jong ED, Hense J, et al. (12 authors; last author Müller K-R). Towards robust foundation models for digital pathology. *Nature Communications* 2026; 17: 5218. DOI 10.1038/s41467-026-73923-2. PMID 42277006, PMCID PMC13260997. Published 11 June 2026.

**Reference, preprint.** Same authors. Towards Robust Foundation Models for Digital Pathology. arXiv:2507.17845 (v1, 22 July 2025; only version).

Full author list: Jonah Kömen, Edwin D. de Jong, Julius Hense, Hannah Marienwald, Jonas Dippel, Philip Naumann, Eric Marcus, Lukas Ruff, Maximilian Alber, Jonas Teuwen, Frederick Klauschen, Klaus-Robert Müller.

**Sources read.** arXiv listing and v1 full text (HTML); publisher page with full text (https://www.nature.com/articles/s41467-026-73923-2); the published Supplementary Information PDF; Crossref record.

**Year: the arXiv id belongs to 2025.** Citing it as 2026 is correct only for the Nature Communications version.

**A benchmark of robustness to medical-centre differences: CONFIRMED.** Published abstract: "We introduce PathoROB, a public benchmark quantifying FM robustness to non-biological features." and "Our experiments reveal robustness deficits across all 20 evaluated FMs, with substantial differences between them."

**Phikon-v2 is among the less robust encoders: CONFIRMED.**

- Published Results: "Image/text models (CONCH, CONCHv1.5) and recent large-scale self-supervised models (e.g., Virchow2, Atlas, H-optimus-0) show a higher degree of robustness, while smaller-scale models, which have been primarily trained on TCGA, express lower robustness scores (Ciga, Phikon, Phikon-v2, RudolfV, Kang-DINO, CTransPath)."
- "qualitatively, we find in the t-SNE plot that the representation space of the FM Phikon-v2, for example, is organized by medical center, showing that at the highest level, the model represents images primarily based on the medical center origin."
- "On average, between 28% (Atlas, Virchow2) and 94% (Phikon-v2) of normal patches from the RUMC medical center were incorrectly predicted as tumors." This figure is for classifiers deliberately trained on data in which hospital and class were fully tied together ("trained on fully correlated data (Cramér’s V = 1)").
- "foundation models with better robustness scores (Virchow2, Atlas, CONCHv1.5, Virchow) yielded significantly lower false negative rates than less robust FMs (e.g., H-optimus-0, Prov-GigaPath, MUSK, Phikon-v2)."
- "In Phikon-v2, clustering is predominantly driven by medical center origin".

**What it says about UNI.** The first UNI model is one of the 20 evaluated, but the published main text discusses only UNI2-h by name: "the foundation models with lower robustness ratings (shown for UNI2-h, Phikon-v2 as representatives) did not enable the identification of the tumor areas." Statements about the first UNI are in the preprint's appendix, about the Camelyon dataset:

- "Exceptions to this trend were noted for Phikon-v2 and UNI, where clustering performance remained poor regardless of K. For these FMs, even an optimal K choice yielded clustering scores close to 0. Their learned representation spaces appear to be dominated by medical center information rather than biological signals."
- "models whose embeddings were initially influenced by confounding variables (e.g., HIPT, UNI, RudolfV, Phikon-v2) saw substantial improvements."

**Robustness index values (default, no correction applied)** from the published Supplementary Tables 6, 7 and 8. Higher is more robust.

| Encoder | TCGA 2x2 | Camelyon | Tolkach ESCA |
|---|---|---|---|
| Phikon-v2 | 0.619 | 0.019 | 0.768 |
| UNI | 0.747 | 0.145 | 0.902 |
| UNI2-h | 0.803 | 0.544 | 0.923 |
| Virchow2 | 0.822 | 0.806 | 0.955 |

- The paper's own summary: "Averaged over all datasets, the robustness index scores ranged from 0.446–0.861."
- My arithmetic, not a number printed in the paper: the plain mean of the three columns is 0.469 for Phikon-v2 (19th of 20) and 0.598 for UNI (13th of 20). The same arithmetic gives 0.446 for the lowest model (Ciga) and 0.861 for the highest (Virchow2), which reproduces the paper's stated range.
- The supplement's tables come out of the PDF as columns of numbers and were re-attached to the model names by their printed order. The result matches the preprint's tables exactly for Camelyon and Tolkach ESCA.

**The two versions differ.** The TCGA 2x2 column changed between preprint and journal (preprint: Phikon-v2 0.648, UNI 0.775), and so did the stated range (preprint: "ranging from 0.463–0.877"). Numbers should be taken from the journal version.

## 10. Koyun 2026: PRISM benchmark

**Reference.** Koyun A. PRISM: Pathology Reliability In Scarce-label Medicine. A Tile-level Benchmark of Pathology Foundation Models. arXiv:2610.36517 (v1, 27 October 2026). Sole author Alicem Koyun (Westcliff University). arXiv comment: "30 pages (9 main), 21 figures. Accepted at the Third Workshop on GenAI for Health (GenAI4Health) at NeurIPS 2026".

**Sources read.** arXiv listing and v1 PDF in full text.

**Title, author: CONFIRMED.**

**AUROC 0.994 with UNI between five hospitals, no adaptation: CONFIRMED, with the details below.**

- The number (Appendix H): "Per-model transfer on Camelyon17. Averaged over the twenty pairs and the six label fractions, OOD AUROC and the number of pairs on which target ECE rises: CLIP 0.849 and 8; PLIP 0.966 and 1; CONCH 0.984 and 0; MIDNIGHT 0.989 and 0; GigaPath 0.992 and 1; H-Optimus-0 0.992 and 0; UNI 0.994 and 0; VIRCHOW2 0.995 and 0."
- The task (Section 3.2): "Camelyon17 [3] (WILDS release [19]): patches from five hospitals annotated for one binary task (tumour against normal in lymph node) under a single label definition, differing only in scanner, staining and patient population. Treating each hospital as a domain gives 20 directed transfer pairs."
- The pipeline (Section 5): "a fixed frozen-embedding linear-probe pipeline". Nothing is fitted on the target hospital (Section 3.2): "For transfer evaluation T is fit on the source validation split and applied to the target without target labels."

**What 0.994 is and is not.**

- It is a mean over 20 source-to-target hospital pairs and six label fractions (1% to 100%), not one experiment.
- It is at patch level, not slide level: "slide-level evaluation, confounded with the aggregator [35], is out of scope".
- The patches are balanced by construction: "We draw 20,000 patches per hospital, label-stratified at 50/50".
- At full labels the paper gives only the range across encoders: "at full supervision the eight FMs reach mean OOD AUROC between 0.885 (CLIP) and 0.996 (VIRCHOW2)".
- The author's own caution (Limitations): "All findings concern tile-level classification with frozen representations under one probe protocol; they describe model behaviour under these benchmark conditions, not readiness for clinical deployment".

## 11. Khan et al. 2026: review and benchmark of post-deployment methods

**Reference.** Khan Z, Mozumder MAI, Sohail W, Sumon RI, Joo M-I, Kim H-C. Keeping pathology AI reliable after deployment: a systematic review and benchmark of shift monitoring, test-time adaptation, continual learning and model merging. Research Square preprint, posted 1 December 2026. DOI 10.21203/rs.3.rs-11808478/v1. Not peer reviewed.

Authors as printed on the manuscript: Ziaullah Khan, Md Ariful Islam Mozumder, Wafia Sohail, Rashadul Islam Sumon, Moon-Il Joo, Hee-Cheol Kim (Inje University). The Research Square cover page and Crossref spell three of them differently: "Md Arif Islam Mozumder", "Moon il Joo", "Kim Hee-cheol".

**Sources read.** The PDF at the given URL (74 pages, full text), Crossref record.

**Title, authors, date: CONFIRMED.** "Posted Date: December 1st, 2026".

**The quoted finding: CONFIRMED.** Exact sentence, abstract: "In an open benchmark on Camelyon17-WILDS with four frozen backbones, test-time adaptation recovered up to 81 % of the accuracy a ResNet-50 lost to corruption, but gained at most 0.7 points for the two most accurate foundation models under hospital shift."

**Which models.** The source says "foundation models", not "encoders". Section 9.1: "The frozen backbones are a ResNet-50 pre-trained on ImageNet, Phikon-v2 (Filiot et al. 2024), CONCH (Lu et al. 2024) and UNI2-h (Chen et al. 2024)". The two most accurate are CONCH and UNI2-h. Section 9.2: "For CONCH and UNI2-h, TENT, EATA and SAR changed accuracy by at most 0.4 points on either hospital; over all methods and settings in this section, none raised it by more than 0.7 points, and the largest loss was 38.0 points."

**The same section reports a larger gain for Phikon-v2.** "For Phikon-v2, the foundation model with the lowest hospital-2 accuracy, TENT changed accuracy by +5.1 ± 0.9 points." It also reports instability: "DeYO at its selected setting changed Phikon-v2 by +1.4 points on hospital 1 but −33.7 on hospital 2". The 0.7-point ceiling must not be written as if it applied to Phikon-v2.

**Set-up.** Patch-level tumour classification on Camelyon17-WILDS: "linear heads are trained with five seeds on hospitals 0, 3 and 4 and selected on their held-out patches (id val); every setting is chosen on hospital 1, and hospital 2, the test hospital, is used for no choice." Methods run: BN-adapt, TENT, EATA, SAR, CoTTA, LAME, T3A, DeYO.

## 12. Su 2026: PathScaleBench

**Reference.** Su F. PathScaleBench: A Multidimensional Benchmark of Cross-Scale Representation Behavior and Magnification-Shift Robustness in Pathology Foundation Models. *Journal of Imaging Informatics in Medicine*, published online 7 October 2026. DOI 10.1007/s10278-026-02354-8. PMID 42844502. Sole author Fei Su (University of Technology Sydney). Online ahead of print: no volume, issue or page numbers assigned (PubMed status "aheadofprint"). The Springer page labels it open access under CC BY 4.0 (via page reader).

**Sources read.** PubMed record with abstract (read directly), Crossref record, Europe PMC record, and the Springer article page through the page reader (see the access note at the top).

**Bibliographic details: CONFIRMED.**

**Claim, the most scale-stable encoders lose 8 to 22 points: CONFIRMED on the numbers, with four qualifications.**

- Abstract: "Midnight showed the lowest magnification generalization gap (0.082), followed by Virchow2 (0.181) and UNI2 (0.224)."
- Results (via page reader): "Based on the mean magnification generalization gap (MGG), the most robust models were Midnight (0.082), Virchow2 (0.181), and UNI2 (0.224)" and "whereas Virchow showed the largest mean MGG (0.432)".
- Definition (Methods, via page reader): "Balanced accuracy (BA) was the primary discrimination metric." and "For source scale s and a different target scale t, the magnification generalization gap was MGGs → t = BAs → s—BAs → t." followed by "Positive values indicate degradation under mismatch."

Qualifications:

1. The unit is balanced accuracy on a 0 to 1 scale, so the figures are 8.2, 18.1 and 22.4 points of balanced accuracy.
2. They belong to the three most robust of eight models. The others lose more, up to 43.2 points (Virchow).
3. The task is an eight-class cancer-type probe, not tumour detection: "Eight-class linear probes were trained at one magnification and tested at all three using ten repetitions of five-fold patient-grouped cross-validation." The data are "Seventy-one audited native-40 × The Cancer Genome Atlas whole-slide images from eight cancer types", sampled at 40×, 10× and 2.5×. The gap is a mean over six directed shifts and so includes the 16-fold jump between 40× and 2.5×.
4. The phrase scale-stable is ambiguous in this paper. By representation measures the most stable model was Phikon, not the three above: "Phikon achieved the highest mean CKA (0.714), relative retention (0.774), and neighborhood preservation (0.248)". The paper's point is that these measures do not agree: "global alignment, local correspondence, biological identity, neighborhood topology, and downstream robustness are not interchangeable."

**Relevance to UNI and Phikon-v2.** The eight models are Phikon, UNI, Virchow, Virchow2, UNI2, Midnight, GigaPath and GigaPath-Flash (via page reader). Phikon-v2 is not among them. The article text gives no gap number for the first UNI or for Phikon.

## 13. Moutselos & Maglogiannis 2026: magnification shift in quality control

**Reference.** Moutselos K, Maglogiannis I. When Does Supervision Beat Reconstruction? Magnification Shift and the Robustness of AI Quality Control in Digital Pathology. Research Square preprint, posted 9 November 2026. DOI 10.21203/rs.3.rs-11447191/v1. Europe PMC PPR1362152. Authors Konstantinos Moutselos and Ilias Maglogiannis (University of Piraeus). Not peer reviewed.

**Sources read.** Research Square PDF (25 pages, full text), Europe PMC record, Crossref record.

**Claim, training at more than one scale repairs most of the cross-magnification loss: CONFIRMED in substance, but the scope is narrower than the claim.**

- Abstract: "Training the UNI2-h probe with resampled copies removed most of its rise but lowered accuracy on the original images."
- Results 3.4: "Training the UNI2-h probe on resampled copies as well removed most of the effect. On the resampled benchmark its clean false positives fell from 619,578 to 12,596 grid cells and F1 returned to 0.80; on Fırat the difference-in-differences fell from +0.095 to +0.021. The price was paid at the original magnification: F1 −0.037 (−0.091 to −0.003) and 4.6 times more clean false positives (12,459 grid cells)."
- Discussion: "Training on resampled copies (scale augmentation) removed most of the effect but lowered accuracy at the original magnification. It was tested against the same resampling it was trained on, so its benefit under real scanner differences remains to be shown."

Scope:

1. The task is artifact detection for slide quality control, not tumour classification: "A linear probe on UNI2-h features and diffusion-reconstruction detectors adapted from PixCell used the same 16 annotated training slides."
2. The second scale is simulated on the same tissue, not scanned: "To isolate magnification we resampled every patch to half resolution and back, keeping the tissue unchanged."
3. The loss being repaired is a rise in false alarms on clean tissue: "the probe’s clean false positives rose from 2,724 to 619,578 grid cells, a factor of 227, and its F1 fell from 0.82 to 0.49".
4. The repair cost accuracy at the original scale, and the authors say its benefit under real scanner differences is unshown.

**Also in this paper.** "The same resampling raised the Phikon-v2 probe’s clean false positives on the development benchmark 3.8-fold, against 227-fold for UNI2-h".

## 14. Guichemerre et al. 2026: bias reinforcement in source-free adaptation

**Reference.** Guichemerre A, Karimian B, Belharbi S, et al. (9 authors; last author Granger E). Selective Prediction Forgetting for Adaptation of Weakly Supervised Localization of Histology Images. arXiv:2603.12468 (v3, 15 December 2026). Preprint.

Full author list: Alexis Guichemerre, Banafsheh Karimian, Soufiane Belharbi, Natacha Gillet, Nicolas Thome, Pourya Shamsolmoali, Mohammadhadi Shateri, Luke McCaffrey, Eric Granger.

Version history: v1, 12 March 2026, under a different title, "Adaptation of Weakly Supervised Localization in Histopathology by Debiasing Predictions". v2, 14 October 2026, and v3 carry the current title.

**Sources read.** arXiv listings of v1, v2 and v3; full text (HTML) of v1 and v3.

**Title, authors: CONFIRMED, noting that the title changed.**

**The sentence: found only in version 1.** v1 abstract: "Source-Free (Unsupervised) Domain Adaptation (SFDA) methods are commonly employed to address domain shift. However, because they rely on self-training, the initial bias is reinforced over training iterations, degrading both classification and localization tasks."

**The current version does not contain it: DIFFERS.** In v2 and v3 the abstract says instead: "Since source-free (unsupervised) domain adaptation (SFDA) methods typically rely on pseudo-labels, inaccurate pseudo-label estimation causes suboptimal adaptation and poor classification and localization performance." The words "self-training" and "confirmation bias" do not appear anywhere in v3. The nearest statements in v3 are:

- Fig. 2 caption: "Conventional methods reinforce confident pseudo-labels. However, in histology, confidence does not necessarily imply correctness, and erroneous pseudo-labels amplify the initial bias and attract uncertain samples toward the dominant class."
- Introduction: "the resulting skewed pseudo-label distribution tends to reinforce dominant-class over-prediction during adaptation [Guichemerre et al., 2024], leading to poor performance."

**Suitability as a citation for confirmation bias in self-training: weak as the main citation.**

1. It is a method paper for a narrower problem: source-free adaptation of weakly supervised localization models, where predictions pile up on a few dominant classes under strong shifts across organs.
2. The bias-reinforcement statement is its motivation, credited to the authors' earlier paper (Guichemerre et al. 2024, "Source-free domain adaptation of weakly-supervised object localization models for histology", a CVPR workshop paper, not checked here).
3. The quoted wording survives only in a superseded version.

Use Arazo et al. 2020 (item 15) for the general point. Keep this one, if at all, as a pathology example, citing a named version and quoting that version's wording.

## 15. Arazo et al. 2020: pseudo-labelling and confirmation bias

**Reference.** Arazo E, Ortego D, Albert P, O'Connor NE, McGuinness K. Pseudo-Labeling and Confirmation Bias in Deep Semi-Supervised Learning. In: *2020 International Joint Conference on Neural Networks (IJCNN)*, Glasgow, United Kingdom, 19–24 July 2020, pp. 1–8. DOI 10.1109/IJCNN48605.2020.9207304. Preprint arXiv:1908.02983 (v1 8 August 2019, v5 29 June 2020).

**Sources read.** arXiv listing, Crossref record.

**Bibliographic details: CONFIRMED.** Authors Eric Arazo, Diego Ortego, Paul Albert, Noel E. O'Connor, Kevin McGuinness. The proceedings have no running page numbers; Crossref gives "1-8".

**Supporting sentence, abstract.** "We show that a naive pseudo-labeling overfits to incorrect pseudo-labels due to the so-called confirmation bias and demonstrate that mixup augmentation and setting a minimum number of labeled samples per mini-batch are effective regularization techniques for reducing it."

## 16. Lipton, Wang, Smola 2018: label shift

**Reference.** Lipton ZC, Wang Y-X, Smola A. Detecting and Correcting for Label Shift with Black Box Predictors. *Proceedings of the 35th International Conference on Machine Learning (ICML)*, PMLR 80: 3122–3130, 2018. Preprint arXiv:1802.03916 (v1 12 February 2018, v3 26 July 2018).

**Sources read.** PMLR page (https://proceedings.mlr.press/v80/lipton18a.html), arXiv listing.

**Bibliographic details: CONFIRMED.** PMLR lists the authors as Zachary Lipton, Yu-Xiang Wang, Alexander Smola; arXiv lists Zachary C. Lipton, Yu-Xiang Wang, Alex Smola.

**Supporting sentence, abstract.** "We propose Black Box Shift Estimation (BBSE) to estimate the test distribution p(y). BBSE exploits arbitrary black box predictors to reduce dimensionality prior to shift correction."

## 17. Zhou et al.: learning with local and global consistency

**Reference.** Zhou D, Bousquet O, Lal TN, Weston J, Schölkopf B. Learning with Local and Global Consistency. In: Thrun S, Saul L, Schölkopf B (eds), *Advances in Neural Information Processing Systems 16 (NIPS 2003)*, pp. 321–328. MIT Press.

**Sources read.** The official proceedings page (https://papers.nips.cc/paper_files/paper/2003/hash/87682805257e619d49b8e0dfdc14affa-Abstract.html), its BibTeX file and its metadata file.

**Title, authors, volume, editors, publisher: CONFIRMED.** Page heading: "Advances in Neural Information Processing Systems 16 (NIPS 2003)". Authors as listed: Dengyong Zhou, Olivier Bousquet, Thomas N. Lal, Jason Weston, Bernhard Schölkopf.

**Pages: CONFIRMED as 321–328.** The metadata file has "page_first": 321, "page_last": 328. The BibTeX file leaves the pages field empty.

**Year: 2003 in the official record; 2004 COULD NOT CHECK.** The official BibTeX gives year = {2003}, the conference year. The bound volume is usually dated 2004, and search results for the Max Planck institute's record show 2004, but that page refused automated reading. Citing it as NIPS 2003 or as MIT Press 2004 are both defensible; the manuscript should use one consistently.

## 18. Vongkulbhisal et al. 2019: unifying heterogeneous classifiers

**Reference.** Vongkulbhisal J, Vinayavekhin P, Visentini-Scarzanella M. Unifying Heterogeneous Classifiers With Distillation. In: *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, Long Beach, CA, June 2019, pp. 3175–3184 (open-access version). IEEE Xplore version: pp. 3170–3179, DOI 10.1109/CVPR.2019.00329. Preprint arXiv:1904.06062 (12 April 2019).

**Sources read.** arXiv listing, the CVF open-access page, Crossref record.

**Title and venue: CONFIRMED.** arXiv comment: "Accepted to CVPR 2019".

**Two page ranges exist.** The CVF open-access page says "pp. 3175-3184". The IEEE record under the DOI says 3170–3179. If the DOI is given, use 3170–3179.

**One-sentence description, from the abstract.** "In this paper, we study the problem of unifying knowledge from a set of classifiers with different architectures and target classes into a single classifier, given only a generic set of unlabelled data." The method generalises knowledge distillation: it estimates "soft labels over all classes from unlabelled samples" and uses them "in lieu of ground truth labels to train a unified classifier". The motivating case is the same as the manuscript's: "data is collected from multiple sources, but the sources cannot share their data, e.g., due to privacy concerns, and only privately trained models can be shared." It differs in that its classifiers cover different sets of classes and that it trains a new single model.

## 19. Gao et al. 2026: unsupervised ensemble of polygenic risk scores

**Reference.** Gao C, Huang Y-J, Tubbs JD, et al. (11 authors; last author Duan R). Unsupervised ensemble learning for efficient integration of pre-trained polygenic risk scores. *Nature Communications* 2026. DOI 10.1038/s41467-026-79681-5. Published online 10 December 2026. Article in press: no volume or article number yet. The page gives the citation as "Nat Commun (2026). https://doi.org/10.1038/s41467-026-79681-5".

Full author list: Chenyin Gao, Yu-Jyun Huang, Justin D. Tubbs, Yi Han, Min Guo, Sijia Li, Erica Ma, Dailin Luo, Jordan W. Smoller, Phil H. Lee, Rui Duan.

**Sources read.** Publisher page and the article PDF posted there (full text), Crossref record.

**Title, authors: CONFIRMED.**

**Weights pre-trained risk scores for a new population by their mutual agreement: CONFIRMED.** Abstract: "Here we present UNSemblePRS (UNsupervised enSemble Polygenic Risk Score), an unsupervised framework that combines pre-trained polygenic risk score models without requiring observed outcomes or target-population genetic association data. Instead, UNSemblePRS aggregates models based on prediction concordance across candidate models."

**Claim, akin to the spectral meta-learner: fair, and the paper says so itself.** Introduction: "UNSemblePRS builds on prior work in unsupervised model aggregation. For example, Parisi et al.15 introduced a meta-classifier that integrates a set of binary classifiers under the assumption of conditional independence; […] These methods share a common strategy: constructing a concordance matrix from model outputs, applying spectral decomposition, and deriving a consensus prediction via weighted averaging, with weights determined by the eigenvectors." Reference 15 is Parisi et al., PNAS 2014.

**How it differs from the plain spectral meta-learner.** "UNSemblePRS advances these approaches through two key innovations. First, it employs a kernel function in place of simple correlation to measure concordance. […] Second, UNSemblePRS allows zero weights to be assigned, thereby excluding models with potentially poor performance rather than forcing all models to contribute." It uses "a polynomial kernel of degree three" and "the rank-one sparse PCA algorithm", and the inputs are continuous scores, not class votes.

**A limitation the paper reports.** "when candidate models are weak, the aggregation procedure assigns nearly equal weights, yielding performance similar to a simple average across candidate PRS models."

**Notes.** The page states: "This version is subject to further edits and will be replaced automatically by the final Version of Record." The PDF text loses the letters "fi" in places; they are restored in the quotes above.

## 20. Vanchhay et al. 2026: gastric slides across five hospitals

**Reference.** Vanchhay N, Hussain A, Ziaullah K, et al. (17 authors; last author Kim HC). With foundation-model features, aggregator complexity does not improve cross-hospital discrimination in gastric whole-slide image classification. arXiv:2610.41328 (v1, 30 October 2026). Preprint.

Full author list as on arXiv: Nheng Vanchhay, Ali Hussain, Khan Ziaullah, Moon-Il Joo, Md Ariful Islam Mozumder, Rashedul Islam Sumon, Won-Ae Lee, Min-Sun Cho, Hyeong-Chan Shin, Yujun Park, Baek Hwan Cho, Nam-Hoon Cho, Heejung An, Heung-Kook Choi, Haeyoun Kang, Hyunki Kim, Hee Cheol Kim. This is the same Inje University group as item 11.

**Sources read.** arXiv listing and v1 PDF in full text.

**Title, authors: CONFIRMED.**

**A label-free set-up at a new hospital from ten unlabelled slides, for stomach cancer: CONFIRMED, but it is not the paper's main result.**

- Abstract: "The alignment, which subtracts each hospital’s mean feature vector without labels, onboarded a new hospital from ten unlabelled slides and cost 0.002 AUC without held-out-hospital data, but its accuracy gains were small and inconsistent."
- Results: "across folds the mean AUC moves by less than 10−3 between N=10 and N=all, so a new hospital is onboarded from N*=10 unlabelled slides with no retraining."
- Task (Methods): "slide-level classification of gastric carcinoma (predominantly adenocarcinoma) versus non-tumour mucosa, with binary labels and no patch-level annotations". Data: "5,036 H&E-stained gastric WSIs collected retrospectively from five tertiary care hospitals in the Republic of Korea".

**What it does, precisely.**

1. The headline is a negative result: "The central finding is a negative one for architecture: with strong foundation-model features, the hierarchical aggregator does not exceed attention-based pooling under a matched training recipe, and global max pooling given the same recipe is significantly better (P = 0.0002)".
2. The label-free step is mean-centring of frozen features per hospital, "a label-free, first-moment alignment that subtracts each hospital’s mean embedding at inference using only the scanner identifier". The ten slides are used only to estimate that mean. Features are from UNI and GenBio-PathFM.
3. Its effect on accuracy is modest: "Its accuracy effect, by contrast, is small and depends on the statistic".
4. The ten-slide curve comes from one configuration and one run: "the single-scale 256 px model (the seed-42 run of the three-seed sweep; Methods)".
5. Evaluation is leave-one-hospital-out: "each hospital in turn is held out for testing and never used for training or model selection."
