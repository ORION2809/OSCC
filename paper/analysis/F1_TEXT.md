# Histology figure: ready to insert once the panels exist

1. `python paper/analysis/f1_crops.py` (needs data.mendeley.com), look at all six panels, then `python paper/analysis/f1_figure.py`.
2. Insert after Figure 2 (false alarms by diagnosis) as Figure 3; the later figures move up by one (Figure 3 to 4, 4 to 5, in captions and text).

**Caption.** SinaiU-OMP images as the pre-specified method saw them. A to E: for each diagnosis, the image with the median score of its class; F: the carcinoma with the lowest
score. Below each panel, how often the image was called carcinoma over random draws of ten normal reference images. Images were chosen by score before any was viewed, not for their
appearance. Central field, at the resolution estimated for the image; bar, 100 µm (approximate). H&E. From Hammad et al. [R-Sinai], CC BY 4.0; cropped and resized.

**Methods, one sentence.** "The images of Figure 3 were chosen by a rule on their scores, fixed before any was viewed."

No histological description is written until the pathologist has looked at the panels: what tissue features explain the calls is theirs to say.
If a panel turns out to be unusable (blank field, arrows on it), it stays and the caption says so; the rule allows no exchange.
