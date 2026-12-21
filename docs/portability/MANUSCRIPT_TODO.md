# Before the manuscript can be submitted

[`MANUSCRIPT.md`](MANUSCRIPT.md) is a complete first draft of the science. This page lists what it still needs, in the
order that matters. Items 1 to 3 can only be done by the authors.

## 1. Decisions that are the authors' to take

| Decision | Why it matters | Options |
|---|---|---|
| **The statement about the overlapping test set** (section 3.1 of the draft names a published paper) | It says a published external test set lies inside its training set. The evidence is file names, sizes and checksums of two public archives (`evidence/lineage_oscc_normal_vs_rahman_archives.json`). A named claim about other authors' work should not first reach them through a journal | (a) Write to the authors with the evidence and wait for their answer before submitting; (b) submit with the statement and inform them the same day; (c) describe the overlap in the public archive without naming the paper. The literature check recommends (a), followed by a letter to that journal |
| **A preprint** | Three of the findings (the camera link in ORCHID, the overlap, the scale repair) can be rediscovered by groups already auditing these collections; a dated preprint fixes priority | Post on medRxiv or arXiv at submission, earlier, or not at all |
| **The journal** | Decides length, format and the reporting checklist | See section 1b: with no fee, Artificial Intelligence in Medicine, IEEE JBHI or Computers in Biology and Medicine for the AI readership; Oral Oncology or JCO Clinical Cancer Informatics for the clinical one once the pathologist is a co-author; Journal of Imaging Informatics in Medicine as the closest in content |
| **Registering future test plans** | "Pre-specified with a publicly dated record" is honest but weaker than a registry entry | Lodge the HISTAI plan (`CONFIRMATION.md` 14 and 16) with OSF before its slides are opened |

## 1b. Journals: what was checked on 21 December

The authors' conditions: a journal that welcomes AI in medicine, a recognised name, and no large fee. Checked on
the publishers' own price lists and policy pages where they could be read; the notes, with what could not be read,
are in [`evidence/reference_checks/journal_shortlist.md`](evidence/reference_checks/journal_shortlist.md). Impact
factors are as the journal or publisher shows them.

| Journal | Impact factor | Cost to the authors | What the check found |
|---|---|---|---|
| Artificial Intelligence in Medicine (Elsevier) | 7.8 | None on the subscription route (open access $3,440) | Fits if the work is framed as AI methodology |
| IEEE Journal of Biomedical and Health Informatics | about 7 | None up to 8 pages; page charges beyond; limit 14 pages | States that public datasets are acceptable; AI tools, code included, disclosed in the acknowledgments |
| Computers in Biology and Medicine (Elsevier) | 6.3 | None on the subscription route (open access $3,080) | Broad scope; good fit |
| Medical Image Analysis (Elsevier) | 14 | None on the subscription route (open access $4,570) | The method has to be the contribution; the audit part fits less well |
| Oral Oncology (Elsevier) | 4 | None on the subscription route (open access $4,500) | Disease fits; a clinical journal |
| JCO Clinical Cancer Informatics (ASCO) | 2.8 (2024) on the one page read | None on the standard route (from search text only) | 3,000 words; asks for "clinically relevant research" |
| Journal of Imaging Informatics in Medicine (Springer) | 3.1 | None on the subscription route (open access $4,890) | Closest in content: three related papers between October and December 2026 (references 32 to 34 of the draft) |
| Journal of Dental Research | 6.6 | $40 per printed page | 3,200 words and five figures or tables |
| MELBA | none | $10 to submit, nothing to publish | Its policy allows AI tools only for polishing text or drafting bullet points: not suitable for this draft as it stands |
| npj Digital Medicine; npj Precision Oncology; Communications Medicine; Scientific Reports; Patterns; PLOS Digital Health | 18.0; 9.9; 7.4; 4.9; 10.8; not shown | Open access only: $4,290 to $4,590; $4,290 to $4,590; $3,890 to $4,090; $2,850 to $2,950; $4,900; not found | Out on cost. Springer Nature's automatic discount does not cover India. Patterns may charge a fifth of its fee to authors from lower-middle-income countries (seen in search text only: worth one direct check) |

Preprints: allowed by Elsevier, Springer Nature, IEEE and Wiley as publishers; not confirmed for the society-owned
journals (Modern Pathology, Laboratory Investigation, Journal of Pathology Informatics).

**The limit that matters most: how much AI assistance a journal accepts.** Every journal read allows AI tools if
their use is disclosed, but not to the same extent. Elsevier rules out "generating sections of a manuscript without
genuine intellectual contribution from the author"; Springer Nature forbids AI "writing results or discussion
independently" and permits drafting from the authors' input; Sage lists a submission generated "using a series of
prompts" as inappropriate; MELBA allows polishing only; IEEE asks for disclosure, code included; PLOS Digital
Health says that disclosure does not affect its decision. This draft, its analysis and its code were produced by an
AI assistant from the authors' questions and direction. To meet these policies the authors have to make the paper
theirs: check each analysis and statement, rewrite what they would put differently, add their own interpretation
(the pathologist's reading and clinical judgement above all), and be able to defend every choice. The disclosure
must describe the real extent of the assistance. Read the chosen journal's own guide before submitting: individual
journals can be stricter than their publisher.

## 1a. A pathologist co-author (offered on 21 December)

An oral pathologist with a record in oral oncology pathology is available as co-author. What she is asked to do
is in [`FOR_THE_PATHOLOGIST.md`](FOR_THE_PATHOLOGIST.md) (as a PDF: `for_the_pathologist.pdf`; the draft as a
PDF: `MANUSCRIPT.pdf`): three blinded reading sheets, a check of how the diagnoses were grouped, and a critical
reading of the draft. Send her the three sheets (`rahman_review.pdf` and `orchid_review.pdf` in this folder;
`gumed_tile_review.pdf`, which is not on GitHub because its pictures are the Gdańsk catalogue's: it is in
`work/portability/out/` on the original computer and `python tools/portability/gumed_tile_sheet.py` rebuilds it) and
the three `*_review_answers.csv` files, **not** the `*_review_key.csv` files. When her answers are back,
`python tools/portability/score_review.py` turns them into a result (what it computes was written down before any
sheet was read) for section 3 of the draft, and the sentence in the Limits that no pathologist has reviewed the
disputed pictures goes. Ask her as well whether her institution has an agreement that covers open-access fees, and which journal
she would choose.

## 2. What only the authors can supply

- Authors, affiliations, contributions, funding, competing interests.
- An ethics statement. The study uses only public, de-identified collections; many journals still ask for a
  statement or an exemption.
- The statement on the use of AI tools, in the journal's wording. The analysis code, figures and draft were prepared
  with an AI coding assistant; the authors must check them and take responsibility.
- Licences: UNI and several collections are for non-commercial use (UNI; the Gdańsk slides, CC BY-NC-SA 4.0;
  HISTAI, CC BY-NC 4.0). Check each collection's terms on redistribution of derived features before the repository
  is cited as the data source.

## 3. Science still open

| Item | State | What it needs |
|---|---|---|
| Confirmation on HISTAI | Plan, reader and scoring script are fixed and rehearsed; the slides (`histai/HISTAI-mixed`) had not been approved on 21 December | The owners' approval; then three commands (`RESUME.md`, section 9). Section 3.11 of the draft is a placeholder until then |
| A pathologist's reading of the disputed pictures | Two blinded sheets are ready (`rahman_review.pdf`, `orchid_review.pdf`) | A pathologist; answers into the `*_review_answers.csv` files |
| Whole slides | Failed by slide on Gdańsk. The study of more tiles per slide was run on 21 December under its rule: 64 tiles and the highest tile lift the three Gdańsk results to 0.94 to 0.96 by slide (section 3.5 of the draft). Chosen on those slides, so development | HISTAI, where the same setting is applied once (already in its plan and scoring script) |
| Comparison with published label-free adaptation methods | Done on 21 December with published settings (section 3.6, Table S15): none ahead of the method; T3A level with it in each condition with a different setting | A reviewer may ask for tuned settings or an adapted encoder: neither is possible without target labels or more compute, and the draft says so |
| The anchored self-teaching step and the revised second classifier | Development only | HISTAI, or another untouched collection |
| A further encoder without adjustment | Not done (the literature check suggests it as a comparison) | Access to a third encoder and a re-run of `ablation.py` |
| A consecutive series from a working laboratory, read by pathologists | None | The authors' own or a partner's laboratory |

## 4. References

Checked on 21 December 2026 by three automated readers, each against the paper's own page; their notes, with the
quotations, are in [`evidence/reference_checks/`](evidence/reference_checks/). Every reference exists. The authors should
still open each one once.

| No. | Reference | What the check found |
|---|---|---|
| 1 | Sung et al. 2026 (GLOBOCAN 2024) | Confirmed: 452,205 cases and 194,108 deaths, lip and oral cavity, for 2024. The 2022 release (Bray et al. 2024) gave 389,846 and 188,438: do not mix the two |
| 2 | Hua & Zhou 2026 | Confirmed: AUROC 95.2 and 94.5 on source validation, 58.0 and 50.2 on ORCHID's test split; the sentence on scale is in its abstract; 1,208 distinct files and 28 pictures under both labels |
| 3 | Sumon et al. 2026 | Numbers confirmed (0.947 to 0.993 inside, 0.344 to 0.721 held out). They are nine configurations of eight encoders, two of them pathology models, and the paper does not name its held-out oral collection. The fall from 0.911 to 0.569 at 1% tumour is on lymph-node patches, as the draft now says |
| 4 | Ren et al. 2026 | Confirmed: 85.67% against 98.04%; the outside set is 500 pictures from the authors' own hospital |
| 5 | Cui et al. 2026 | Confirmed: 0.7095 before and 0.9344 after batch-norm parameters were tuned on 400 target pictures; the outside set is the Uberlândia collection (OCDC) |
| 6 | Nogueira & Gomes 2026 | Confirmed. Their wording is "appears to be"; the Kaggle copy they examined is another upload whose file listing equals the one named by reference 24 |
| 7 to 9 | Howard 2021; Parisi 2014; Waytowich 2016 | Confirmed |
| 10 | Wu 2017 | Differs from the earlier literature check: the method asks the new subject for labels (five per round) and makes pseudo-labels for source subjects. The draft cites it only for what holds |
| 11 | Rahman et al. 2020 | Confirmed: 1,224 pictures, 230 patients, Leica DM 750 with ICC50 HD camera, labels from pathology reports |
| 12 | Chaudhary et al. 2024 (ORCHID) | Confirmed. The published paper names one imaging system, the preprint two; neither says which classes were photographed on which |
| 13 | TCGA Network 2015 | Confirmed. TCGA asks for an acknowledgement sentence in publications that use its data |
| 14 | Ribeiro-de-Assis et al. 2023 (NDB-UFES) | Confirmed for the article (237 pictures, 69 patients). The data record's version 5 of 17 December 2026 lists 203 pictures; this study used the 237-picture version |
| 15 | dos Santos et al. 2022 (OCDC) | Confirmed: 1,020 patches, 15 slides, 0.5025 µm per pixel. Unresolved: the public files carry only seven slide name prefixes, which is the unit this study resampled |
| 16 | Bahaa 2026 (Alexandria) | Confirmed. The paper says 1,714 pictures of 115 cases; the repository lists 1,778 files; the paper does not explain the gap |
| 17 | Huang et al. 2021 and the CPTAC-HNSCC collection | Confirmed. The archive asks for this sentence: "Data used in this publication were generated by the National Cancer Institute Clinical Proteomic Tumor Analysis Consortium (CPTAC)." |
| 18 | Hammad et al. 2026 (SinaiU-OMP) | Confirmed: 300 pictures, one per case. The paper says CC BY-NC 4.0, the data record CC BY 4.0 |
| 19 | Gdańsk slides | The records exist in the DOI registry (creator, "deposited in ZMDL-GUMED"). **Not confirmed: the licence (recorded on 19 December as CC BY-NC-SA 4.0) and how the collection asks to be cited.** The catalogue now answers automated readers with a bot check: open one record in a browser |
| 20, 21 | Huang Z et al. 2026 (DOLCHID); Guan et al. 2026 (Multi-OSCC) | Confirmed |
| 22 | Chen et al. 2024 (UNI) | Confirmed, including that TCGA and CPTAC were purposely left out of its training set |
| 23 | Filiot et al. 2024 (Phikon-v2) | Confirmed, including that its training set holds TCGA (29,502 slides) and CPTAC (6,193 slides). A preprint; no journal version found |
| 24 | Yan, Sun and Wang 2026 | Confirmed: 5,192 training pictures, 0.9992 on 528 pictures, both archives named in the paper. The checker reproduced the overlap from the public file listings (names and sizes). No correction or comment found; PubPeer could not be opened |
| 25 | Nechaev et al. 2025 (HISTAI) | Confirmed for the paper (60,110 slides). The subset this study plans to use, "mixed", is described in the project's repository, not in the paper |
| 26 | Olsson et al. 2022 | Confirmed: 44 errors on 179 biopsies, of which 108 were benign mimics and 71 rare cancer subtypes |
| 27 to 30 | Kanavati & Tsuneki 2021; Arazo 2020; Lipton 2018; Jaffe et al. 2016 | Confirmed (27 is cited in its journal version; 30 is the five-author AISTATS paper) |

## 4a. Form (state on 21 December)

The draft is now in journal form: standard terms, a structured abstract of about 300 words, a main text of about
6,100 words without tables (5,000 before the additions of the afternoon of 21 December), an abstract of about 320
words, 40 references, six figures (numbered in order of first mention), four tables, and a supplement ([`SUPPLEMENT.md`](SUPPLEMENT.md): formal
methods, all settings and software versions, the dated record of what was fixed before each test, eighteen
supplementary tables, the completed TRIPOD+AI checklist). Edit the sources, not the
built files: `MANUSCRIPT.src.md`, `SUPPLEMENT.src.md` and `references.json`, then run
`python tools/portability/build_manuscript.py`, which numbers the references and writes `MANUSCRIPT.md`,
`SUPPLEMENT.md` and both PDFs (the PDFs leave out the `[N..]` tags).

Still to do for form:

- Fit the chosen journal's limits. Several journals allow 3,000 to 3,500 words and abstracts of 250 to 300; sections
  3.1 (detail of the three artefacts), 3.5 (second paragraph), 3.9 (second paragraph), 3.10 and 3.11 are the first
  candidates to move into the supplement.
- Transfer the TRIPOD+AI table (supplement, S3) into the journal's official form with page numbers.
- The two supplementary references were checked against their DOI registry records on 21 December. S2 (PLIP)
  agrees in every field. S1 (Reinhard et al.) agrees except that the record gives issue 4 where the draft had 5
  (now 4) and spells the second author "Adhikhmin"; the draft keeps "Ashikhmin". Look at the article's first
  page once for the issue number and the spelling.
- A participant flow diagram (TRIPOD+AI item 20a) is not drawn; Table 1 and section 2.2 give the counts.
- Age and sex are now reported for TCGA, CPTAC and the Gdańsk catalogue, with the method's AUROC by sex and by
  age group (supplement S2.11, Tables S12 and S13; `tools/portability/subgroups.py`). In the Gdańsk catalogue the
  value for women is lower (0.852 by case against 0.978 for men) on seven carcinoma cases: the pathologist
  co-author should say whether anything in those cases explains it. NDB-UFES also carries age and sex in its
  metadata file, which is not in the repository; adding it needs that dataset downloaded again.
- The pre-cancer question (leukoplakia with dysplasia against OSCC in NDB-UFES) was measured only with an early
  setting and is not in the draft; it should be re-run with the final setting or left out knowingly.

## 5. Checks before sending

- Run `python tools/portability/paper_numbers.py` and `python tools/portability/figures.py` once more and confirm that
  `PAPER_NUMBERS.md` and the figures are unchanged (`git status` shows nothing).
- Read every number in the abstract against `PAPER_NUMBERS.md`.
- Fill a reporting checklist (TRIPOD+AI or CLAIM, as the journal asks).
- A draft prepared separately in a cloud session (`docs/paper/MANUSCRIPT.md` on its branch
  `claude/confident-mayer-ovsnq6`) never reached GitHub. If it is recovered, compare the two before going on.
