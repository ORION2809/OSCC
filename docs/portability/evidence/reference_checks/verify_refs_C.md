# Reference check C: 19 citations checked against their primary sources

Checked on 21 December 2026. Every verdict below comes from text fetched that day from the paper itself (publisher page, PubMed Central full text, PubMed, arXiv/bioRxiv) or from the dataset's own repository record. Nothing is filled in from memory. Quotes are verbatim.

**Verdict labels.** CONFIRMED: the source says this (quote given). DIFFERS: the source says something else (quote given). COULD NOT CHECK: the source could not be read (reason given). NOT FOUND: no such item.

**Where I did arithmetic myself** it is marked "my arithmetic"; those numbers are not printed in the source in that form.

## Verdicts at a glance

| # | Item | Verdict |
|---|------|---------|
| 1 | Olsson 2022 | 44 of 179 errors CONFIRMED; "chosen for benign mimics" DIFFERS (108 benign mimics + 71 rare cancers) |
| 2 | Kanavati & Tsuneki 2021 | CONFIRMED; later published in *Cancers* |
| 3 | Iizuka 2020 | CONFIRMED (one three-class model per organ) |
| 4 | TRIPOD+AI 2024 | CONFIRMED (items 18c, 18d); an erratum exists |
| 5 | Peikert 2021 | Preregistration as Code CONFIRMED; the freeze is a Zenodo archive, not a bare commit (DIFFERS in mechanism) |
| 6 | Thakur 2026 | Exists; five hospitals and date CONFIRMED; "public commit beforehand" DIFFERS (commit was private until after the analyses) |
| 7 | GLOBOCAN | DOI 10.3322/caac.70090 is real: GLOBOCAN 2024. 452,205 / 194,108 CONFIRMED for 2024; 389,846 / 188,438 CONFIRMED for 2022 |
| 8 | Bates 2023 | CONFIRMED |
| 9 | Campanella 2019 | Drops of 3 and about 6 points CONFIRMED; "trained on 44,732" DIFFERS (that is the whole dataset) |
| 10 | NDB-UFES | Article CONFIRMED (237 images, 69 patients); the repository's current version (17 Dec 2026) now says 203 images |
| 11 | OCDC | CONFIRMED from the authors' paper; file listing shows only 7 slide name prefixes |
| 12 | TCGA HNSC 2015 | CONFIRMED |
| 13 | CPTAC HNSCC | CONFIRMED (paper and imaging DOI) |
| 14 | HISTAI | arXiv 2505.12120 CONFIRMED; "mixed" subset is not in the paper, only in the README and on Hugging Face |
| 15 | DOLCHID | CONFIRMED; associated paper in *Scientific Data*; images are microscope photographs, not whole slides |
| 16 | Gdańsk slides | DOIs and descriptions CONFIRMED from the DOI registry; licence and requested citation COULD NOT CHECK (site blocks automated reading) |
| 17 | Hankinson 2025 | Range 0.31 to 0.43 holds for three of four systems; the fourth was 0.17; abstract says 0.42 where the table says 0.43 |
| 18 | Zhu 2026 | CONFIRMED (abstract only) |
| 19 | Hiraoka 2026 | CONFIRMED, wording exact; said of all modalities, not pathology alone |

---

## 1. Olsson et al. 2022

**Olsson H, Kartasalo K, Mulliqi N, et al.** Estimating diagnostic uncertainty in artificial intelligence assisted pathology using conformal prediction. *Nature Communications* 2022;13:7761. Published 15 December 2022. DOI 10.1038/s41467-022-34945-8. PMID 36522311; PMCID PMC9755280.

Full author list (14, one a group): Henrik Olsson; Kimmo Kartasalo; Nita Mulliqi; Marco Capuccini; Pekka Ruusuvuori; Hemamali Samaratunga; Brett Delahunt; Cecilia Lindskog; Emiel A M Janssen; Anders Blilie; ISUP Prostate Imagebase Expert Panel; Lars Egevad; Ola Spjuth; Martin Eklund.

Read: Europe PMC full-text XML of PMC9755280; PubMed record.

- **Claim: the AI was wrong on 44 of 179 biopsies.** CONFIRMED. Results: "For Test set 6, the conformal predictor flagged 143 predictions (80%) for human intervention (i.e., uncertain multiple predictions) and committed 3 errors (2%). In contrast, the AI system without CP, providing diagnosis for all samples, committed 44 errors (25%) (Table 3)." Table 3, last column: "All cases, n = 179 ... 44 (25%)".
- **Claim: the 179 were chosen for rare benign mimics of cancer.** DIFFERS. The set mixes benign mimics and rare cancer subtypes. Methods: "we used a set of 179 biopsies containing rare prostate tissue morphologies. These tissue sections contain morphologies that are typically difficult to diagnose or grade for pathologists, such as benign mimics of prostate cancer and rare prostate cancer subtypes (adenosis [n = 36], basal cell hyperplasia [n = 21], clear cell cribriform hyperplasia [n = 3], prostatic atrophy [n = 37], posatrophic hyperplasia [n = 5], Cowperʼs glands [n = 6], cancer of atrophic type [n = 11], foamy gland cancer [n = 13], prostatic intraepithelial neoplasia (PIN-like) carcinoma [n = 3], pseudohyperplastic cancer [n = 41], small-cell cancer [n = 3])."
  - Table 3, row "AI point predictions for cancer detection, Error, n (%)": adenosis 16 (44%); basal cell hyperplasia 1 (5%); clear cell cribriform hyperplasia 0 (0); prostatic atrophy 9 (24%); post-atrophic hyperplasia 3 (60%); Cowper's glands 5 (83%); atrophy-like cancer 3 (27%); foamy 0 (0); PIN-like cancer 2 (67%); pseudohyperplastic 4 (10%); small-cell cancer 1 (33%); all cases 44 (25%).
  - My arithmetic from that row: benign mimics 34 errors in 108 biopsies (31%); rare cancer subtypes 10 errors in 71 (14%). If the manuscript wants the benign-mimic figure specifically, it is 34 of 108, and it should say it was summed from Table 3.
- **Claim: the paper is about estimating diagnostic uncertainty / flagging unreliable predictions.** CONFIRMED. Abstract: "We demonstrate the use of conformal prediction to detect unreliable predictions, using histopathological diagnosis and grading of prostate biopsies as example."

## 2. Kanavati & Tsuneki 2021

**Preprint: Kanavati F, Tsuneki M.** Breast invasive ductal carcinoma classification on whole slide images with weakly-supervised and transfer learning. bioRxiv 2021.07.06.451320, posted 7 July 2021. DOI 10.1101/2021.07.06.451320.

**Published version: Kanavati F, Tsuneki M.** Breast Invasive Ductal Carcinoma Classification on Whole Slide Images with Weakly-Supervised and Transfer Learning. *Cancers* 2021;13(21):5368. Published 26 October 2021. DOI 10.3390/cancers13215368. PMID 34771530; PMCID PMC8582388. (The bioRxiv record itself lists this DOI as the published version.) Cite the journal version.

Read: bioRxiv API record and JATS XML of the preprint; NCBI full-text XML of PMC8582388.

- **Claim: all ten false positives on a test set were fibroadenomas.** CONFIRMED, in both versions (quotes below are from the journal version; the preprint has the same two sentences, with "Tab. 3" for "Table 3"). Results: "Table 3 shows a confusion matrix breakdown by subtype for the false positives and true negatives using a probability threshold of 0.5. All 10 false positive WSIs were fibroadenomas." Discussion: "All of the false positive cases in the biopsy test set were fibroadenomas (see Table 3)."
  - Scope: the core needle biopsy test set (522 slides), one model ("TL model x10"), threshold 0.5. Table 3 of the journal version, transcribed: false-positives (10 WSIs): fibroadenoma 10 (100.0%). True-negatives (223 WSIs): fibroadenoma 121 (54.3%); mastopathy 67 (30.0%); normal 24 (10.8%); fibrosis 6 (2.7%); ductal hyperplasia 2 (0.9%); granulation tissue 2 (0.9%); fat necrosis 1 (0.4%).
  - So 10 of the 131 fibroadenomas in that test set were called cancer (my arithmetic: 7.6%); the other 121 were correctly negative.
  - Authors' explanation: "Fibroadenomas exhibit a wide range of morphology [38], and it could be that the variety was not fully represented in the training set, which only had 91 cases of fibroadenomas compared to the 131 in the test set."

## 3. Iizuka et al. 2020

**Iizuka O, Kanavati F, Kato K, Rambeau M, Arihiro K, Tsuneki M.** Deep Learning Models for Histopathological Classification of Gastric and Colonic Epithelial Tumours. *Scientific Reports* 2020;10:1504. Published 30 January 2020. DOI 10.1038/s41598-020-58467-9. PMID 32001752; PMCID PMC6992793.

Read: Europe PMC full-text XML of PMC6992793; PubMed record.

- **Claim: three classes, adenocarcinoma, adenoma (benign tumour) and non-neoplastic, with the benign tumour a class of its own.** CONFIRMED. Abstract: "The models were trained to classify WSI into adenocarcinoma, adenoma, and non-neoplastic." Introduction: "We then trained a CNN based on the inception-v3 architecture for each organ, using millions of tiles extracted from the WSIs, to classify a tile into one of three labels: adenocarcinoma, adenoma, and non-neoplastic."
  - Adenoma as benign: "Epithelial benign tumors (e.g., adenoma) and non-neoplastic lesions (e.g., gastritis and polyp) also occur from gastric mucosa."
  - What "non-neoplastic" holds: "Any regions that did not contain adenocarcinoma or adenoma were included under the non-neoplastic label, which consisted of inflammatory (e.g., gastritis, colitis) and hyperplastic (e.g., fundic gland polyp, colorectal polyp) lesions as well as normal."
  - Wording note: it is one three-class model per organ (a stomach model and a colon model), not a single model for both.

## 4. Collins et al. 2024 (TRIPOD+AI)

**Collins GS, Moons KGM, Dhiman P, et al.** TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ* 2024;385:e078378. Published 16 April 2024. DOI 10.1136/bmj-2023-078378. PMID 38626948; PMCID PMC11019967. 34 authors; last author Patricia Logullo.

Erratum listed by PubMed: *BMJ* 2024;385:q902 (18 April 2024), DOI 10.1136/bmj.q902. I did not read what it corrects.

Read: NCBI full-text XML of PMC11019967; PubMed record.

- **Claim: bibliographic details.** CONFIRMED as above.
- **Claim: it asks for registration information (register name and number).** CONFIRMED. Checklist item 18d, "Registration", applies to development and evaluation ("D;E"): "Provide registration information for the study, including register name and registration number, or state that the study was not registered".
- **Claim: it asks for the study protocol's availability.** CONFIRMED. Item 18c, "Protocol" ("D;E"): "Indicate where the study protocol can be accessed or state that a protocol was not prepared".
  - Context: "TRIPOD+AI includes a section on open science, covering issues such as funding declarations (item 18a), conflicts of interest (18b), protocol availability (18c), study registration (18d), data sharing (18e), and code sharing (18f)." The checklist has 27 items ("the expanded 27 item checklist").

## 5. Peikert, van Lissa & Brandmaier 2021

**Peikert A, van Lissa CJ, Brandmaier AM.** Reproducible Research in R: A Tutorial on How to Do the Same Thing More Than Once. *Psych* 2021;3(4):836–867. Published 9 December 2021. DOI 10.3390/psych3040053.

Read: the MDPI article page (citation metadata and full text).

- **Claim: proposes preregistration as code.** CONFIRMED. Abstract: "we present several applications including the preregistration of research plans with code (Preregistration as Code, PAC). PAC eschews all ambiguity of traditional preregistration and offers several more advantages." Body: "PAC involves preregistering the intended analysis code and the major part of the final scientific report as a dynamic document, including typical sections like introduction, methods, and results."
- **Claim: fixing an analysis plan in a version-controlled public repository.** DIFFERS in the mechanism. The paper recommends Git for version control, but the act that fixes the plan is an archived, uneditable copy, made through Zenodo from a public GitHub repository: "After researchers are satisfied with their draft preregistration, they should archive a time-stamped and uneditable version of the project that serves as the preregistration. zenodo.org [51] is a publicly funded service provider that archives digital artefacts for research and provides digital object identifiers (DOI) for these archives." and "Please note that you can only link public GitHub repositories to zenodo.org." and "you trigger the archival by creating a GitHub release." Summary sentence: "embed these into a manuscript that serves as a preregistration in an uneditable online repository."
  - So this paper supports "analysis plan as code, frozen as a time-stamped uneditable archive". It does not say a commit in a public repository is enough on its own.

## 6. Thakur 2026

**Thakur A.** Stain and shift monitoring in digital pathology AI: can a monitor tell when changes harm diagnostic accuracy? A pre-registered five-hospital study. arXiv:2612.08458v1 [cs.CV], submitted 5 December 2026 (only version). DOI 10.48550/arXiv.2612.08458. Author affiliation on the paper: Data Sciences, Harrisburg University of Science and Technology. 24 pages. Preprint; no journal reference.

Read: arXiv API record and abstract page; the PDF (all 24 pages, text extracted); the public GitHub repository record and the cited commit via the GitHub API.

- **Claim: it exists, title and author.** CONFIRMED as above. Single author, Abhishek Thakur.
- **Claim: posted 5 December 2026.** CONFIRMED. arXiv: "Submitted on 5 Dec 2026".
- **Claim: a five-hospital pathology study.** CONFIRMED, with a qualification: the five hospitals are those of a public dataset, not sites the author recruited. Abstract: "In a pre-registered study on CAMELYON17 (five hospitals; 11,763 tiles), with each hospital held out in turn, a ResNet-50 tumour classifier was trained under four stain-handling conditions, three times each (60 models)."
- **Claim: the analysis plan was fixed beforehand as a dated public repository commit.** DIFFERS in one respect that matters. The commit is dated before any test result, but it was made in a private repository; the public repository was created three days later, after the analyses had finished.
  - Section 4.1: "The analysis plan was committed as docs/analysis_plan.md (commit 927e44b) on 2 November 2026 at 11:50 EST, before any test-set result was computed. The study's public repository was created on 5 November 2026, three days after this commit, and carries it unchanged [43]"
  - The paper states the limit itself: "A commit's date, however, is written by the author's own computer, so the public repository cannot by itself show when the plan was written. The independent record is GitHub's server log of the push to the study's private working repository, which dates it to 16:50:23 UTC on 2 November 2026, the minute of the commit; it can be shown to editors on request."
  - Section 5.1: "All 60 training runs, the pre-registered analysis and the post-hoc analyses were completed between 2 and 4 November 2026."
  - "This study was not entered in a third-party registry (the confirmatory study was, Section 4.10)."
  - GitHub API, read today: repository `athakur569/stainrob-benchmark` created 2026-11-05T21:23:21Z; commit `927e44b386ae847d0e178c4be0169108c8c6bdaf` has author and committer date 2026-11-02T16:50:23Z, message "Pre-register the CAMELYON17 analysis plan (docs/analysis_plan.md)", and adds `docs/analysis_plan.md`. These match the paper.
  - arXiv comment field: "Analysis plan pre-registered as commit 927e44b of github.com/athakur569/stainrob-benchmark".
  - One loose end on the repository page: its one-line description still reads "Work in progress (PhD): label-free validity monitoring for computational pathology. CAMELYON17 data pipeline built, tested and frozen; experiments not yet run." That line has evidently not been updated since before the runs the paper reports; I note it only so nobody is surprised by it.
- **What exactly was pre-specified.** From Sections 4.8 and 4.9:
  - Three hypotheses. "H1, detect. Within each fold, across the 36 damage conditions, the stronger a monitor's signal, the larger the accuracy loss: a positive rank correlation with ΔG (Spearman ρ > 0, one-sided) for Tier 2 and Tier 1b." "H2, size of change is not harm." (monitor signals compared with colour difference and 1 − SSIM as rankers of accuracy loss). "H3, a falsifiable prediction written after the pilot." (the pixel-statistics monitor will over-react to stain). "Each hypothesis has stated conditions that would count against it."
  - A false-alarm check with a 5% budget: "The pre-registered check split each fold's training slides into halves".
  - A stopping rule for the real-hospital arm: "If in-hospital AUROC reaches 0.98 in the first fold scored, the real-hospital results are treated as uninformative about harm for every hypothesis".
  - Enforcement in code: "The training code refuses to score test data unless that file is committed unchanged, and each run records the commit it ran under."
  - Changes after the commit: "The plan was not edited. Seven deviations were recorded (Table 4), each dated, with its reason." Post-hoc analyses "were written down and committed before they ran, except the exploratory analysis in Section 5.5."
  - A dose-range pilot was run before the commit, on training-split data only.
- Other points a citing manuscript should know: the follow-on confirmatory study (TCGA breast) is the one registered with a third party ("registered on the Open Science Framework (osf.io/mz3ph) under embargo"). The paper declares that a large language model wrote the code, ran the analyses and drafted the manuscript under the author's direction.

## 7. GLOBOCAN: world and India figures for lip and oral cavity

**What DOI 10.3322/caac.70090 is.** A real paper, the newer release. **Sung H, Filho AM, Laversanne M, et al.** Global cancer statistics 2024: GLOBOCAN estimates of incidence and mortality worldwide for 34 cancers in 186 countries. *CA: A Cancer Journal for Clinicians* 2026;76(4):e70090. Published online 8 July 2026. DOI 10.3322/caac.70090. PMID 42417444; PMCID PMC13343830. Eight authors: Hyuna Sung; Adalberto M. Filho; Mathieu Laversanne; Jacques Ferlay; Rebecca L. Siegel; Isabelle Soerjomataram; Ahmedin Jemal; Freddie Bray.

**The earlier release.** **Bray F, Laversanne M, Sung H, et al.** Global cancer statistics 2022: GLOBOCAN estimates of incidence and mortality worldwide for 36 cancers in 185 countries. *CA: A Cancer Journal for Clinicians* 2024;74(3):229–263. Published online 4 April 2024. DOI 10.3322/caac.21834. PMID 38572751. Seven authors: Freddie Bray; Mathieu Laversanne; Hyuna Sung; Jacques Ferlay; Rebecca L. Siegel; Isabelle Soerjomataram; Ahmedin Jemal.

Read: Crossref and Europe PMC records for both DOIs; Europe PMC full-text XML of PMC13343830 (the 2024-estimates paper); IARC fact sheets (current PDFs, and for the 2022 release the Internet Archive's November 2024 copies of the same IARC PDFs). The Wiley page for the 2022 paper returned HTTP 403, so its Table 1 was not opened; the 2022 figures below are from IARC's own 2022 fact sheet.

- **Claim: 452,205 new cases and 194,108 deaths worldwide.** CONFIRMED, as GLOBOCAN 2024 estimates for the year 2024, cancers of the lip and oral cavity (ICD-10 C00–C06).
  - Sung et al., Table 1 ("New cases and deaths for 34 cancers and for all cancers combined in 2024"), row "Lip, oral cavity": incidence rank 14, 452,205 cases, 2.2% of all cases; mortality rank 15, 194,108 deaths, 2.0% of all deaths.
  - Table 2 by sex: males 319,340 cases; females 132,865 cases (sum 452,205).
  - Site definition: "lip, oral cavity (C00–C06)".
  - IARC fact sheet "Lip, oral cavity", footer "GLOBOCAN 2024 - 08.07.2026": cases 452 205, ASR (World) 4.5, rank 14; deaths 194 108, ASR (World) 1.9, rank 15.
- **Claim: GLOBOCAN 2022 gave 389,846 new cases and 188,438 deaths.** CONFIRMED from IARC's 2022 fact sheet "Lip, oral cavity", footer "Globocan 2022 (version 1.1) - 08.02.2024": cases 389 846, ASR 4.0, rank 16; deaths 188 438, ASR 1.9, rank 15. (Archived copy of 22 November 2024 of the IARC PDF.)
- **India, lip and oral cavity.** The fact sheet at the given URL is now the 2024 release (footer "GLOBOCAN 2024 - September, 2026"):
  - 2024: 205,878 new cases (rank 2, 13.2% of all cancers); 86,307 deaths (rank 3, 9.6%); 5-year prevalence 458,969. Males 159,734 cases (rank 1, 20.4%); females 46,144 (rank 3, 5.9%).
  - 2022 release, same URL as archived on 12 November 2024 (footer "Globocan 2022 (version 1.1) - 08.02.2024"): 143,759 new cases (rank 2, 10.2%); 79,979 deaths (rank 2, 8.7%); 5-year prevalence 370,106.
  - Sung et al. also say: "In India, lip and oral cavity cancer ranks second for incidence and third for mortality, reflecting one of the world's highest oral cancer burdens."
- **Which to cite.** Both are real. The current one is GLOBOCAN 2024 (Sung et al. 2026): 452,205 cases and 194,108 deaths worldwide, 205,878 and 86,307 in India. Do not pair the 2024 figures with the Bray 2024 citation, or the 2022 figures with the newer DOI. IARC's suggested website citation (printed on the fact sheets): "Ervik M, Laversanne M, Lam F, Colombet M, Ferlay J, Filho AM, Bray F (2026). Global Cancer Observatory: Cancer Today (2024 estimates, version 1.0). Lyon, France: International Agency for Research on Cancer. Available from: https://gco.iarc.who.int/today, accessed [DD Month YYYY]."

## 8. Bates et al. 2023

**Bates S, Candès E, Lei L, Romano Y, Sesia M.** Testing for outliers with conformal p-values. *The Annals of Statistics* 2023;51(1):149–178 (February 2023). DOI 10.1214/22-AOS2244. arXiv:2104.08279.

Read: Crossref record; arXiv record (journal reference field: "Ann. Statist. 51(1): 149-178 (February 2023)").

- **Claim: bibliographic details.** CONFIRMED.
- **Use in the manuscript (a threshold set from n known-normal samples has a known false-alarm rate on new normals).** Supported by the abstract, with one distinction the manuscript should keep. Abstract: "We propose a solution based on conformal inference, a general framework yielding p-values that are marginally valid but mutually dependent for different test points." and "We then introduce a new method to compute p-values that are valid conditionally on the training data and independent of each other for different test points". Also: "our techniques also yield a uniform confidence bound for the false positive rate of any outlier detection algorithm, as a function of the threshold applied to its raw statistics."
  - So the ordinary guarantee is marginal (on average over calibration sets); the guarantee for one fixed calibration set is the paper's second, conditional method. I read the abstract only, not the theorems.

## 9. Campanella et al. 2019

**Campanella G, Hanna MG, Geneslaw L, et al.** Clinical-grade computational pathology using weakly supervised deep learning on whole slide images. *Nature Medicine* 2019;25(8):1301–1309. Published online 15 July 2019. DOI 10.1038/s41591-019-0508-1. PMID 31308507; PMCID PMC7418463. Ten authors: Gabriele Campanella; Matthew G. Hanna; Luke Geneslaw; Allen Miraflor; Vitor Werneck Krauss Silva; Klaus J. Busam; Edi Brogi; Victor E. Reuter; David S. Klimstra; Thomas J. Fuchs.

Read: Crossref record; NCBI full-text XML of PMC7418463 (the author manuscript, NIHMS1609511).

- **Claim: trained on 44,732 slides.** DIFFERS. 44,732 is the whole dataset, including validation, test and external slides. Abstract: "We evaluated this framework at scale on a dataset of 44,732 whole slide images from 15,187 patients without any form of data curation." Methods: "Each dataset was randomly divided at the patient level in training (70%), validation (15%) and test (15%) sets." and, for the 12,727 outside prostate slides, "For prostate only, the external slides were not used during training, but only at test time". Safe wording: "a dataset of 44,732 slides from 15,187 patients".
  - Aside, my arithmetic: the three dataset sizes given in the text (24,859 prostate, 9,962 skin, 9,894 lymph node) add to 44,715, not 44,732. Quote the headline figure as the paper states it.
- **Claim: AUROC drop of about 3 points on another scanner.** CONFIRMED. "we scanned a substantial subset of the in-house prostate test set (1,274 out of 1,784) on a Philips IntelliSite Ultra Fast Scanner ... We observed a decrease in performance in terms of AUC of 3% points (Fig. 5a and Extended Data Fig. 5a)."
- **Claim: about 6 points on slides prepared at other institutions.** CONFIRMED. "we gathered a very large set consisting of over 12,000 prostate consultation slides submitted to the Memorial Sloan Kettering Cancer Center (MSK) from other institutions in the United States and abroad. ... We applied the MIL-RNN model trained at 20× to the large submitted slides dataset and observed a drop of about 6% points in terms of AUC (Fig. 5a and Extended Data Fig. 5a). Importantly, the decrease in performance was mostly seen in the specificity to the new test set, while sensitivity remained high." Figure 5 legend: "Performance in terms of AUC decreased by 3 and 6% for the Philips scanner and external slides, respectively."
  - Exact AUC values on those two sets: COULD NOT CHECK. They are only in Figure 5a and Extended Data Figure 5a, not in the text. The in-house prostate test AUC is given as 0.991 for the MIL-RNN model at 20×.
  - Two details worth keeping: the outside slides were "produced at their respective institutions but scanned on the whole slide scanners at MSK" (so that test varies slide preparation, not the scanner); and the authors add: "It should be noted that these slides are typically diagnostically challenging and are the basis for the requested expert pathologist review." My reading: the 6 points may therefore mix harder cases with laboratory differences, so do not attribute all of it to the laboratory.

## 10. NDB-UFES dataset

**Ribeiro-de-Assis MCF, Soares JP, de Lima LM, et al.** NDB-UFES: An oral cancer and leukoplakia dataset composed of histopathological images and patient data. *Data in Brief* 2023;48:109128. Published online 7 April 2023 (June 2023 volume). DOI 10.1016/j.dib.2023.109128. PMID 37122923; PMCID PMC10139872. Seven authors: Maria Clara Falcão Ribeiro-de-Assis; Júlia Pessini Soares; Leandro Muniz de Lima; Liliana Aparecida Pimenta de Barros; Tânia Regina Grão-Velloso; Renato A. Krohling; Danielle Resende Camisasca.

**Data record.** Mendeley Data, DOI 10.17632/bbmmm4wgr8 (current version 5, DOI 10.17632/bbmmm4wgr8.5, published 17 December 2026; version 4 published 16 March 2023). Licence CC BY 4.0. Contributors listed on the record: Maria Clara Falcão Ribeiro de Assis; Leandro Muniz de Lima; Liliana Aparecida Pimenta de Barros; Tânia Regina Velloso; Renato Krohling; Danielle Camisasca. Institution: Universidade Federal do Espirito Santo.

**Companion paper linked from the record.** de Lima LM, Ribeiro de Assis MCF, Soares JP, et al. Importance of complementary data to histopathological image analysis of oral leukoplakia and carcinoma using deep neural networks. *Intelligent Medicine* 2023;3(4):258–266. DOI 10.1016/j.imed.2023.01.004.

Read: NCBI full-text XML of PMC10139872; Mendeley Data public record (versions 5 and 4). The data files themselves were not opened (the file server answered with a bot check).

- **Claim: 237 images.** CONFIRMED in the article. "A total of 237 images were captured, 89 leukoplakia with dysplasia images, 57 leukoplakia without dysplasia images and 91 carcinoma images."
- **Claim: 69 patients.** CONFIRMED in the article. "In total, 137 patients were identified and data were collected from 69 patients so far (Fig. 1)." Also: "The amount of lesions included were 47 from leukoplakias and 30 from OSCC, totalizing 77 lesions."
- **Claim: classes OSCC, leukoplakia with dysplasia, leukoplakia without dysplasia.** CONFIRMED (same sentence as above).
- **Claim: image size 2048 × 1536.** CONFIRMED. "The images were saved in PNG format at 2048 × 1536 size pixels". Taken "with 10x and 40x objectives" on a "Leica DM500 Microscope ... and Leica ICC50 HD Microscope Camera".
- **Claim: authors and article number.** CONFIRMED as above (article 109128).
- **Material change in the repository, four days before this check.** The record's current text no longer says 237.
  - Version 4 (16 March 2023): "A total of 237 samples (image and metadata) were labeled in the 77 lesions of 69 patients of the dataset. Additionally, a total of 3763 histopathological image patches were relabeled."
  - Version 5 (17 December 2026): "A total of 203 histopathological images were labeled for the lesions of 69 patients of the dataset. Additionally, a total of 3111 histopathological image patches were relabeled." And: "This updated version of P-NDB-UFES redistributes the patches into new folds to avoid data leakage between them. In the first version, patches of the same NDB-UFES image were found in different folds for multiple images, and some patches came from images that were never released in NDB-UFES. This version keeps only the patches from images published in NDB-UFES (3,111 patches from 203 images) ... these images, together with the images of the same patient, were joined into 61 case groups."
  - Whether the image archive itself now holds 203 or 237 images: COULD NOT CHECK (files not opened). The manuscript should state which version it used and count the images in that download. The article's patch set was 3,763 patches of 512 × 512 pixels (1,930 with dysplasia, 1,126 carcinoma, 707 without dysplasia).

## 11. OCDC dataset

**Data record.** H&E-stained oral squamous cell carcinoma histological images dataset. Mendeley Data, Version 1, published 28 December 2022. DOI 10.17632/9bsc36jyrt.1. Licence CC BY 4.0. Institution: Universidade Federal de Uberlândia. Contributors in the record's order: Dalí Freire; Paulo Faria; Adriano Loyola; Sergio Cardoso; Bruno Travencolo; Marcelo do Nascimento. The authors cite it themselves as: "dos Santos, D.F.D., Loyola, A., Cardoso, S., de Faria, P.R., Travençolo, B.A.N., do Nascimento, M.Z.: H&E-stained oral squamous cell carcinoma histological images dataset. Mendeley Data V1 (2022). 10.17632/9bsc36jyrt.1".

**Associated papers.**
- The one that describes the dataset in detail: **dos Santos DFD, de Faria PR, Travençolo BAN, do Nascimento MZ.** Influence of Data Augmentation Strategies on the Segmentation of Oral Histological Images Using Fully Convolutional Neural Networks. *Journal of Digital Imaging* 2023;36(4):1608–1623. Published online 3 April 2023. DOI 10.1007/s10278-023-00814-z. PMID 37012446; PMCID PMC10406800.
- The one linked from the Mendeley record (the segmentation method, first use of these slides): **dos Santos DFD, de Faria PR, Travençolo BAN, do Nascimento MZ.** Automated detection of tumor regions from oral histological whole slide images using fully convolutional neural networks. *Biomedical Signal Processing and Control* 2021;69:102921. DOI 10.1016/j.bspc.2021.102921. (Bibliographic details from Crossref; text not read.)

Read: Mendeley Data public record; PubMed Central page of PMC10406800.

- **Claim: 1,020 patches of 640 × 640 pixels.** CONFIRMED. Mendeley description: "The OCDC dataset presents 1,020 histological images of size 640x640 pixels containing tumor regions fully annotated for segmentation purposes. All the histological images are digitized at 20x magnification." Paper: "A total of 1020 image-patches of size 640 × 640 pixels were randomly extracted from these 15 WSIs and the content of each image-patch was hand-annotated by a pathologist."
- **Claim: from 15 whole-slide images, Aperio AT2, 20×, 0.5025 microns per pixel.** CONFIRMED in the paper. "tissue samples obtained after surgical procedure in 15 OSCC-affected patients were digitized into 15 WSIs using the Slide Scanner Aperio AT2 (Leica Biosystems Imaging, Inc., Nussloch, Germany) coupled to a computer (Dell Precision T3600) at × 20 magnification and pixel-level resolution of 0.5025 μm × 0.5025 μm."
- **Claim: with tumour masks.** CONFIRMED. "The H&E-stained OCDC dataset is a public dataset that consists of tissue images and their corresponding tumor region annotation masks".
- **Claim: Federal University of Uberlândia.** CONFIRMED. "built using tissue specimens retrieved from the Department of Oral and Medical Pathology Services archives in the Federal University of Uberlândia between 2006 and 2013."
- **Year and version.** CONFIRMED: 2022, Version 1 (the only version).
- **Things a cross-laboratory manuscript should know.**
  - The authors' own split mixes patients: "the number of patients is low and image patches from the same patient were used in the training and test sets. The 15 WSI are from 15 different patients." Their split is 840 training and 180 test patches.
  - One annotator: "The OCDC dataset images were originally annotated by one specialist." (The Mendeley description says "labeled manually by a specialist and validated by a pathologist.")
  - Unresolved observation from the record's file listing (2,459 files, complete by byte count): the 1,020 mask files carry only seven distinct name prefixes (1009009, 1009010x1000902, 1009011, 1009014, 1009016x1000903, 1009017, 1009023; 150 patches each except 120 for 1009017). I could not tell whether these seven prefixes stand for the 15 slides in some grouped way or whether the public patches come from fewer slides; the description file in the deposit was not opened. Group by these prefixes, not by an assumed 15, when splitting.

## 12. TCGA head and neck 2015

**The Cancer Genome Atlas Network.** Comprehensive genomic characterization of head and neck squamous cell carcinomas. *Nature* 2015;517(7536):576–582. Published 28–29 January 2015 (Crossref gives 28 January, PubMed 29 January). DOI 10.1038/nature14129. PMID 25631445; PMCID PMC4311405.

Read: Crossref and PubMed records. CONFIRMED. The author is the group name only.

## 13. CPTAC head and neck 2021 and its imaging collection

**Huang C, Chen L, Savage SR, et al.; Clinical Proteomic Tumor Analysis Consortium.** Proteogenomic insights into the biology and treatment of HPV-negative head and neck squamous cell carcinoma. *Cancer Cell* 2021;39(3):361–379.e16. Published online 7 January 2021 (March 2021 issue). DOI 10.1016/j.ccell.2020.12.007. PMID 33417831; PMCID PMC7946781. Last named authors: Hui Zhang, Bing Zhang.

Read: Crossref and Europe PMC records.

- **Claim: bibliographic details.** CONFIRMED. The full page range is 361–379.e16.
- **Claim: imaging collection "CPTAC-HNSCC", DOI 10.7937/k9/tcia.2018.uw45nh81.** CONFIRMED (DOI registry record and the collection's own page). The archive's required citation, verbatim: "National Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC). (2018). The Clinical Proteomic Tumor Analysis Consortium Head and Neck Squamous Cell Carcinoma Collection (CPTAC-HNSCC) (Version 19) [dataset]. The Cancer Imaging Archive. https://doi.org/10.7937/k9/tcia.2018.uw45nh81"
  - It also asks for this sentence in publications: "Data used in this publication were generated by the National Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC)."
  - Collection page, read today: Version 19, updated 2025/02/26; 207 subjects overall. Tissue slide images: whole-slide images in SVS format, 112 subjects, 390 images, licence CC BY 4.0. Radiology images are under the NIH Controlled Data Access Policy.
  - The Imaging Data Commons portal lists the same collection, linked to the same DOI. Its table row reads: CPTAC-HNSCC; Original Collection; Public; Head and Neck Cancer; SM (slide microscopy); 112; Head-Neck.

## 14. HISTAI dataset

**Nechaev D, Pchelnikov A, Ivanova E.** HISTAI: An Open-Source, Large-Scale Whole Slide Image Dataset for Computational Pathology. arXiv:2505.12120v1 [eess.IV; cs.CV], submitted 17 May 2025 (only version). DOI 10.48550/arXiv.2505.12120. Preprint; no journal reference.

Read: arXiv API record and the paper's HTML full text; the GitHub README; Hugging Face public records (no login).

- **Claim: arXiv id and authors.** CONFIRMED: 2505.12120.
- **Claim: more than 60,000 slides.** CONFIRMED for the paper; the repository now states more. Paper abstract: "a large, multimodal, open-access WSI collection comprising over 60,000 slides from various tissue types." Paper Table 1 total: 60,110 slides, 26,142 cases, in eight subsets. GitHub README (last pushed 4 June 2025): "comprising over 112,000 slides"; "Total slides: 112,801", "Total cases: 47,279", in nine subsets.
- **Claim: licence CC BY-NC 4.0.** CONFIRMED for the dataset. README: "The HISTAI dataset is licensed under **CC BY-NC 4.0** and intended for research purposes only." Hugging Face tags: `license:cc-by-nc-4.0`. (The "CC BY 4.0" shown on arXiv is the licence of the paper text, not the data.)
- **Claim: hosted on Hugging Face under histai/HISTAI-\*.** CONFIRMED for the slide subsets, with two qualifications.
  - Access is gated. `histai/HISTAI-mixed`, `HISTAI-skin-b2` and `HISTAI-breast` are marked gated "manual". The repository card says: "We reserve the right not to approve the request if you don't support our efforts."
  - The metadata is not on Hugging Face. `histai/HISTAI-metadata` lists only `.gitattributes` and `README.md`, and its description begins: "UPD: due to Hugging Face storage limitations we can't upload the metadata file here, so feel free to download it from Google drive: https://drive.google.com/file/d/18mNh2yYO4nUIsGlwyrHRnzFWF27GT8mw/view?usp=sharing". I did not open the Google Drive file or any slide.
- **Claim: a "mixed" subset exists.** CONFIRMED in the README and on Hugging Face; it is NOT in the arXiv paper. README table: "HISTAI-mixed | 52,691 | 21,137" (slides, cases). The Hugging Face file listing for `histai/HISTAI-mixed` (created 2 June 2025) shows 52,691 `.tiff` files in 21,137 case folders, which matches. The paper's Table 1, posted two weeks earlier, lists only hematologic, gastrointestinal, breast, thorax, skin-b2, skin-b1, colorectal-b1 and colorectal-b2. So a manuscript using HISTAI-mixed must cite the repository as well as the paper, since the paper does not describe that subset.
- Useful for a cross-laboratory argument: "The majority of the slides were digitized using Leica Aperio GT450 and AT2 scanners, though some were scanned with Hamamatsu or 3DHISTECH systems. However we can't determine the exact model of the scanner for individual slides."

## 15. DOLCHID dataset

**Data record.** Dental Odontogenic Lesion CBCT and Histopathology Integrated Dataset for Benchmarking Deep Learning Algorithms. figshare (Springer Nature portal), Version 1, published 20 May 2026. DOI 10.6084/m9.figshare.30156622.v1. Licence CC BY 4.0. One file, DOLCHID.zip, 42.6 GB (not downloaded). Authors as listed on figshare: Jinman Kim; Zimo Huang; Tian Xia; Shengfu Huang; Lei Bi; Tianfu Wu; Bing Liu.

**Associated paper.** **Huang Z, Xia T, Wu T, et al.** Dental Odontogenic Lesion CBCT and Histopathology Integrated Dataset for Benchmarking Deep Learning Algorithms. *Scientific Data* 2026;13:758. Published 27 March 2026. DOI 10.1038/s41597-026-07112-7. Seven authors: Zimo Huang; Tian Xia; Tianfu Wu; Bing Liu; Shengfu Huang; Lei Bi; Jinman Kim. The article text is under CC BY-NC-ND 4.0; the dataset is CC BY 4.0.

Read: figshare API record; the article page on nature.com.

- **Claim: full title, authors, associated paper.** CONFIRMED as above. Note the author order differs between the figshare record (Kim first) and the paper (Huang first). The paper cites the data as "Huang, Z. et al. Dental Odontogenic Lesion CBCT and Histopathology Integrated Dataset. figshare. https://doi.org/10.6084/m9.figshare.30156622 (2026)."
- **Claim: Wuhan University.** CONFIRMED as the place of data collection. "CBCT scans in our dataset were obtained from the radiology department at the School & Hospital of Stomatology, Wuhan University, Hubei, China." and "sent for examination in the histopathology department of the School & Hospital of Stomatology, Wuhan University." First and last authors are at the University of Sydney.
- **Claim: H&E pictures of four odontogenic lesions paired with CBCT; 262 patients.** CONFIRMED. figshare description: "It comprises 262 patient cases ... including 44 dentigerous cysts, 54 radicular cysts, 92 odontogenic keratocysts, and 72 ameloblastomas".
- **Claim: licence CC BY 4.0.** CONFIRMED (figshare record: "CC BY", https://creativecommons.org/licenses/by/4.0/).
- **Nature of the histology images.** One microscope photograph per case, not a whole-slide scan: "the slides were digitised using a light microscope (Olympus, Tokyo, Japan) at either 40× or 100× magnification. The digital pathological images were saved in JPG format". (The paper also says "the H&E-stained images were originally in PNG format"; files are named like `AME_1_HIST_Image.png`.) Region of interest outlined by two pathologists. Ethics approval: School & Hospital of Stomatology, Wuhan University (2020-B22).
- **What the classes are.** Three cysts and one tumour; there is no carcinoma class. "(1) Dentigerous Cyst (DC), (2) Radicular Cyst (RC), (3) Odontogenic Keratocyst (KCOT) for cysts, and (4) ameloblastoma (AME) for tumours." The paper does not label each class benign or malignant; its only statement is "Most odontogenic lesions are benign, although some may exhibit locally aggressive and destructive behaviour". If the manuscript calls all four "benign", it needs a pathology reference for that, not this paper.

## 16. Medical University of Gdańsk digital slides (Bridge of Knowledge)

**What could be read.** The catalogue site mostwiedzy.pl answers automated requests with a bot check ("Protected by Anubis"), both by direct request and through the web-reading tool. An archived copy of one catalogue page exists at the Internet Archive (17 March 2025), but the permission system for this session refused that fetch ("Unauthorized Access"), and I did not try another route. So everything below comes from the DOI registry (DataCite), where the catalogue itself deposits each record's title, creator, publisher, year and description. No slide download was requested.

**How a slide is recorded (two examples from the DOI registry; wording verbatim, but the registry runs the fields together without spaces, so I have put the breaks back).**
- DOI 10.34808/bvtv-m317. Title: "Squamous cell carcinoma, NOS - Male, 75 - Tissue image [10110730048212421]". Creator: "Gdański Uniwersytet Medyczny". Publisher: "Gdańsk University of Technology". Year 2021. Description: "This is the histopathological image of OTHER AND ILL-DEFINED SITES IN LIP, ORAL CAVITY AND PHARYNX tissue sample obtained in Medical University Gdańsk and deposited in ZMDL-GUMED. The sample image was taken using: Pannoramic 250 3DHistech slide scanner (20x magnification) and saved to DICOM format. ... Diagnosis: Classification: ICD-O_3.2 Classification code: SQUAMOUS CELL NEOPLASMS Diagnosis: Squamous cell carcinoma, NOS Result of the histopathological examination: Squamous cell carcinoma with focal keratinization. Sample: Material: FFPE Collecting method: Surgical biopsy Topography: LIP, ORAL CAVITY AND PHARYNX Organ: OTHER AND ILL-DEFINED SITES IN LIP, ORAL CAVITY AND PHARYNX Tissue: Pharynx, NOS Type of staining: positive/HE ... Organization: Source: Medical University Gdańsk" (Note the tissue: this one is pharynx, although it sits under the lip, oral cavity and pharynx heading.)
- DOI 10.34808/3c3y-f164. Title: "Uterus, unspecified - Female, 44 - Tissue image [413073001884421]". Year 2022. Description includes "Classification: ICD-10_10-20 Classification code: Chapter II - Neoplasms Diagnosis: Uterus, unspecified".

- **Claim: slides are published as individual datasets with DOIs.** CONFIRMED. The registry holds 22,633 records naming the creator "Gdański Uniwersytet Medyczny", and the same number say "deposited in ZMDL-GUMED" in the description. DOI prefix 10.34808; the records sampled are of type Dataset; publication years 2021 (8,249) and 2022 (14,384). 22,309 are titled "Tissue image" and the other 324 "Cell image".
- **Claim: ICD-O diagnosis in the description.** CONFIRMED in part. Two classification schemes are in use. In the 13 records I sampled, those with a tumour morphology diagnosis (squamous cell carcinoma, squamous cell papilloma, granular cell tumor, lymphoma) carry "Classification: ICD-O_3.2" with the morphology group and term; the others (chronic pharyngitis, radicular cyst, chronic tonsillitis, and the uterus record above, which is filed under ICD-10 "Chapter II - Neoplasms") carry "Classification: ICD-10_10-20" with an ICD-10 chapter and diagnosis. Each also has a free-text "Result of the histopathological examination". So read the Classification field on every record; ICD-O is not used throughout, and an ICD-10 record can still be a neoplasm.
- **Claim: licence CC BY-NC-SA 4.0 (or similar).** COULD NOT CHECK. The registry records carry no licence field for this series, and the catalogue pages could not be read. The only indication is a search-engine summary of the pages, which reports "Creative Commons: by-nc-sa 4.0"; that is not a reading of the source. A person should open one record in a browser and copy the licence line before the manuscript states it.
- **Claim: name of the collection/project.** CONFIRMED in part. The deposits name the collection "ZMDL-GUMED". What the letters stand for, and the "Department of Pathomorphology", appear nowhere in the registry text (it says only "Source: Medical University Gdańsk"): COULD NOT CHECK. A descriptive book chapter is registered: Skokowski J, Bolcewicz M, et al. "The Digital Tissue and Cell Atlas and the Virtual Microscope" (2022), book chapter, publisher Gdańsk University of Technology, DOI 10.34808/x55q-sz53_dyr_roz3 (a second registration, 10.34808/x55q-sz53_dyr_roz3_ok, exists). Its text could not be read, and the two registry records disagree on two author names (Kamila Kreft or Kamila Jendernalik; Thierry van de Wetering or Thierry Vanelslander), so do not cite it until someone has opened the chapter. A search-engine summary says it describes about twenty thousand images made under the "Bridge of Data" project and a CC BY-SA licence, which would conflict with the per-record licence above; both statements are unverified.
- **Claim: how it asks to be cited.** COULD NOT CHECK (any "cite as" text is on the unread page). What the registry supports, per slide: Gdański Uniwersytet Medyczny (year). Title [dataset]. Gdańsk University of Technology. https://doi.org/10.34808/...
- **Scanners, from registry text search (counts are full-text search hits, a guide only).** Pannoramic 250 3DHistech 19,620; Pannoramic 1000 1,889; Olympus VS200 1,124 (these sum to 22,633). "20x magnification" 22,618; "40x magnification" 15. All say "saved to DICOM format". The collection therefore spans three scanner models from one institution.
- **Oral and nearby records.** They exist, carcinomas and other tumours both. Four read in full:
  - 10.34808/8w3x-yz87, "Verrucous squamous cell carcinoma - Unknown, 36 - Tissue image [3300730069411451]": "Tissue: Dorsal surface tongue, NOS"; "Type of staining: positive/IHC"; "Antibody: Epstein-Barr Virus".
  - 10.34808/fkr7-j123, "Granular cell tumor, NOS - Female, 24 - Tissue image [5060730006989201]": "Tissue: Tongue, NOS"; "Type of staining: positive/IHC"; "Antibody: s100".
  - 10.34808/e6ms-6e75, "Squamous cell papilloma, NOS - Male, 32 - Tissue image [8160730027018391]": "Tissue: Pharynx, NOS"; "Type of staining: positive/HE".
  - 10.34808/bvtv-m317 (the carcinoma quoted above): "Tissue: Pharynx, NOS".
  - What this shows: the topography heading groups lip, oral cavity and pharynx together, so oral cavity slides must be picked out by the "Organ" and "Tissue" fields; and some records are immunohistochemistry, not H&E (two of these four), so "Type of staining" must be checked too.
  - The descriptions give the ICD-O term but not the words benign or malignant, nor the behaviour digit. Sorting tumours into benign and malignant is therefore the manuscript's own step and needs its own stated rule.
  - A reliable count of oral cavity slides could not be made from the registry search (the run-together description text defeats phrase search).

## 17. Hankinson et al. 2025

**Hankinson P, Clark M, Walsh H, Khurram SA.** A head-to-head comparison of four grading systems for oral epithelial dysplasia. *Histopathology* 2025;86(6):933–941. Published online 17 December 2024 (May 2025 issue). DOI 10.1111/his.15400. PMID 39688116; PMCID PMC11964578.

Read: Crossref record; NCBI full-text XML of PMC11964578.

- **Claim: three pathologists agreed at only kappa 0.31 to 0.43 on oral epithelial dysplasia grading systems.** DIFFERS in part. Four systems were tested; three fall in that range and the fourth is lower.
  - Table 2 ("Interobserver agreement analysis of three independent graders. Light's kappa coefficients are given for each grading system with 95% confidence intervals"), all cases: WHO 0.43 (0.34–0.52); Binary 0.31 (0.21–0.40); Two-point 0.17 (0.09–0.24); Six-point 0.41 (0.32–0.52).
  - Results text: "The WHO system and six-point model had the greatest interobserver agreement, with kappa coefficients of 0.43 [95% confidence interval (CI) = 0.34–0.52] and 0.41 (95% CI = 0.32–0.52), respectively. The binary system had lower agreement at 0.31 (95% CI = 0.21–0.40) ... The two-point model had a significantly lower kappa coefficient than WHO or six-point grading at 0.17 (95% CI = 0.09–0.24)."
  - The paper is inconsistent with itself on the WHO value: the abstract says "The WHO, binary, two- and six-point systems had kappa coefficients of 0.42, 0.31, 0.17 and 0.41, respectively", the Results and Table 2 say 0.43.
  - Accurate wording: "Light's kappa among three pathologists was 0.43 for WHO grading, 0.31 for binary grading, 0.41 for a six-point model and 0.17 for a two-point model (Table 2)". If only the WHO standard is cited: 0.43 (95% CI 0.34–0.52), noting the abstract gives 0.42.
  - Setting: 142 biopsy specimens from a retrospective cohort of 137 patients; "Unweighted Light's kappa coefficient"; the three graders were "Two consultant oral and maxillofacial pathologists ... and one senior registrar in oral and maxillofacial pathology" in one specialist department. Full agreement on WHO grade "was seen in 45% of the cases in the first instance".

## 18. Zhu et al. 2026

**Zhu HT, Chen PC, Wang RM, Zeng YY, Leng CY, Li ZJ.** Accuracy of image-based deep learning in oral squamous cell carcinoma diagnosis: a systematic review and meta-analysis. *Journal of Evidence-Based Dental Practice* 2026;26(3):102313 (September 2026 issue; first published online 13 June 2026). DOI 10.1016/j.jebdp.2026.102313. PMID 42556899. (The publisher prints the title in capitals.)

Read: Crossref record; PubMed abstract via Europe PMC. Not open access; the full text was not read.

- **Claim: published models for OSCC histopathology pool to sensitivity 98% and specificity 97%.** CONFIRMED from the abstract. "DL was developed based on histopathological images in 31 studies, which had a pooled sensitivity of 0.98 (95% CI 0.97-0.98) and a specificity of 0.97 (95% CI 0.96-0.98), with an AUC of 0.99 (95% CI 0.50-1.00)."
  - This is the binary-classification subgroup ("For binary classification, DL demonstrated strong performance."). 52 studies in the review overall; searches "up to June 3, 2025"; risk of bias by QUADAS-2.
  - The interval on the pooled AUC is printed as 0.50–1.00.
  - Anything about how many of the 31 studies had external validation: COULD NOT CHECK (not in the abstract).

## 19. Hiraoka et al. 2026

**Hiraoka S, Kawamura K, Akiyama R, Itakura Y, Tanaka S, Uzawa N.** Artificial intelligence for diagnosis and triage in oral cancer: a clinician-centered narrative review. *International Journal of Clinical Oncology* 2026;31(5):794–803. Published online 12 March 2026 (May 2026 issue). DOI 10.1007/s10147-026-03002-5. PMID 41817640; PMCID PMC13102810.

Read: Crossref record; Europe PMC full-text XML of PMC13102810.

- **Claim: a review saying external validation "remains the exception" in oral cancer AI.** CONFIRMED, exact wording. Discussion: "Three patterns recur. First, external validation remains the exception; when present, performance typically drops relative to internal testing, as shown across clinical photographs, digital pathology, and radiology [9, 19, 33]."
  - Scope: the sentence is about oral cancer AI across all modalities, not histopathology alone.
  - The same review is more favourable about pathology one paragraph later, and a careful citation should not hide that: "clinical photographs and digital pathology show emerging strength for external validation, whereas prospective designs and clinical impact endpoints remain scarce across all modalities". On pathology specifically: "A 2025 study reported external validation for an OED transformation model, a critical milestone".
  - It is a narrative review, not a systematic one: "Because this is a narrative review, we did not aim for exhaustive coverage"; it covers "peer-reviewed PubMed-indexed English-language studies up to October 2025" and excludes preprints.

---

## Not found, or materially different from the claims as given

- Nothing was NOT FOUND. All 19 items exist.
- **Item 1.** The 179 biopsies are not all benign mimics: 108 benign mimics and 71 rare cancer subtypes. Errors on benign mimics were 34 of 108 (summed from Table 3).
- **Item 5.** The freeze the paper recommends is a time-stamped, uneditable Zenodo archive made from a public GitHub repository, not a commit alone.
- **Item 6.** The pre-registration commit was made in a private repository; the public repository was created three days later, after the analyses were complete, and the study was not in a third-party registry. The author says so in the paper.
- **Item 7.** Two GLOBOCAN releases exist. 452,205 / 194,108 belong to GLOBOCAN 2024 (Sung et al. 2026, DOI 10.3322/caac.70090); 389,846 / 188,438 belong to GLOBOCAN 2022 (Bray et al. 2024). India: 205,878 / 86,307 (2024) against 143,759 / 79,979 (2022).
- **Item 9.** 44,732 slides is the whole dataset, not the training set. Exact AUCs behind the "3" and "about 6" point drops are only in a figure.
- **Item 10.** The repository's version 5 (17 December 2026) describes 203 images and 3,111 patches, where the article and version 4 say 237 and 3,763.
- **Item 11.** The public file listing shows seven slide name prefixes, against 15 slides in the paper; unresolved.
- **Item 14.** The paper describes 60,110 slides in eight subsets; the "mixed" subset (52,691 slides) is only in the README and on Hugging Face. Access is gated, and the metadata file is on Google Drive, not Hugging Face.
- **Item 15.** The histology is one microscope photograph per case, not whole-slide images.
- **Item 16.** Licence, the collection's full name, the department and the requested citation could not be verified; the site refuses automated reading. Classification is ICD-O 3.2 on some records and ICD-10 on others.
- **Item 17.** Four systems, not one range: 0.43, 0.31, 0.41 and 0.17. Abstract and table disagree on the WHO value (0.42 against 0.43).
- **Item 19.** The quoted sentence covers all modalities; the same review calls pathology's external validation "emerging".
