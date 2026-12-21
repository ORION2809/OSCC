# Reference check A: items 1–14 against primary sources

Checked on 21 December 2026. Every verdict below comes from the primary source itself, read on that day. Nothing was filled in from memory.

## How the checking was done

- **PMC papers (items 1–5, 7–9, 13):** the full-text XML of each PMC record was downloaded from NCBI (E-utilities `efetch`, `db=pmc`), which is the same text the `pmc.ncbi.nlm.nih.gov/articles/PMC…` page shows. Quotes were searched in that raw text, not summarised by a model.
- **Bibliographic lines:** cross-checked against the PubMed record (E-utilities `efetch`, `db=pubmed`) and the Crossref record for the DOI. Both were also checked for linked corrections, errata or comments.
- **Item 6 (Springer):** the publisher PDF was downloaded and its text extracted locally.
- **Items 8 and 10 (Nature):** the publisher HTML page was downloaded and searched. For item 8 the medRxiv full-text XML of the preprint was also downloaded.
- **Item 11 (MELBA):** the journal landing page and the journal PDF were downloaded and searched.
- **Item 12 (arXiv):** arXiv API record, arXiv HTML and PDF.
- **Item 14:** PubMed abstract and the Springer landing page. The full text is behind a paywall.
- **Dataset repositories:** Mendeley Data public API records, Zenodo records, one GitHub README, and the public Kaggle dataset metadata and file listings. Only metadata and file listings were read (file names, sizes and, on Mendeley, SHA-256 hashes). No image files were downloaded.
- Every quotation from a paper in this file was checked by script to appear verbatim in the downloaded source text (white space normalised; for PDF sources, line-break hyphens rejoined). Three exceptions are marked where they occur: two sentences in item 5(d) where the web address is written out inside the brackets, and one sentence in item 11(c) that a page break splits in the PDF.

**Verdict words:** CONFIRMED, DIFFERS (the source says something else), COULD NOT CHECK. PARTLY means one part is CONFIRMED and another DIFFERS; each part is then labelled separately.

**Not found:** nothing. All 14 references exist and match the URLs given.

## Things that differ materially from the claims as given

1. **Item 2 (Sumon et al.).** The nine are not "pathology encoders". They are nine configurations of eight encoders, of which only two (Phikon, Phikon-v2) are pathology foundation models. Claims (c) and (d) are true, but both experiments were run on **breast-cancer lymph-node patches (PatchCamelyon)**, not on oral tissue. Only claims (a) and (b) concern an oral-to-oral test.
2. **Item 1(d) (Hua & Zhou).** The centre crop was the only scale manipulation tried on the ORCHID test, and it did not help. But the paper also has a cross-magnification protocol (100× against 400×) inside the Rahman data. Scale-aware training is named as something that closing the gap "will require"; it is not in the paper's "In future work" sentence.
3. **Item 5 (Yan, Sun and Wang).** All four factual claims are confirmed and no correction is attached. In addition, the public file listings show that the Kaggle training set contains every one of the 528 "external" files, with the same file names and byte sizes (details under item 5). The paper does not say this.
4. **Item 8 (ORCHID).** The published paper names one microscope system only (Leedz Micro Imaging, ToupView software). The preprint names two (Nikon with NIS-Elements, and Leedz with ToupView). Neither gives a camera model, the pixel size of the original photographs, or which classes were photographed on which system. The preprint has a different title and one extra author.
5. **Item 10 (Hammad et al.).** Confirmed, with one mismatch between paper and repository: the paper says the data are CC BY-NC 4.0, the Mendeley record says CC BY 4.0.
6. **Item 11 (Bahaa).** Both numbers exist. The paper and the Mendeley description say 1,714 images from 115 cases. The Mendeley file listing holds 1,778 JPEG files.
7. **Item 12 (Kalra et al.).** It is a tumour **segmentation** paper (Dice scores, not AUROC). The words "Brazilian" and "American" are not in the paper; it names the external sets TCGA HNSC, ORCA and OCDC. Only TCGA HNSC is evaluated as whole-slide images; ORCA and OCDC are patch-level image sets.
8. **Item 14 (Beryl Rachel J et al.).** Only the abstract is readable. The three claims match the abstract; no numbers on re-reading or on external performance could be checked.

---

## 1. Hua & Zhou 2026

**Hua Z, Zhou Y.** Domain-generalizable oral cancer classification: bridging multi-center histopathological datasets. *Frontiers in Medicine* 2026;13:1951350. doi:10.3389/fmed.2026.1951350. PMID 42780371. PMCID PMC13597261. Published 9 September 2026. No correction linked in PubMed or Crossref.

Source read: PMC13597261 full text.

**(a) Trained on the Rahman dataset; about 0.95 internally and 0.50–0.58 AUROC on ORCHID: CONFIRMED.**

- Training data (Section 3.5): "All experiments use the public Histopathological imaging database for oral cancer analysis (27): 1,224 H&E images (100×: 89 normal, 439 OSCC; 400×: 201 normal, 495 OSCC) captured with a Leica DM750 microscope and ICC50 HD camera from biopsies of 230 patients at two Indian institutions."
- External test (Section 4.12): "evaluated once, with no adaptation and nothing tuned on the target, on the test split of the ORCHID oral-cancer histology database (96): 1,264 images of 150 patients (163 normal, 1,101 OSCC)". Reference 96 is Chaudhary et al.
- Result (Section 4.12): "The checkpoints that reach 94%–95% AUROC on source-domain validation fall to 58.0%±8.3% (ERM) and 50.2%±8.4% (SICA) on the external cohort—at or barely above chance—with Normal specificity collapsing to 30%–35% at 67%–76% sensitivity, i.e. both models label most external images as malignant."
- Table 8, AUROC in % (mean ± SD over three seeds):

| Method | Field of view | Source validation | External (ORCHID) |
|---|---|---|---|
| ERM | Native field | 95.2 | 58.0 ± 8.3 |
| ERM | 0.4 centre crop | 95.2 | 53.2 ± 9.2 |
| SICA (theirs) | Native field | 94.5 | 50.2 ± 8.4 |
| SICA (theirs) | 0.4 centre crop | 94.5 | 51.1 ± 6.3 |

The "internal" figure is the source-domain validation AUROC of the same checkpoints. Models are ResNet-18 at 192-pixel input.

**(b) "field-of-view scale rather than stain": CONFIRMED.** Exact sentence, in the Abstract:

> "Finally, on a genuinely independent 150-patient cohort we report a negative result: every method, ours included, falls to chance-level discrimination, because the binding constraint is field-of-view scale rather than stain."

The same point in Section 4.12: "(i) The dominant factor is scale, not stain: ORCHID is captured at a higher magnification than either training magnification, so at a fixed 192-pixel input the tissue is rendered at roughly twice the apparent scale of the 400× images; cropping zooms further in rather than out, and no crop can widen the field beyond the sensor." And: "but the axis that breaks cross-institution transfer in this cohort is field-of-view scale, and no method evaluated here—ours included—survives it."

**(c) 1,208 distinct files among 1,224; 28 pictures (2.3%) under both labels: CONFIRMED.** Section 3.5, "Stage 1: exact duplicates":

- "Hashing the raw bytes of all 1,224 files yields only 1,208 distinct MD5 digests."
- "Sixteen groups contain byte-identical files, and in fourteen the identical image is filed under both class folders—for example Normal_400x_176–183 are bit-for-bit identical to OSCC_400x_111–118, and Normal_100x_72–74 to OSCC_100x_345–347."
- "In total 28 images (2.3% of the corpus) carry mutually contradictory labels—14 normal images, i.e. 4.8% of the normal class, each paired with an identical file labelled OSCC—and two further pairs are redundant within-class copies."

*Independent check from the repository itself.* The Mendeley Data public record for the dataset (ftmp4cvtmb, version 2, the version this paper used) lists a SHA-256 hash for each of the 1,224 files. Counting those hashes gives 1,208 distinct values and 16 duplicate groups: 14 groups pair a Normal file with an OSCC file (28 files) and 2 groups are within one label. This agrees with the paper exactly. The 16 groups are:

| Group | Files with the same SHA-256 |
|---|---|
| 1–3 | Normal_100x_72 = OSCC_100x_347; Normal_100x_73 = OSCC_100x_346; Normal_100x_74 = OSCC_100x_345 |
| 4–11 | Normal_400x_176 … Normal_400x_183 = OSCC_400x_111 … OSCC_400x_118 (in order) |
| 12–14 | Normal_400x_57 = OSCC_400x_330; Normal_400x_58 = OSCC_400x_331; Normal_400x_59 = OSCC_400x_332 |
| 15 | Normal_100x_5 = Normal_100x_7 (same label) |
| 16 | OSCC_400x_363 = OSCC_400x_472 (same label) |

**(d) Only scale experiment was centre-cropping, which did not help; scale-aware training left as future work: PARTLY.**

- Confirmed: "Restricting the field of view to a 0.4 centre crop does not help." (Section 4.12; see Table 8 above.) This was the only scale manipulation applied to the ORCHID test.
- Differs: the paper also runs a cross-magnification leave-one-domain-out protocol inside the Rahman data (train on 100×, test on 400×, and the reverse). "This is consistent with our own cross-magnification protocol, where a single fourfold change of magnification already drives all ten algorithms down to 55%–66% AUROC (Table 2)." A frozen pathology encoder was also tested there: "on cross-magnification the pathology encoder collapses to 57.3%±16.0%, below the ImageNet ViT (67.2%±4.7%)".
- Scale-aware training was not attempted. It is named as a requirement, not listed as planned work: "Two consequences follow: performance on a simulated stain-shift benchmark must not be read as an estimate of deployment performance, and closing the real gap will require scale-aware training, representations pre-trained across magnifications (Section 4.13) and site-level recalibration with a small labelled sample from the target." The Conclusion's "In future work we will extend SICA from binary detection to multi-class dysplasia grading and to other tissue types and staining protocols, apply its invariance terms on top of a pathology foundation encoder rather than an ImageNet backbone" sentence goes on to whole-slide images, test-time adaptation and multi-institutional validation. It does not mention scale.
- The authors also limit their own conclusion: "our models are trained at 192 pixels with a deliberately modest budget so that ten algorithms can be compared fairly, so the failure shows that stain invariance alone does not confer cross-institution robustness in this setting—not that such robustness is unattainable."

---

## 2. Sumon et al. 2026

**Sumon RI, Akter S, Mozumder AQ, Ali Al-Onaizan MH, Chelloug SA, Muthanna M.** Few-Shot Prototype Adaptation of Frozen Pathology Foundation Models for Cross-Tissue and Cross-Cancer Transfer: From Oral Squamous Cell Carcinoma to Breast Cancer Lymph Node Metastases. *Cancers (Basel)* 2026;18(22):3624. doi:10.3390/cancers18223624. PMID 43088154. PMCID PMC13800425. Published 12 November 2026. No correction linked in PubMed or Crossref.

Source read: PMC13800425 full text.

**What the study is.** The main target is not oral tissue: "The target domain was PatchCamelyon, a public dataset of sentinel lymph node patches from breast cancer patients; its metastases are breast carcinoma, so the transfer crosses both tissue type and cancer histology." The oral source is three public Kaggle collections (Table 1):

| Label | Description in the paper | Malignant | Normal | Total |
|---|---|---|---|---|
| DS1 | "oral histopathology set [23]" (ref. 23 is Rahman et al.), fields at 100× and 400× | 2698 | 2494 | 5192 |
| DS2 | "multi-cancer collection, oral subset", 512 × 512 px fields | 5001 | 5001 | 10,002 |
| DS3 | "oral set with differentiation grades", 400× fields | 7061 | 1035 | 8096 |

Data availability: "All datasets are publicly available: the oral and multi-cancer collections on Kaggle (ashenafifasilkebede/dataset; maestroalert/cancer; mohitkumarhalder/oralnew) and PatchCamelyon on Zenodo (record 2546921)."

The paper does not name DS3 as ORCHID. My own observation: the first page of the public Kaggle file listing for `mohitkumarhalder/oralnew` has file names such as `ResizedOralFull/Test/mdoscc/o-3-00-01-102_p0.jpg`, which follow the naming scheme the ORCHID paper describes. That is an inference from file names, not a statement by either paper.

**(a) Nine frozen pathology encoders, 0.95–0.99 internally and 0.34–0.72 with an independent oral collection held out: numbers CONFIRMED, description DIFFERS.**

- Internal (Section 4.1, Table 3, oral test folds, n = 1983): "On oral tissue the ImageNet-based encoders performed similarly (accuracy 0.88–0.91, AUROC 0.95–0.97), and the pathology foundation models were better (accuracy 0.96, AUROC 0.99)." Table 3 internal AUROC runs from 0.947 to 0.993.
- Held out (Section 4.2, Table 4): "Generalisation between oral collections was limited (Table 4). With DS3, the only collection independent of the others, held out, AUROC was 0.34–0.72; training on DS3 and testing on DS1 and DS2 together gave 0.49–0.65." Followed by: "The failure on lymph node tissue is the far end of a problem that already exists between oral collections."
- What differs: these are nine *configurations* of eight frozen encoders. Seven configurations are general-purpose (EfficientNet-B0 at 96 px and 224 px, ConvNeXt V2-Tiny, Swin V2-Tiny, Swin V2-Base, MambaVision-Tiny, DINOv2 ViT-B/14). Only Phikon and Phikon-v2 are pathology foundation models. Abstract: "We compared nine encoders in ten configurations, including three pathology foundation models (Phikon, Phikon-v2 and the recent Midnight model)." Midnight is not in Table 4.

Table 4 in full (AUROC on the held-out data, frozen encoders):

| Encoder | DS1 held out | DS2 held out | DS3 held out | DS1 + DS2 held out |
|---|---|---|---|---|
| EfficientNet-B0 (96 px) | 0.920 | 0.787 | 0.602 | 0.538 |
| EfficientNet-B0 (224 px) | 0.940 | 0.789 | 0.682 | 0.609 |
| ConvNeXt V2-Tiny | 0.936 | 0.842 | 0.344 | 0.544 |
| Swin V2-Tiny | 0.939 | 0.894 | 0.564 | 0.599 |
| Swin V2-Base | 0.934 | 0.903 | 0.521 | 0.644 |
| MambaVision-Tiny | 0.920 | 0.852 | 0.699 | 0.488 |
| DINOv2 ViT-B/14 | 0.935 | 0.867 | 0.721 | 0.578 |
| Phikon | 0.981 | 0.963 | 0.426 | 0.627 |
| Phikon-v2 | 0.978 | 0.963 | 0.637 | 0.647 |

**(b) Phikon-v2 scored 0.64 in that held-out test: CONFIRMED.** Table 4, DS3 held out: 0.637. Two other Phikon-v2 figures also round to 0.64 and should not be confused with it: 0.647 when trained on DS3 and tested on DS1 + DS2, and 0.644 on PatchCamelyon (Table 3).

**(c) A threshold set from known-normal samples (250 normal patches): CONFIRMED, on lymph-node data.**

- Methods (Section 3.8): "Sensitivity at fixed specificity is reported in two ways: retrospectively, from the ROC curve of the evaluation pool, and prospectively, with the threshold set on a separate calibration set of 250 labelled normal adaptation patches that were not in the support set and then applied unchanged to the evaluation pool."
- Results (Section 4.8): "With thresholds set prospectively on a separate calibration set of 250 labelled normal adaptation patches, the prototype classifier reached sensitivities of 0.833, 0.769 and 0.671 at realised specificities of 0.888, 0.933 and 0.966 (mean over 20 draws; logistic regression 0.887, 0.845 and 0.779; Supplementary Table S19)."
- What it refers to: PatchCamelyon lymph-node patches. The classifier is the Phikon prototype classifier built from 50 labelled target patches per class. The 250 normal patches set only the operating threshold. The target specificities were 90%, 95% and 98%.

**(d) A normals-only method fell from 0.911 to 0.569 when cancer was rare in the unlabelled target pool: CONFIRMED, on lymph-node data.**

- Method (Section 3.6): "Normal-only labels. With k normal target patches and no labelled tumour, we tested a centroid rule −s0(x) that uses the unlabelled pool for standardisation, a one-class detector using the normal patches alone (standardised distance from their mean) [43,44], and a classifier separating oral carcinoma from the target normals."
- Results (Section 4.4): "Labelling target normals while keeping the unlabelled pool restored most of the performance without any tumour label (Figure 4a): with Phikon, 0.911 with 50 normal patches and 0.931 with 1000."
- "This result, however, depends on the unlabelled pool, which was about half metastatic. With pools of the same size (9000 patches) and the same 50 labelled normals, AUROC was 0.910 ± 0.028 with 50% tumour, 0.857 with 25%, 0.730 ± 0.088 with 10%, 0.569 with 1%, and 0.551 with none (Figure 5; Supplementary Table S20)."
- "The normal-only result is thus specific to a tumour-rich unlabelled pool and should not be expected where metastatic tissue is rare."

Exact numbers and what they refer to (all Phikon, AUROC on the PatchCamelyon evaluation pool, 50 labelled normal patches):

| Unlabelled pool | AUROC |
|---|---|
| Full adaptation pool, about half metastatic | 0.911 |
| 9,000 patches, 50% tumour | 0.910 ± 0.028 |
| 9,000 patches, 25% tumour | 0.857 |
| 9,000 patches, 10% tumour | 0.730 ± 0.088 |
| 9,000 patches, 1% tumour | 0.569 |
| 9,000 patches, no tumour | 0.551 |
| No pool, statistics of the 50 normals alone | 0.797 |

So 0.911 is the full pool and 0.569 is the 1% pool; the like-for-like 50% figure is 0.910. Also: "Normal patches used strictly alone, as a one-class detector, gave 0.80 with Phikon, 0.72 with Phikon-v2 and 0.43–0.58 with the other seven configurations of the original comparison (0.77 with Midnight)."

---

## 3. Ren et al. 2026

**Ren Y, Li R, Chen D.** A histopathology image–based computer-aided classification study for oral squamous cell carcinoma. *Frontiers in Oncology* 2026;16:1806332. doi:10.3389/fonc.2026.1806332. PMID 42057820. PMCID PMC13120932. Published 14 April 2026. Ren and Li share first authorship. No correction linked in PubMed or Crossref.

Source read: PMC13120932 full text.

**Best external result without target-site labels is AUROC 0.857 against 0.980 internally: CONFIRMED.**

- Internal (Abstract): "The proposed method achieved Acc 87.35%, F1 91.27%, and AUC 98.04% on one test set, and Acc 79.34%, F1 86.86%, and AUC 90.74% on another test set."
- External (Table 7, "External validation results when transferring models trained on public datasets to the external validation cohort"):

| Training → Testing | Acc (%) | Precision (%) | Recall (%) | F1 (%) | AUC (%) |
|---|---|---|---|---|---|
| Dataset1 → External validation dataset | 79.21 | 80.34 | 77.92 | 79.11 | 85.67 |
| Dataset2 → External validation dataset | 76.54 | 77.20 | 75.63 | 76.41 | 83.12 |

- No target labels were used: "Importantly, this cohort is used only for external testing, and no image from the external cohort is involved in model training, validation, hyper-parameter tuning, or any form of model selection."

**What the task, datasets and journal actually are.**

- Journal: Frontiers in Oncology (section "Cancer Epidemiology and Prevention").
- Task: binary Normal against OSCC, image-level, on H&E photographs. The model is a Swin-Transformer backbone with a stain-suppression module and a spatial transformer head that treats patches as instances.
- Dataset 1: "Dataset 1 is collected from the oral cancer histopathology image repository released by Rahman et al. Rahman et al. (33), which contains H&E-stained images at two magnification levels with image-level labels." 290 Normal and 934 OSCC, 1224 images. "We split the dataset into training, validation, and testing sets with a ratio of 7:1:2." The split is by image; the paper does not mention patients.
- Dataset 2: "Dataset 2 is derived from the ORCHID high-resolution oral pathology image resource released by Chaudhary et al." 1502 Normal and 10188 OSCC, 11690 images, same 7:1:2 split.
- External cohort: the authors' own hospital. "This external cohort contains 500 H&E-stained oral histopathology images with image-level labels for binary classification (Normal vs OSCC), including 400 Normal images and 100 OSCC images." Ethics approval is from Panzhihua Central Hospital. No microscope, magnification or patient count is given for it.
- 0.857 is the Rahman-trained model and 0.980 is its internal test AUC on Rahman. The ORCHID-trained model scores 90.74% internally and 83.12% externally. The paper has no Rahman-to-ORCHID or ORCHID-to-Rahman test.

*My arithmetic, not the paper's:* 79.21% of 500 images is 396.05 images, and with 100 OSCC images recall can only move in whole percentage points. The Table 7 values therefore cannot come from one run on 400 + 100 images. They may be averages over runs; the paper does not say, and gives no standard deviations for this table.

---

## 4. Cui et al. 2026

**Cui Y, Gao X, Guo W, et al.** (7 authors; last author Wang Z). Oral squamous cell carcinoma diagnosis: an interpretable deep learning approach using multi-scale pathological images. *BMC Oral Health* 2026;26(1):1690. doi:10.1186/s12903-026-08945-9. PMID 42351078. PMCID PMC13556042. Published 25 June 2026. No correction linked in PubMed or Crossref.

Source read: PMC13556042 full text.

**External 0.934 reached only after part of the model was fine-tuned on 400 pictures from the new site: CONFIRMED.**

- Methods, "External testing": "Specifically, 500 samples were randomly selected from the independent external dataset, with 400 used to construct the target-domain fine-tuning set and 100 reserved as a strictly isolated external test set."
- What was retrained: "the backbone weights of the pretrained model were frozen, and the scaling (γ) and shift (β) parameters within the batch normalization (BN) layers were updated to align with the target domain distribution."
- Results: "As shown in Table 4, without domain adaptation, PGMA-Net exhibited weak overall performance on the external test set, with an AUC of 0.7095 and an accuracy of 0.6373, indicating significant domain shift issues." Then: "The AUC improved to 0.9344, and the accuracy improved to 0.8762."
- Other variants: "After applying color normalization alone, PGMA-Net achieved an AUC of 0.7294 and an accuracy of 0.6952 on the external test set." And: "The model after domain adaptation without TTA achieved an AUC of 0.9261 and an accuracy of 0.8667 on the external test set."
- Internal: "On the internal test set, PGMA-Net achieved good classification performance with an Area Under the receiver operating characteristic Curve (AUC) of 0.9740 and an accuracy of 0.9268".

Datasets: trained on the Rahman dataset (1,224 images; Table 1 gives 89/439 at 100× and 201/495 at 400×). External data: "The external test data were derived from clinically confirmed samples obtained from the archives of the Department of Oral and Maxillofacial Pathology at the Federal University of Uberlândia, from patients diagnosed with OSCC [32]." That is Mendeley Data 9bsc36jyrt (Freire et al., "H&E-stained oral squamous cell carcinoma histological images dataset"): 1,020 images of 640 × 640 pixels cropped from whole-slide images, 20×, Aperio AT2; 451 with tumour, 569 without. The Mendeley record calls it the OCDC dataset, which is the same OCDC used in item 12.

*My arithmetic, not the paper's:* the stated test set is 100 images, but the reported accuracies 0.8762, 0.8667 and 0.6952 equal 92/105, 91/105 and 73/105, and none is a multiple of 1/100. The pre-adaptation accuracy 0.6373 equals 650/1020 (or 65/102). The size of the test set behind the 0.9344 figure is therefore unclear.

---

## 5. Yan, Sun and Wang 2026

**Yan J, Sun L, Wang S.** A weakly supervised deep learning model for OSCC diagnosis and lesion highlighting in histopathology images. *Translational Cancer Research* 2026;15(7):531. doi:10.21037/tcr-2026-0470. PMID 42591559. PMCID PMC13462440. Published online 24 June 2026; issue dated 31 July 2026.

Sources read: PMC13462440 full text; PubMed record 42591559; publisher page `tcr.amegroups.org/article/view/120210/html`.

**(a) Trained on a Kaggle set of 5,192 pictures (2,494 normal, 2,698 cancer): CONFIRMED.** Methods: "This dataset comprised 5,192 histopathology images, including 2,494 normal images and 2,698 OSCC images, corresponding to 48.0% and 52.0% of the dataset, respectively."

**(b) AUROC 0.9992 on an "independent external" set of 528 pictures: CONFIRMED.**

- "…and were used to assess generalization on an independent cohort. This external validation set included 528 histopathology images, comprising 89 normal images and 439 OSCC images."
- "The ROC curve closely approached the top-left corner, with an AUC of 0.9992 (95% CI: 0.9980–0.9999)."
- "The confusion matrix showed 81 true normal cases, 8 normal cases misclassified as OSCC, 3 OSCC cases misclassified as normal, and 436 correctly predicted OSCC cases."
- The paper's own wording for the set is "independent external validation cohort". It also says: "External validation was performed as a one-time evaluation on the Mendeley dataset only and did not involve any training, hyperparameter tuning, or threshold selection, ensuring independence and objectivity of the external test."

**(c) The external set is the 100× part of the Rahman dataset (89 + 439 = 528): CONFIRMED.**

- "The Mendeley Data dataset contains 1,224 H&E-stained histopathological images and is divided into 100× and 400× magnification subsets."
- "In the present study, the Kaggle OSCC-Normal dataset was used for model training and five-fold internal validation, while the 100× subset from the Mendeley Data dataset was used as an independent external validation cohort to evaluate model generalizability across different public data sources."
- The Mendeley identifier given (ftmp4cvtmb) is the Rahman dataset. The Mendeley record lists the contributors as Tabassum Yesmin Rahman, Lipi B. Mahanta, Anup K. Das and Jagannath D. Sarma.

*Further check from the repositories' public file listings (mine, not in the paper).*

- Kaggle `mangalmanan/oscc-normal` (the training set the paper names) lists 5,192 files: 2,494 under `data_dis/Normal` and 2,698 under `data_dis/OSCC`. Of these, 3,968 have names starting `aug_` (2,204 Normal, 1,764 OSCC) and 1,224 do not (290 Normal, 934 OSCC).
- All 1,224 non-`aug_` files have the same file name and the same byte size as the 1,224 files in the Rahman Mendeley record.
- All 528 files of the Mendeley 100× subset (89 Normal, 439 OSCC) are present in the Kaggle training set with identical name and byte size.
- So every image of the "independent external" set is also in the Kaggle set that was used for training and five-fold cross-validation. That set further holds the 3,968 `aug_` files, which Nogueira & Gomes (item 6) describe as augmented copies of the originals. Byte identity is inferred from 1,224 of 1,224 matching name-and-size pairs; the Kaggle listing gives no hashes and I did not download images.
- The Kaggle record for `mangalmanan/oscc-normal` has an empty description, licence "Unknown", and a total size of 3,190,768,633 bytes. That is exactly the total size of `ashenafifasilkebede/dataset`, the Kaggle copy discussed in item 6, and the two listings contain the same 5,192 (file name, size) pairs.
- The paper does not mention augmentation, overlap or leakage anywhere, and does not say which fold's model was used for the external test.

**(d) Which Kaggle dataset and which source for the external set, quoted exactly.**

- Training: "The training and internal validation data were obtained from the OSCC-Normal dataset hosted on the Kaggle platform (https://www.kaggle.com/datasets/mangalmanan/oscc-normal)." (The address is a hyperlink in the article; it is written out here.)
- External: "The external validation data were obtained from a publicly released Mendeley Data dataset (https://data.mendeley.com/datasets/ftmp4cvtmb/1) and were used to assess generalization on an independent cohort." (Address written out in the same way.)
- Also: "The external validation data were obtained from the publicly released Mendeley Data dataset titled “A histopathological image repository of normal epithelium of Oral Cavity and Oral Squamous Cell Carcinoma”."
- Only one Kaggle dataset is named. The name "Rahman" does not appear anywhere in the paper, including the reference list; the dataset is identified only by its Mendeley address and title.

**(e) Any correction, comment or erratum attached: NONE FOUND.**

- PubMed record 42591559: no comment or correction links.
- Crossref: no "update-to" entry, and no work registered as updating this DOI.
- Europe PMC: no comment or correction list; cited by 0.
- PMC page and full-text XML: no related-article or erratum notice.
- Publisher page: no notice; the only matches for "correction" or "retraction" are the journal's policy menu.
- COULD NOT CHECK: PubPeer (the site returned HTTP 403).

Side note: the Abstract gives the mean cross-validation AUC as 0.9919, while the Results give "0.9928±0.0019 for AUC" as the cross-fold mean of best epochs. 0.9919 is the pooled value in Figure 4A.

---

## 6. Nogueira & Gomes 2026

**Nogueira M, Gomes EF.** Data Leakage Concerns in Training and Evaluation Protocols for Oral Cancer Image Classification. *SN Computer Science* 2026;7(5):530. doi:10.1007/s42979-026-05141-y. Received 6 August 2025, accepted 21 May 2026, published 8 June 2026. Open access (CC BY 4.0). No update linked in Crossref.

Source read: publisher PDF (14 pages).

**The Kaggle copy is the 1,224 originals (290 normal, 934 OSCC) plus 2,204 augmented normal and 1,764 augmented OSCC, giving 2,494 and 2,698: CONFIRMED.**

- Section "Dataset" (page 4; line breaks removed): "The Kaggle database appears to be an augmented extension of the Histopathological database, though this relationship is not explicitly stated in its documentation. While it retains the original 1224 images from the Histopathological database, it includes an additional 2,204 augmented normal-class images and 1,764 augmented OSCC-class images."
- The same paragraph says the augmented images "are identifiable by their "aug_" filename prefix and are exclusively allocated to the training set."
- Table 1, "Class distribution of the datasets [5]":

| Class | Kaggle database [9] | Histopathological database [16] |
|---|---|---|
| Normal | 2494 | 290 |
| OSCC | 2698 | 934 |
| Total | 5192 | 1224 |

- Earlier (page 3): "The dataset available on Kaggle [9], appears to have been derived from the original dataset [16] using data augmentation. However, this information is not disclosed on the Kaggle platform."
- Also: "where augmented samples constituted approximately 88% of the Normal class and 65% of the OSCC class."

Notes:

- The authors' wording is cautious ("appears to be"). Reference 9 is "Kebede AF. Histopathologic oral cancer detection using CNNs" at `kaggle.com/datasets/ashenafifasilkebede/dataset`. Reference 16 is Rahman et al. 2020. The word "popular" is not theirs.
- Independent check from the public Kaggle file listing of `ashenafifasilkebede/dataset`: 5,192 files; 1,224 without the `aug_` prefix (290 Normal, 934 OSCC), every one matching a Rahman Mendeley file in name and byte size; 3,968 with the prefix (2,204 Normal, 1,764 OSCC). The folders are `train` (2,435 Normal, 2,511 OSCC), `val` (28, 92) and `test` (31, 95). The Kaggle record's title is "Histopathological Imaging Dataset for Oral Cancer", its description repeats the Rahman text ("Total 1224 images are there in this repository…") and its licence reads "CC0: Public Domain".

---

## 7. Rahman et al. 2020

**Rahman TY, Mahanta LB, Das AK, Sarma JD.** Histopathological imaging database for oral cancer analysis. *Data in Brief* 2020;29:105114. doi:10.1016/j.dib.2020.105114. PMID 32021884. PMCID PMC6994517. Published online 13 January 2020 (April 2020 volume). No correction linked in PubMed or Crossref.

Source read: PMC6994517 full text; Mendeley Data record ftmp4cvtmb.

**(a) 1,224 images; 100×: 89 normal and 439 OSCC; 400×: 201 normal and 495 OSCC: CONFIRMED.** Abstract: "The repository is composed of 1224 images divided into two sets of images with two different resolutions. First set consists of 89 histopathological images with the normal epithelium of the oral cavity and 439 images of Oral Squamous Cell Carcinoma (OSCC) in 100x magnification. The second set consists of 201 images with the normal epithelium of the oral cavity and 495 histopathological images of OSCC in 400x magnification." The Mendeley file listing has exactly these four counts.

**(b) From 230 patients: CONFIRMED.** Abstract: "The images were captured using a Leica ICC50 HD microscope from Hematoxyline and Eosin (H&E) stained tissue slides collected, prepared and catalogued by medical experts from 230 patients." Specifications table: "Biopsy slides were collected from two reputed healthcare service institutions, Ayursundra Healthcare Pvt. Ltd and Dr B. Borooah Cancer Institute from 230 patients recommended for Oral Biopsy test."

**(c) Captured with a Leica ICC50 HD microscope camera: CONFIRMED.** The abstract calls it "a Leica ICC50 HD microscope" (quoted above). The Specifications table is more precise: "Images were captured using a Leica DM 750 microscope with camera model ICC50 HD, in 100x (10x objective lens × 10x eyepiece) and 400x (40x objective lens × 10x eyepiece) magnifications (size 2048× 1536 pixels)." So the microscope is a Leica DM 750 and the camera is the ICC50 HD. No microns-per-pixel value is given.

**(d) Sentence on pathology reports used for labelling: CONFIRMED.** Section 2, "Experimental design, materials, and methods":

> "We have also collected the corresponding pathological reports of the patients, which are used for labelling of the images."

**(e) Journal, volume, article number: CONFIRMED.** Data in Brief, volume 29, article 105114.

Other details: collection period October 2016 to November 2017; "The tissue sections belong to the buccal mucosa"; sections cut at 3 μm. The data citation in the paper is: Rahman, Tabassum Yesmin (2019), "A histopathological image repository of the normal epithelium of Oral Cavity and Oral Squamous Cell Carcinoma", Mendeley Data, v1, doi 10.17632/ftmp4cvtmb.1. The Mendeley record is now at version 2 (9 January 2023) under the name "Histopathological imaging database for Oral Cancer analysis", licence CC BY 4.0. All 1,224 files in the current record carry the upload date 7 November 2019, the date of version 1, so the version 1 files (cited in item 5) and the version 2 files (cited in item 1) appear to be the same uploads. The version 1 record itself could not be retrieved separately. The public release has no patient or slide identifiers in the file names (`Normal_100x_1.jpg` and so on).

---

## 8. ORCHID dataset paper

**Published paper.** **Chaudhary N, Rai A, Rao AM, et al.** (10 authors; last author Ahmad T). High-resolution AI image dataset for diagnosing oral submucous fibrosis and squamous cell carcinoma. *Scientific Data* 2024;11(1):1050. doi:10.1038/s41597-024-03836-6. PMID 39333529. PMCID PMC11436638. Published 27 September 2024. No correction linked in PubMed or Crossref.

**Preprint.** Chaudhary N, Rai A, Rao AM, et al. (11 authors; the extra author is Kutum R). ORCHID: A Comprehensive Oral Cancer Histology Image Database for Histopathological Analytics and Diagnostics. medRxiv 2023.08.14.23294094, version 1, posted 22 August 2023. doi:10.1101/2023.08.14.23294094. medRxiv does not link it to the published paper.

Sources read: PMC11436638 full text; Nature page; supplementary Table S1 and the supplementary legends file; medRxiv full-text XML; Zenodo records 12636426 and 12646943.

**(a) Authors, title, journal, year: CONFIRMED** as Scientific Data 2024, with the title above. The published title does not contain the word ORCHID; the preprint title does.

**(b) Classes normal, OSMF and OSCC with three grades: CONFIRMED.**

- Abstract: "The ORCHID database is an extensive multicenter collection of high-resolution images captured at 1000X effective magnification (100X objective lens), encapsulating various oral cancer and precancer categories, such as oral submucous fibrosis (OSMF) and oral squamous cell carcinoma (OSCC). Additionally, it also contains grade-level sub-classifications for OSCC, such as well- differentiated (WD), moderately-differentiated (MD), and poorly-differentiated (PD)."
- Methods: "The buccal mucosa tissue samples were collected for three classes, normal, OSMF, and OSCC, with grade-wise annotation from the pathologists at each hospital."
- Data Records: "Figure 2 presents a summary of the number of images available in each of the five classes(folders), which are as follows, Normal, OSMF, WDOSCC, MDOSCC, and PDOSCC."
- "The data consists of digitized slides that were collected from 150 patient samples and stained for analysis (Table S1)." Table S1 gives patients per class: Normal 14, OSMF 31, WDOSCC 44, MDOSCC 42, PDOSCC 19, total 150.

**(c) Microscopes, cameras, image sizes, and which classes on which camera system.**

- Published paper: "Images were acquired using a 1000X magnification (100X objective) lens from Leedz microimaging (LMI) bright field microscopy. To capture the images consistently, we utilized ToupView imaging software, which was configured for automatic adjustments."
- "We collected approximately 100–150 images per tissue slide, which were stored in PNG file format."
- "After normalization, we generated image patches of size 512 by 512 pixels from 1000X magnified images (Fig. 1d). The patches were generated by left-to-right sequential cropping (overlapping 256 pixels) in the original images."
- Staining: "To eliminate staining variations across different laboratories, the preparation of H&E slides involved five histopathology labs, each utilizing their own independently developed and optimized protocols for the staining process." Reinhard stain normalisation was applied before patches were cut.
- Preprint (DIFFERS from the published paper): "Images were acquired using a 100X objective lens from Nikon and Leedz microimaging (LMI) bright field microscopy. Images were collected with the microscope’s NIS elements and ToupView image software, respectively." Patches there were 300 by 300 pixels with 150 overlap.
- Not stated in either version: any camera model, the pixel dimensions of the original photographs, any microns-per-pixel value. The only physical scale given is in the Figure 1 legend of both versions ("The scale bar is 10 μm." in the published paper).
- **Which classes on which camera system: NOT STATED** in the published paper, its Table S1, its supplementary legends, the preprint, or the Zenodo records. The published paper mentions one system only, so it gives no mapping at all.

The data are on Zenodo under CC BY 4.0: training set (doi 10.5281/zenodo.12636426) and validation and test sets (doi 10.5281/zenodo.12646943). The Zenodo descriptions add no acquisition details.

---

## 9. Multi-OSCC: Guan et al. 2026

**Guan J, Guo J, Chen Q, et al.** (9 authors; last author Xie Y). A High Magnifications Histopathology Image Dataset for Oral Squamous Cell Carcinoma Diagnosis and Prognosis. *Scientific Data* 2026;13(1):371. doi:10.1038/s41597-026-06736-z. PMID 41651871. PMCID PMC12988227. Published 6 February 2026. No correction linked in PubMed or Crossref.

Sources read: PMC12988227 full text; GitHub README of `guanjinquan/OSCC-PathologyImageDataset`; Zenodo record 16842637.

**(a) 1,325 patients: CONFIRMED.** Abstract: "we introduce Multi-OSCC, a new histopathology image dataset comprising 1,325 OSCC patients". One loose sentence in the Introduction reads "Our dataset contains 1325 high-resolution images from 1325 patients, captured at multiple magnifications (×200, ×400, ×1000)", although elsewhere the paper says six images per patient.

**(b) Text says ×200, ×400 and ×1000; file names say 2X, 4X, 10X: CONFIRMED.**

- Abstract: "Each patient is represented by six high resolution histopathology images captured at ×200, ×400, and ×1000—two per magnification—covering both the core and edge tumor regions."
- Data Record: "Images captured from the tumor core region are labeled 01_2X.jpg, 01_4X.jpg, and 01_10X.jpg, corresponding to magnifications of ×200, ×400, and ×1000, respectively. Similarly, images from the tumor margin are labeled 02_2X.jpg, 02_4X.jpg, and 02_10X.jpg at the same respective magnifications."

**(c) No microns-per-pixel value reported: CONFIRMED.** The full text has no occurrence of micron, μm, µm, "mpp", "per pixel", "pixel size", "scale bar" or "calibration". The only acquisition statement is: "Using an Olympus microscope, high-resolution (2592 × 1944 pixels) digital images were captured from both the core and edge slides at three magnifications (×200, ×400, and ×1000)." No microscope model, camera model, objective or eyepiece is named. The GitHub README and the Zenodo record (doi 10.5281/zenodo.16842637, CC BY-SA 4.0, one 34.6 GB archive) give no physical scale either. Figure images were not inspected for scale bars.

---

## 10. Hammad et al. 2026 (SinaiU-OMP)

**Hammad M, Ghoneim MM, Shaker WM, Meshoul S, Arafa MM.** SinaiU-OMP dataset: A curated histopathological image dataset for oral and maxillofacial pathology to support ai research. *Scientific Reports* 2026;16(1):31147. doi:10.1038/s41598-026-70053-z. Received 3 February 2026, accepted 31 August 2026, published 5 September 2026. No update linked in Crossref. A PubMed search by DOI returned no record on 21 December 2026.

Sources read: Nature article page; Mendeley Data record y9cjhmf8rz.

**(a) 300 H&E images in five classes: CONFIRMED.** Abstract: "a curated collection of 300 real histopathological images representing five essential diagnostic classes in oral and maxillofacial pathology: Normal oral mucosa, Oral Squamous Cell Carcinoma (OSCC), Odontogenic Keratocyst (OKC), Ameloblastoma–Plexiform (AB), and Pleomorphic Adenoma (PA)." Per class: "Class_0 Normal : 71 images.", "Class_1 Oral Squamous Cell Carcinoma (OSCC) : 100 images.", "Class_2 Odontogenic Keratocyst (OKC) : 52 images.", "Class_3 Ameloblastoma (Plexiform) : 22 images.", "Class_4 Pleomorphic Adenoma (PA) : 55 images."

**(b) Mendeley Data identifier y9cjhmf8rz: CONFIRMED.** Data availability: "…Mendeley Data, V1, doi: 10.17632/y9cjhmf8rz.1." The Mendeley record exists (version 1, published 15 January 2026) and lists 303 files: 300 images (288 JPG, 6 TIF, 5 PNG, 1 GIF) plus a metadata spreadsheet, a CSV and a README.

- Mismatch: the paper says "The dataset is released under a Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0) license." The Mendeley record shows CC BY 4.0.
- The Mendeley description calls it the "SinaiU-OMD Dataset" (a typo for OMP).

**(c) Magnifications, and one image per case.**

- Magnifications: "Representative diagnostic fields were selected by oral pathologists at commonly used microscopic magnifications (primarily 10×, 20×, and 40×). Each image corresponds to a unique case. We captured one representative field of view per case." And in Limitations: "Images were also captured at different magnifications (10×, 20×, 40×), introducing additional variability."
- One image per case: CONFIRMED. "Each image in the SinaiU-OMP dataset corresponds to a unique case with one representative field of view captured per case, such that 300 images represent 300 unique cases."
- Equipment: "All images originate from a single institution (Sinai University, Arish branch) using a single imaging platform (Leica DM3000 microscope with DFC295 camera)."
- Not stated in the article text: which image is at which magnification, and any microns-per-pixel value. The metadata spreadsheet on Mendeley could not be downloaded (HTTP 403), so I could not check whether it records magnification per image.

---

## 11. Bahaa 2026 (Alexandria OSCC dataset)

**Bahaa S.** A Histopathological Image Dataset for Oral Squamous Cell Carcinoma and Normal Tissue Analysis. *Machine Learning for Biomedical Imaging (MELBA)* 2026; volume 2026, Special Issue "MICCAI Open Data 2026": 758–763 (article 2026:037). doi:10.59275/j.melba.2026-273d. Sole author; Oral Pathology, Faculty of Dentistry, Alexandria University. No update linked in Crossref.

Publication date: the journal page and Crossref give 21 September 2026. The PDF header prints "Received: 2026-06-19, Published 2026-09-31", a date that does not exist.

Sources read: MELBA landing page; MELBA PDF (6 pages); Mendeley Data record 7m9zkcx539 and its folder list.

**(a) Authors, title, venue: CONFIRMED** as above. Dataset citation in the paper: Bahaa, Salma (2026), "Histopathological images of oral squamous cell carcinoma and normal tissue", Mendeley Data, V1, doi: 10.17632/7m9zkcx539.1. The Mendeley record matches (version 1, 15 February 2026, CC BY 4.0).

**(b) Normal and OSCC at 100× and 400×; number of images and cases: CONFIRMED, and both numbers exist.**

- Paper, Abstract: "we introduce a curated, expert-labeled, AI-ready histopathological dataset consisting of 1,714 images obtained from 115 patients, explicitly designed to differentiate between OSCC and completely healthy oral tissue."
- Paper, Methods: "The dataset comprises 115 histopathological cases, including 49 cases of OSCC and 66 cases of normal tissue." Then "At 400× magnification (40× objective), 427 OSCC images and 437 normal images were obtained" and "At 100× magnification (10× objective), 421 OSCC images and 429 normal images were acquired". These add up to 1,714.
- The Mendeley description gives the same four counts and the same 115 cases.
- The Mendeley **file listing** holds 1,778 JPEG files, all with distinct SHA-256 hashes:

| Folder on Mendeley | Files listed | Count in paper | Distinct case numbers in file names |
|---|---|---|---|
| First set / 400x OSCC | 453 | 427 | 34 |
| First set / 400X normal epithelium | 480 | 437 | 28 |
| Second set / 100X OSCC | 421 | 421 | 41 |
| Second set / 100x normal epithelium | 424 | 429 | 61 |
| Total | 1,778 | 1,714 | |

- So 1,714 images from 115 patients is what the paper and the repository description state, and 1,778 files is what the repository actually lists. The paper does not explain the difference.
- Case numbers restart in each folder (`Case 1. 1.jpg` and so on). Neither the paper nor the repository says whether "Case 1" in a 100× folder is the same patient as "Case 1" in the 400× folder of the same class. The paper also does not explain how the per-folder case counts relate to 49 OSCC and 66 normal cases.
- Table 1 of the paper (described as "on image basis"), as extracted from the PDF text, totals 424 OSCC and 444 normal images by sex and by age group (868 in all), while its anatomical-site rows sum to 499 OSCC and 444 normal. None of these matches the 848 OSCC and 866 normal images stated in the text.

**(c) Microscope and camera: CONFIRMED from both sources.**

- Paper: "Image acquisition was performed using an Olympus DP20 digital" (end of page 3) "camera mounted on an Olympus BX41-P polarizing light microscope (Olympus, USA), with CellSens Standard software." (top of page 4, line-break hyphen removed). The sentence is split in the PDF by a page break and Table 1.
- Mendeley description: "Histological images were captured by Olympus Microscope DP20 Camera attached to Olympus BX41- P Polarizing Light Microscope, California, USA using CellSens standard software."
- Image size: "All images were stored in JPEG format with a resolution of 1600 × 1200 pixels. The images were subsequently standardized to a resolution of 1100 × 1200 pixels." The Mendeley description says only 1,600 × 1,200.
- Limitation stated by the author: "all tissue slides were collected from a single institution and captured using the same microscope". No microns-per-pixel value is given.

Related earlier study cited in the paper: Bahaa S, Ramadan O, Darwish ZE, El-Fiky E, Saleh MM. Texture-based image feature analysis for the classification of oral squamous cell carcinoma using machine learning approach. BMC Oral Health 2026;26(1):105 (taken from the paper's reference list, not checked separately).

---

## 12. Kalra et al. 2026 (arXiv 2612.02849)

**Kalra H, Nath PS, Nagar SR, et al.** (11 authors: Harshit Kalra, Parvathy S. Nath, Saurabh R. Nagar, Washim Saahil, Sandip P. Trivedi, Shravan Hanasoge, Nilmani Mathur, Rajdeep Sensarma, Swapnil Rane, Piyush Srivastava, Tripti Bameta). DUET: A Dual Horizon Pipeline for Uncertainty-Aware Tumor Segmentation. arXiv:2612.02849v1 [cs.CV], submitted 1 December 2026. Preprint, not peer reviewed. Affiliations: Tata Institute of Fundamental Research, Tata Memorial Hospital, ACTREC, Homi Bhabha National Institute, IIT Bombay.

Sources read: arXiv API record, arXiv HTML and PDF of version 1.

**An oral tumour model trained on an Indian cohort and tested on Brazilian and American collections, on whole-slide images, posted 1 December 2026: PARTLY (true in substance; the wording and the task differ).**

- Posted 1 December 2026: CONFIRMED. The PDF is stamped "arXiv:2612.02849v1 [cs.CV] 1 Dec 2026"; the arXiv record gives 2026-12-01 22:22:52 UTC.
- Task: tumour-epithelium **segmentation** with two failure detectors, not classification. Three encoders: ImageNet ResNet34 ("CNN-Seg"), DINOv2 ViT-L ("ViTL-Seg") and UNI2-h ("UNI2H-Seg").
- Indian training cohort: CONFIRMED. Contribution list: the models are trained "on an Indian cohort" "and show that they generalize to multiple external cohorts from different populations, scanners and staining protocols, including TCGA HNSC", ORCA and OCDC. Implementation: "All three models, CNN-Seg, ViTL-Seg and UNI2H-Seg, were trained on 409 OCAT slides, split 85:15 into a training set and a validation set, referred to as OCAT train and OCAT val respectively." OCAT and N0 are clinical-trial cohorts: "The first group contained whole-slide images (WSIs) of early- to late-stage OSCC from two clinical trial cohorts."
- External sets (Section 4): "The second group contained three external head and neck squamous cell carcinoma datasets: 468 diagnostic WSIs from TCGA HNSC […] and two publicly available patch-level datasets, ORCA […] and OCDC […]. ORCA was derived from a subset of the TCGA HNSC diagnostic slides and provides publicly available annotated masks."
- "Brazilian" and "American": DIFFERS in wording. Neither word, nor "Brazil", appears in the paper. The paper cites OCDC as dos Santos et al., "Hematoxylin and eosin stained oral squamous cell carcinoma histological images dataset" (arXiv:2303.10172). The matching Mendeley record (9bsc36jyrt, same authors, described there as the OCDC dataset) lists Universidade Federal de Uberlandia as the institution, so OCDC is Brazilian by its own repository page. The paper does not say where the TCGA slides come from; that TCGA (The Cancer Genome Atlas) is a United States programme is general knowledge, not something read from this paper. ORCA is not a separate population, being cut from TCGA HNSC slides.
- Whole-slide images: PARTLY. Training, N0 and TCGA HNSC are whole-slide images. ORCA and OCDC are patch-level image sets.
- N0 is not external: "The N0 patches, which come from the same hospital and scanners as the training data but were collected for different studies, lie almost entirely within the training distribution."

**Headline results.** Table 2, "Tumor segmentation results in % (mean over slides, or over images for ORCA and OCDC)", Dice only (read from the arXiv HTML table; the TCGA HNSC row was also matched in the PDF text):

| Dataset | Role | CNN-Seg | ViTL-Seg | UNI2H-Seg |
|---|---|---|---|---|
| OCAT val | internal validation | 86.9 | 86.6 | 89.5 |
| N0 | same hospital, different trial | 82.3 | 82.5 | 85.2 |
| TCGA HNSC | external, whole slides | 81.2 | 82.2 | 86.0 |
| ORCA | external, patch-level | 76.7 | 78.8 | 78.9 |
| OCDC | external, patch-level | 79.2 | 81.6 | 78.5 |

- Authors' reading: "All three models were trained only on OCAT, which covers an Indian population and a small number of scanners. Nevertheless, every model, including CNN-Seg, generalizes to datasets from other populations and multiple scanner types, as shown by their performance on the TCGA HNSC, ORCA and OCDC cohorts."
- "Although UNI2H-Seg achieves the highest overall performance, its margin over CNN-Seg is modest, below 5 Dice points in every case, and CNN-Seg is ahead on OCDC."
- Out-of-distribution detection (Table 3, percentage of slides flagged at a 5% false-positive rate, whole-slide level, their feature score): TCGA HNSC 23.7 (CNN-Seg), 40.8 (ViTL-Seg), 95.1 (UNI2H-Seg).
- Patches are 256 × 256 pixels at 1 micron per pixel. Code: `github.com/TMC-ComputationalPathology/DUET-TumorSeg`.

---

## 13. Paun et al. 2026

**Paun LA, Taciuc IA, Dumitru M, et al.** (9 authors; last author Costache A). Cross-Domain Generalization of a CNN Trained on Oral and Oropharyngeal Squamous Cell Carcinoma Histopathology Using External Validation on Metastatic Lymph Node Tissue. *Cancers (Basel)* 2026;18(17):2752. doi:10.3390/cancers18172752. PMID 42738275. PMCID PMC13565022. Published 25 August 2026. No correction linked in PubMed or Crossref.

Source read: PMC13565022 full text.

**An oral model called 67% of normal lymph-node patches malignant: CONFIRMED (66.68%).**

- Results: "Additionally, 3924 of 11,775 normal lymph node images were correctly identified, yielding a specificity of 33.32% (CI95% = 32.48–34.18%)."
- Table 3 (confusion matrix on the external set): Actual Normal: 3,924 predicted normal, 7,851 predicted metastasis, 11,775 in total. Actual Metastasis: 768 predicted normal, 7,457 predicted metastasis, 8,225 in total.
- Discussion: "The asymmetric external error pattern was further reflected by a false-positive rate of 66.68%, compared with a false-negative rate of only 9.34%, confirming that the decrease in external performance was predominantly driven by overclassification of normal lymph node tissue rather than failure to detect metastatic patches."

Context: the model is "An ImageNet-pretrained EfficientNetB0 backbone was used as a fixed feature extractor with a task-specific binary classification head", trained on three public Kaggle oral and oropharyngeal sets (14,760 malignant and 8,530 normal images). The lymph-node data are breast-cancer sentinel nodes, not oral cancer nodes: "The dataset represents the publicly available Histopathologic Cancer Detection (PatchCamelyon) dataset derived from the CAMELYON16 challenge." 20,000 patches of 96 × 96 pixels were used. Internal accuracy 91.48%, external accuracy 56.91%, external sensitivity 90.66%. One typo in the paper: the confidence interval printed beside the external sensitivity (56.22–57.59%) is the accuracy interval.

---

## 14. Beryl Rachel J et al. 2026

**J BR [Beryl Rachel J.], Maraimalai N, Sood A, et al.** (14 authors; last author listed as Ahmed T). Generalizability of Deep Learning Architectures for Oral Squamous Cell Carcinoma Classification in Histopathology: A Comparative CNN–Vision Transformer Study with External Validation and Label-Quality Analysis. *Journal of Imaging Informatics in Medicine* 2026. Online ahead of print, 13 October 2026; no volume or pages yet. doi:10.1007/s10278-026-02355-7. PMID 42870166. No correction linked in PubMed or Crossref.

**Only the abstract is readable.** Europe PMC lists the full text as "Subscription required" and the article as not open access. The Springer page, read through a page-fetch tool, showed only the abstract with a purchase prompt. I found no preprint or open copy in two web searches. Everything below is from the PubMed abstract.

**Two oral pathologists agreed at kappa 0.975: CONFIRMED (abstract).** "Images were independently reviewed by two oral pathologists, with discordant cases adjudicated by a senior pathologist (Cohen's κ = 0.975)." This refers to the authors' own internally curated set: "A total of 10,817 H&E-stained image patches from 114 patients were classified as OSCC or normal/control."

**Pathologists re-read cancer-labelled pictures: CONFIRMED (abstract).** "To investigate the observed reduction in external performance, cancer-labelled images from the external datasets underwent post hoc expert pathological review for potential label discordance." A later sentence narrows it: "Cancer-labelled images from External Dataset 2 were post hoc reassessed for label discordance." The abstract is inconsistent on whether one or both external sets were re-read.

**A drop on outside data partly attributed to label quality: CONFIRMED (abstract).** "Substantial external degradation across models highlights the effects of domain shift and label quality, emphasizing expert annotation, independent validation, reproducible benchmarking, and multi-institutional datasets for clinical translation."

**COULD NOT CHECK (paywall):** which two external datasets were used, how many images were re-read and how many were judged mislabelled, and any internal or external performance figure. The abstract gives none of these. It names eight ImageNet-pre-trained architectures fine-tuned with three seeds, says "ConvNeXt-Tiny demonstrated the strongest overall performance", and calls the internal dataset "{MIDAS}". The PubMed abstract repeats its methods passage twice.

---

## Sources that could not be read

- Item 14 full text (Springer paywall).
- PubPeer (HTTP 403), for item 5(e).
- Mendeley Data file downloads (HTTP 403); only the public metadata and file listings were read.
- Kaggle web pages (browser check); the public Kaggle metadata and file-listing endpoints were read instead.
