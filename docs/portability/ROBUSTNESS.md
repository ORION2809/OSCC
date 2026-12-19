# Fourth plan: what each part of the method buys, how it behaves when cancer is rare, and whether it can tell when it is failing

Written 19 December 2026, **before any of its results**, and committed before `tools/portability/robustness.py` is
first run. Nothing in the frozen method changes. These analyses take the frozen method and the collections it has
already been scored on, and ask three questions that a reviewer will ask and that the literature check
(`LITERATURE_CHECK.md`, closing section) said the write-up needs.

All collections below have been scored before, so none of this is a confirmation. It is a fixed list of analyses,
written down first so that none can be chosen after seeing how it came out. Every figure is reported, whatever it shows.

## Test sets

The frozen setting (UNI and Phikon-v2 experts at 0.40 and 0.57 um per pixel, `confirm_cptac.py` `KEYS`), second draw.

| Set | Non-cancer / cancer | Where it comes from |
|---|---|---|
| The nine scoreboard rows (TCGA, OCDC, NDB fine, NDB coarse, Alexandria 400x quarter, ORCHID normal, ORCHID OSMF, Rahman 100x, Rahman 400x) | as in `SCOREBOARD.md` | leave one lab out |
| CPTAC-HNSCC | 69 / 111 slides | kept aside, `confirm_cptac.py` |
| Alexandria 100x; Alexandria 400x unseen cancer against normal | 424 / 421; 480 / 391 | kept aside, `confirm_kept_aside.py alexandria` |
| SinaiU-OMP normal against OSCC; normal and benign lesions against OSCC | 71 / 96; 195 / 96 | kept aside, `confirm_kept_aside.py sinai` |
| Gdańsk: non-tumour; benign tumours; all non-cancer, each against squamous cell carcinoma | 126 / 151; 168 / 151; 294 / 151 | kept aside, `confirm_gumed.py` |

Sixteen sets. "Primary sets" below are the twelve that ask cancer against normal or non-tumour tissue (all except ORCHID OSMF, SinaiU-OMP with benign lesions,
and Gdańsk's benign and all-non-cancer questions). The other four are where the method is known to be weak.

## A. What each part buys (ablation)

On every set, AUROC with a 95% interval (groups resampled), for:

1. each expert alone: the best one (picked with the test labels, so an unreachable upper reference), the median one, the worst one;
2. a plain average of the experts' rank scores;
3. one pooled classifier: the same tile recipe trained once on all teaching collections together (each collection and each class
   weighted equally, as in `leave_one_out.py`), one per encoder and scale, averaged over the four;
4. the agreement-weighted combination (step 2 of the method);
5. the plain average, then adaptation (step 3 applied to 2);
6. the pooled classifier, then adaptation (step 3 applied to 3);
7. the frozen method: agreement, then adaptation. It must reproduce the figures already recorded; if it does not, that is reported first.

Reported: the table, and for each component the median and range over the twelve primary sets of the difference it makes
(agreement against plain average; adaptation against none; the method against the pooled classifier; the method against the median expert).
No pass mark. The question is which steps matter, and whether a simpler recipe would do as well.

## B. When cancer is rare or common among the new lab's unlabelled pictures

The combination weights and the adaptation both read the new lab's unlabelled pictures, so they can depend on how many of them are cancer.
A published normals-only method fell from 0.91 to 0.57 when cancer was rare in that pool (Sumon et al. 2026). In a screening clinic most
biopsies are not cancer; in a cancer centre most are.

For each primary set, and for Gdańsk's benign question, the unlabelled pool is redrawn so that cancer makes up
**2, 5, 10, 20, 35, 50, 65, 80 and 95 %** of it: as many pictures as the set allows at that share, drawn without replacement, 20 drawings per share
(groups are not resampled). A share is skipped where fewer than 5 pictures of either class would be drawn. On each drawing the experts' scores
(trained on the teachers alone, so not changed by the drawing) are combined and adapted afresh, and scored on that drawing. Reported per set and share:
mean AUROC of the combination and of the adapted score, the 10th percentile over drawings, and sensitivity and specificity with ten known non-cancer
pictures of the drawing setting the threshold (as in `scoreboard.decision`).

**Mark, fixed now:** the method counts as robust to the share of cancer on a set if its mean adapted AUROC at every share from 5 % to 95 % is
within 0.03 of its value at the set's own share. Reported: on how many of the twelve primary sets that holds, and the lowest share at which it holds on all
of them. At 2 %, too few cancers are drawn on most sets for a stable AUROC; that share is reported and not marked.

## C. Can the method tell, without labels, when it is failing?

A lab adopting the method has no labels. It would be worth more if it said itself when its result should not be trusted. An earlier flag for
unfamiliar tissue did not work (`unfamiliar.py`, PLAN 2.8). This tries three label-free estimates of the method's own AUROC, all from the
unlabelled pictures of the set:

1. **(primary) mixture estimate**: a two-group Gaussian mixture is fitted to the combined score (step 2, before adaptation; the same fit the
   adaptation step uses), and AUROC is computed with each picture's posterior as a soft label: the sum over pairs of p_i (1 - p_j) [s_i > s_j], divided by the sum of p_i (1 - p_j);
2. **spectral estimate**: from the leading eigenvalue of the experts' off-diagonal score covariance (the quantity the weights come from), the mean
   expert's separation between the classes, turned into an AUROC as for two normal groups, with the share of cancer taken from the mixture;
3. **agreement**: the mean rank correlation between pairs of experts.

Each is compared with the true AUROC of the frozen method over all sixteen sets and over every drawing of part B:
Spearman correlation, and mean absolute error for 1 and 2. Also reported: the mixture's estimate of the share of cancer against the true share.

**Mark, fixed now:** the primary estimate is useful if (a) its Spearman correlation with the true AUROC over the sixteen sets is 0.6 or more, and
(b) a warning at an estimated AUROC below 0.93 would catch at least two of the three Gdańsk questions and SinaiU-OMP with benign lesions (the four sets where
the frozen method fell short), while raising it on no more than three of the eight sets where the frozen method came within 0.03 of a model trained inside the lab
(TCGA, OCDC, NDB fine, Alexandria 400x quarter, CPTAC, Alexandria 100x, Alexandria 400x unseen, SinaiU-OMP normal).
If it fails either, it is recorded under what did not help.

## What this does and does not show

A shows which parts carry the result on sets that were used while the method was built (the nine scoreboard rows) and on sets kept aside; it changes no
setting. B tests one assumption of the method, and it simulates the share of cancer by subsampling public collections, which is not a real clinic. C is a
first look on sixteen sets, too few to set a clinical warning level; its threshold 0.93 is fixed here without having seen any estimate.

Writes `work/portability/out/robustness.json`; the evidence copy goes to `docs/portability/evidence/`.

## Correction, 19 December 2026, before any result of this plan was seen

Written after a smoke test of the script on two sets (NDB fine and SinaiU-OMP normal against OSCC, part A only, and part B on NDB
fine with two drawings), which showed nothing about any mark below. The set counts above are wrong arithmetic: nine scoreboard rows
and eight kept-aside questions make **seventeen** sets, not sixteen. By the rule written above ("all except ORCHID OSMF, SinaiU-OMP
with benign lesions, and Gdańsk's benign and all-non-cancer questions"), the primary sets are **thirteen**: the twelve named, plus
Gdańsk's non-tumour question. The rule stands and the counts follow it: "the twelve primary sets" in parts A and B means these
thirteen, and "over the sixteen sets" in part C means the seventeen. Gdańsk's non-tumour question is therefore both a primary set
(parts A and B) and one of the four sets where the frozen method fell short (part C, mark b). Nothing else changes.

The frozen figures on record that part A must reproduce are those in `evidence/scoreboard.json` (`draw2_both_encoders_two_scales`)
and the `confirm_*.json` files.

## Results in one paragraph (run 19 December 2026; `evidence/robustness.txt`)

The recomputed frozen figures match the record on all seventeen sets (to 0.001). **A:** pooling many teachers is what carries the
result (frozen method minus the median expert: +0.085, positive on 13 of 13 primary sets; about level with the best expert, which
can only be picked with labels). The agreement weighting adds little over a plain average (+0.004 median), and adaptation adds +0.010
median (up to +0.057). "Plain average, then adapted" is level with the frozen method (+0.001). **B: mark not met.** The method holds at
shares of cancer from about 35 to 65 %, and only 2 of 13 primary sets stay within 0.03 at every share from 5 to 95 %. At 10 % cancer:
CPTAC 0.864 (0.995 at its own share), SinaiU-OMP 0.788 (0.971), Gdańsk non-tumour 0.712 (0.899). The combination before adaptation does
not fall (CPTAC 0.993, SinaiU-OMP 0.886, Gdańsk 0.849 at 10 %): the two-group mixture of the adaptation step is what fails when one group
is small. **C: mark not met.** The mixture estimate of the method's own AUROC is overconfident (0.97 to 1.00 on every set, Spearman 0.47)
and warns on none of the four sets that fell short. Its estimate of the share of cancer follows the truth only loosely (Spearman 0.75,
mean error 0.125). A bug in the first run of part B is recorded in the commit history: the combination's AUROC was overwritten by a
key clash. It was fixed and rerun, and the adapted figures were unchanged.

# Fifth plan: an adaptation step that does not need cancer to be common, written before it is developed

Written 19 December 2026, after the results above and before any candidate recipe has been run.

**The idea.** A lab adopting the method already supplies ten known non-cancer pictures, to set the decision threshold. The same ten
pictures can (i) estimate the share of cancer in the pool (the share above the threshold they set, corrected for the one in ten
non-cancer pictures expected above it) and (ii) anchor the adaptation, instead of a two-group mixture that assumes both groups are large.

**Development: the nine scoreboard rows only** (TCGA, OCDC, NDB fine, NDB coarse, Alexandria 400x quarter, ORCHID normal and OSMF, Rahman
100x and 400x), the sets used while the method was built. Shares of 5, 10, 20, 35, 50, 65, 80 and 95 %, 10 drawings each, as in part B.
On every drawing, ten non-cancer pictures are drawn as the known ones. They take part in the adaptation as known non-cancer, and
every AUROC, for every recipe including the frozen one, is computed on the other pictures of the drawing. Candidates, at most six:

1. the frozen adaptation (reference);
2. no adaptation (the combination alone);
3. anchored adaptation: the share of cancer estimated from the ten pictures; the teaching pictures are the ten known ones and the lowest-scored
   half of the estimated non-cancer pictures as non-cancer, and the highest-scored half of the estimated cancer pictures, above the threshold, as cancer;
4. as 3, but adaptation is skipped (the combination is kept) when the estimated share is below 10 % or above 90 %;
5. the frozen adaptation with the mixture replaced by counts from the estimated share (no anchors);
6. one variant of 3 or 4, if development shows a clear reason for one; it is named and committed with the choice.

**The choice**, made on development alone and committed (`lists/prevalence_choice.json`) before anything else is run: the candidate with the
highest mean, over the nine rows, of its worst mean AUROC over the shares from 5 to 95 %, among those no more than 0.005 below the frozen
adaptation at each row's own share (mean over the nine rows).

**Then, once, on the kept-aside sets**: CPTAC, Alexandria 100x, Alexandria 400x unseen, SinaiU-OMP normal (primary), Gdańsk non-tumour
(primary), and descriptively Gdańsk benign tumours and SinaiU-OMP with benign lesions. The frozen method's behaviour under these shares has been
seen on them (part B). The chosen recipe's has not. **Marks:** (1) on at least four of the five primary kept-aside sets, the chosen recipe's mean AUROC
at every share from 5 to 95 % (where it can be drawn) is within 0.03 of the frozen method at the set's own share; (2) at the own share, the chosen
recipe is no more than 0.01 below the frozen method on every primary kept-aside set. Both are reported whatever they show.

## Fifth plan: results (19 December 2026; `evidence/prevalence_develop.txt`, `evidence/prevalence_confirm.txt`)

**Development** (the nine scoreboard rows). Mean over the rows of each recipe's worst mean AUROC over the shares from 5 to 95 %:
frozen adaptation 0.893; no adaptation 0.911 (but 0.014 below the frozen method at the own share, so not eligible); anchored 0.914;
anchored, skipped below 10 % or above 90 % 0.9145; counts from the estimated share without anchors 0.909. The rule chose the gated
anchored recipe (`lists/prevalence_choice.json`, committed in 2e45e74 before the run below). The ten known pictures estimate the share of
cancer well when it is low (5 to 20 %) and underestimate it when it is high (0.67 for 95 % on ORCHID), because some cancers score below the
normals' threshold. The underestimate shrinks the teaching set and does no visible harm.

**Confirmation, run once** on the kept-aside sets. Ten drawings per share, AUROC on the pictures other than the ten known:

| Kept-aside set | Frozen method, own share | Frozen, worst share 5-95 % | Chosen recipe, own share | Chosen, worst share 5-95 % | Within 0.03 at every share |
|---|---|---|---|---|---|
| CPTAC-HNSCC | 0.995 | 0.856 (10 %) | 0.986 | **0.972** (10 %) | yes |
| Alexandria 100x | 0.975 | 0.910 (95 %) | 0.977 | **0.948** (95 %) | yes |
| Alexandria 400x unseen | 1.000 | 0.986 (5 %) | 1.000 | **0.998** | yes |
| SinaiU-OMP normal against OSCC | 0.972 | 0.758 (10 %) | 0.970 | **0.899** (10 %) | no |
| Gdańsk non-tumour against carcinoma | 0.900 | 0.611 (5 %) | 0.891 | **0.783** (10 %) | no |
| *Gdańsk benign tumours (descriptive)* | 0.843 | 0.734 | **0.898** | 0.776 | |
| *SinaiU-OMP with benign lesions (descriptive)* | 0.868 | 0.697 | **0.917** | 0.772 | |

**Mark 1 (at least four of five robust): not met, three of five. Mark 2 (no loss over 0.01 at the own share): met** (the largest loss is CPTAC's, 0.009).
The mean worst-share AUROC over the five primary sets rises from 0.824 to 0.920. On SinaiU-OMP and Gdańsk the floor at 10 % sits where the combination
itself sits before any adaptation (0.862 and 0.787 at 10 %): the recipe removes the harm the old adaptation did, and it cannot repair the experts.

Not planned, reported because it was in the output: at their own share, the anchored recipe lifts the two benign-tumour questions by 5 points
(Gdańsk 0.843 to 0.898, SinaiU-OMP 0.868 to 0.917). On those questions the ten known non-cancer pictures are drawn from all non-cancer pictures,
benign tumours included, so the adaptation is taught some benign tumours as non-cancer. That is the same ten pictures a lab already supplies, but
it is a use of non-cancer labels, and the figure is from one run on sets seen before. It points to a cheaper route than a second judge, to be
tested on a collection that has not been seen.
