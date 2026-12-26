# Third test of the benign tumor work, on DermpathNet: DRAFT of the plan and the mark

Written 26 December 2026. **A draft, not yet fixed.** It becomes a plan only when the open points at the end are settled and it is committed as
PLAN_DERMPATH.md, before any picture is opened. So far only the published article has been read. No table, picture or thumbnail
of the collection has been opened (they are on Zenodo, which the networks of this work do not allow so far).

## Is it large enough?

DermpathNet (Xu et al., Scientific Data 2026, PMC12987945): 7,772 pictures, 166 diagnoses, cut from open-access articles. The article gives no
number per diagnosis. Its Figure 3b shows pictures and articles per group; read off the bars, to about 10 either way:

| Group | Pictures | Articles |
|---|---|---|
| Adnexal (sweat gland type), benign and malignant | 695 | 465 |
| Follicular (hair follicle type), benign and malignant | 235 | 150 |
| Sebaceous, benign and malignant | 40 | 30 |
| Keratinocytic, benign and malignant (squamous cell carcinoma would be here) | 1,970 | 1,235 |
| Cystic | 160 | 120 |

- Gland and hair types: about 650 articles. In Figure 2 most adnexal diagnoses stand under "benign" (about 14 to 6). Table 3 names five benign ones:
  poroma, syringoma, syringocystadenoma papilliferum, pilomatricoma, cutaneous lymphadenoma. The benign share in articles is not given.
- **Squamous cell carcinoma is not named in the text, and its number is unknown.** The names in Figure 2 could not be read at the size shown.

What is needed, worked out on slides already used (paper/analysis/dec26; R43). A published picture gives only a few tiles, so each slide was cut
down to 2, 4 or 8 tiles. Gain in AUROC, carcinoma against benign, from the benign-aware part, and how often a test of a given size would show it
(95% interval above zero; drawn from the same slides, so somewhat hopeful):

| Slides | Tiles | AUROC without, with | 25 + 25 | 60 + 60 | 100 + 100 |
|---|---|---|---|---|---|
| COBRA, adnexal tumors | 2 | 0.72, 0.83 | 75% | 99% | 100% |
| COBRA, adnexal tumors | 4 | 0.77, 0.85 | 65% | 97% | 100% |
| Gdansk, salivary, jaw and other tumors | 2 | 0.74, 0.79 | 24% | 52% | 74% |
| Gdansk, salivary, jaw and other tumors | 4 | 0.78, 0.84 | 34% | 86% | 98% |

So 60 carcinomas and 100 benign tumors, one article each, are the least that makes sense. Many pictures will be unusable (low power, special
stains, small panels). Counting on two in five being usable, the tables would have to list **at least 150 articles with squamous cell carcinoma and
250 with a benign gland or hair type tumor**. The second looks likely from Figure 3. The first can only be counted in the tables.

**Step 1, tables only.** Count articles per diagnosis. Below either number the collection is not used, and that is written down.

## What it can and cannot show

Can: whether knowing benign tumors from other laboratories helps to rank squamous cell carcinoma above benign gland and hair type tumors, in
pictures from hundreds of hospitals. Cannot: the cut-off (there are no known non-neoplastic slides of one laboratory), the self-teaching (there is no one
laboratory to adapt to), or jaw tumors (it is skin). It therefore does not replace Addis Ababa, which can test the whole fix.

## Groups, from the tables and captions alone

- carcinoma: squamous cell carcinoma, invasive; in situ, keratoacanthoma and verrucous forms left out.
- benign: benign adnexal, follicular and sebaceous tumors. Shown apart by diagnosis if 10 or more.
- control: cysts.
- left out: every other group, basal cell carcinoma and malignant adnexal tumors among them.
- One article counts once: its usable pictures of one diagnosis are put together, at most 16 tiles. Articles in two of the groups are left out.
- Pictures whose caption names only immunohistochemistry, a special stain or another method are left out. The same picture found twice is kept once.
- Scale read by the scale tool; outside 0.1 to 1.1 um per pixel, or fewer than 2 tiles, left out.

## Arms (code and classifiers as frozen; nothing trained on DermpathNet)

- P: the ensemble of carcinoma classifiers, no benign tumors known, no self-teaching.
- Q: the lower of P and the benign-aware judges (teachers SinaiU-OMP and Gdansk). This is the first step of both fixes.
- Without a mark: the judges alone; the label-free method A; each diagnosis; pictures at 0.1 to 0.6 um per pixel only.

## Mark S. Met if all hold

1. AUROC of carcinoma against benign tumors is higher with Q than with P, and the 95% interval of the difference (articles resampled 5,000 times) lies above zero;
2. the difference is at least 0.03;
3. against cysts, the AUROC of Q is no more than 0.03 below that of P (only if 40 or more articles with cysts can be used).

**Not informative** if fewer than 60 articles with carcinoma or 100 with benign tumors can be used, or if a classifier trained inside the collection
stays below 0.80 for carcinoma against benign tumors.

One scoring run. The result goes into the paper whichever way it falls, beside the miss of the first COBRA test, in these words if met: "helped to
rank carcinoma above benign gland and hair type tumors of the skin in published pictures; the cut-off was not tested".

## Open points, to be settled before this is fixed

- the counts of step 1;
- the caption words for special stains, and a check of the picture's colors, tried on pictures already used;
- license: each picture carries its article's license, so no picture goes into the paper or the repository;
- published pictures are chosen to look typical, which favors every arm; this goes into the limitations.
