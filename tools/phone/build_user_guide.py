"""Builds the OralPath 1.0 user guide as Markdown and as PDF from one text, so the two cannot drift apart.

  python tools/phone/build_user_guide.py
Writes USER_GUIDE.md and USER_GUIDE.pdf into releases/v1.0 (pictures come from releases/v1.0/images).
In the text, **double stars** mark bold.
"""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import RELEASE as OUT  # noqa: E402
IMG = OUT / "images"

GUIDE = [
    ("title", "OralPath 1.0: user guide", "Research test version, 17 December 2026. For testing only, not for diagnosis."),

    ("h2", "What this app does"),
    ("p", "OralPath looks at **one photo** of an H&E-stained oral biopsy slide and suggests which of five classes it most "
          "resembles: normal mucosa, oral submucous fibrosis (OSMF), or well, moderately or poorly differentiated "
          "squamous cell carcinoma (OSCC). Everything runs on the phone. The app has no internet access and uploads nothing."),
    ("note", "**This is a research prototype, not a diagnostic tool.** On clean slide images it named the exact class in "
             "37 of 79 tests. It is better at telling cancer from non-cancer: it caught 41 of 47 cancers and cleared 25 of "
             "32 non-cancers. Grading is weak: 18 of 41. Please use it to test the workflow and to tell us where it fails."),

    ("h2", "1. What you need"),
    ("bullets", [
        "An Android phone with Android 10 or later and about 1.5 GB of free space.",
        "The file **OralPath-v1.0.apk** (377 MB).",
        "A microscope with H&E slides. To try the app without one, use the pictures in the **sample-images** folder.",
    ]),

    ("h2", "2. Install the app"),
    ("steps", [
        "Copy **OralPath-v1.0.apk** to the phone, by USB cable or through Google Drive.",
        "On the phone, open the file from the Files app.",
        "Android asks whether this source may install apps. Allow it, go back, and tap **Install**.",
        "If Play Protect shows a warning (the app is not from the Play Store), open **More details** and choose **Install anyway**.",
        "Open OralPath. The first start prepares the model, which takes a few seconds and up to a minute on a slow phone. "
        "The app is ready when the card at the top says **Model ready**.",
    ]),
    ("images", [("01_home.png", "The home screen when the app is ready.")]),
    ("p", "If Android says the app cannot be installed, uninstall any earlier OralPath test build first. Uninstalling "
          "deletes the cases stored in the app."),

    ("h2", "3. Take a photo through the microscope"),
    ("steps", [
        "Bring the area of interest into focus by eye.",
        "Tap **Take photo**. Allow camera access the first time.",
        "Hold the phone camera over the eyepiece until the bright circle appears. An eyepiece phone adapter makes this much easier.",
        "Move the **Zoom** slider until tissue fills the whole frame and no black ring is visible.",
        "Tap the picture to focus. Use **Exposure** if the tissue looks too dark or washed out.",
        "Tap the round button to take the photo.",
    ]),
    ("images", [("03_camera.png", "The camera screen (pointed at a blank surface here). The white frame is what will be analysed.")]),

    ("h2", "4. Or choose an existing image"),
    ("p", "Tap **Choose image** and pick a picture from the phone. To try the app without a microscope, copy the pictures "
          "from the **sample-images** folder to the phone first."),

    ("h2", "5. Check the image"),
    ("p", "Before analysing, the app checks that the photo is something the model can be trusted on. A blue card saying "
          "**Photo quality looks OK** means you can go on. A red card lists what is wrong."),
    ("images", [
        ("04_review_ok.png", "A good photo."),
        ("09_review_ring.png", "Dark eyepiece ring: zoom in."),
        ("10_review_colour.png", "Yellow tint: fix the light."),
    ]),
    ("table", ["The app says", "What to do"], [
        ["This does not look like an H&E-stained slide", "Wrong picture, or the colours are far off. Retake the photo."],
        ["Looks blurry", "Refocus the microscope, tap to focus, hold still, retake."],
        ["Dark edges (eyepiece ring)", "Zoom in until tissue fills the frame."],
        ["Darker than the slide images the model was trained on", "Turn up the microscope light or the Exposure slider."],
        ["Brighter and more washed out", "Turn down the light or the Exposure slider."],
        ["Colour cast: empty glass looks yellow, red or blue", "Adjust the lamp or its filter until empty glass looks white."],
        ["Mostly blank or over-exposed", "Move to an area with tissue."],
    ]),
    ("p", "You can still analyse a photo that has warnings, but the result will be marked **not reliable**. In our tests "
          "these problems changed the model's answer in about half of the photos or more, so it is better to retake."),

    ("h2", "6. Add the case details"),
    ("p", "All fields are optional and appear on the report: patient ID, specimen or slide number, biopsy site, stain, "
          "magnification, who took the photo, and notes. The app remembers the name in **Photographed by**. "
          "Then tap **Analyse**. The answer takes about one second."),
    ("images", [("05_review_details.png", "Case details before analysing.")]),

    ("h2", "7. Read the result"),
    ("images", [
        ("06_result.png", "A result with higher certainty."),
        ("07_result_more.png", "Scroll down for all classes and the buttons."),
        ("08_result_low.png", "A result with low certainty."),
    ]),
    ("bullets", [
        "**Title:** the class the model finds most likely.",
        "**Model certainty** is one of three levels. **Higher** means the top class has 60% or more; in our test 10 of 11 "
        "such results were right. **Low** means under 60%; about 4 in 10 such results were right. "
        "**Not reliable for this photo** means the photo failed the quality check.",
        "**Summary:** names the second possibility whenever it has 20% or more, and gives **all cancer grades together**. "
        "Trust that combined figure more than the grade: the model separates cancer from non-cancer much better than it grades.",
        "**Based on 1 photo:** one field of view does not represent the whole slide.",
        "**All classes:** the share the model gives to each of the five classes.",
    ]),
    ("images", [
        ("11_review_not_slide.png", "A photo that is not a slide is stopped here."),
        ("12_result_unreliable.png", "If analysed anyway, the result card is red."),
    ]),

    ("h2", "8. Make a report"),
    ("p", "On the result screen tap **Share PDF** and choose where to send or save it. The one-page report has the photo, "
          "the case details, the AI result, and a box for the pathologist's own diagnosis and signature."),
    ("images", [("16_report.png", "The PDF report.")]),

    ("h2", "9. Case history"),
    ("p", "The home screen lists recent cases, and **All** opens the full list. Tap a case to open it again. "
          "**Delete case** removes the photo and result from the phone. Cases from photos that failed the quality check "
          "are marked **Photo not reliable** in red."),
    ("images", [
        ("13_home_cases.png", "Recent cases on the home screen."),
        ("14_history.png", "The full list."),
        ("15_delete.png", "Deleting a case."),
    ]),

    ("h2", "10. Settings"),
    ("p", "**Settings** on the home screen offers the model file and the number of processor threads. Version 1.0 contains "
          "only the fast model. Leave the threads at 4."),
    ("images", [("02_settings.png", "Settings.")]),

    ("h2", "11. Privacy"),
    ("bullets", [
        "The app has no internet permission. It asks only for the camera.",
        "Photos and case details are stored inside the app on the phone. They leave the phone only when you share a PDF.",
        "Uninstalling the app deletes all cases.",
    ]),

    ("h2", "12. What we would like you to record"),
    ("p", "The most useful thing you can give us is real phone photos together with your own diagnosis."),
    ("bullets", [
        "For each slide: your diagnosis, the app's result and certainty level, and the magnification.",
        "The microscope and phone you used.",
        "Any quality warnings, and whether retaking the photo changed the result.",
        "For some fields, take the photo twice and note whether the answer stayed the same.",
        "Anything confusing in the app or the report.",
    ]),
    ("p", "Please share the PDF reports with the **Pathologist's review** box filled in."),

    ("h2", "13. Known limits of version 1.0"),
    ("bullets", [
        "The exact class is right about half the time on clean slide images, and grading is weaker than that.",
        "The model was trained on scanned slide images, not phone photos. Changes in lighting, colour or framing often change its answer.",
        "It analyses one photo at a time, not a whole case.",
        "It gives an answer for any picture. The quality check stopped 11 of 12 non-slide pictures in our test, not all.",
        "It was trained on H&E slides only.",
    ]),

    ("h2", "14. If something goes wrong"),
    ("table", ["Problem", "Try this"], [
        ["App not installed", "Free up space, uninstall an older OralPath build, and install again. Very old 32-bit phones are not supported."],
        ["Model failed to load, or stays on Preparing the model", "Close the app and open it again. If it persists, reinstall."],
        ["Camera screen is black", "Allow the camera in the phone's Settings, under Apps, OralPath, Permissions."],
        ["The answer changes between two photos of the same field", "This happens in version 1.0. Please note it down for us."],
    ]),
]


def md_inline(text):
    return text


def pdf_inline(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def build_markdown():
    out = []
    for block in GUIDE:
        kind = block[0]
        if kind == "title":
            out += [f"# {block[1]}", "", f"*{block[2]}*", ""]
        elif kind == "h2":
            out += [f"## {block[1]}", ""]
        elif kind == "p":
            out += [md_inline(block[1]), ""]
        elif kind == "note":
            out += [f"> {md_inline(block[1])}", ""]
        elif kind == "bullets":
            out += [f"- {md_inline(t)}" for t in block[1]] + [""]
        elif kind == "steps":
            out += [f"{i}. {md_inline(t)}" for i, t in enumerate(block[1], 1)] + [""]
        elif kind == "images":
            width = 420 if block[1][0][0].startswith("16_") else 240
            cells = " ".join(f'<td align="center" valign="top"><img src="images/{f}" width="{width}"><br><sub>{c}</sub></td>' for f, c in block[1])
            out += [f"<table><tr>{cells}</tr></table>", ""]
        elif kind == "table":
            out += ["| " + " | ".join(block[1]) + " |", "|" + "---|" * len(block[1])]
            out += ["| " + " | ".join(row) + " |" for row in block[2]] + [""]
    (OUT / "USER_GUIDE.md").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")


def build_pdf():
    teal = colors.HexColor("#0E5E6F")
    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["Normal"], fontName="Helvetica", fontSize=10.5, leading=14.5, spaceAfter=6)
    h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=teal, spaceAfter=4)
    sub = ParagraphStyle("sub", parent=body, fontSize=10, textColor=colors.HexColor("#555555"), spaceAfter=10)
    h2 = ParagraphStyle("h2", parent=body, fontName="Helvetica-Bold", fontSize=13.5, leading=17, textColor=teal, spaceBefore=10, spaceAfter=5)
    cap = ParagraphStyle("cap", parent=body, fontSize=8.5, leading=10.5, alignment=TA_CENTER, textColor=colors.HexColor("#444444"), spaceAfter=0)
    cell = ParagraphStyle("cell", parent=body, fontSize=9.5, leading=12.5, spaceAfter=0)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold")
    page_w = A4[0] - 36 * mm

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawString(18 * mm, 10 * mm, "OralPath 1.0 user guide · research use only, not for diagnosis")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    story = []
    pending_heading = None            # keep a heading on the same page as what follows it

    def add(flowable):
        nonlocal pending_heading
        if pending_heading is not None:
            story.append(KeepTogether([pending_heading, flowable]))
            pending_heading = None
        else:
            story.append(flowable)

    def text_flowable(block):
        if block[0] == "p":
            return Paragraph(pdf_inline(block[1]), body)
        items = [ListItem(Paragraph(pdf_inline(t), body), leftIndent=14) for t in block[1]]
        return ListFlowable(items, bulletType="1" if block[0] == "steps" else "bullet", bulletFontName="Helvetica", bulletFontSize=10,
                            leftIndent=14, start=None if block[0] == "steps" else "•")

    def picture(name, width):
        from PIL import Image as PILImage
        with PILImage.open(IMG / name) as im:
            ratio = im.height / im.width
        return Image(str(IMG / name), width=width, height=width * ratio)

    skip = False
    for index, block in enumerate(GUIDE):
        if skip:
            skip = False
            continue
        kind = block[0]
        nxt = GUIDE[index + 1] if index + 1 < len(GUIDE) else None
        # Text followed by one screenshot: put the screenshot beside the text instead of below it.
        if kind in ("p", "bullets", "steps") and nxt and nxt[0] == "images" and len(nxt[1]) == 1 and not nxt[1][0][0].startswith("16_"):
            name, caption = nxt[1][0]
            side = Table([[[text_flowable(block)], [picture(name, 140), Spacer(1, 3), Paragraph(pdf_inline(caption), cap)]]], colWidths=[page_w - 160, 160])
            side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, 0), 0), ("RIGHTPADDING", (0, 0), (0, 0), 10),
                                      ("LEFTPADDING", (1, 0), (1, 0), 10), ("RIGHTPADDING", (1, 0), (1, 0), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
            add(side)
            skip = True
            continue
        if kind == "title":
            story += [Paragraph(pdf_inline(block[1]), h1), Paragraph(pdf_inline(block[2]), sub)]
        elif kind == "h2":
            pending_heading = Paragraph(pdf_inline(block[1]), h2)
        elif kind == "p":
            add(Paragraph(pdf_inline(block[1]), body))
        elif kind == "note":
            t = Table([[Paragraph(pdf_inline(block[1]), body)]], colWidths=[page_w])
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FBE9E7")), ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#C62828")),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            add(t)
            story.append(Spacer(1, 6))
        elif kind in ("bullets", "steps"):
            items = [ListItem(Paragraph(pdf_inline(t), body), leftIndent=14) for t in block[1]]
            add(ListFlowable(items, bulletType="1" if kind == "steps" else "bullet", bulletFontName="Helvetica", bulletFontSize=10, leftIndent=14, start=None if kind == "steps" else "•"))
        elif kind == "images":
            report = block[1][0][0].startswith("16_")
            width = 290 if report else 140
            row, caps = [], []
            for f, c in block[1]:
                from PIL import Image as PILImage
                with PILImage.open(IMG / f) as im:
                    ratio = im.height / im.width
                img = Image(str(IMG / f), width=width, height=width * ratio)
                row.append(img)
                caps.append(Paragraph(pdf_inline(c), cap))
            t = Table([row, caps], colWidths=[width + 14] * len(row), hAlign="LEFT")
            t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, 0), 0, colors.white),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 1), (-1, 1), 3), ("BOTTOMPADDING", (0, 1), (-1, 1), 8)]))
            for i in range(len(row)):   # thin frame around each screenshot so its white edge shows on the page
                t.setStyle(TableStyle([("LINEBELOW", (i, 0), (i, 0), 0.3, colors.HexColor("#BBBBBB"))]))
            add(t)
        elif kind == "table":
            data = [[Paragraph(pdf_inline(h), head) for h in block[1]]] + [[Paragraph(pdf_inline(c), cell) for c in row] for row in block[2]]
            t = Table(data, colWidths=[page_w * 0.42, page_w * 0.58], repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D3ECF1")), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9FB8BE")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
            add(t)
            story.append(Spacer(1, 6))
    doc = SimpleDocTemplate(str(OUT / "USER_GUIDE.pdf"), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm,
                            title="OralPath 1.0 user guide", author="OralPath research project")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build_markdown()
    build_pdf()
    from pypdf import PdfReader
    pdf = OUT / "USER_GUIDE.pdf"
    print("USER_GUIDE.md", (OUT / "USER_GUIDE.md").stat().st_size, "bytes | USER_GUIDE.pdf", round(pdf.stat().st_size / 1e6, 2), "MB,", len(PdfReader(str(pdf)).pages), "pages")
