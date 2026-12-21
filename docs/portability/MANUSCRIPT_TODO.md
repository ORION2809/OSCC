# Before the manuscript can be submitted

[`MANUSCRIPT.md`](MANUSCRIPT.md) is a complete first draft of the science. This page lists what it still needs, in the
order that matters. Items 1 to 3 can only be done by the authors.

## 1. Decisions that are the authors' to take

| Decision | Why it matters | Options |
|---|---|---|
| **The statement about the overlapping test set** (section 3.1 of the draft names a published paper) | It says a published external test set lies inside its training set. The evidence is file names, sizes and checksums of two public archives (`evidence/lineage_oscc_normal_vs_rahman_archives.json`). A named claim about other authors' work should not first reach them through a journal | (a) Write to the authors with the evidence and wait for their answer before submitting; (b) submit with the statement and inform them the same day; (c) describe the overlap in the public archive without naming the paper. The literature check recommends (a), followed by a letter to that journal |
| **A preprint** | Three of the findings (the camera link in ORCHID, the overlap, the scale repair) can be rediscovered by groups already auditing these collections; a dated preprint fixes priority | Post on medRxiv or arXiv at submission, earlier, or not at all |
| **The journal** | Decides length, format and the reporting checklist | The 2026 papers on this subject appeared in Frontiers in Medicine, Cancers, BMC Oral Health, Translational Cancer Research; a methods-and-benchmark framing also fits a computational pathology or medical image analysis journal |
| **Registering future test plans** | "Pre-specified with a publicly dated record" is honest but weaker than a registry entry | Lodge the HISTAI plan (`CONFIRMATION.md` 14 and 16) with OSF before its slides are opened |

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
| Confirmation on HISTAI | Plan, reader and scoring script are fixed and rehearsed; the slides (`histai/HISTAI-mixed`) had not been approved on 21 December | The owners' approval; then three commands (`RESUME.md`, section 9). Section 3.9 of the draft is a placeholder until then |
| A pathologist's reading of the disputed pictures | Two blinded sheets are ready (`rahman_review.pdf`, `orchid_review.pdf`) | A pathologist; answers into the `*_review_answers.csv` files |
| Whole slides | Failed by slide on Gdańsk; a study of more tiles per slide is prepared (`tiles_study.py`, rule fixed first) | The study's result, then either a repair or a stated scope |
| The anchored self-teaching step and the revised second classifier | Development only | HISTAI, or another untouched collection |
| A further encoder without adjustment | Not done (the literature check suggests it as a comparison) | Access to a third encoder and a re-run of `ablation.py` |
| A consecutive series from a working laboratory, read by pathologists | None | The authors' own or a partner's laboratory |

## 4. References

REFERENCE STATUS TABLE TO BE INSERTED: every reference is being checked against its primary source.

## 5. Checks before sending

- Run `python tools/portability/paper_numbers.py` and `python tools/portability/figures.py` once more and confirm that
  `PAPER_NUMBERS.md` and the figures are unchanged (`git status` shows nothing).
- Read every number in the abstract against `PAPER_NUMBERS.md`.
- Fill a reporting checklist (TRIPOD+AI or CLAIM, as the journal asks).
- A draft prepared separately in a cloud session (`docs/paper/MANUSCRIPT.md` on its branch
  `claude/confident-mayer-ovsnq6`) never reached GitHub. If it is recovered, compare the two before going on.
