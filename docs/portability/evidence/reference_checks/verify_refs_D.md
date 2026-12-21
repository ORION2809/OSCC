# Reference check D: six adaptation methods (CORAL, T3A, Tent, SHOT, DANN, AdaBN) checked against their primary sources

Checked on 21 December 2026. Every statement below comes from text fetched that day from the paper itself (proceedings or journal PDF, arXiv listing and PDF), the conference or journal web page, the DOI registry, or the authors' own code repository. Nothing is filled in from memory. Quotes are verbatim; line-end hyphens in PDFs are closed up. Equations were read off a rendered image of the page and are written here in plain text; they are marked *equation* and are not in quotation marks.

**How each source was read.** *Read directly* means the page, PDF or file was downloaded with a plain command-line client (no login, no cookies, no browser disguise) and I read the saved text myself. Code is quoted with the commit it was read at and its line numbers. Three sites refused automated reading and were left alone: dblp (bot check), OpenReview (bot check), ScienceDirect (HTTP 403). Nothing in this file rests on a search-result snippet, so the label *snippet only* does not occur.

**Quotation marks.** Double quotation marks are used only for words copied from a source. Every quotation and every code line in this file was checked by script against the saved copies of the sources (see the note at the end).

**Page numbers.** For CORAL they are the proceedings page numbers printed on the PDF (2058 to 2065). For the other five they are the page numbers of the PDF that was read (for SHOT, PDF page 1 is proceedings page 6028; for T3A, PDF page 1 is proceedings page 2427).

**Verdict labels.** CONFIRMED: the source says this (quote given). DIFFERS: the source says something else (quote given). NOT STATED: the source is silent. NOT READABLE: the source could not be opened.

**Paper against code.** For CORAL, T3A, Tent and SHOT the paper and the authors' code do not agree on every detail. Where they differ, both are quoted and the difference is spelled out in part (c).

## Verdicts at a glance

| # | Method | Citation | Settings as described |
|---|--------|----------|-----------------------|
| 1 | CORAL | CONFIRMED. AAAI-16; Proceedings of the AAAI Conference on Artificial Intelligence 30(1), 2016; pages 2058 to 2065 (printed on the PDF only); DOI 10.1609/aaai.v30i1.10306 | All four checks CONFIRMED. Normalisation is preprocessing, not a line of Algorithm 1. The released code feeds the SVM a kernel that is not the plain kernel of the aligned features. |
| 2 | T3A | CONFIRMED. NeurIPS 34 (2021), pages 2427 to 2440 | File name DIFFERS: it is `adapt_algorithms.py`. The description matches the code. The paper's Eq. 5 (mean, not normalised sum) and its Eq. 6 wording DIFFER from the code. M values CONFIRMED. M is chosen on training-domain validation data. The code's no-filter value (−1) silently drops one support per class per call. |
| 3 | Tent | CONFIRMED. ICLR 2021 | Paper: Adam, batch 128, LR 0.001 for everything except ImageNet; SGD with momentum, batch 64, LR 0.00025 for ImageNet. Repo config: batch 200, Adam, LR 1e-3. Prediction-before-update CONFIRMED in code and as the paper's default; the paper's CIFAR-C table was produced offline. |
| 4 | SHOT | CONFIRMED. ICML 2020, PMLR 119:6028-6039 | All CONFIRMED for the Office and Office-Home defaults. Paper exceptions: β = 0.1 for Digits, learning rate 1e−3 for VisDA-C. Nesterov and ε = 1e-5 are in the code only. The pseudo-label function was changed on 6 June 2022. |
| 5 | DANN | CONFIRMED. JMLR 17(59):1−35, 2016 | All CONFIRMED, for the deep image experiments (Section 5.2.2). JMLR's own web page and BibTeX misspell the seventh author as "Mario March". |
| 6 | AdaBN | Both versions exist. Journal: Pattern Recognition 80 (2018) 109-117, DOI 10.1016/j.patcog.2018.03.005, author order Li, Wang, Shi, Hou, Liu. arXiv 1603.04779: author order Li, Wang, Shi, Liu, Hou; ICLR 2017 Workshop Track | One-line idea CONFIRMED from the arXiv text. Journal full text NOT READABLE. |

---

## 1. CORAL

Sources for this section (all read directly):

- [C-P] AAAI proceedings PDF: https://ojs.aaai.org/index.php/AAAI/article/download/10306/10165
- [C-W] AAAI proceedings page: https://ojs.aaai.org/index.php/AAAI/article/view/10306 (reached from https://doi.org/10.1609/aaai.v30i1.10306)
- [C-A] arXiv listing and PDF: https://arxiv.org/abs/1511.05547 and https://arxiv.org/pdf/1511.05547 (v2)
- [C-R] DOI registry record: https://api.crossref.org/works/10.1609/aaai.v30i1.10306
- [C-G] Authors' repository VisionLearningGroup/CORAL at commit 339844fa3336b74a51a170b6c2848056931c0311: README https://raw.githubusercontent.com/VisionLearningGroup/CORAL/339844fa3336b74a51a170b6c2848056931c0311/README.md and code archive https://raw.githubusercontent.com/VisionLearningGroup/CORAL/339844fa3336b74a51a170b6c2848056931c0311/code/CORAL_Source_Code.zip (file `CORAL_Source_Code/code/Ex_CORAL.m` inside it). The README says where the code is: "CORAL: the source code is in code/CORAL_Source_Code.zip, the data used in reference 1 is included in /dataset folder". The first comment line of `Ex_CORAL.m` reads `% Source code adapted from GFK and SA.`

### (a) Bibliographic details

- **Authors, in order:** Baochen Sun; Jiashi Feng; Kate Saenko.
- **Title:** Return of Frustratingly Easy Domain Adaptation.
- **Venue:** Proceedings of the Thirtieth AAAI Conference on Artificial Intelligence (AAAI-16). Serial title: Proceedings of the AAAI Conference on Artificial Intelligence, volume 30, number 1, 2016.
- **Pages:** 2058 to 2065.
- **DOI:** 10.1609/aaai.v30i1.10306. **Stable URL:** https://ojs.aaai.org/index.php/AAAI/article/view/10306.
- **arXiv:** 1511.05547 (v1 17 November 2015; v2 9 December 2015).

Where each item was read:

- [C-W] page text: "Vol. 30 No. 1 (2016): Thirtieth AAAI Conference on Artificial Intelligence"; section "Technical Papers: Machine Learning Methods"; "Published" 2016-03-02 (the page's hidden metadata also carries an issue date of 2016-02-18); how-to-cite line "Sun, B., Feng, J., & Saenko, K. (2016). Return of Frustratingly Easy Domain Adaptation. Proceedings of the AAAI Conference on Artificial Intelligence, 30(1). https://doi.org/10.1609/aaai.v30i1.10306".
- [C-P] first-page header: "Proceedings of the Thirtieth AAAI Conference on Artificial Intelligence (AAAI-16)". The numbers printed at the foot of its eight pages run from 2058 to 2065.
- **Caveat on pages.** The page range is printed on the PDF only. It is not in the AAAI page's metadata, not in its BibTeX export, and not in the DOI registry record [C-R] (which has volume 30, issue 1, issued 2016-03-02, ISSN 2374-3468 and 2159-5399, and no page field). dblp, which would normally confirm it, was NOT READABLE.
- [C-A] listing: "[Submitted on 17 Nov 2015 (v1), last revised 9 Dec 2015 (this version, v2)]"; comments field: "Fixed typos. Full paper to appear in AAAI-16. Extended Abstract of the full paper to appear in TASK-CV 2015 workshop".
- Not to be confused with two later items by the same group. The DOI registry search also returned a 2017 book chapter by the same three authors, "Correlation Alignment for Unsupervised Domain Adaptation" (DOI 10.1007/978-3-319-58347-1_8, pages 153-171). The authors' README [C-G] lists Deep CORAL separately: "Deep CORAL: Correlation Alignment for Deep Domain Adaptation", Baochen Sun and Kate Saenko, "ECCV 2016 Workshops".

### (b) Settings

**1. The algorithm: CONFIRMED.** [C-P] p. 2061, Algorithm 1 "CORAL for Unsupervised Domain Adaptation" (*equation*, read off the rendered page; the arXiv v2 PDF has the same four lines):

```
Input:  Source Data D_S, Target Data D_T
Output: Adjusted Source Data D_S*
C_S  = cov(D_S) + eye(size(D_S, 2))
C_T  = cov(D_T) + eye(size(D_T, 2))
D_S  = D_S * C_S^(-1/2)      % whitening source
D_S* = D_S * C_T^(1/2)       % re-coloring with target covariance
```

- [C-P] p. 2058: "More concretely, CORAL aligns the distributions by re-coloring whitened source features with the covariance of the target distribution."
- Authors' code [C-G], `Ex_CORAL.m` lines 38 to 40: `cov_source = cov(Xr) + eye(size(Xr, 2));` then `cov_target = cov(Xtt) + eye(size(Xtt, 2));` then `A_coral = cov_source^(-1/2)*cov_target^(1/2);`

**2. The regularisation is the identity, λ = 1: CONFIRMED.**

- [C-P] p. 2060: "The traditional whitening is adding a small regularization parameter λ to the diagonal elements of the covariance matrix to explicitly make it full rank and then multiply the original feature by the inverse square root (or square root for coloring) of it."
- [C-P] p. 2060: "In this paper, we set λ to 1. The final algorithm can be written in four lines of MATLAB code as illustrated in Algorithm 1."
- [C-P] p. 2061, Figure 3 caption: "Sensitivity of Covariance Regularization Parameter λ with λ ∈ {0, 0.001, 0.01, 0.1, 1}. When λ = 0, there is no regularization and we use the analytical solution in Equation (2)."
- [C-G] README: "For CORAL, there is only ONE papameter -- regularization parameter (λ) which was set to 1 empricically." (spelling as in the source)

**3. Does the paper say features are normalised before alignment? Yes, as preprocessing: CONFIRMED for the shallow (SURF) features; NOT STATED for the deep features.**

- [C-P] p. 2060, Section 3.1: "As illustrated in Figure 2, μt = μs = 0 after feature normalization" (the sentence goes on to say the two covariances still differ).
- [C-P] p. 2059, Figure 2 caption: "The original source and target domains have different distribution covariances, despite the features being normalized to zero mean and unit standard deviation."
- [C-P] p. 2062, shallow-feature experiment: "The SURF features were encoded with 800-bin bag-of-words histograms and normalized to have zero mean and unit standard deviation in each dimension."
- [C-P] p. 2061, Section 3.3: "Standard feature normalization (zero mean and unit variance) does not address this issue, as illustrated in Figure 2(a)."
- Deep features (AlexNet fc6 and fc7): the paragraph "Object Recognition with Deep Features" says nothing about normalising them. NOT STATED.
- Authors' code [C-G], `Ex_CORAL.m` lines 8, 9, 13 and 14: each domain is scaled to unit row sum and then z-scored, separately for source and target, before CORAL: `fts = fts ./ repmat(sum(fts,2),1,size(fts,2));` then `Source = zscore(fts,1);` and, for the target, the same first line followed by `Target = zscore(fts,1);`
- [C-G] README: "The most commonly used data pre-processing approach for visual domain adaptation is l1 normalization and zscore (the one used in the source code of CORAL, SA, GFK, etc.). l2 normalization also works pretty well (or even better than l1/zscore) on deep features (for the ''shallow'' methods)."

**4. The classifier is trained on the aligned source features: CONFIRMED in the paper.**

- [C-P] p. 2058: "Then, supervised learning proceeds as usual–training a classifier on the transformed source features."
- [C-P] p. 2061: the classifier "can be trained on the adjusted source features and directly applied to target features".
- [C-P] p. 2062: "We follow the standard procedure (Fernando et al. 2013; Donahue et al. 2014) and use a linear SVM as the base classifier. The model selection approach of (Fernando et al. 2013) is used to set the C parameter for the SVM by doing cross-validation on the source domain."
- The target features are not transformed: Algorithm 1 has one output, "Adjusted Source Data", and the classifier is "directly applied to target features".
- Why source to target and not the reverse, [C-P] p. 2061: "An alternative approach would be whitening the target and then re-coloring it with the source covariance. However, as demonstrated in (Harel and Mannor 2011; Fernando et al. 2013) and our experiments, transforming data from source to target space gives better performance."

### (c) Wrong in the description, and things to watch

- **Nothing in the description is wrong.**
- **Normalisation is not part of the four lines.** Algorithm 1 neither centres nor scales. The zero-mean assumption in the derivation holds only "after feature normalization", and the released code normalises each domain separately first (row-sum scaling, then z-score). A re-implementation that runs only the four lines on raw features is not what the authors ran on SURF features.
- **The released code does not fit a plain linear SVM to the aligned features.** It passes libsvm precomputed kernels. `Ex_CORAL.m` line 41: `Sim_coral = Xr * A_coral * Xtt';` line 42: `accy_coral(iter) = SVM_Accuracy(Xr, A_coral, Ytt, Sim_coral, Yr);` line 60, inside `SVM_Accuracy`: `Sim_Trn = trainset * M *  trainset';` line 71: `model = svmtrain(trainlabels, Sim_Trn, sprintf('-t 4 -c %d -q',CVal));` The libsvm README shipped in the same archive defines the option: "4 -- precomputed kernel (kernel values in training_set_file)". So the test kernel is Xr·A·Xtt′, aligned source against untouched target, which is what the paper describes. The training kernel is Xr·A·Xr′, aligned source against unaligned source. A linear SVM fitted to the aligned source features would use Xr·A·A′·Xr′ instead. This is my reading of the code, not a statement by the authors. The README explains the intent: "We used the same trick (please refer to the SVM_Accuracy function in Ex_CORAL.m) as SA to ensure this."
- **C is tuned on the source only.** `Ex_CORAL.m` line 65: `C = [0.001 0.01 0.1 1.0 10 100 1000 10000];` line 67 uses `-v 2`, which the libsvm README defines as "-v n: n-fold cross validation mode".
- **Order of operations in the code.** The z-score is computed on the whole source domain (line 9) before the 20-per-class training subsample is drawn (line 34: `Xr = Source(inds,:);`), and the covariance is computed on that subsample (line 38).
- Not checked: what the second argument `1` of `zscore(fts,1)` selects. I did not open MATLAB documentation.

---

## 2. T3A

Sources for this section:

- [T-W] NeurIPS proceedings page (read directly): https://proceedings.neurips.cc/paper_files/paper/2021/hash/1415fe9fea0fa1e45dddcff5682239a0-Abstract.html
- [T-P] Paper PDF (read directly): https://proceedings.neurips.cc/paper_files/paper/2021/file/1415fe9fea0fa1e45dddcff5682239a0-Paper.pdf
- [T-S] Supplement PDF (read directly): https://proceedings.neurips.cc/paper_files/paper/2021/file/1415fe9fea0fa1e45dddcff5682239a0-Supplemental.pdf
- [T-B] BibTeX from the proceedings (read directly): https://proceedings.neurips.cc/paper_files/paper/2021/file/1415fe9fea0fa1e45dddcff5682239a0-Bibtex.bib
- [T-C] Official code, repository matsuolab/T3A at commit ff8cde5f06f61035c957720c6275c33893e0f564 (2 December 2021, head of `master`; read directly): https://raw.githubusercontent.com/matsuolab/T3A/ff8cde5f06f61035c957720c6275c33893e0f564/domainbed/adapt_algorithms.py and https://raw.githubusercontent.com/matsuolab/T3A/ff8cde5f06f61035c957720c6275c33893e0f564/domainbed/scripts/unsupervised_adaptation.py and https://raw.githubusercontent.com/matsuolab/T3A/ff8cde5f06f61035c957720c6275c33893e0f564/README.md
- OpenReview forum https://openreview.net/forum?id=e_yvNqkJKAW: NOT READABLE (bot check).

### (a) Bibliographic details

- **Authors, in order:** Yusuke Iwasawa; Yutaka Matsuo.
- **Title:** Test-Time Classifier Adjustment Module for Model-Agnostic Domain Generalization.
- **Venue:** Advances in Neural Information Processing Systems 34 (NeurIPS 2021). Editors M. Ranzato, A. Beygelzimer, Y. Dauphin, P.S. Liang, J. Wortman Vaughan. Publisher Curran Associates, Inc. Year 2021.
- **Pages:** 2427 to 2440.
- **Stable URL:** the proceedings page [T-W]. No DOI is given there, and a DOI registry search by title returned none.

Where read:

- [T-W]: "Yusuke Iwasawa, Yutaka Matsuo"; "Advances in Neural Information Processing Systems 34 (NeurIPS 2021)"; page metadata citation_volume = 34, citation_firstpage = 2427, citation_lastpage = 2440, citation_publication_date = 2021-12-06.
- [T-B]: `pages = {2427--2440},` and `volume = {34},` and `year = {2021}` and `publisher = {Curran Associates, Inc.},`
- [T-P] p. 1 footer: "35th Conference on Neural Information Processing Systems (NeurIPS 2021), virtual."
- Code is official: [T-S] A.1, "Code is available at https://github.com/matsuolab/T3A."; [T-C] README, "This codebase is the official implementation of `Test-Time Classifier Adjustment Module for Model-Agnostic Domain Generalization` (NeurIPS2021, Spotlight".
- The method's name is spelled two ways in the paper itself: abstract, "test-time template adjuster (T3A)"; Section 3, "We call our method T3A, for Test-Time Templates Adjuster."

### (b) Settings

Line numbers are for `domainbed/adapt_algorithms.py` at the commit above unless another file is named.

**1. Support sets are initialised with the linear classifier's weight vectors: CONFIRMED.**

- Paper [T-P] p. 4 (*equation*, after Eq. 3): the initial support set of class k is the single vector ω^k / ‖ω^k‖, the classifier's weight vector for that class divided by its L2 norm.
- Code lines 43 to 47: `warmup_supports = self.classifier.weight.data` ... `warmup_prob = self.classifier(self.warmup_supports)` ... `self.warmup_ent = softmax_entropy(warmup_prob)` ... `self.warmup_labels = torch.nn.functional.one_hot(warmup_prob.argmax(1), num_classes=num_classes).float()`

**2. Each test feature is added to the support set of its predicted (argmax) class: CONFIRMED.** The prediction used is that of the original, unadjusted classifier.

- Paper [T-P] p. 4, Algorithm 1 (*equation*): for each x in the batch, ŷ = argmax of q_ω(Y = y_k | f_θ(x)) (Eq. 2), then S^k = S^k ∪ { f_θ(x) / ‖f_θ(x)‖ } for y_k = ŷ (Eq. 3). Text: "If the input data contains multiple samples at the same time (e.g., a batch of data), the above procedure is repeated for each sample in the batch."
- Code lines 64 to 66 and 72 to 74: `p = self.classifier(z)` ... `yhat = torch.nn.functional.one_hot(p.argmax(1), num_classes=self.num_classes).float()` ... `ent = softmax_entropy(p)` ... `self.supports = torch.cat([self.supports, z])` ... `self.labels = torch.cat([self.labels, yhat])` ... `self.ent = torch.cat([self.ent, ent])`

**3. Supports are filtered to the M lowest prediction-entropy per class: CONFIRMED in the code; the paper's wording DIFFERS.**

- Code lines 91 and 92 (ascending sort, keep the first `filter_K`): `_, indices2 = torch.sort(ent_s[y_hat == i])` then `indices.append(indices1[y_hat==i][indices2][:filter_K])`. The entropy is that of the original classifier's output, line 242: `return -(x.softmax(1) * x.log_softmax(1)).sum(1)`
- Paper [T-P] p. 5, Eq. 6 (*equation*): S^k_t = { z | z ∈ S^k_t, H_ω(Ŷ|z) ≤ α^k }, with the sentence that α^k "is the M-th largest entropy of the support set". Read literally that keeps everything at or below the M-th largest entropy, which is not what the code does. The paper's intent matches the code: p. 7, "T3A has one hyperparameter M for deciding the number of supports to restore".
- Why filter, [T-P] p. 5: "Also, some pseudo-labels are assigned to the wrong class, and using this data is not desirable as it adds noise to the templates and may deteriorate performance."

**4. Which values of M (`filter_K`) are searched: CONFIRMED (1, 5, 20, 50, 100 and no filter).**

- Paper [T-P] p. 7: "Specifically, we tested M ∈ {1,5,20,50,100,N/A} for T3A, where N/A means restoring all samples".
- Code, `domainbed/scripts/unsupervised_adaptation.py` lines 325 to 328: `if args.adapt_algorithm in ['T3A']:` ... `'filter_K': [1, 5, 20, 50, 100, -1],`

**5. Supports are L2-normalised and the class weight is the normalised sum of its supports: CONFIRMED in the code; the paper's Eq. 5 DIFFERS.**

- Code lines 77 to 79: `supports = torch.nn.functional.normalize(supports, dim=1)` then `weights = (supports.T @ (labels))` then `return z @ torch.nn.functional.normalize(weights, dim=0)`
- Paper [T-P] p. 4, Eq. 5 (*equation*): c^k = (1 / |S^k|) Σ over z in S^k_t of z. That is the mean of the (already normalised) supports, with no second normalisation.

**6. The output is the inner product of the feature with these class weights: CONFIRMED.** The feature itself is not normalised at this step.

- Code line 79, as above: `return z @ torch.nn.functional.normalize(weights, dim=0)`
- Paper [T-P] p. 4, Eq. 4 (*equation*): γ_c(Y = y_k | f_θ(x)) = exp(z · c^k) / Σ_j exp(z · c^j), with z = f_θ(x). Text on the template idea: "prediction is done by measuring the distance (dot product) between the template and the representation of the input data".

**7. How the paper chooses M: on training-domain validation data, never on the test domain.**

- [T-P] p. 7: "We used standard training-domain validation for selecting hyperparameters, which uses the subset of each training domain to choose a model. As reported in [17], we split the data from each domain into 80% and 20% splits and use larger splits for training and smaller splits to select hyperparameters."
- [T-P] p. 7: "It is worth emphasizing that these parameters should be selected before the deployment, i.e., before accessing the test data. We simply selected these hyperparameters by the average accuracy in the training-domain validation data when using these adjustment modules."
- In the code the adapted model is evaluated, with adaptation switched on, on every split including the held-out training-domain splits, and reset between splits: `unsupervised_adaptation.py` line 367, `acc, ent = accuracy_ent(adapted_algorithm, loader, weights, device, adapt=True)`, and line 370, `adapted_algorithm.reset()`. The step that then picks M from these records is not in this script; I did not trace it further.
- Only the supplementary oracle comparison uses the test domain, [T-S] Table 28 caption: "the results here select the hyper-parameter in the test-domain validation set (Oracle setup [17])".

**Other settings read on the way.**

- Test batch size in the script: `unsupervised_adaptation.py` line 135, `args.test_batch_size = 32  # default`. The paper does not state a test-time batch size.
- T3A predicts a batch after adding that batch to the supports. [T-P] Algorithm 1: "# Step1. Adjust the template for each class using the B." then "# Step2. Predict based on the distance between the adjusted template." Code lines 72 to 79 run in that order.
- No gradient steps. [T-P] abstract: "T3A is back-propagation-free and modifies only the linear layer".

### (c) Wrong in the description, and things to watch

- **WRONG: the file name.** The file is `domainbed/adapt_algorithms.py`, with an s. The path `domainbed/adapt_algorithm.py` returns HTTP 404 at https://raw.githubusercontent.com/matsuolab/T3A/master/domainbed/adapt_algorithm.py.
- **The description matches the code, not the paper's equations, in two places.** (i) Class weight: the code uses the L2-normalised sum of supports; the paper's Eq. 5 is the mean with no re-normalisation. These are not the same classifier, because the mean of unit vectors has a norm that varies from class to class. (ii) Filter: the code keeps the `filter_K` lowest-entropy supports per class; the paper's sentence says the threshold is the "M-th largest entropy". If the manuscript describes T3A as implemented, say it follows the official code.
- **The no-filter setting is not quite no filter in the official code** (my reading of the code; I did not run the authors' file). Lines 85 to 88: `if filter_K == -1:` then `indices = torch.LongTensor(list(range(len(ent_s))))` and then, unconditionally, `indices = []`. The loop that follows slices with `[:filter_K]`, which for −1 means all but the last, that is, all but the highest-entropy support of each class. Lines 95 to 97 then overwrite the stored supports (`self.supports = self.supports[indices]`), so one support per class is discarded on every call, and a class holding a single support is left with none. A plain-Python copy of the index logic that I wrote to check this gave, for three classes holding 5, 2 and 1 supports: with the filter set to 5, all kept (5, 2, 1); with the filter set to −1, sizes 4, 1 and 0.
- **The weight-vector supports are not protected.** They carry an entropy (line 46) and are filtered like any other support, so with M = 1 a class keeps its single lowest-entropy support, which need not be the classifier weight.
- **Label of the initial supports.** In the code the class of each weight-vector support is the classifier's own argmax on that weight vector (line 47), not the row index. The paper simply assigns ω^k to class k.
- The paper normalises supports when they are added (Eq. 3); the code stores raw features and normalises at use (line 77). Same result.

---

## 3. Tent

Sources for this section:

- [N-P] arXiv PDF, version 3 (read directly): https://arxiv.org/pdf/2006.10726
- [N-A] arXiv listing (read directly): https://arxiv.org/abs/2006.10726
- [N-I] ICLR 2021 conference site (read directly): https://iclr.cc/virtual/2021/poster/2874
- [N-C] Official code, repository DequanWang/tent at commit e9e926a668d85244c66a6d5c006efbd2b82e83e8 (20 May 2021, head of `master`; repository is archived; read directly): files `tent.py`, `cfgs/tent.yaml`, `conf.py`, `cifar10c.py`, `README.md` under https://raw.githubusercontent.com/DequanWang/tent/e9e926a668d85244c66a6d5c006efbd2b82e83e8/
- OpenReview forum https://openreview.net/forum?id=uXl3bZLkr3c: NOT READABLE (bot check).

### (a) Bibliographic details

- **Authors, in order:** Dequan Wang; Evan Shelhamer; Shaoteng Liu; Bruno Olshausen; Trevor Darrell. The first two are marked as equal contributors.
- **Title:** Tent: Fully Test-Time Adaptation by Entropy Minimization.
- **Venue:** International Conference on Learning Representations (ICLR), 2021.
- **Volume, issue, pages:** none. No source read gives any.
- **Stable URL:** https://openreview.net/forum?id=uXl3bZLkr3c (the address the authors and the conference site give; the page itself was NOT READABLE). arXiv 2006.10726 (v1 18 June 2020; v2 2 November 2020; v3 18 March 2021), arXiv DOI 10.48550/arXiv.2006.10726.

Where read:

- [N-P] running header on every page: "Published as a conference paper at ICLR 2021". First-page footnote: "∗Equal contribution."
- [N-A] comments field: "ICLR 2021 Spotlight".
- [N-I]: "Tent: Fully Test-Time Adaptation by Entropy Minimization"; "Dequan Wang ⋅ Evan Shelhamer ⋅ Shaoteng Liu ⋅ Bruno Olshausen ⋅ trevor darrell"; "2021 Poster"; its "Paper" link points to https://openreview.net/forum?id=uXl3bZLkr3c.
- [N-C] README: "by Dequan Wang\*, Evan Shelhamer\*, Shaoteng Liu, Bruno Olshausen, and Trevor Darrell (ICLR 2021, spotlight)." Its BibTeX has `booktitle={International Conference on Learning Representations},` and `year={2021},` and `url={https://openreview.net/forum?id=uXl3bZLkr3c}`
- Title spelling: the arXiv listing writes "Tent: Fully Test-time Adaptation by Entropy Minimization" (lower-case t in time); the conference site and the authors' BibTeX write "Test-Time".
- Spotlight or poster: the authors (arXiv comment, README) say spotlight; the conference site page is labelled "2021 Poster". The OpenReview decision could not be read.

### (b) Settings

**1. What is updated: CONFIRMED.** Normalisation layers only: their statistics are re-estimated from the test batch and their affine scale and shift are updated by gradient. Everything else is frozen.

- [N-P] p. 4: "For implementation, we simply repurpose the normalization layers of the source model. We update their normalization statistics and affine parameters for all layers and channels during testing."
- [N-P] p. 4: "Note that the statistics µ,σ are estimated from the data while the parameters γ,β are optimized by the loss."
- [N-P] p. 4, Initialization: "The normalization statistics {µl,k,σl,k} from the source data are discarded."
- [N-P] p. 4, Iteration: "The normalization statistics are estimated for each layer in turn, during the forward pass."
- Code [N-C] `tent.py` lines 99 to 109: `model.train()` ... `model.requires_grad_(False)` ... `if isinstance(m, nn.BatchNorm2d):` ... `m.requires_grad_(True)` ... `# force use of batch stats in train and eval modes` ... `m.track_running_stats = False` ... `m.running_mean = None` ... `m.running_var = None`
- Code `tent.py` lines 75 to 77, the parameters given to the optimiser: `if isinstance(m, nn.BatchNorm2d):` ... `if np in ['weight', 'bias']:  # weight is scale, bias is shift`

**2. The loss is the Shannon entropy of the predictions: CONFIRMED.**

- [N-P] p. 3: the test-time objective "is to minimize the entropy" of the model's predictions, and "In particular, we measure the Shannon entropy (Shannon, 1948)"; *equation*: H(ŷ) = −Σ_c p(ŷ_c) log p(ŷ_c).
- Code `tent.py` line 45: `return -(x.softmax(1) * x.log_softmax(1)).sum(1)` and line 57: `loss = softmax_entropy(outputs).mean(0)`

**3. Optimiser, learning rate and batch size stated in the paper.**

- [N-P] p. 5, paragraph "Optimization", in full: "We optimize the modulation parameters γ,β following the training hyperparameters for the source model with few changes. On ImageNet we optimize by SGD with momentum; on other datasets we optimize by Adam (Kingma & Ba, 2015). We lower the batch size (BS) to reduce memory usage for inference, then lower the learning rate (LR) by the same factor to compensate (Goyal et al., 2017). On ImageNet, we set BS = 64 and LR = 0.00025, and on other datasets we set BS = 128 and LR = 0.001."
- So: **ImageNet: SGD with momentum, batch size 64, learning rate 0.00025. Every other dataset, which includes CIFAR-10-C and CIFAR-100-C: Adam, batch size 128, learning rate 0.001.** The paper says 128, not 200. Its own scope words are "on other datasets"; it does not list them one by one.
- NOT STATED in the paper: the momentum value for ImageNet, Adam's betas, weight decay.
- Models in the paper, [N-P] p. 4: "For corruption we use residual networks (He et al., 2016) with 26 layers (R-26) on CIFAR-10/100 and 50 layers (R-50) on ImageNet."

**4. What the official repository's CIFAR-10-C config uses.**

- [N-C] `cfgs/tent.yaml`: `ADAPTATION: tent`, `ARCH: Standard`, `BATCH_SIZE: 200`, `DATASET: cifar10`, `METHOD: Adam`, `STEPS: 1`, `BETA: 0.9`, `LR: 1e-3`, `WD: 0.`
- So: **batch size 200, Adam (first beta 0.9), learning rate 1e-3, weight decay 0, one step per batch.**
- The optimiser is built in `cifar10c.py` lines 105 to 108: `return optim.Adam(params,` ... `lr=cfg.OPTIM.LR,` ... `betas=(cfg.OPTIM.BETA, 0.999),` ... `weight_decay=cfg.OPTIM.WD)`
- The code's built-in default batch size, used when a config does not override it, is 128: `conf.py` line 97, `_C.TEST.BATCH_SIZE = 128`. The 200 comes only from `cfgs/tent.yaml`.
- Other defaults in `conf.py`: `_C.OPTIM.LR = 1e-3`, `_C.OPTIM.METHOD = 'Adam'`, `_C.OPTIM.BETA = 0.9`, `_C.OPTIM.MOMENTUM = 0.9`, `_C.OPTIM.NESTEROV = True`, `_C.OPTIM.WD = 0.0`, `_C.OPTIM.STEPS = 1`, `_C.MODEL.EPISODIC = False`.

**5. Do a batch's predictions come from the forward pass made before the update on that batch? CONFIRMED in the code and as the paper's default scheme.**

- [N-P] p. 4: "Note that the transformation update follows the prediction for the current batch, and so it only affects the next batch (unless forward is repeated). This needs just one gradient per point of additional computation, so we use this scheme by default for efficiency."
- Code `tent.py` lines 54 to 61: `outputs = model(x)` ... `loss = softmax_entropy(outputs).mean(0)` ... `loss.backward()` ... `optimizer.step()` ... `optimizer.zero_grad()` ... `return outputs`
- Online, state carried across batches: `conf.py` line 37, `# By default tent is online, with updates persisting across batches.`
- One pass: `cifar10c.py` line 48 scores the returned outputs, `acc = accuracy(model, x_test, y_test, cfg.TEST.BATCH_SIZE)`, and the accuracy routine it calls (RobustBench v0.1, pinned in the repository's requirements) makes one call per batch, `output = model(x_curr)`.
- The model is reset before each corruption and severity: `cifar10c.py` lines 37 to 40, `# reset adaptation for each combination of corruption x severity` ... `model.reset()`
- With one step per batch (`STEPS: 1`) this holds exactly. With more steps the returned outputs come from the last forward pass, made after the earlier steps and before the last one (`tent.py` lines 30 to 33).

### (c) Wrong in the description, and things to watch

- **Batch size for CIFAR: the paper says 128. The 200 is the repository's example config only.** Both numbers are real; they come from different places. Learning rate 0.001 and Adam are CONFIRMED for the non-ImageNet datasets in both the paper and the repository.
- **The repository example is not the paper's experiment.** [N-C] README: "The purpose of the example is explanation, not reproduction: exact details of the model architecture, optimization settings, etc. may differ from the paper." And: "Please check back soon for **reference code** to exactly reproduce the ImageNet-C results in the paper." The example model is RobustBench's `Standard` (README heading "WRN-28-10", "the default model for [RobustBench]"), where the paper used a 26-layer residual network.
- **The paper's CIFAR-C and digit numbers were not produced online.** [N-P] p. 5, on Table 2 (CIFAR-10-C and CIFAR-100-C): "Adaptation is offline for fair comparison with offline baselines." [N-P] p. 4: "For offline adaptation, the model is first updated and then inference is repeated." The same sentence about offline adaptation appears for the digit experiments (p. 6). The online numbers in the paper are the ImageNet-C ones, p. 6: "Tent reaches a new state-of-the-art of 44.0% by online adaptation and 42.3% by offline adaptation." If the manuscript runs Tent online in one pass, it follows the paper's default scheme and the repository, not the protocol behind the paper's CIFAR table.
- **The code adapts only 2-D batch-normalisation layers.** `tent.py` tests `isinstance(m, nn.BatchNorm2d)` in both `configure_model` and `collect_params`. Other normalisation layers would be left frozen by this code.
- **Batch statistics are per batch, with no running average.** `m.track_running_stats = False` with the running mean and variance set to `None` (lines 107 to 109).

---

## 4. SHOT

Sources for this section:

- [S-W] PMLR page (read directly): https://proceedings.mlr.press/v119/liang20a.html
- [S-P] PMLR PDF (read directly): https://proceedings.mlr.press/v119/liang20a/liang20a.pdf
- [S-A] arXiv listing and PDF, version 6 (read directly): https://arxiv.org/abs/2002.08546 and https://arxiv.org/pdf/2002.08546
- [S-C] Official code, repository tim-learn/SHOT at commit f7d555a0d53b525b885e5ef2a887a267a5be3c36 (22 February 2024, head of `master`; read directly): files `object/image_target.py`, `object/loss.py`, `object/network.py`, `object/run.sh`, `readme.md` under https://raw.githubusercontent.com/tim-learn/SHOT/f7d555a0d53b525b885e5ef2a887a267a5be3c36/
- [S-O] The same script as it stood in 2020, commit aeb744f9b13d3452ec44857403725038c8777997 (23 July 2020; read directly): https://raw.githubusercontent.com/tim-learn/SHOT/aeb744f9b13d3452ec44857403725038c8777997/object/image_target.py

### (a) Bibliographic details

- **Authors, in order:** Jian Liang; Dapeng Hu; Jiashi Feng.
- **Title:** Do We Really Need to Access the Source Data? Source Hypothesis Transfer for Unsupervised Domain Adaptation.
- **Venue:** Proceedings of the 37th International Conference on Machine Learning (ICML 2020), Proceedings of Machine Learning Research volume 119. Editors Hal Daumé III and Aarti Singh. Publisher PMLR.
- **Pages:** 6028 to 6039. **Year:** 2020.
- **Stable URL:** https://proceedings.mlr.press/v119/liang20a.html. PMLR gives no DOI. arXiv 2002.08546 (v1 20 February 2020; v6 1 June 2021).

Where read:

- [S-W]: "Jian Liang, Dapeng Hu, Jiashi Feng" and "Proceedings of the 37th International Conference on Machine Learning, PMLR 119:6028-6039, 2020." Its BibTeX has `pages = {6028--6039},` and `volume = {119},` and `month = {13--18 Jul},` and `editor = {III, Hal Daumé and Singh, Aarti},`. Page metadata: citation_firstpage = 6028, citation_lastpage = 6039, citation_issn = 2640-3498. Its "Software" link points to https://github.com/tim-learn/SHOT.
- [S-A] comments field: "ICML2020. Fix the typos for Digits. Code is available at" followed by the repository link. The hyper-parameter paragraph in arXiv v6 is word for word the one in the PMLR PDF.
- Not to be confused with the journal extension named in the repository's README, "Source Data-absent Unsupervised Domain Adaptation through Hypothesis Transfer and Labeling Transfer" (Liang, Hu, Wang, He, Feng; IEEE TPAMI; DOI 10.1109/tpami.2021.3103390 in the DOI registry search).

### (b) Settings

Line numbers are for `object/image_target.py` at commit f7d555a unless another file is named.

**1. The classifier (hypothesis) is frozen and the feature extractor is trained: CONFIRMED.**

- [S-P] abstract: "SHOT freezes the classifier module (hypothesis) of the source model and learns the target-specific feature extraction module by exploiting both information maximization and self-supervised pseudo-labeling to implicitly align representations from the target domains to the source hypothesis."
- [S-P] Algorithm 1: "Initialization: Freeze the final classifier layer ht = hs, and copy the parameters from gs to gt as initialization."
- Code lines 141 to 143: `netC.eval()` then `for k, v in netC.named_parameters():` then `v.requires_grad = False`
- Code lines 146 to 157, backbone `netF` and bottleneck `netB` both go to the optimiser: `param_group += [{'params': v, 'lr': args.lr * args.lr_decay1}]` ... `param_group += [{'params': v, 'lr': args.lr * args.lr_decay2}]` ... `optimizer = optim.SGD(param_group)`

**2. The loss: CONFIRMED.** Entropy of predictions, minus entropy of the mean prediction, plus β times cross-entropy to the pseudo-labels.

- [S-P] p. 4: "In practice, we minimize the following Lent and Ldiv that together constitute the IM loss:". Eq. 3 (*equation*): L_ent = −E_x Σ_k δ_k(f_t(x)) log δ_k(f_t(x)); L_div = Σ_k p̂_k log p̂_k, where p̂ is the mean output over the target domain. L_div is the negative of the entropy of the mean prediction.
- [S-P] p. 5, Eq. 7 (*equation*): L(g_t) = L_ent + L_div − β E Σ_k 1[k = ŷ_t] log δ_k(h_t(g_t(x_t))). Text: "where β >0 is a balancing hyper-parameter."
- Code lines 190 to 207: `pred = mem_label[tar_idx]` ... `classifier_loss = nn.CrossEntropyLoss()(outputs_test, pred)` ... `classifier_loss *= args.cls_par` ... `entropy_loss = torch.mean(loss.Entropy(softmax_out))` ... `msoftmax = softmax_out.mean(dim=0)` ... `gentropy_loss = torch.sum(-msoftmax * torch.log(msoftmax + args.epsilon))` ... `entropy_loss -= gentropy_loss` ... `im_loss = entropy_loss * args.ent_par` ... `classifier_loss += im_loss`

**3. β = 0.3: CONFIRMED, with one exception in the paper.**

- [S-P] p. 6: "We utilize β = 0.3 for all experiments except β = 0.1 for Digits."
- Code line 317: `parser.add_argument('--cls_par', type=float, default=0.3)`. Line 318: `parser.add_argument('--ent_par', type=float, default=1.0)`

**4. The pseudo-label procedure: CONFIRMED.**

- [S-P] p. 4: "First, we attain the centroid for each class in the target domain, similar to weighted k-means clustering,". Eq. 4 (*equation*): c_k^(0) = Σ_x δ_k(f̂_t(x)) ĝ_t(x) / Σ_x δ_k(f̂_t(x)), the mean of the features weighted by the softmax output for class k.
- [S-P] p. 4: "Then, we obtain the pseudo labels via the nearest centroid classifier:" and "measures the cosine distance between".
- [S-P] p. 4: "Finally, we compute the target centroids based on the new pseudo labels:". Eq. 6 (*equation*): c_k^(1) is the plain mean of the features whose pseudo-label is k, and the labels are assigned once more by nearest centroid.
- [S-P] p. 4: "In practice, we update the centroids and labels in Eq. (6) for multiple rounds. However, experiments verify that updating for once gives sufficiently good pseudo labels."
- Code lines 263 to 288 (function `obtain_label`): `all_output = nn.Softmax(dim=1)(all_output)` ... `aff = all_output.float().cpu().numpy()` ... `for _ in range(2):` ... `initc = aff.transpose().dot(all_fea)` ... `initc = initc / (1e-8 + aff.sum(axis=0)[:,None])` ... `dd = cdist(all_fea, initc[labelset], args.distance)` ... `pred_label = dd.argmin(axis=1)` ... `predict = labelset[pred_label]` ... `aff = np.eye(K)[predict]`. First pass: centroids weighted by softmax outputs, then nearest centroid. Second pass: centroids from the hard labels, then nearest centroid again.
- Distance, code line 326: `parser.add_argument('--distance', type=str, default='cosine', choices=["euclidean", "cosine"])`

**5. Pseudo-labels renewed every epoch: CONFIRMED.**

- [S-P] p. 6: "For learning in the target domain, we update the pseudo-labels epoch by epoch, and the maximum number of epochs is empirically set as 15."
- Code lines 160, 161 and 174 to 177: `max_iter = args.max_epoch * len(dset_loaders["target"])` ... `interval_iter = max_iter // args.interval` ... `if iter_num % interval_iter == 0 and args.cls_par > 0:` ... `mem_label = obtain_label(dset_loaders['test'], netF, netB, netC, args)`. With the defaults `--max_epoch` 15 and `--interval` 15 (lines 305 and 306) the interval is one epoch.

**6. 15 epochs: CONFIRMED.** Paper sentence above. Code line 305: `parser.add_argument('--max_epoch', type=int, default=15, help="max iterations")`

**7. Batch size 64: CONFIRMED.** [S-P] p. 6: "Besides, we set the batch size to 64 for all the tasks." Code line 307: `parser.add_argument('--batch_size', type=int, default=64, help="batch_size")`

**8. SGD, momentum 0.9, weight decay 1e-3: CONFIRMED. Nesterov: CONFIRMED in the code, NOT STATED in the paper.**

- [S-P] p. 6: "Concretely, we adopt mini-batch SGD with momentum 0.9 and weight decay 1e−3 and learning rate η0 = 1e−2 for the new layers and layers learned from scratch for all experiments except η0 = 1e−3 for VisDA-C."
- Code lines 27 to 29: `param_group['weight_decay'] = 1e-3` ... `param_group['momentum'] = 0.9` ... `param_group['nesterov'] = True`

**9. Learning rate 1e-2 for the new (bottleneck) layers and a tenth of that for the pretrained backbone: CONFIRMED, with one exception in the paper.**

- [S-P] p. 6: "We train the whole network through back-propagation, and the newly added layers are trained with learning rate 10 times that of the pre-trained layers (backbone in Fig. 2)." The sentence quoted under item 8 gives η0 = 1e−2, and 1e−3 for VisDA-C.
- Code lines 310, 319 and 320: `parser.add_argument('--lr', type=float, default=1e-2, help="learning rate")` ... `parser.add_argument('--lr_decay1', type=float, default=0.1)` ... `parser.add_argument('--lr_decay2', type=float, default=1.0)`. `lr_decay1` multiplies the backbone's rate and `lr_decay2` the bottleneck's (lines 148 and 153).
- The VisDA-C command in `object/run.sh` passes `--net resnet101 --lr 1e-3`.

**10. Schedule η = η0 (1 + 10 p)^(−0.75): CONFIRMED.**

- [S-P] p. 6: "We further adopt the same learning rate scheduler" (*equation*: η = η0 · (1 + 10 · p)^(−0.75)) "as (Ganin & Lempitsky, 2015; Long et al., 2018), where p is the training progress changing from 0 to 1."
- Code lines 23 to 26: `def lr_scheduler(optimizer, iter_num, max_iter, gamma=10, power=0.75):` ... `decay = (1 + gamma * iter_num / max_iter) ** (-power)` ... `param_group['lr'] = param_group['lr0'] * decay`. It is called every iteration (line 185).

**11. The ε = 1e-5 inside the entropy: CONFIRMED in the code, NOT STATED in the paper.**

- `object/loss.py` lines 11 and 12: `epsilon = 1e-5` then `entropy = -input_ * torch.log(input_ + epsilon)`
- The diversity term uses the same constant through an argument, `image_target.py` line 323: `parser.add_argument('--epsilon', type=float, default=1e-5)`, used on line 204 (quoted under item 2).
- The paper's Eq. 3 has no ε.

### (c) Wrong in the description, and things to watch

- **Nothing in the description is wrong.** Two of its values have exceptions in the paper: β = 0.1 for Digits, and η0 = 1e−3 for VisDA-C.
- **Nesterov momentum and ε = 1e-5 are code facts, not paper facts.** If the manuscript cites the paper for them, cite the code instead.
- **The pseudo-label function in the repository today is not the one that produced the paper's numbers.** [S-C] readme: "**2022/6/6      We correct a bug in the pseudo-labeling function (def obtain_label), many thanks to @TomSheng21.**" The 2020 version [S-O] computed the set of non-empty classes once and reused it in the second pass: `for round in range(1):` ... `aff = np.eye(K)[pred_label]` ... `dd = cdist(all_fea, initc[labelset], args.distance)`. The current version recomputes that set inside each of its two passes (`cls_count = np.eye(K)[predict].sum(axis=0)` and `labelset = np.where(cls_count>args.threshold)` are now inside the loop). The procedure described in the brief fits both versions.
- **Details of the pseudo-labelling that are in the code only.** (i) With cosine distance, a constant 1 is appended to every feature and the result is L2-normalised before the centroids are formed, lines 270 and 271: `all_fea = torch.cat((all_fea, torch.ones(all_fea.size(0), 1)), 1)` then `all_fea = (all_fea.t() / torch.norm(all_fea, p=2, dim=1)).t()`. (ii) The features are the bottleneck outputs, line 251: `feas = netB(netF(inputs))`. (iii) Classes that no sample is currently assigned to are left out of the nearest-centroid step (`labelset`, with `--threshold` default 0). (iv) Labels are computed with the networks in evaluation mode over the whole target set through the un-augmented loader (lines 175 to 177), then training resumes.
- **The diversity term uses the mini-batch mean in the code.** Line 203: `msoftmax = softmax_out.mean(dim=0)`. The paper defines p̂ as "the mean output embedding of the whole target domain".
- **VisDA-C only:** the pseudo-label loss is switched off during the first epoch, lines 194 and 195: `if iter_num < interval_iter and args.dset == "VISDA-C":` then `classifier_loss *= 0`.
- The bottleneck (a linear layer followed by batch normalisation, `object/network.py` lines 75 to 89) is part of what is trained, at the full learning rate. The classifier is weight-normalised (`--layer` default `"wn"`).

---

## 5. DANN

Sources for this section:

- [D-W] JMLR page (read directly): https://jmlr.org/papers/v17/15-239.html, its BibTeX https://jmlr.org/papers/v17/15-239.bib, and the volume index https://jmlr.org/papers/v17/
- [D-P] JMLR PDF (read directly): https://jmlr.org/papers/volume17/15-239/15-239.pdf
- [D-A] arXiv listing and PDF, version 4 (read directly): https://arxiv.org/abs/1505.07818 and https://arxiv.org/pdf/1505.07818
- [D-C] Authors' Caffe extension, repository ddtm/caffe, branch `grl`, commit 25fddca8ac00fc0eb7a471a7dd7d7c1d9170d9f1 (26 July 2015; read directly): files `src/caffe/layers/gradient_scaler_layer.cpp`, `src/caffe/proto/caffe.proto`, `src/caffe/solver.cpp`, `examples/adaptation/protos/solver.prototxt`, `examples/adaptation/protos/train_val.prototxt`, `examples/adaptation/scripts/prepare_dirs.py`, `README.md` under https://raw.githubusercontent.com/ddtm/caffe/25fddca8ac00fc0eb7a471a7dd7d7c1d9170d9f1/
- The project page the paper cites for code, http://sites.skoltech.ru/compvision/projects/grl/, now redirects to the university's home page: NOT READABLE as such. An archived copy (Internet Archive capture of 14 January 2018, read directly) links its "code" to https://github.com/ddtm/caffe/tree/grl, which is how [D-C] was identified.

### (a) Bibliographic details

- **Authors, in order:** Yaroslav Ganin; Evgeniya Ustinova; Hana Ajakan; Pascal Germain; Hugo Larochelle; François Laviolette; Mario Marchand; Victor Lempitsky.
- **Title:** Domain-Adversarial Training of Neural Networks.
- **Journal:** Journal of Machine Learning Research, volume 17, number 59, pages 1 to 35, 2016.
- **Stable URL:** http://jmlr.org/papers/v17/15-239.html. JMLR gives no DOI. arXiv 1505.07818 (v1 28 May 2015; v4 26 May 2016), arXiv DOI 10.48550/arXiv.1505.07818.

Where read:

- [D-P] first page: "Journal of Machine Learning Research 17 (2016) 1-35 Submitted 5/15; Published 4/16"; author block lists all eight names, including "Mario Marchand"; "Editor: Urun Dogan, Marius Kloft, Francesco Orabona, and Tatiana Tommasi".
- [D-W] page line: "17(59):1−35, 2016." Page metadata: citation_volume = 17, citation_issue = 59, citation_firstpage = 1, citation_lastpage = 35, citation_issn = 1533-7928.
- [D-A] journal reference field: "Journal of Machine Learning Research 2016, vol. 17, p. 1-35"; comments: "Published in JMLR:" followed by the JMLR link.
- **A trap in JMLR's own metadata.** The JMLR page, the volume index and the BibTeX file all give the seventh author as "Mario March": page line "Yaroslav Ganin, Evgeniya Ustinova, Hana Ajakan, Pascal Germain, Hugo Larochelle, François Laviolette, Mario March, Victor Lempitsky"; BibTeX `author  = {Yaroslav Ganin and Evgeniya Ustinova and Hana Ajakan and Pascal Germain and Hugo Larochelle and Fran{\c{c}}ois Laviolette and Mario March and Victor Lempitsky},`. The PDF and arXiv say Marchand. Do not paste JMLR's BibTeX unchanged.
- Not to be confused with two related items. The paper itself says, [D-P] p. 5: "A part of this paper has been published as a conference paper (Ganin and Lempitsky, 2015)." And the DOI registry search returned a 2017 book-chapter reprint under the same title and authors (DOI 10.1007/978-3-319-58347-1_10, pages 189-209). Neither is the JMLR article.

### (b) Settings

**1. Gradient reversal layer: CONFIRMED.**

- [D-P] p. 12: "The gradient reversal layer has no parameters associated with it. During the forward propagation, the GRL acts as an identity transformation. During the backpropagation however, the GRL takes the gradient from the subsequent level and changes its sign, i.e., multiplies it by −1, before passing it to the preceding layer."
- [D-P] p. 13, Eqs. 16 and 17 (*equation*): R(x) = x and dR/dx = −I.
- Code [D-C] `gradient_scaler_layer.cpp` line 58 (forward): `top[0]->ShareData(*bottom[0]);` and line 69 (backward): `caffe_cpu_scale(count, Dtype(-coeff_), top_diff, bottom_diff);`

**2. Adaptation factor λ_p = 2 / (1 + exp(−γ p)) − 1 with γ = 10: CONFIRMED.**

- [D-P] p. 21: "The domain adaptation parameter λ is initiated at 0 and is gradually changed to 1 using the following schedule:" (*equation*: λ_p = 2 / (1 + exp(−γ · p)) − 1) "where γ was set to 10 in all experiments (the schedule was not optimized/tweaked)."
- Code `gradient_scaler_layer.cpp` lines 22 to 25: `float progress = std::min(1.f, static_cast<float>(iter) / max_iter_);` then `coeff_ = 2.f * height_ / (1.f + exp(-alpha_ * progress)) -` `height_ + lower_bound_;`. Defaults in `caffe.proto` lines 527 to 529: `optional float lower_bound = 1 [default = 0.0];` ... `optional float upper_bound = 2 [default = 1.0];` ... `optional float alpha = 3 [default = 10.0];`. The code's `alpha` is the paper's γ.

**3. Learning-rate schedule μ_p = μ_0 / (1 + α p)^β with μ_0 = 0.01, α = 10, β = 0.75: CONFIRMED.**

- [D-P] p. 21: "Instead, the learning rate is adjusted during the stochastic gradient descent using the following formula:" (*equation*: μ_p = μ_0 / (1 + α · p)^β) "where p is the training progress linearly changing from 0 to 1, µ0 = 0.01, α = 10 and β = 0.75 (the schedule was optimized to promote convergence and low error on the source domain)."

**4. Momentum 0.9: CONFIRMED.** [D-P] p. 21: "A momentum term of 0.9 is also used."

**5. Batch composition: CONFIRMED. Batch size 128, half source and half target.**

- [D-P] p. 22: "Finally, note that the model is trained on 128-sized batches (images are preprocessed by the mean subtraction). A half of each batch is populated by the samples from the source domain (with known labels), the rest constitutes the target domain (with labels not revealed to the algorithms except for the train-on-target baseline)."
- Code [D-C], Office example `train_val.prototxt`: the training-phase `source_data` layer and the training-phase `target_data` layer each have `batch_size: 64`.

### (c) Wrong in the description, and things to watch

- **Nothing in the description is wrong.**
- **These are the settings of the deep image-classification experiments** (Section 5.2.2, "CNN architectures and Training Procedure"), not of the whole paper. Shallow experiments, [D-P] p. 17: "Finally, the learning rate µ is fixed at 10−3", with λ chosen from a grid: "the adaptation parameter λ is chosen among 9 values between 10−2 and 1 on a logarithmic scale". (The PDF text layer flattens the exponents: these are 10 to the power −3 and 10 to the power −2.) Re-identification experiments, p. 28: "We used learning rate fixed to 0.001 and momentum of 0.9." and "128-sized batches were used for source data and 128-sized batches for target data."
- **The schedule λ_p applies only to the feature extractor.** [D-P] pp. 21 to 22: "Note however that these λp were used only for updating the feature extractor component Gf. For updating the domain classification component, we used a fixed λ = 1, to ensure that the latter trains as fast as the label predictor Gy."
- **How the authors' Office example realises the learning rate** (code written for the 2015 conference version, per its README: "This is an extension to Caffe which allows one to reproduce some of the results presented in the paper [Unsupervised Domain Adaptation by Backpropagation]"). `solver.prototxt`: `base_lr: 0.001`, `momentum: 0.9`, `lr_policy: "inv"`, `gamma: 0.001`, `power: 0.75`. Caffe's rule, `solver.cpp` line 370: `//    - inv: return base_lr * (1 + gamma * iter) ^ (- power)`. The layers added for adaptation carry `lr_mult: 10` on their weights, so they start at 0.01 and the pretrained layers (`lr_mult: 1`) at 0.001. `prepare_dirs.py` sets `'grl_alpha': 10.0,` and `'grl_max_iter': 10000` with `'max_iter': 50000,` so in this example the reversal schedule runs its full course in the first fifth of the iterations.
- The page-level date on the JMLR PDF is "Submitted 5/15; Published 4/16".

---

## 6. AdaBN

Sources for this section:

- [A-A] arXiv listing and PDF, version 4 (read directly): https://arxiv.org/abs/1603.04779 and https://arxiv.org/pdf/1603.04779
- [A-R] DOI registry record for the journal article (read directly): https://api.crossref.org/works/10.1016/j.patcog.2018.03.005
- [A-I] ICLR 2017 archived programme pages (read directly): https://iclr.cc/archive/www/doku.php%3Fid=iclr2017:workshop_posters.html and https://iclr.cc/archive/www/doku.php%3Fid=iclr2017:conference_posters.html
- [A-O] OpenAlex index record (read directly; a secondary index, not the publisher): https://api.openalex.org/works/doi:10.1016/j.patcog.2018.03.005
- Publisher page https://www.sciencedirect.com/science/article/pii/S003132031830092X (where https://doi.org/10.1016/j.patcog.2018.03.005 leads): NOT READABLE (HTTP 403 to both tools tried). The journal article's full text was therefore not read.

### (a) Bibliographic details: which is the proper citation

**Both exist, with different titles and a different author order.**

Journal version (peer-reviewed, has a DOI):

- **Authors, in order:** Yanghao Li; Naiyan Wang; Jianping Shi; Xiaodi Hou; Jiaying Liu.
- **Title:** Adaptive Batch Normalization for practical domain adaptation.
- **Journal:** Pattern Recognition, volume 80, pages 109 to 117, August 2018. No issue number. ISSN 0031-3203. Publisher Elsevier.
- **DOI:** 10.1016/j.patcog.2018.03.005.
- Read in [A-R]: `"title":["Adaptive Batch Normalization for practical domain adaptation"]`, `"volume":"80"`, `"page":"109-117"`, `"published-print":{"date-parts":[[2018,8]]}`, authors in the order given above with Yanghao Li marked first. The registry's own BibTeX export (https://doi.org/10.1016/j.patcog.2018.03.005 with a BibTeX request) reads `author={Li, Yanghao and Wang, Naiyan and Shi, Jianping and Hou, Xiaodi and Liu, Jiaying}, year={2018}, month=Aug, pages={109–117}`.

Preprint and workshop version:

- **Authors, in order:** Yanghao Li; Naiyan Wang; Jianping Shi; Jiaying Liu; Xiaodi Hou.
- **Title:** Revisiting Batch Normalization For Practical Domain Adaptation.
- **Where:** arXiv 1603.04779 (v1 15 March 2016; v4 8 November 2016), arXiv DOI 10.48550/arXiv.1603.04779. Presented in the ICLR 2017 Workshop Track.
- Read in [A-A]: listing "[Submitted on 15 Mar 2016 (v1), last revised 8 Nov 2016 (this version, v4)]"; PDF author line "Yanghao Li†, Naiyan Wang‡, Jianping Shi⋄, Jiaying Liu†, Xiaodi Hou‡"; PDF running header "Under review as a conference paper at ICLR 2017". The listing has no journal reference and no comment.
- Read in [A-I], workshop page: "Below are the Workshop Track papers presented at each of the poster sessions"; under "Wednesday Morning (April 26th, 10:30am to 12:30pm)": "W14: Revisiting Batch Normalization For Practical Domain Adaptation". The paper is not on the conference-track poster page. The OpenReview record was NOT READABLE.

**Recommendation.** Cite the Pattern Recognition article as the archival reference, with its own author order (Hou before Liu), and add the arXiv number if the manuscript quotes the preprint's wording. Caveat: I could not open the journal text, so every method quotation below is from the arXiv version.

### (b) The one-line idea: CONFIRMED from the arXiv text

Batch-normalisation statistics are re-estimated on the target domain; nothing else in the network is changed.

- [A-A] p. 9, conclusion: "The main idea is to replace the statistics of each BN layer in source domain with those in target domain."
- [A-A] p. 10: "In contrary to other methods that use Maximum Mean Discrepancy (MMD) or domain confusion loss to update the weights in CNN for domain adaptation, our method only modifies the statistics of BN layer."
- [A-A] p. 1: "We hypothesize that the label related knowledge is stored in the weight matrix of each layer, whereas domain related knowledge is represented by the statistics of the Batch Normalization (BN) (Ioffe & Szegedy, 2015) layer. Therefore, we can easily transfer the trained model to a new domain by modulating the statistics in the BN layer."
- [A-A] p. 1, abstract: "In contrary to other deep learning domain adaptation methods, our method does not require additional components, and is parameter-free."
- [A-A] p. 4, Algorithm 1 "Adaptive Batch Normalization (AdaBN)" (*equation*, read off the rendered page): for each neuron j, "Concatenate neuron responses on all images of target domain"; compute μ_j^t = E(x_j^t) and σ_j^t = sqrt(Var(x_j^t)); then for each test image m of the target domain compute the BN output y_j(m) := γ_j (x_j(m) − μ_j^t) / σ_j^t + β_j. The learned scale γ_j and shift β_j are kept.
- [A-A] p. 4, footnote 1: "In practice we adopt an online algorithm (Donald, 1999) to efficiently estimate the mean and variance."
- Journal abstract, as held by the secondary index [A-O] (not the publisher's page): "By modulating the statistics from the source domain to the target domain in all Batch Normalization layers across the network, our approach achieves deep adaptation effect for domain adaptation tasks."

### (c) Wrong in the description, and things to watch

- **WRONG if applied to the journal version: the author order.** The order given in the brief (Li, Wang, Shi, Liu, Hou) is the arXiv order. The journal article's order is Li, Wang, Shi, Hou, Liu.
- **The two versions have different titles.** "Revisiting Batch Normalization For Practical Domain Adaptation" is the arXiv and workshop title; "Adaptive Batch Normalization for practical domain adaptation" is the journal title.
- **The statistics are those of the whole target domain, not of each test batch.** Algorithm 1 pools "all images of target domain". This differs from Tent and from per-batch test-time normalisation, which use the current batch only.
- The statistics-only statement holds for the unsupervised case. The same paper adds, [A-A] p. 5: "For (semi-)supervised domain adaptation, we may use the labeled data to fine-tune the weights as well."
- Not verified: whether the journal text changed the algorithm or the experiments relative to arXiv v4.

---

## Wrong, or materially different from the description as given

- **T3A, file name.** `domainbed/adapt_algorithms.py`, not `adapt_algorithm.py`.
- **T3A, paper against code.** The brief describes the code. The paper's Eq. 5 is a mean (no re-normalisation) and its Eq. 6 sentence says "M-th largest entropy". The code's no-filter value, −1, drops the highest-entropy support of every class at each call.
- **Tent, batch size.** Paper: 128 for CIFAR and the other non-ImageNet datasets (64 for ImageNet). 200 is the repository's `cfgs/tent.yaml` only, and the repository says its example may differ from the paper.
- **Tent, online or offline.** One pass with prediction before update is the paper's default scheme and what the repository does; the paper's CIFAR-C and digit tables were produced with offline adaptation.
- **SHOT.** β = 0.1 for Digits and learning rate 1e−3 for VisDA-C are the paper's stated exceptions. Nesterov and ε = 1e-5 are in the code only. The pseudo-label function was changed on 6 June 2022.
- **DANN.** JMLR's web page and BibTeX print the seventh author as "Mario March"; the paper says Mario Marchand.
- **AdaBN.** Journal author order is Li, Wang, Shi, Hou, Liu. Journal title differs from the arXiv title.
- **CORAL.** Nothing wrong. Page numbers rest on the PDF alone. The released code normalises both domains before CORAL and trains the SVM through a precomputed kernel that differs from the plain kernel of the aligned features.

## Could not be read

- **dblp** (https://dblp.org/search/publ/api, seven queries, one per title): bot-check page titled "Making sure you're not a bot!" to the command-line client, and an access-denied page to the web-fetch tool. Nothing from dblp is used.
- **OpenReview** (https://openreview.net/forum?id=uXl3bZLkr3c for Tent, https://openreview.net/forum?id=e_yvNqkJKAW for T3A): redirected to a challenge page; the web-fetch tool got the same check. Nothing from OpenReview is used. I did not try its programming interface, so as not to step around the check.
- **ScienceDirect** (https://www.sciencedirect.com/science/article/pii/S003132031830092X): HTTP 403 to both tools. The AdaBN journal article's text and its publisher-side metadata were not read; its citation rests on the DOI registry.
- **Skoltech project page** cited by the DANN paper (http://sites.skoltech.ru/compvision/projects/grl/): redirects to the university home page. An archived copy was read instead.
- **Old AAAI library link** in the CORAL README (http://www.aaai.org/ocs/index.php/AAAI/AAAI16/paper/download/12443/11842): HTTP 404.
- **PMLR supplementary file guess** (https://proceedings.mlr.press/v119/liang20a/liang20a-supp.pdf): HTTP 404; the PMLR page lists no supplement, and the 12-page PDF contains the appendix.

## Every URL opened, and how it was read

*Direct* means downloaded and read by me as saved text or rendered pages.

**arXiv (all direct)**

- https://arxiv.org/abs/1511.05547 and https://arxiv.org/pdf/1511.05547 (CORAL, v2)
- https://arxiv.org/abs/2006.10726 and https://arxiv.org/pdf/2006.10726 (Tent, v3)
- https://arxiv.org/abs/2002.08546 and https://arxiv.org/pdf/2002.08546 (SHOT, v6)
- https://arxiv.org/abs/1505.07818 and https://arxiv.org/pdf/1505.07818 (DANN, v4)
- https://arxiv.org/abs/1603.04779 and https://arxiv.org/pdf/1603.04779 (AdaBN, v4)

**Proceedings, journal and conference sites (all direct unless marked)**

- https://doi.org/10.1609/aaai.v30i1.10306, which leads to https://ojs.aaai.org/index.php/AAAI/article/view/10306
- https://ojs.aaai.org/index.php/AAAI/article/download/10306/10165 (CORAL PDF)
- https://ojs.aaai.org/index.php/AAAI/citationstylelanguage/get/bibtex?submissionId=10306&publicationId=8665 (CORAL BibTeX export; no pages in it)
- https://www.aaai.org/ocs/index.php/AAAI/AAAI16/paper/view/12443, which leads to https://aaai.org/papers/10306-return-of-frustratingly-easy-domain-adaptation/ (title, authors, volume 30; no pages)
- http://www.aaai.org/ocs/index.php/AAAI/AAAI16/paper/download/12443/11842: 404, not readable
- https://proceedings.neurips.cc/paper_files/paper/2021 (list, used to find the T3A entry)
- https://proceedings.neurips.cc/paper_files/paper/2021/hash/1415fe9fea0fa1e45dddcff5682239a0-Abstract.html
- https://proceedings.neurips.cc/paper_files/paper/11809-/bibtex, which leads to https://proceedings.neurips.cc/paper_files/paper/2021/file/1415fe9fea0fa1e45dddcff5682239a0-Bibtex.bib
- https://proceedings.neurips.cc/paper_files/paper/2021/file/1415fe9fea0fa1e45dddcff5682239a0-Paper.pdf
- https://proceedings.neurips.cc/paper_files/paper/2021/file/1415fe9fea0fa1e45dddcff5682239a0-Supplemental.pdf
- https://proceedings.mlr.press/v119/liang20a.html and https://proceedings.mlr.press/v119/liang20a/liang20a.pdf
- https://proceedings.mlr.press/v119/liang20a/liang20a-supp.pdf: 404, not readable
- https://jmlr.org/papers/v17/15-239.html, https://jmlr.org/papers/v17/15-239.bib, https://jmlr.org/papers/volume17/15-239/15-239.pdf, https://jmlr.org/papers/v17/
- https://iclr.cc/virtual/2021/papers.html and https://iclr.cc/virtual/2021/poster/2874 (Tent)
- https://iclr.cc/archive/www/doku.php%3Fid=iclr2017:workshop_posters.html, https://iclr.cc/archive/www/doku.php%3Fid=iclr2017:conference_posters.html, https://iclr.cc/archive/www/2017.html (AdaBN at ICLR 2017)
- https://openreview.net/forum?id=uXl3bZLkr3c and https://openreview.net/forum?id=e_yvNqkJKAW: bot check, not readable (command-line client and web-fetch tool)
- https://doi.org/10.1016/j.patcog.2018.03.005, which leads to https://linkinghub.elsevier.com/retrieve/pii/S003132031830092X (a redirect stub only)
- https://www.sciencedirect.com/science/article/pii/S003132031830092X: HTTP 403, not readable (command-line client and web-fetch tool)
- http://sites.skoltech.ru/compvision/projects/grl/: redirects to https://www.skoltech.ru/, not readable as the project page
- https://web.archive.org/web/2017id_/http://sites.skoltech.ru/compvision/projects/grl/ (archived copy of that project page, capture of 14 January 2018; direct)

**DOI registry and indexes (all direct)**

- https://api.crossref.org/works/10.1609/aaai.v30i1.10306 and https://api.crossref.org/works/10.1016/j.patcog.2018.03.005
- https://api.crossref.org/works?query.bibliographic=... , seven title searches (CORAL, AdaBN under both titles, DANN, Tent, SHOT, T3A). They returned DOIs only for CORAL and the AdaBN journal article, plus the related items named in the text.
- https://doi.org/10.1016/j.patcog.2018.03.005 and https://doi.org/10.1609/aaai.v30i1.10306 requested as BibTeX and as citation JSON (served by the registry)
- https://api.openalex.org/works/doi:10.1016/j.patcog.2018.03.005 (secondary index; used only for the journal abstract of AdaBN)
- https://dblp.org/search/publ/api?q=...&format=json , seven title searches: bot check, not readable (command-line client; one retried with the web-fetch tool, access denied)

**Code repositories (all direct)**

- https://api.github.com/repos/matsuolab/T3A, .../commits/master, .../git/trees/HEAD?recursive=1 (repository facts and file list)
- https://raw.githubusercontent.com/matsuolab/T3A/master/ and the same files pinned at .../ff8cde5f06f61035c957720c6275c33893e0f564/ (identical): `domainbed/adapt_algorithms.py`, `domainbed/scripts/unsupervised_adaptation.py`, `README.md`; from `master` only: `scripts/unsup.sh`, `scripts/hparam_search.sh`, `scripts/launch.sh`, `domainbed/model_selection.py`, `domainbed/scripts/collect_results.py`
- https://raw.githubusercontent.com/matsuolab/T3A/master/domainbed/adapt_algorithm.py: 404 (the name given in the brief)
- https://api.github.com/repos/DequanWang/tent, .../commits/HEAD, .../git/trees/HEAD?recursive=1
- https://raw.githubusercontent.com/DequanWang/tent/e9e926a668d85244c66a6d5c006efbd2b82e83e8/ : `tent.py`, `cfgs/tent.yaml`, `cfgs/norm.yaml`, `cfgs/source.yaml`, `conf.py`, `cifar10c.py`, `norm.py`, `README.md`, `requirements.txt`
- https://raw.githubusercontent.com/RobustBench/robustbench/v0.1/robustbench/utils.py and .../master/robustbench/utils.py (the accuracy routine Tent's example calls; third-party library)
- https://api.github.com/repos/tim-learn/SHOT, .../commits/HEAD, .../git/trees/HEAD?recursive=1, .../commits?path=object/image_target.py&per_page=50
- https://raw.githubusercontent.com/tim-learn/SHOT/f7d555a0d53b525b885e5ef2a887a267a5be3c36/ : `object/image_target.py`, `object/loss.py`, `object/network.py`, `object/run.sh`, `object/image_source.py`, `digit/uda_digit.py`, `digit/digit.sh`, `readme.md`
- `object/image_target.py` at three earlier commits: .../aeb744f9b13d3452ec44857403725038c8777997/, .../5d808ac152b215f4ad197aef3bc8027dc204d42a/, .../72780800940e0360057218a12c1c0ce4bace11bd/
- https://api.github.com/repos/VisionLearningGroup/CORAL, .../commits/HEAD, .../git/trees/HEAD?recursive=1
- https://raw.githubusercontent.com/VisionLearningGroup/CORAL/339844fa3336b74a51a170b6c2848056931c0311/ : `README.md`, `code/README.md`, `code/CORAL_Source_Code.zip` (read inside it: `code/Ex_CORAL.m`, `code/Ex_CORAL_batch.m`, `data/README.txt`, `libsvm-3.20/README`)
- https://api.github.com/repos/ddtm/caffe, .../branches/grl, .../git/trees/25fddca8ac00fc0eb7a471a7dd7d7c1d9170d9f1?recursive=1
- https://raw.githubusercontent.com/ddtm/caffe/25fddca8ac00fc0eb7a471a7dd7d7c1d9170d9f1/ : `README.md`, `src/caffe/layers/gradient_scaler_layer.cpp`, `src/caffe/proto/caffe.proto`, `src/caffe/solver.cpp`, `examples/adaptation/protos/solver.prototxt`, `examples/adaptation/protos/train_val.prototxt`, `examples/adaptation/scripts/prepare_dirs.py`, `examples/adaptation/scripts/prepare_experiments.sh`

## Note on the quotation check

After writing this file I ran a script over it that takes every string in double quotation marks and every code span, and looks for it in the saved copies of the sources (PDF text, page text, code files, registry records), ignoring only case, spacing, hyphens and dashes, the style of quotation marks, and typographic ligatures.

- Code spans that are code or configuration lines: all matched.
- Quotations: all matched except six, which I confirmed by eye. Two are the arXiv "Submitted on" lines for CORAL and AdaBN (the page has a link inside the sentence). One is the T3A README sentence, which has a code span inside it. One is the T3A sentence beginning "Also, some pseudo-labels", where the PDF text layer drops a stray accent mark into the sentence; it was read from the rendered page. One is the DANN sentence beginning "Note however that these", which runs across the break between pages 21 and 22; both halves were read on the rendered pages. One is the title of the dblp bot-check page, read from the raw page.
- Equations are not covered by the script. Each was read on a rendered image of its page: CORAL Algorithm 1 and Eqs. 1 and 2; T3A Algorithm 1 and Eqs. 2 to 6; Tent's entropy equation on page 3 and its optimisation paragraph on page 5; SHOT Eqs. 3 to 7; DANN Eqs. 16 to 18 and the two schedules on page 21; AdaBN Algorithm 1.
