# Improving the repair for benign tumors: plan of 24 December 2026

Asked for by the author after the COBRA test missed its criterion. COBRA has been scored, so from here it is a development set. Its result stays in the paper as it fell.
All of this is development on collections scored before (Gdańsk, SinaiU-OMP, COBRA; for harm: TissueNet, CPTAC, CATCH). None of it can confirm anything.
Seen before this was written, in the stored COBRA result: at the ten-reference threshold inflamed skin is called carcinoma as often (15%) as epidermal tumors (15%, 16%),
and the in-domain model calls 11% of the benign tumors, against 12% for arm D.

R34 Where do the false alarms in COBRA come from? (a) Share of each group called in excess of the non-neoplastic share, A to D and in-domain. (b) The same at thresholds that give every arm
    the same share of non-neoplastic slides called (5, 10, 15%), and at 90% sensitivity. (c) How much of the width of the interval comes from the draw of ten references, how much from the
    slides. (d) Is the score's scale to blame: ranks spread the negatives evenly, so the mean plus 1.28 SD of ten references falls inside them by design.
R35 Repairs of the threshold, label-free, on the scores of arms A, B, D as they are. Candidates, fixed here: k in {1.28, 1.64, 2, 2.5} on ranks; the same on the unranked score of the last
    self-training step; the higher of the reference threshold and the point where a two-group mixture of the scores is even (0.5) or 0.9 for carcinoma; the largest of the ten references.
R36 Repairs of the teaching: COBRA as a third benign teacher (tested on Gdańsk and SinaiU-OMP); benign teachers' weights; tested on COBRA only with the teachers it had.
Choice rule: on every collection with benign tumors (Gdańsk, SinaiU-OMP, COBRA, each never its own teacher), sensitivity at least 0.90 of arm A's, i.e. no more than 5 points lower, and the
non-neoplastic share no higher; among those take the candidate whose largest benign share over the three collections is smallest. It must also cost no more than 5 points of sensitivity on
TissueNet and CPTAC, and with 5% and 10% carcinoma. If two are within 1 point, the simpler. Every candidate is reported.

Added 24 December, 11:45 IST, after a first look at R34 and R35. Seen: in COBRA the excess of benign tumors called over inflamed skin lies in the adnexal tumors and the six inverted follicular
keratoses; seborrheic keratoses are called less often than inflamed skin in every arm. The draw of ten references makes up about 60% of the variance of D minus A. Taking the higher of the reference
threshold and the point where the mixture gives 0.9 for carcinoma cuts the scatter between draws to a third, but costs CPTAC a third of its sensitivity on ranks. Arm D in Gdansk is unstable: rounding
the features to single precision moves its AUROC for non-neoplastic slides from 0.893 to 0.862.
R37 More candidates, for the score. s0 as it is; s1 standardized unranked scores averaged in place of ranks in self-training; s2 self-training repeated on 25 samples of 80% of the cases and averaged;
    s1+s2 together; s3 no self-training after the two judges are joined (lower of the two ranks). Each with the benign teachers it had and with COBRA added (Gdansk, SinaiU-OMP). Thresholds: 1.28 SD; the higher
    of 1.28 SD and the mixture's 0.5 point; the same with 0.9. Same choice rule.

Added 24 December, 12:00 IST, after R37 had been seen. No candidate with a mixture threshold passes the rule: where carcinoma and normal tissue are far apart (CPTAC, SinaiU-OMP) that point calls almost no
normal tissue and loses 7 to 13 points of sensitivity. s1 (scores averaged unranked) with 64 tiles is as good or better than s0 on every collection but one figure.
R38 Last candidates. Threshold halfway: the reference threshold, or, if the mixture's 0.5 point is higher, the middle between the two. With s0 and s1, 16 tiles for photomicrographs and CPTAC, 64 tiles and
    their maximum for slides that have them, benign teachers as in R37. Then the choice rule over R35 to R38, and the check with 5% and 10% carcinoma (Gdansk, COBRA, CPTAC; 20 samples each). No further
    candidates after this.

Added 24 December, 12:15 IST, after R38 had been seen. Without the check at 5% and 10% carcinoma the rule picks s1 with the halfway threshold and the benign teachers as they were: benign tumors called 5% (Gdansk),
32% (SinaiU-OMP), 10% (COBRA). COBRA as a further teacher brings nothing (5%, 34%). With the check, every candidate with the benign classifier fails: at 5 to 10% carcinoma they lose 10 to 31 points against A in
Gdansk and CPTAC. The line "no further candidates" is therefore broken once, for a form the paper already prescribes when carcinoma is rare:
R39 The same recipe anchored on the ten references (adapt2.judges_adapt, soft weight 25): as it is on ranks, and with scores averaged unranked (s1); reference and halfway threshold; ten references drawn 40 times, at each
    collection's own share and at 5% and 10%. Same rule. If one of them passes, it is the choice; if none does, the choice is s1 with the halfway threshold for collections where carcinoma is common, and the paper says so.

Added 24 December, 12:30 IST, after R39. By the rule the choice is R39's s1 with the halfway threshold: it is the only kind of candidate that also holds with rare carcinoma (Gdansk 57 and 63% sensitivity at 5 and 10%
carcinoma against 31 and 47% for A; COBRA 95 and 96 against 67 and 77; CPTAC 91 and 91 against 28 and 50). But on benign tumors it is no better than the earlier repair (COBRA 13 against 11%, Gdansk 5 against 2%,
SinaiU-OMP 47 against 49%; ameloblastoma 66%). More scoring tricks on the same inputs are not expected to change that. So one change of what the laboratory supplies:
R40 Known benign tumors of the laboratory's own, still no carcinoma label. Beside the ten non-neoplastic references, b = 5, 10 or 20 images of benign tumors (drawn at random from the laboratory's own, whole cases) teach
    "not carcinoma" in the self-training of R39's choice: with the same weight as any other image, or with a third of the weight of the negatives. Threshold unchanged, and also: not below the mean plus 1.28 SD
    of the known benign tumors' own out-of-fold scores. 40 draws; known cases left out of the scoring. Read-outs as R39b, ameloblastoma apart. Benign tumors of the target laboratory are known by diagnosis from
    its archive, as the ten references are. Same choice rule against R39's choice.

## Results, 24 December, 13:00 IST (development only)
Cause (R34): no excess of epidermal tumors over inflamed skin in any arm of COBRA (15% each); the threshold is built to call about 10 to 15% of all non-carcinoma; ten references carry about 60% of the variance of D minus A.
Choice (R39): two judges with the anchored step, scores averaged unranked, threshold halfway between the reference threshold and the mixture's even point. Against the label-free method A, sensitivity / benign / non-neoplastic:
Gdansk 77/5/10 against 74/26/12; SinaiU-OMP 94/46/8 against 97/69/14; COBRA 96/13/11 against 89/23/16; TissueNet 94/-/13 against 89/-/15; CPTAC 98/-/6 against 98/-/14. With 5 and 10% carcinoma far better than A.
Not better than the earlier repair on benign tumors themselves; in COBRA the interval against A still includes zero (-9 points [-28 to 6]).
COBRA as a further benign teacher (R36, in R37 and R38): no gain. Known benign tumors of the laboratory's own (R40), 20 of them with a third of the weight: SinaiU-OMP 46 to 37% (ameloblastoma 66 to 59%), COBRA 13 to 12%, Gdansk
unchanged, sensitivity unchanged. Used for the threshold as well, they bring SinaiU-OMP to 12% and ameloblastoma to 24%, but at a sensitivity of 78% instead of 94%.

## R41, development slides, written after computing (24 December, evening)

Which part of the steadier fix does what (60 drawings; carcinoma / benign / non-neoplastic called carcinoma, %):

| Slides, share of carcinoma | Ensemble, 16 tiles | A | Ensemble, 64 tiles and maximum | the same, anchored, no benign classifier | D | N |
|---|---|---|---|---|---|---|
| COBRA first list, as collected | 84/29/15 | 87/22/15 | 94/34/14 | 97/27/13 | 93/12/13 | 96/13/11 |
| 10% | 83/31/16 | 78/27/17 | 96/38/17 | 96/36/16 | 86/15/17 | 96/26/15 |
| 5% | 84/30/15 | 71/26/16 | 95/38/15 | 95/37/15 | 82/14/16 | 96/27/15 |
| Gdansk, as collected | 70/19/11 | 75/26/12 | 85/16/13 | 86/13/8 | 69/2/12 | 77/4/9 |
| 10% | 63/16/8 | 44/19/9 | 80/15/11 | 80/15/10 | 21/1/9 | 64/3/10 |
| 5% | 63/19/12 | 31/18/12 | 78/15/12 | 78/15/12 | 8/1/8 | 56/4/11 |

The sensitivity comes from reading 64 tiles and from not self-training where carcinoma is rare. What the benign-aware part adds is fewer
benign tumors called, at a cost in sensitivity in Gdansk. The comparison of mark R, against A, does not show this.

## R42, post hoc on the second COBRA list: written before it is computed

The second COBRA test compared N with A and D only. The fairer yardstick for a sensitivity gain is the ensemble on 64 tiles with their maximum,
which has no self-training and no benign classifier. It is no new version of the fix, it was computed inside the scoring run and not printed. It
is now scored with the same drawings and the same threshold rule as A (the reference threshold), and so is the ensemble on 16 tiles. Reported as
post hoc, whichever way it falls: N minus ensemble (64 tiles) for carcinoma, benign and non-neoplastic slides at the three mixes, with the
same two intervals. Nothing is chosen with it, the verdicts of the plan stand. The run also recomputes A, D and N, to check that the
result can be reproduced on another computer.
