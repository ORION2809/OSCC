# Third test of the benign tumor work, on published pictures (DermpathNet): plan and mark, fixed before any picture was opened

Written 28 December 2026. Read so far: the published article, and the collection's three tables (label, article, caption, license). No picture or
thumbnail of the collection has been opened. The draft of 26 December, with the same mark, is in the history of this file. What changed from it is at the end.

## The question

Does knowing benign tumors from other laboratories help to rank squamous cell carcinoma above benign gland and hair follicle type tumors, in
pictures from hundreds of hospitals?

It does not test the cut-off (no hospital here gives ten known non-neoplastic slides), the self-teaching for one laboratory, or jaw tumors.
Addis Ababa (PLAN_SECOND.md) remains the test of the whole fix.

## Collection

DermpathNet (Xu et al., Scientific Data 2026; Zenodo record 17650963): 7,772 pictures cut from open-access articles, 152 diagnoses with pictures.
Its tables list 1,546 pictures from 959 articles under squamous cell carcinoma (many of the mouth and throat) and about 330 articles with benign gland, hair
follicle and sebaceous tumors. It holds no inflamed skin, wart or seborrheic keratosis. Labels come from words in the articles, and the makers' pathologists looked the pictures over.

## Who is in which group (tools/portability/dermpath.py list; from tables and captions alone)

- **Carcinoma:** label squamous cell carcinoma, of the mouth, throat or skin by the words of caption and title, or with no site named. Left out: other organs,
  in situ (full-thickness change included), verrucous, keratoacanthoma, metastases, and captions that name another state of the tissue.
- **Benign:** 27 labels of benign gland, hair follicle and sebaceous tumors. Left out: hyperplasia, nevus, hamartoma, accessory nipple, and any caption that names
  a cancer.
- **Cysts,** as a control.
- For all: the caption or title names the diagnosis; the caption names H&E and no other stain or method; the license is open.
- One article counts once, with its commonest diagnosis. Articles with two of the groups are left out, and pictures whose file name
  stands in two articles or under a diagnosis outside the group.

The list is committed before the pictures are downloaded. Its words are software's work, not a pathologist's.

## From picture to score

- Figures are cut into panels along their gutters. Panels under 224 pixels, and panels that are not H&E by color (green lowest in at least 70% of stained pixels),
  are left out. The same panel met twice is kept once, and not at all if two groups show it.
- Scale: read by the scale tool; panels outside 0.1 to 1.1 um per pixel are left out. Panels under 448 pixels are read from six tiles at full size, because the
  tool's larger probes do not fit. This is new and has not been checked on its own.
- An article's tiles are put together, at most 16 kept. Fewer than 2: left out.
- Encoders, tile scales and classifiers as frozen. Nothing is trained on DermpathNet for the arms below.

## Arms

- **P:** the ensemble of carcinoma classifiers, no benign tumors known, no self-teaching.
- **Q:** the lower of P and the benign-aware judges (teachers SinaiU-OMP and Gdansk), the first step of both fixes.
- Without a mark: the judges alone; the label-free method A.

## Mark S. Met if all hold

1. AUROC of carcinoma against benign tumors is higher with Q than with P, and the 95% interval of the difference (articles resampled 5,000 times within
   each group) lies above zero;
2. the difference is at least 0.03;
3. against cysts, the AUROC of Q is no more than 0.03 below that of P (if at least 40 articles with cysts can be used);
4. with skin carcinomas alone, Q is still above P (if at least 30 can be used). The benign tumors are all of the skin, most carcinomas are not, and a gain
   that came from the site would show here.

**Not informative** if fewer than 80 articles with carcinoma or 60 with benign tumors can be used, or if a classifier trained inside the collection stays below
0.80 for carcinoma against benign tumors.

How often a test of this size would show the gain, on development slides cut down to 2 to 8 tiles (R43; paper/analysis/dec26; optimistic, since drawn from
the same slides): with 80 carcinomas and 60 benign tumors, in 99 to 100% of tries on COBRA's adnexal tumors (gain 0.08 to 0.11) and in 53 to 90% on Gdansk's salivary and jaw
tumors (gain 0.05 to 0.06).

## How it is written up

One scoring run. The result goes into the paper whichever way it falls, beside the miss of the first COBRA test. If met: "helped to rank carcinoma above benign
gland and hair follicle type tumors in published pictures; the cut-off was not tested". Reported without a mark: skin and mouth carcinomas apart, each diagnosis with
10 or more articles, panels read at 0.6 um per pixel or finer. Limitations: published pictures are chosen to look typical, labels come from articles, an article stands for a patient.
No picture goes into the paper or the repository.

## Changes from the draft of 26 December

Made after reading the tables, before any picture: carcinomas of the mouth and throat are included (the draft expected skin); condition 4 was added for that reason; the
least numbers went from 60 carcinomas and 100 benign tumors to 80 and 60, because carcinomas are plentiful and benign tumors are not; panels and the H&E check were added.
Rehearsed on development slides (COBRA's first list, 4 tiles a slide; proves nothing): P 0.83, Q 0.90, difference 0.07 [0.03, 0.12].

## Corrections of 28 December, after the list was first made (commit c50e5b5), still before any picture was downloaded

The first list held 131 articles with carcinoma, 166 with benign tumors and 74 with cysts. 24 captions a group were read. Three word rules were changed:

- a picture listed under two labels of the same group in one article (such as pilomatricoma and pilomatrixoma) had been thrown out as a double file name; it now counts once;
- carcinomas with no site named are kept, as a site of their own;
- captions with "full-thickness" change are left out, because that is carcinoma in situ.

The least number of usable articles with carcinoma went from 100 to 80, because a test with 80 and 60 finds the gain nearly as often as one with 100 and 60 (R43). No picture had
been downloaded or opened when this was written, and nothing changes after that.
