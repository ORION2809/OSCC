# Second clean test on mouth tissue: plan and mark, fixed before the images are requested

Written 23 December 2026, 02:41 IST. No image of this collection has been opened and access has not been requested. Read so far: the public page of
the collection on the MIDAS network (Indian Institute of Science) and the public record of a feature set derived from it (IEEE DataPort, doi 10.21227/f3tg-zr69).

## Why

After the acquisition audit (Supplement S2.27) one unseen dataset, CPTAC, is left as sound evidence of transfer against normal tissue. It covers the whole head and
neck; for its tumors of the mouth alone the interval reached a loss of 0.036. A second dataset, of the mouth only, with normal and carcinoma from the
same department, is the evidence the paper lacks most.

## The collection

"A histopathological image repository for oral potentially malignant disorders and oral squamous cell carcinoma", Department of Oral Pathology and
Microbiology, AIIMS, New Delhi. 177 cases, DICOM, 3.54 GB, collected from 2022, restricted access on request. The derived record counts 112 labeled patients:
53 normal, 49 OSCC, 10 dysplasia. These counts are the record's; ours replace them once the files are read. The licence is not stated on the collection's page
(the derived record says CC BY 4.0) and must be settled before anything is published from it.

## Known risk: shared patients with a source dataset

ORCHID was collected at five centers, AIIMS New Delhi among them. The **ORCHID classifier is therefore left out** of every score that counts, as for all classifiers of
the same provider. The score with it is given beside, without a mark. Images are also compared with ORCHID by the near-duplicate search of Supplement R22.

## Order of the steps

1. *Before any score*: list files, labels, stain, image size, scanner or camera, pixel spacing, date. Leave out images not stained with H&E, duplicates, and
   images filed under two labels. Write the list and commit it.
2. *Acquisition audit, before any score*: the random forest of S2.27 on those data alone, cross-validated by patient, normal against OSCC. **At an AUROC of 0.70 or
   more the test is not clean**: it is run and reported, but not counted as evidence of transfer whatever it shows.
3. *Resolution*: from the DICOM pixel spacing. If absent, estimated from nuclear size by the existing tool, without labels.
4. One scoring run, with the code and settings frozen for CPTAC and SinaiU-OMP (features of UNI and Phikon-v2; 0.40 and 0.57 um per pixel; at most 16 tiles, top 30%;
   agreement weighting; self-training as pre-specified). Several images of a patient: the mean of the image scores. Patients are resampled (2,000).

## Mark

**E. Transfer against normal tissue of the mouth** (normal against OSCC, by patient). Met if the label-free method's AUROC is no more than 0.03 below that of the
in-domain model. *Firmly met* if, in addition, the lower end of the 95% interval of the difference is above -0.03.

Not informative if step 2 finds 0.70 or more, if fewer than 30 patients remain in either class, or if the in-domain model stays below 0.90.

Without a mark: sensitivity and specificity at the threshold from ten normal images (20 draws); anchored self-training; the ensemble alone; a pooled classifier with the same
self-training; dysplasia against OSCC and against normal; the score with the ORCHID classifier.

Recorded expectation: point criterion met, not firmly (about 50 patients a class leave an interval of roughly plus or minus 0.03).

## How each outcome is written

- Met or firmly met: a second dataset, of the mouth, supports transfer against normal tissue. Results, abstract and conclusion say "two unseen datasets".
- Not met: abstract and conclusion say that transfer held in one unseen dataset and failed in another.
- Not informative: said so, with the figures; the abstract keeps "one unseen dataset".
