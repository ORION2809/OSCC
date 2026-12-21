# Trying the method on your own laboratory's pictures

One command scores a folder of H&E pictures for oral squamous cell carcinoma without asking for any diagnosis. You
hand over the pictures and name ten or more of them that you know hold no cancer; it returns one score per picture
and a flag. This page says what you need, how to run it, how to read the result, what it was tested on, and where
it is known to be wrong.

**Research use only.** It is not a diagnostic device, it has not been tested on consecutive cases of a working
laboratory, and it cannot tell you how accurate it is on your material (see "Checking it against your own
diagnoses"). Everything runs on your own machine; no picture leaves it.

## What you need

| | |
|---|---|
| Pictures | H&E, photographed through a microscope or exported as image tiles from a scanner: jpg, png, tif, bmp or gif, in one folder (sub-folders are read too). Fifty or more is sensible; fewer than twenty is refused. Scanner slide files stored as SVS or another tiled pyramidal TIFF are read too: up to 64 tissue tiles of each slide at random positions, of which 16 are used (`--tiles`; for whole surgical slides see "Whole slides" below). Other slide formats (ndpi, mrxs, DICOM) are not read. |
| Ten known non-cancer pictures | Ten or more pictures of that folder that you know hold no cancer. They fix the threshold, so they must be typical of **everything non-cancer you want the flag to stay quiet on**. See "Choosing the ten pictures". |
| The scale, if you know it | Microns per pixel of your camera and objective. If you do not know it, the tool reads it from the pictures. |
| A computer | Python 3.10 or later, about 8 GB of memory. A GPU or an Apple-silicon Mac helps: about 3 seconds a picture on a Mac mini (M-series), several times slower on a processor alone. |
| The two encoders | UNI needs a one-time access request on Hugging Face (`MahmoodLab/UNI`), then `python tools/phone/fetch_uni.py`. Phikon-v2 is open and is fetched on first use. Both are licensed for non-commercial research. |
| The teachers | The features of the teaching collections are in this repository: `python tools/portability/sync_stores.py restore` unpacks them (about 1 GB). |

```bash
git clone https://github.com/ORION2809/OSCC && cd OSCC
pip install -r tools/phone/requirements.txt -r tools/portability/requirements.txt
python tools/phone/fetch_uni.py
python tools/portability/sync_stores.py restore
```

## Running it

```bash
# the usual case: one microscope, one objective, scale known
python tools/portability/new_lab.py /path/to/pictures --normal /path/to/ten_normal.txt --um 0.25

# scale not known: the tool reads it, one value per image size
python tools/portability/new_lab.py /path/to/pictures --normal /path/to/ten_normal.txt

# pictures taken with several objectives: the tool reads the scale of every picture
python tools/portability/new_lab.py /path/to/pictures --normal /path/to/ten_normal.txt --mixed

# several pictures per patient: say how the patient is named in the file path, so that a patient's pictures stay together
python tools/portability/new_lab.py /path/to/pictures --normal known_normal_folder --case 'patient_(\d+)'
```

`--normal` takes a text file with one file name per line, or the name of a sub-folder that holds the known
non-cancer pictures. `--um-table scales.csv` gives a scale per picture (`file name,microns per pixel`). A second
run on the same folder reuses the features it already computed.

## What comes back

In `<your folder>/oralpath/` (or `--out`):

- **`scores.csv`**: one row per picture, highest score first: file, case, microns per pixel, tiles used, whether you
  handed it over as non-cancer, three scores, and the flag.
- **`report.json`**: how the scale was obtained, the threshold, how many pictures are flagged by each score, what
  the self-teaching step did, the experts' weights, and every note and warning.

A score is a position in the ranking of **this folder's** pictures, higher meaning more like cancer. It is not a
probability, and scores from two runs cannot be compared. The flag marks pictures above the threshold: the mean
score of your known non-cancer pictures plus 1.28 standard deviations, so that about nine in ten pictures like
them stay below it.

| Score | What it is | When to use it |
|---|---|---|
| `score_combination` | 32 experts (one per teaching collection, encoder and scale), weighted by how they agree on your pictures | The safe baseline: it does not depend on how common cancer is in your folder |
| `score_frozen` | The combination, then the self-teaching step exactly as it was confirmed on the collections kept aside | Only if at least a quarter of your pictures are cancer. With cancer at a tenth or less it falls well below the combination (by 0.07 on average, by 0.17 to 0.28 on three collections) |
| `score_version2` (default for the flag) | The combination, then a self-teaching step anchored on your known non-cancer pictures | The default: it keeps most of what self-teaching gains where cancer is common and stays with the combination where it is rare. Chosen in development; its confirmation on untouched data is planned, not done |

## What it was tested on

Each collection below was scored with none of its diagnoses used. "Inside" is a model trained on that collection's
own diagnoses with patients held out: what a laboratory could reach by labelling its own pictures.

| Material | Collections | Method (AUROC) | Inside |
|---|---|---|---|
| Cancer against normal tissue (NDB-UFES: against leukoplakia without dysplasia), camera pictures, finer than about 0.6 µm per pixel | Alexandria 400×, SinaiU-OMP, NDB-UFES fine, Rahman 400× | 0.84 to 1.00 | 0.83 to 1.00 |
| The same, coarser (low magnification, about 0.6 to 1.0 µm per pixel) | Alexandria 100×, NDB-UFES coarse, Rahman 100× | 0.89 to 0.98 | 0.93 to 1.00 |
| Cancer against normal tissue, scanned slides, a few tiles per slide | TCGA, CPTAC, OCDC patches | 0.97 to 1.00 | 0.99 to 1.00 |
| Cancer against a pre-cancerous condition (OSMF) or normal, one Indian collection with several cameras | ORCHID | 0.90 to 0.92 by picture; 0.97 to 0.98 by patient on its one clean camera | 0.96 to 0.97 by picture |
| **Cancer against benign tumours** | SinaiU-OMP, Gdańsk slides | **0.84 to 0.88** | 0.99 |
| **Whole surgical slides, 16 tiles a slide, non-tumour against carcinoma** | Gdańsk slides | **0.90 by slide, 0.95 by case** | 0.97 |
| The same slides with `--tiles 64 --slide-summary highest` (development: the setting was chosen on these slides) | Gdańsk slides | 0.96 by slide, 0.96 by case (`score_version2`) | 0.99 with the same tiles |

Full tables: [`SCOREBOARD.md`](SCOREBOARD.md). How the tests were fixed beforehand: [`CONFIRMATION.md`](CONFIRMATION.md).

## Where it is known to be wrong

1. **Benign tumours are called cancer.** No teaching collection holds one. About three in ten pictures of
   ameloblastoma and pleomorphic adenoma, and more than a third of benign jaw tumours on whole slides, are flagged.
   A second classifier that has seen benign tumours (`benign_aware.py`) closes about half of the gap in development;
   it is not part of this command.
2. **Rare cancer and the frozen score.** See the table of scores above.
3. **Low magnification** scores a few points lower than high magnification, and pictures coarser than about 1.1 or
   finer than about 0.05 µm per pixel were never tested: the tool refuses a folder whose middle scale lies outside
   that range, and leaves out single pictures outside 0.03 to 1.7.
4. **Whole slides.** A slide's label belongs to the case, and a few tiles need not show the tumour: on whole
   surgical specimens the method scored 0.90 by slide where a model trained inside scored 0.97. The command reads
   slide files, but that caution applies to every score it gives for them. For whole specimens there is a second
   setting, `--tiles 64 --slide-summary highest`: all 64 tiles are used and a slide is scored by its most
   suspicious tile. On the Gdańsk slides it lifted `score_version2` from 0.88 to 0.96 by slide for non-tumour
   slides against carcinoma, and from 0.84 to 0.94 with benign tumours as the other side; at the ten-slide
   threshold 84 to 90 in 100 carcinoma slides were flagged, up from 64 to 74. On 48 TCGA frozen-section slides,
   where 16 tiles already sufficed, it changed the scores by 0.01 at most. It is not the default because it was
   chosen on the Gdańsk slides themselves and has not yet been confirmed on another collection
   (`tiles_study.py`, `tiles_more.py`). It applies to folders of slide files only.
5. **It gives no warning.** Three label-free readings of how the experts agree were tested on every scored
   collection, and none follows the accuracy actually reached (`self_check.py`). A folder on which the method does
   badly looks, from the scores alone, like one on which it does well.
6. **Labels in the teaching collections describe the patient, not the picture**, and no pathologist has yet reviewed
   the pictures on which the method and those labels disagree.

## Choosing the ten pictures

The ten pictures define what "not cancer" looks like on your microscope and where the flag starts. A worked
example, on SinaiU-OMP (Egypt; 71 normal, 96 OSCC and 124 benign-lesion pictures, a collection no expert was taught
on), run through this command from its original pictures:

| Folder | The ten known non-cancer pictures | Flag catches of the cancers | Flag stays quiet on non-cancer | What it flags among the benign lesions |
|---|---|---|---|---|
| Normal and OSCC pictures only | ten normal pictures | 97% | 92% | (none in the folder) |
| Everything, benign lesions included | ten normal pictures | 97% | 49% | 61% to 82% of each kind |
| Everything, benign lesions included | ten drawn from all non-cancer pictures (6 normal, 4 benign) | 44% | 94% | 0% to 17% of each kind |

(`score_version2`; AUROC 0.985, 0.863 and 0.864.) If your folder holds benign tumours and your ten pictures are all
normal tissue, the flag means "not normal" and catches most benign tumours with the cancers. If your ten pictures
include benign tumours, the flag stays quiet on them and misses more than half of the cancers. Neither is a
repair: the method does not separate carcinoma from benign tumours well, and the choice only moves the threshold.

## Checking it against your own diagnoses

If you know the diagnosis of some pictures, the tool can be scored against them. Put a word that marks the cancer
pictures in their file or folder names (the tool never reads names for anything but the `--case` pattern), run the
command, then:

```bash
python tools/portability/new_lab_check.py evaluate /path/to/pictures/oralpath --cancer 'OSCC'
```

It prints the AUROC of the three scores with an interval, and what each would catch and spare at the threshold,
on the pictures you did not hand over as non-cancer. Thirty cancer and thirty non-cancer pictures give an interval
of roughly ±0.08 around an AUROC of 0.9.

## How the command was checked

- Its scoring path gives, slide for slide, the score of the method as confirmed on CPTAC (largest difference 0;
  `python tools/portability/new_lab_check.py scores`).
- Run from SinaiU-OMP's original pictures with the stored scale readings, it reproduces the stored results: 0.990
  for normal against OSCC and 0.881 with the benign lesions in the folder (`score_frozen`).
- Run from the same pictures with nothing but the pictures and ten normal ones, reading every picture's scale
  itself, it gives 0.989 and 0.889 (`evidence/new_lab_check_evaluate_*.json`).
- Run on 48 TCGA frozen-section slide files on disk (24 normal, 24 tumour; TCGA left out of the teachers), it gives
  0.977 for `score_frozen`, the figure the study obtained for TCGA held out, and 0.988 for `score_version2`
  (`fetch_tcga_sample.py` fetches the files).
- With `--slide-summary highest`, its scoring path gives the scores of the whole-slide study on the stored tiles of
  those 48 slides (largest difference 0); that option has not been run from slide files end to end.
