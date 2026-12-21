"""A plain PDF from one of this study's Markdown notes, for readers who will not open GitHub.

  python tools/portability/md_to_pdf.py docs/portability/FOR_THE_PATHOLOGIST.md [out.pdf]

Handles what these notes use: headings, paragraphs, bullet and numbered lists, simple tables, images on a line of their
own, bold, italics and code spans. Not a general Markdown converter.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK, INK2 = colors.HexColor("#191919"), colors.HexColor("#666666")
REGULAR, BOLD = "Helvetica", "Helvetica-Bold"


def fonts() -> None:
    """A font that has the letters Helvetica lacks (the n-acute of Gdańsk, the multiplication sign), if the system has one."""
    global REGULAR, BOLD
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for folder in ("/System/Library/Fonts/Supplemental", "/Library/Fonts", "/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts"):
        for names in (("Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf", "Arial Bold Italic.ttf"), ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf"),
                      ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")):
            files = [Path(folder) / n for n in names]
            if all(f.exists() for f in files):
                for tag, f in zip(("Body", "Body-Bold", "Body-Italic", "Body-BoldItalic"), files):
                    pdfmetrics.registerFont(TTFont(tag, str(f)))
                pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic", boldItalic="Body-BoldItalic")
                REGULAR, BOLD = "Body", "Body-Bold"
                return


def inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)                      # links: keep the words
    text = re.sub(r"`([^`]+)`", r'<font face="Courier" size="8.5">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    return re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<i>\1</i>", text)


def build(src: Path, out: Path) -> None:
    fonts()
    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["Normal"], fontName=REGULAR, fontSize=10, leading=14, textColor=INK, spaceAfter=6)
    cell = ParagraphStyle("cell", parent=body, fontSize=9, leading=12, spaceAfter=0)
    h1 = ParagraphStyle("h1", parent=body, fontName=BOLD, fontSize=16, leading=20, spaceAfter=10)
    h2 = ParagraphStyle("h2", parent=body, fontName=BOLD, fontSize=12, leading=16, spaceBefore=10, spaceAfter=6)
    h3 = ParagraphStyle("h3", parent=body, fontName=BOLD, fontSize=10.5, leading=14, spaceBefore=6, spaceAfter=4)
    flow, para, items, numbered, rows = [], [], [], False, []
    width = A4[0] - 40 * mm

    def end_para():
        if para:
            flow.append(Paragraph(inline(" ".join(para)), body))
            para.clear()

    def end_list():
        nonlocal numbered
        if items:
            flow.append(ListFlowable([ListItem(Paragraph(inline(t), body), leftIndent=14) for t in items], bulletType="1" if numbered else "bullet", bulletFormat="%s." if numbered else None,
                                     bulletFontSize=9 if numbered else 6, leftIndent=16, bulletColor=INK2))
            flow.append(Spacer(1, 4))
            items.clear()

    def end_table():
        if rows:
            n = len(rows[0])
            share = [max(len(re.sub(r"[*`]", "", r[i])) for r in rows) for i in range(n)]
            share = [min(max(s, 16), 60) for s in share]
            t = Table([[Paragraph(inline(c if k else f"**{c}**"), cell) for c in r] for k, r in enumerate(rows)], colWidths=[width * s / sum(share) for s in share], repeatRows=1)
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.6, INK2), ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#c2c2c2")),
                                   ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
            flow.extend([t, Spacer(1, 8)])
            rows.clear()

    for line in src.read_text().split("\n"):
        s = line.rstrip()
        if s.startswith("|"):
            end_para(); end_list()
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                rows.append(cells)
            continue
        end_table()
        image = re.fullmatch(r"!\[[^\]]*\]\(([^)]+)\)", s.strip())
        bullet = re.match(r"^\s*([-*]|\d+\.)\s+(.*)", s)
        if not s.strip():
            end_para(); end_list()
        elif s.startswith("#"):
            end_para(); end_list()
            level = len(s) - len(s.lstrip("#"))
            flow.append(Paragraph(inline(s.lstrip("#").strip()), {1: h1, 2: h2}.get(level, h3)))
        elif image:
            end_para(); end_list()
            f = (src.parent / image.group(1)).resolve()
            if f.exists():
                im = Image(str(f))
                scale = min(1.0, width / im.imageWidth)
                im.drawWidth, im.drawHeight = im.imageWidth * scale, im.imageHeight * scale
                block = [im, Spacer(1, 8)]
                if flow and isinstance(flow[-1], Paragraph) and flow[-1].getPlainText().startswith("Figure"):
                    block = [KeepTogether([flow.pop(), *block])]             # a figure's legend stays on the page of its picture
                flow.extend(block)
        elif bullet and not para:
            if items and (bullet.group(1)[0].isdigit() != numbered):
                end_list()
            numbered = bullet.group(1)[0].isdigit()
            items.append(bullet.group(2))
        elif items and line.startswith("  "):
            items[-1] += " " + s.strip()                                          # a list item continued on the next line
        else:
            end_list()
            para.append(s.strip())
    end_para(); end_list(); end_table()
    SimpleDocTemplate(str(out), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm, title=src.stem.replace("_", " ").title(), invariant=1).build(flow)      # invariant: no date in the file, so the same text gives the same PDF


if __name__ == "__main__":
    source = Path(sys.argv[1])
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else source.with_suffix(".pdf")
    build(source, target)
    print("written:", target)
