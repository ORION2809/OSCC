"""A blinded review sheet for a pathologist: are Rahman's disputed labels wrong, or is the model?

  python tools/portability/make_review_sheet.py

Five classifiers trained on five other labs are combined (portable.py, without adaptation) and score every
Rahman picture. The sheet holds, for each magnification, the 20 pictures labelled normal that score most
cancer-like, the 20 labelled cancer that score least cancer-like, and 20 pictures where label and model agree
(10 of each label), all shuffled and numbered. Neither the label nor the score is shown.

Writes docs/portability/rahman_review.pdf (for the reviewer) and rahman_review_key.csv (not for the reviewer:
number, file, label, model percentile, why it was included), plus an empty answers file to fill in.
"""
from __future__ import annotations

import csv
import io
import random
import sys
import warnings
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from paths import RAHMAN, REPO  # noqa: E402

warnings.filterwarnings("ignore")
DOCS = REPO / "docs" / "portability"


def combined_scores(cols: dict, tgt: str) -> np.ndarray:
    test = cols[tgt]
    sources = [k for k in cols if L.LAB[k] != L.LAB[tgt] and k not in L.TEST_ONLY]
    s = []
    for src in sources:
        tr, te = L.standardise([cols[src]], test, own=False)
        model = L.fit_select(tr[0], cols[src]["y"], L.bag_weights([cols[src]])[0])
        s.append(P.ranks(L.score_bags(model, te, "top")))
    s = np.stack(s, axis=1)
    return s @ P.agreement_weights(s)


def main() -> int:
    cols = L.load_collections()
    rng = random.Random(18)
    items = []
    for tgt, mag in (("rahman400", "400x"), ("rahman100", "100x")):
        z = combined_scores(cols, tgt)
        y, names = cols[tgt]["y"], cols[tgt]["group"]
        pct = np.array([100.0 * (z < v).mean() for v in z])
        order = np.argsort(z)
        normal_high = [i for i in order[::-1] if y[i] == 0][:20]
        cancer_low = [i for i in order if y[i] == 1][:20]
        normal_low = [i for i in order if y[i] == 0][:60]
        cancer_high = [i for i in order[::-1] if y[i] == 1][:120]
        agree = rng.sample(normal_low, 10) + rng.sample(cancer_high, 10)
        for i, why in [(i, "labelled normal, model says cancer") for i in normal_high] + [(i, "labelled cancer, model says not cancer") for i in cancer_low] + \
                      [(i, "label and model agree") for i in agree]:
            items.append({"file": str(names[i]), "magnification": mag, "label": "cancer" if y[i] == 1 else "normal", "model_percentile": round(float(pct[i]), 1), "why": why})
    rng.shuffle(items)
    for n, it in enumerate(items, 1):
        it["number"] = n

    pdf = DOCS / "rahman_review.pdf"
    c = canvas.Canvas(str(pdf), pagesize=A4)
    w, h = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, h - 70, "Review of 120 oral histology pictures")
    c.setFont("Helvetica", 11)
    text = ["These are H&E photomicrographs of oral tissue from a public collection (Rahman et al. 2020), at x100 or x400.",
            "For each picture, please judge the picture alone, not what the patient may have had:",
            "",
            "    C  = carcinoma is visible in this field",
            "    N  = no carcinoma visible in this field (normal, reactive or benign tissue)",
            "    ?  = cannot tell from this picture (out of focus, too little tissue, other reason)",
            "",
            "Write one letter per picture in the answers file (rahman_review_answers.csv) or on the page.",
            "A short comment is welcome where the choice was hard. The pictures are in random order.",
            "There are no trick pictures and no expected number of each answer."]
    y0 = h - 110
    for line in text:
        c.drawString(50, y0, line)
        y0 -= 17
    c.showPage()
    per_page, iw, ih = 6, 250, 188
    for k, it in enumerate(items):
        slot = k % per_page
        if slot == 0 and k:
            c.showPage()
        col, row = slot % 2, slot // 2
        x = 40 + col * (iw + 20)
        y = h - 50 - (row + 1) * (ih + 55) + 40
        im = Image.open(RAHMAN / it["file"]).convert("RGB")
        if im.size[0] < im.size[1]:
            im = im.rotate(90, expand=True)
        buf = io.BytesIO()                                       # as JPEG, or the file grows to hundreds of megabytes
        im.resize((1000, 750), Image.LANCZOS).save(buf, format="JPEG", quality=88)
        buf.seek(0)
        c.drawImage(ImageReader(buf), x, y, width=iw, height=ih)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(x, y - 14, f"{it['number']}")
        c.setFont("Helvetica", 10)
        c.drawString(x + 30, y - 14, f"x{it['magnification'][:-1]}        C  [  ]      N  [  ]      ?  [  ]")
    c.save()
    with (DOCS / "rahman_review_key.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["number", "file", "magnification", "label", "model_percentile", "why"])
        wr.writeheader()
        wr.writerows(sorted(items, key=lambda r: r["number"]))
    with (DOCS / "rahman_review_answers.csv").open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["number", "answer (C, N or ?)", "comment"])
        wr.writerows([[it["number"], "", ""] for it in sorted(items, key=lambda r: r["number"])])
    print(f"{len(items)} pictures; {pdf} ({pdf.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
