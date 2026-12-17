# OralPath: plan for the next stage (version 2)

Written 17 December 2026, when version 1.0 was frozen. Read [RESEARCH_GUIDE.md](RESEARCH_GUIDE.md) first
for what version 1 is and how it was measured.

## Where version 1 stands

Version 1.0 is a working phone app around a weak model.

| What we measured on the phone | Version 1.0 |
|---|---|
| Exact class out of 5, clean slide images | 37 of 79 (47%) |
| Cancers caught / non-cancer cleared, clean slide images | 41 of 47 / 25 of 32 |
| Right grade among cancers called cancer | 18 of 41 (44%) |
| Same answer after a phone-style change to the photo | 4 to 15 of 15, depending on the change |
| Exact class when patients are kept separate (earlier frozen model) | 34% |
| Time per photo on the Mivi One | about 1 second |

The app, the report and the photo guard are worth keeping. The model has to be replaced.

## Goal of version 2

A pathologist photographs several fields of one case and gets a checklist they can trust more often
than not, with a clear "not sure" when the app should not be trusted.

Proposed targets, to confirm before work starts. All are measured with patients kept separate.

| Target | Version 1.0 | Version 2 target |
|---|---|---|
| Cancer vs not cancer: cancers caught / non-cancer cleared | 67% / 69% | 90% / 85% |
| Tumour differentiation (3 grades), AUC on the Multi-OSCC test patients | not measured | 0.80 (best published: 0.81) |
| Same answer after a phone-style change (dark, bright, yellow tint, eyepiece ring, rotation) | 27% to 60% | 90% |
| Non-tissue photos refused | 11 of 12 | 95% or more, and none shown as "higher certainty" |
| Time per photo on the Mivi One | 1 s | 3 s or less |

## What version 1 taught us

1. **UNI was loaded without its LayerScale weights** in every training run, so the features were not
   the published ones. Even the frozen model scored 26% to 34%.
2. **ORCHID's own train/test split shares patients** (149 patients, 61 identical images). Scores on it
   are optimistic.
3. **There is too little graded data.** ORCHID has 105 graded cancer patients. Multi-OSCC has 1,325,
   photographed through a microscope camera, and our loader used none of them.
4. **The model breaks on phone-style photos.** ORCHID images all have nearly the same brightness
   (154 to 160 out of 255), so the model never saw lighting or colour vary. A darker, brighter or
   yellow-tinted copy of the same image changed the answer in more than half the cases.
5. **Correcting the colours before the model is not a fix.** It helped tinted and dark photos but
   changed the answer on 4 in 10 clean images.
6. **It answers confidently on anything.** A landscape photo was called OSMF at 92%.
7. **One photo is the wrong unit.** A grade is a judgement over many fields.

## Work packages, in order

### 1. Fix the foundations

- Load UNI with `timm` as its model card shows (`init_values=1e-5`), and check that no weights are
  reported as unexpected.
- Make one patient-separated split file and use it for every run. Delete the other splits from the
  configs.
- Make the evaluation script report patient-level results and confidence intervals, not only patches.
- Retrain the frozen-UNI head as the new baseline.

Done when: the frozen baseline on the patient-separated split is recorded and beats 34% exact class.

### 2. Bring in the data we already have

- Fix the Multi-OSCC loader (`model/data/datasets/multi_oscc_source.py`): the 34.6 GB download is on
  Lightning, the labels are complete, and the loader skipped all 1,325 patients, most likely because
  it looked for the extracted files in the wrong folder.
- Use its six labels: differentiation, recurrence, lymph-node metastasis, tumour invasion, cancer
  embolus, perineural invasion.
- Keep ORCHID for normal and OSMF, which Multi-OSCC does not have.
- Get the PLISM smartphone set (the same tissue photographed by 6 phones and 7 scanners) for testing.

Done when: one table lists every patient, source, label and split.

### 3. Compare encoders without training any of them

- Turn every image into an embedding once per encoder, then train only small classifiers on top.
- Encoders: UNI (loaded correctly), UNI2-h, one of H-optimus-1 or Virchow2, and the small ones that
  could run on a phone: H0-mini, RudolfV 2-S, RudolfV 2-B, Hibou-B.
- Score each on every label with patient-grouped cross-validation.

Done when: one table shows accuracy per encoder and label, and we have picked a phone encoder and a
reference encoder.

### 4. Make it survive phone photos

- Train with the changes that broke version 1: brightness up and down, colour tint, a dark eyepiece
  ring, zoom, rotation and mirroring.
- At analysis time, average the answer over the four rotations and mirrors of the photo.
- In the app, cut the lit circle out of an eyepiece photo before analysing.
- Test on three sets: the 180 altered copies from version 1, PLISM, and the research fellow's real
  photos.

Done when: the stability target above is met on all three sets.

### 5. Give a result for a case, not a photo

- App: a case holds 6 to 10 photos at two or three magnifications.
- Model: combine the photos' embeddings into one case-level answer.
- Output: a checklist (tissue type, differentiation, perineural invasion, invasion, embolus,
  lymph-node risk, recurrence risk) in place of one grade.

Done when: case-level results beat single-photo results on the test patients.

### 6. Make the app honest about what it does not know

- Refuse non-tissue photos by their distance from known slide images in embedding space, on top of
  the colour check.
- Re-measure certainty on a test set of several hundred images and replace the "10 of 11" wording.
- Show the three most similar reference images beside each result.
- Add a heatmap later, when the model is worth explaining.

### 7. App version 2

- Multi-photo cases and the checklist result.
- A field for the pathologist's own diagnosis, and an export of app result against pathologist
  diagnosis as a spreadsheet.
- Resize photos exactly the way training did (version 1 differs slightly and flips about 1 answer
  in 9).
- A report for the whole case.

### 8. MedGemma as the writing assistant

- Measure MedGemma 2's speed on the phone first. If it is too slow, run it on the Mac.
- The fixed steps (photo, checks, models) stay in code and always run. MedGemma receives the finished
  case sheet and writes the report text, answers questions and takes dictation.
- Give it four to six tools at most: similar cases, grading criteria, compare with an earlier case,
  re-analyse a photo, dictation to report.
- Test it with about 30 scripted conversations with known right answers.

### 9. Field test with the research fellow (starts now, runs alongside)

Version 1.0 is good enough to collect what we need most: real phone photos with a pathologist's label.

- Aim for 100 or more photos from 30 or more slides, with the pathologist's diagnosis for each.
- Photograph some fields twice, to measure whether the answer repeats.
- Record the microscope, phone and magnification.
- Keep the PDFs with the pathologist's review box filled in.

These photos become the test set that matters for version 2.

## What I need from you

| Needed | Why |
|---|---|
| Phone-verify the Kaggle account | Kaggle only gives free GPUs to verified accounts |
| Accept UNI2-h on Hugging Face; request H0-mini, H-optimus-1 and RudolfV 2 | The last three are approved by hand |
| Decide whether Lightning credits may be used | The Multi-OSCC and TCGA downloads are there |
| The research fellow's time and slides | Work package 9 |

## Risks

- **Small encoders may lose too much accuracy.** Then the phone sends photos to a computer on the
  same Wi-Fi for analysis.
- **Multi-OSCC comes from one hospital in China.** Results may not carry over to Indian laboratories;
  the field test will show.
- **Normal and OSMF examples exist only in ORCHID,** from few patients (14 normal patients in its
  test set).
- **Differentiation may stay near AUC 0.8** even with everything fixed. That is a second opinion, not
  a diagnosis.

## Not in version 2

Tissue segmentation, an iPhone app, and regulatory work.
