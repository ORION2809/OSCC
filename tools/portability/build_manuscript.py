"""The manuscript and its supplement from their sources: numbered references, and PDFs without the traceability tags.

  python tools/portability/build_manuscript.py

docs/portability/MANUSCRIPT.src.md cites references by key ([R-Hua], [R-Parisi, R-Wu]) and numbers by item of
PAPER_NUMBERS.md ([N87]). This script
  - numbers the references in order of first citation from docs/portability/references.json and writes MANUSCRIPT.md
    with the reference list (the [N..] tags stay: they are the trace from every number to its result file);
  - writes MANUSCRIPT.pdf and, if SUPPLEMENT.md exists, SUPPLEMENT.pdf, with the [N..] tags and the drafting note removed,
    as a reader or a journal would see them.
A reference key that is cited but not in references.json, or listed there but never cited, stops the build.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from md_to_pdf import build  # noqa: E402

DOCS = Path(__file__).resolve().parents[2] / "docs" / "portability"
CITE = re.compile(r"\[(R-[A-Za-z]+(?:[;,]\s*R-[A-Za-z]+)*)\]")
TAG = re.compile(r"\s*\[N\d+[^\]]*\]")


def clean(text: str) -> str:
    """Without the traceability tags and the drafting note (the italic paragraph under the title)."""
    text = TAG.sub("", text)
    return re.sub(r"\n\*Draft of .*?\*\n", "\n", text, flags=re.S)


def pdf(markdown: str, out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / out.with_suffix(".md").name
        f.write_text(markdown.replace("](figures/", f"]({DOCS / 'figures'}/"))
        build(f, out)


def main() -> int:
    refs = json.loads((DOCS / "references.json").read_text())
    order: list[str] = []

    def number(m: re.Match) -> str:
        keys = [k.strip()[2:] for k in re.split(r"[;,]", m.group(1))]
        for k in keys:
            if k not in refs:
                raise SystemExit(f"cited but not in references.json: {k}")
            if k not in order:
                order.append(k)
        nums = sorted(order.index(k) + 1 for k in keys)
        return "[" + ", ".join(str(n) for n in nums) + "]"

    body = CITE.sub(number, (DOCS / "MANUSCRIPT.src.md").read_text().rstrip("\n"))
    unused = [k for k in refs if k not in order]
    if unused:
        raise SystemExit(f"in references.json but never cited: {unused}")
    text = body + "\n\n" + "\n".join(f"{i + 1}. {refs[k]}." for i, k in enumerate(order)) + "\n"
    (DOCS / "MANUSCRIPT.md").write_text(text)
    main_text = text.split("## Declarations")[0].split("## 1. Introduction")[1]
    words = len(re.sub(r"\|.*", "", clean(main_text)).split())
    abstract = len(clean(text.split("## Abstract")[1].split("## 1. Introduction")[0]).split())
    print(f"MANUSCRIPT.md: {len(order)} references; abstract {abstract} words; main text without tables about {words} words")
    pdf(clean(text), DOCS / "MANUSCRIPT.pdf")
    if (DOCS / "SUPPLEMENT.src.md").exists():
        from supplement_tables import TABLES
        sup = (DOCS / "SUPPLEMENT.src.md").read_text()
        for name, make in TABLES.items():
            if "{{" + name + "}}" in sup:
                sup = sup.replace("{{" + name + "}}", make())
        left = re.findall(r"\{\{[A-Z_]+\}\}", sup)
        if left:
            raise SystemExit(f"no table for {left}")
        (DOCS / "SUPPLEMENT.md").write_text(sup)
        pdf(clean(sup), DOCS / "SUPPLEMENT.pdf")
        print("SUPPLEMENT.md and SUPPLEMENT.pdf written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
