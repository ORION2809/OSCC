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
