# OralPath version 1.0

Frozen on 17 December 2026. A research prototype for testing, not for diagnosis.

## To give to a tester

Send these three items:

| Item | What |
|---|---|
| `OralPath-v1.0.apk` | The Android app, 377 MB, with the model inside. Android 10 or later. |
| `USER_GUIDE.pdf` | How to install and use it, with pictures of every screen. |
| `sample-images/` | Nine slide images for trying the app without a microscope. |

In the GitHub copy of this folder the APK is left out because of its size. Build it from the
repository with `cd android && ./gradlew assembleRelease`; see `RESUME.md` there.

## Everything in this folder

| Item | What |
|---|---|
| [USER_GUIDE.pdf](USER_GUIDE.pdf), [USER_GUIDE.md](USER_GUIDE.md) | The user guide, in two formats with the same text |
| [RESEARCH_GUIDE.md](RESEARCH_GUIDE.md) | What was built, how, and every measurement |
| [NEXT_STAGE_PLAN.md](NEXT_STAGE_PLAN.md) | The plan for version 2 |
| [sample-report.pdf](sample-report.pdf) | A report produced by the app |
| `images/` | The pictures used in the user guide |
| `test-results/` | Raw results of the phone test; `summary.txt` is the readable version |
| `source/` | The app source as built, and the conversion and test scripts |
| `SHA256SUMS.txt` | Checksums |

## The three numbers to remember

On 79 clean slide images, run on the phone:

- exact class right: 37 of 79
- cancers caught: 41 of 47; non-cancers cleared: 25 of 32
- right grade among cancers: 18 of 41
