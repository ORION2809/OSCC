# A request to an oral pathologist: the OralPath portability study

This note is for an oral pathologist who is considering joining the study as a co-author. It says what the study
is, what it found, and exactly what we would ask you to look at. Nothing here needs a computer science background.

## The study in six lines

- Computer models that tell oral squamous cell carcinoma from normal mucosa on H&E pictures work well in the
  laboratory they were trained in and usually fail in another one.
- We studied why, on eleven public collections of pictures and slides (India, Brazil, Egypt, Poland, China, TCGA,
  CPTAC), and built a way to carry such a model to a laboratory it has never seen **without that laboratory's
  diagnoses**: the laboratory only names ten pictures it knows to hold no cancer.
- Scores below are AUROC: 0.5 is a coin toss, 1.0 is perfect separation of carcinoma from non-carcinoma pictures.
- On three collections we had kept completely aside, with the pass mark fixed beforehand, it scored 0.995, 0.975
  and 0.971, where a model trained inside each collection scores 1.000, 0.998 and 1.000.
- It fails where diagnosis is hard: benign tumours are called carcinoma too often (0.84 to 0.87, against 0.99 for
  a model trained inside).
- No patient was recruited and no new patient data were collected. Everything is public and de-identified.

## What we found that we would like a pathologist to judge

1. **Labels that describe the patient, not the field.** In two public collections every picture of a cancer
   patient is labelled "cancer", whatever the field shows. Our models disagree with a share of those labels, and
   we believe many of the disputed fields show no carcinoma. Only a pathologist can say.
2. **Which benign lesions are mistaken for carcinoma.** About three in ten pictures of ameloblastoma and
   pleomorphic adenoma, and more than a third of benign jaw tumours on whole slides, are called carcinoma;
   papillomas and cysts are not.
3. **How we grouped diagnoses.** Two collections come with free-text or coded diagnoses, which we sorted by rule
   into squamous cell carcinoma, benign tumour, non-tumour lesion and other malignancy (lists at the end).
4. **How much of a whole slide is looked at.** On whole surgical specimens the method first looked at 16 small
   fields per slide, taken at random, and missed many carcinomas (0.84 to 0.90). Looking at 64 fields and letting
   the most suspicious field decide for the slide raised this to 0.94 to 0.96, and the share of carcinoma slides
   flagged from about two thirds to 84 to 90 in 100. This was worked out on the same slides, so it still has to
   be confirmed. Is "the most suspicious field decides" how you would want such an aid to behave?
5. **Women and men.** In the Polish slides the score is lower for women than for men (0.85 against 0.98, by
   case), but on seven carcinoma cases only; the two larger collections show no such difference. We would like to
   know whether anything about those cases could explain it, or whether it is chance.

## What we would ask of you

| Task | What it is | Time |
|---|---|---|
| **1. Two blinded reading sheets** | `rahman_review.pdf` (120 pictures) and `orchid_review.pdf` (60 pictures). For each numbered picture: **C** if carcinoma is present in the field, **N** if it is not, **?** if the field cannot be judged, and a comment if you wish. Neither the collection's label nor the model's score is shown. Answers go into the two small tables `rahman_review_answers.csv` and `orchid_review_answers.csv`, or on paper | About two hours |
| **1b. A third sheet: fields from whole slides** | `gumed_tile_review.pdf` (57 items). For each of 57 whole slides from the Gdańsk catalogue, the single field the method found most suspicious, shown enlarged and in its surroundings. The same **C**, **N** or **?** for the marked square, and if you can, a few words on what it shows (normal epithelium, inflammation, salivary gland, a benign tumour and which, and so on). Neither the diagnosis nor the method's call is shown. Answers into `gumed_tile_review_answers.csv`. It tells us whether the method is right for the right reasons, and what exactly misleads it | About an hour |
| **2. Our grouping of diagnoses** | The lists at the end of this note. Please mark any diagnosis you would place in another group, and any group that makes no clinical sense | About half an hour |
| **3. The manuscript** | A critical reading of the draft (`MANUSCRIPT.md`), above all the passages on benign tumours, on what the non-cancer classes are, and on what the result is and is not worth in practice | As for any paper you co-author |

A fourth thing would change the worth of the work more than anything else, and is entirely your decision and
your institution's: a small consecutive series of your own cases, with your diagnoses, on which the frozen method
is run once. It would need your institution's ethics approval and de-identified pictures; we have not asked for
or handled any patient data.

## What co-authorship would mean here

- Your reading of the sheets becomes a result of the paper, reported whatever it shows, and you would be
  responsible for the pathology in it.
- The analysis code, the figures and the draft were prepared with an AI coding assistant working under our
  direction. Every number in the draft is traced to a result file (`PAPER_NUMBERS.md`), and the paper will say
  how the assistant was used, in the journal's wording. You should be comfortable with that before agreeing.
- The tests on the collections kept aside were fixed in writing before they were run (`CONFIRMATION.md`); one
  further test, on a collection called HISTAI, is fixed and not yet run. If you correct our grouping of its
  diagnoses before its slides are opened, your corrections become part of that plan.

## Questions we would like to ask you

1. Among the non-cancer material a head-and-neck service sees, which lesions matter most to tell from carcinoma,
   and are our groups "benign tumour" and "non-tumour lesion" the right ones?
2. Is a picture-level answer of use to you at all, or only a case-level one?
3. Which journal would you choose for this work?

## Our grouping of diagnoses

**Gdańsk slide catalogue (Poland), diagnoses as written in the catalogue.**

- *Benign tumour:* Warthin tumor; pleomorphic adenoma; myoepithelioma; basal cell adenoma; oncocytoma; acidophil
  adenoma; cystadenoma; sialadenoma papilliferum; ameloblastoma; ameloblastic fibro-odontoma; odontogenic myxoma;
  myxoma; odontoma; squamous cell papilloma; granular cell tumor; fibroma; fibrolipoma; leiomyoma; cavernous
  hemangioma; adult rhabdomyoma; angiofibroma; juvenile angiofibroma; chondroid syringoma.
- *Non-tumour lesion:* radicular cyst; developmental odontogenic cysts; mucocele of salivary gland; chronic and
  acute tonsillitis; chronic diseases of tonsils and adenoids; chronic pharyngitis; sialoadenitis;
  sialolithiasis; other diseases of jaws; diseases of pulp and periapical tissues; foreign body granuloma;
  epidermal thickening; amyloidosis; central giant cell granuloma; pyogenic granuloma; nodules of vocal cords;
  acute epiglottitis; sinus, fistula and cyst of branchial cleft.
- *Squamous cell carcinoma:* any diagnosis naming squamous cell carcinoma.
- *Other malignancy, left out of the main questions:* any other diagnosis naming carcinoma, lymphoma, leukemia,
  melanoma, sarcoma, plasmacytoma or chordoma.

**HISTAI (not yet opened), by words in the final conclusion, first match wins.**

1. Metastasis: left out.
2. A conclusion in several numbered parts: left out (the slides cannot be told apart).
3. Carcinoma in situ, dysplasia, leukoplakia: left out.
4. Squamous cell carcinoma.
5. Other malignancy (carcinoma, lymphoma, melanoma, sarcoma, leukaemia, plasmacytoma, myeloma): left out.
6. Benign tumour: pleomorphic adenoma, Warthin tumour, basal cell adenoma, myoepithelioma, oncocytoma,
   cystadenoma, ameloblastoma, odontoma, papilloma, fibroma, haemangioma, lipoma, schwannoma, neurofibroma,
   neuroma, granular cell tumour, naevus, any other adenoma.
7. Non-tumour lesion: tonsillitis, hyperplasia, cyst, sialadenitis, inflammation, granuloma, polyp, keratosis,
   ulcer, mucocele, fibrosis, hypertrophy, abscess, necrosis, reactive changes.

The exact rules are in `tools/portability/gumed_features.py` and `tools/portability/histai_cases.py`.
