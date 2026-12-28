# Handover: the oral cancer transfer paper

Read this first. It is written for whoever picks the work up next, on any computer. Updated 24 December 2026.

## Where things are

| What | Where |
|---|---|
| The current paper | `paper/OSCC_manuscript_revised.pdf` and `.docx` |
| Additions to the supplement (S2.14 to S2.40, Tables S20 to S62, Figures S1 to S3, TRIPOD+AI checklist) | `paper/OSCC_supplement_additions.pdf` and `.docx` |
| The text to edit | `paper/source/MANUSCRIPT.src.md`, `paper/source/SUPPLEMENT_ADDITIONS.md` |
| Build Word and PDF | `python3 paper/source/build.py` (needs pandoc, LibreOffice, python-docx) |
| Plan of the analyses of 22 December, written before each was computed | `paper/analysis/PLAN_22DEC.md` |
| Their scripts and results | `paper/analysis/`, `paper/analysis/results/` |
| The TissueNet test (second organ) | plan `docs/portability/PLAN_TISSUENET.md`, scripts `tools/portability/tissuenet_features.py` and `confirm_tissuenet.py`, result `docs/portability/evidence/confirm_tissuenet.json` |
| Earlier supplement (S1 to S4, Tables S1 to S19), still valid | `docs/portability/SUPPLEMENT.md` |
| Earlier manuscript, replaced by `paper/` | `docs/portability/MANUSCRIPT.md` |

The scripts in `paper/analysis/` were run on another machine and hold its paths. Before running one here, replace
`/home/claude/orion2809/oscc` with this repository's folder, `/home/user/work/oral` with the feature store that
`tools/portability/sync_stores.py restore` fills, and `/home/user/an` with a folder of your own. `base.py` comes first: it
refits the method on the stored features and writes `base.pkl`, which most of the others read. `/mnt/project-files/oscc-paper` is `paper/`.

## State

- Text, figures, supplement and checklist are complete apart from the parts only the authors can write: names, affiliations,
  ethics, funding, interests, contributions and the statement on AI help.
- TissueNet was scored once under a plan committed first. Rare carcinoma: met. Within 0.03 of a model trained inside: met.
  64 tiles against 16: not informative, no harm. It is in the paper.
- 22 December, late: two critical readings of the draft led to analyses R16 to R23 (`paper/analysis/PLAN_22DEC.md`, scripts `r16.py`,
  `r16c.py`, `r19.py`, `r21t.py`, `supp_r16.py`). Main results: image size alone separates carcinoma from normal tissue in SinaiU-OMP (0.96),
  so its pass is no evidence of transfer; CPTAC is clean (0.54); with normal references about 70% of ameloblastomas and pleomorphic adenomas
  are called carcinoma; the ensemble has no advantage over a pooled classifier with self-training on the pre-specified tests; the anchored step
  works by withholding self-training. Title, abstract, results and discussion were rewritten around this.
- CATCH (skin tumors of dogs) was scored once on 23 December under a plan committed first (`docs/portability/PLAN_CATCH.md`). Criterion met:
  trichoblastoma against carcinoma 0.998 with the revised benign-aware classifier, 0.956 without. Histiocytoma, without a criterion: 0.549. It is in the paper (S2.35).
- The histology figure is Figure 3 (`paper/analysis/f1_figure.py`, panels in `paper/source/figures/histology/`).
- Not confirmed on new oral material: the 64-tile rule, the anchored step and the benign-aware classifier. The paper says so.
- Still to come: an independent blinded reading of the disputed images.

## Branches

- `main`: everything finished up to 22 December 2026.
- `work/after-22-dec`: everything after that. Save there after each finished step. It holds analyses R16 to R33, the CATCH and COBRA tests and the rewritten paper.

## Rules that keep the results valid

1. A plan, its pass mark and its scoring script are committed before any image of a new test set is opened, and are not edited afterwards.
2. A new test set is scored once. The result goes into the paper whichever way it falls, failures included.
3. Nothing is tuned on a set that is reported as a test.
4. Never commit tokens, or slide images whose license does not allow it. Do not open or publish the keys of the blinded reading sheets.
5. No force pushes and no rewritten history.

## State on 23 December 2026, evening

The planned test on COBRA (both repairs for benign tumors together) missed its criterion; it is in the abstract, the results, the limitations and Supplement S2.38. Before submission:
- done on 24 December: the COBRA features and `confirm_cobra_scores.npz` are in the repository, with their license (`features/portability/out/README_COBRA.md`);
- Elsevier asks that code written with AI is described in Methods (tool, version, maker), besides the declaration before the references. The text lacks that sentence, and the main text is at its limit of 7,000 words;
- the authors' own sections (names, ethics, funding, interests, contributions, AI statement) and the pathologist's readings;
- recheck volume and pages of the newest references at proof.
Supplement generators run in this order: supp_catch.py, supp_r25.py, supp_r30.py, supp_cobra.py (all in `analysis/`), then `source/build.py`.

## State on 24 December 2026, evening

- Cause of the missed COBRA criterion: mostly the threshold set on ten reference slides (`paper/analysis/PLAN_24DEC.md`, R34 to R42; scripts in `paper/analysis/dec24/`).
- The steadier form of the repairs (`tools/portability/steady.py`) was scored once on 265 new COBRA patients under `docs/portability/PLAN_SECOND.md`. Criterion R (rare carcinoma) met;
  more benign growths called than by the label-free method. Post hoc, the ensemble on 64 tiles without any repair did as well (R42). It is in the paper (S2.39, Tables S58 to S60).
- Open: a test on gland, hair-follicle or jaw tumors of a new laboratory. The plan for the Addis Ababa photomicrographs is fixed in the same file, `tools/portability/addis_features.py` reads them, no picture
  has been opened. The table of patients has to be made from file names first and committed.
- `paper/source/SUPPLEMENT_ADDITIONS.md` now holds S2.39 as text; do not rerun the older supplement generators over it.

## State on 28 December 2026

- DermpathNet (published skin and oral figures) was scored once under `docs/portability/PLAN_DERMPATH.md`: not informative. 468 of 561 panels lay outside the fixed range of resolution; 25 articles with
  carcinoma and 18 with benign tumors were left, 80 and 60 were asked for. In the paper as undecided (S2.40, Tables S61 and S62). Results: `docs/portability/evidence/dermpath*`; code: `tools/portability/dermpath.py`.
  The range is part of the plan: do not widen it and score again.
- R43 (`paper/analysis/dec26/`): how many cases such a test needs, worked out on development slides.
- Still open: the test on Addis Ababa's photomicrographs (plan fixed in PLAN_SECOND.md; the 3.6 GB archive has not been downloaded).
- `paper/source/SUPPLEMENT_ADDITIONS.md` is edited by hand from S2.39 on.
