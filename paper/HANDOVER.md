# Handover: the oral cancer transfer paper

Read this first. It is written for whoever picks the work up next, on any computer. Updated 22 December 2026.

## Where things are

| What | Where |
|---|---|
| The current paper | `paper/OSCC_manuscript_revised.pdf` and `.docx` |
| Additions to the supplement (S2.14 to S2.36, Tables S20 to S53, Figures S1 to S3, TRIPOD+AI checklist) | `paper/OSCC_supplement_additions.pdf` and `.docx` |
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
- Next: the histology figure. The six images are chosen by rule (F1 in the plan, `paper/analysis/results/f1_choice.json`). Run `python paper/analysis/f1_crops.py`
  where data.mendeley.com can be reached, look at the panels, commit `paper/source/figures/histology/`.
- Not confirmed on new oral material: the 64-tile rule, the anchored step and the benign-aware classifier. The paper says so.
- Still to come: an independent blinded reading of the disputed images.

## Branches

- `main`: everything finished up to 22 December 2026.
- `work/after-22-dec`: everything after that. Save there after each finished step. It holds analyses R16 to R29, the CATCH test and the rewritten paper.

## Rules that keep the results valid

1. A plan, its pass mark and its scoring script are committed before any image of a new test set is opened, and are not edited afterwards.
2. A new test set is scored once. The result goes into the paper whichever way it falls, failures included.
3. Nothing is tuned on a set that is reported as a test.
4. Never commit tokens, or slide images whose license does not allow it. Do not open or publish the keys of the blinded reading sheets.
5. No force pushes and no rewritten history.

## State on 23 December 2026, evening

The planned test on COBRA (both repairs for benign tumors together) missed its criterion; it is in the abstract, the results, the limitations and Supplement S2.38. Before submission:
- add the COBRA features (`store_cobra`, `store_cobra__phikon`) and `confirm_cobra_scores.npz` to the repository; the data availability statement says they are there. COBRA is CC BY-NC-SA 4.0: state this licence beside them;
- the authors' own sections (names, ethics, funding, interests, contributions, AI statement) and the pathologist's readings;
- recheck volume and pages of the newest references at proof.
Supplement generators run in this order: supp_catch.py, supp_r25.py, supp_r30.py, supp_cobra.py (all in `analysis/`), then `source/build.py`.
