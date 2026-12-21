"""Score a pathologist's answers on the blinded review sheets against their keys.

  python tools/portability/score_review.py        # reads docs/portability/*_review_answers.csv; writes work/portability/out/review_scores.json

Written on 21 December 2026, before any sheet had been read by anyone, so that what is computed from the answers is fixed
beforehand. A sheet whose answers file is still empty is reported as not yet read.

Sheets of pictures (rahman, orchid; made by make_review_sheet.py). Each picture is on the sheet for one of three reasons: its
collection labels it not cancer and the model scores it as cancer; its collection labels it cancer and the model scores it as
not cancer; or label and model agree. The reader marks C (carcinoma visible in the field), N (none visible) or ? (cannot tell).
  primary     on the pictures where label and model disagree, the share on which the reader sides with the model (N where
              the label says cancer, C where it says not cancer), of the pictures marked C or N; with a 95% interval
  also        the same share for each of the two kinds of disagreement and for each magnification; on the pictures where
              label and model agree, the share on which the reader agrees with both (the control: it should be high); the
              number marked "?" everywhere
What it can show: if the reader sides with the model on most disputed pictures, the labels describe the patient and not the
field, as the study supposes; if with the labels, the model is wrong on them and the study's reading of those collections is.

Sheet of tiles (gumed_tile; made by gumed_tile_sheet.py): the most suspicious tile of a slide.
  1  carcinoma slides the method calls cancer: the share of tiles marked C
  2  carcinoma slides it does not call: the share marked C (C: carcinoma was in view and went unrecognised; N: the tiles
     read may have missed the tumour)
  3  benign tumours and non-tumour lesions it calls cancer: the share marked C, and what the reader writes the square shows
  4  non-cancer slides it does not call: the share marked N (the control)
Intervals are Wilson intervals; the items of one sheet are not independent (several per patient or case), so they are too narrow
and are given as a guide only.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import OUT, REPO  # noqa: E402

DOCS = REPO / "docs" / "portability"


def wilson(k: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    z, p = 1.959964, k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, centre - half), 3), round(min(1.0, centre + half), 3)]


def share(hits: int, n: int) -> dict:
    return {"of": n, "count": hits, "share": round(hits / n, 3) if n else None, "interval": wilson(hits, n)}


def read(which: str) -> tuple[list[dict], dict[int, dict]] | None:
    """The key rows and, by number, the reader's answer; None if nothing has been filled in."""
    key_file, ans_file = DOCS / f"{which}_review_key.csv", DOCS / f"{which}_review_answers.csv"
    if not (key_file.exists() and ans_file.exists()):
        return None
    key = list(csv.DictReader(key_file.open()))
    answers = {}
    for row in csv.reader(ans_file.open()):
        if not row or not row[0].strip().isdigit():
            continue
        mark = (row[1] if len(row) > 1 else "").strip().upper()[:1]
        if mark in ("C", "N", "?"):
            answers[int(row[0])] = {"mark": mark, "rest": [c.strip() for c in row[2:]]}                  # by position: what the square shows, then the comment
    return (key, answers) if answers else None


def pictures(which: str) -> dict:
    got = read(which)
    if got is None:
        return {"read": False}
    key, answers = got
    out: dict = {"read": True, "pictures_on_the_sheet": len(key), "answered": len(answers), "marked_cannot_tell": sum(a["mark"] == "?" for a in answers.values())}

    def sides_with_model(rows: list[dict]) -> dict:
        hits = n = 0
        for r in rows:
            a = answers.get(int(r["number"]))
            if a is None or a["mark"] == "?":
                continue
            says_cancer = r["why"].endswith("model says cancer")              # the label says not cancer
            n += 1
            hits += a["mark"] == ("C" if says_cancer else "N")
        return share(hits, n)

    disputed = [r for r in key if r["why"] != "label and model agree"]
    out["primary: reader sides with the model on the disputed pictures"] = sides_with_model(disputed)
    for why in sorted({r["why"] for r in disputed}):
        out[f"reader sides with the model: {why}"] = sides_with_model([r for r in disputed if r["why"] == why])
    for mag in sorted({r["magnification"] for r in key}):
        out[f"reader sides with the model, {mag}"] = sides_with_model([r for r in disputed if r["magnification"] == mag])
    hits = n = 0
    for r in key:
        a = answers.get(int(r["number"]))
        if r["why"] != "label and model agree" or a is None or a["mark"] == "?":
            continue
        is_cancer = r["label"].lower() not in ("normal", "osmf")
        n += 1
        hits += a["mark"] == ("C" if is_cancer else "N")
    out["control: reader agrees with label and model where they agree"] = share(hits, n)
    return out


def tiles() -> dict:
    got = read("gumed_tile")
    if got is None:
        return {"read": False}
    key, answers = got
    out: dict = {"read": True, "items_on_the_sheet": len(key), "answered": len(answers), "marked_cannot_tell": sum(a["mark"] == "?" for a in answers.values())}
    for why, mark, name in (("carcinoma slide, called cancer", "C", "1: carcinoma slides called cancer, tile marked carcinoma"),
                            ("carcinoma slide, not called", "C", "2: carcinoma slides not called, tile marked carcinoma"),
                            ("benign tumour, called cancer", "C", "3: benign tumours called cancer, tile marked carcinoma"),
                            ("non-tumour lesion, called cancer", "C", "3: non-tumour lesions called cancer, tile marked carcinoma"),
                            ("not cancer, not called", "N", "4: non-cancer slides not called, tile marked no carcinoma (control)")):
        rows = [r for r in key if r["why it is on the sheet"] == why]
        given = [answers[int(r["number"])] for r in rows if int(r["number"]) in answers and answers[int(r["number"])]["mark"] != "?"]
        out[name] = share(sum(a["mark"] == mark for a in given), len(given))
        if why.endswith("called cancer") and not why.startswith("carcinoma"):
            out[name + ": what the reader wrote"] = dict(Counter(a["rest"][0].lower() for a in given if a["rest"] and a["rest"][0]).most_common())
    return out


def main() -> int:
    out = {"rahman": pictures("rahman"), "orchid": pictures("orchid"), "gumed_tile": tiles()}
    for name, r in out.items():
        print(f"\n{name}: " + ("not yet read (the answers file is empty)" if not r["read"] else ""))
        for k, v in r.items():
            if k == "read" or not r["read"]:
                continue
            if isinstance(v, dict) and "share" in v:
                iv = f" [{v['interval'][0]:.2f}-{v['interval'][1]:.2f}]" if v["interval"] else ""
                print(f"   {k}: {v['count']} of {v['of']}" + (f" = {v['share']:.2f}{iv}" if v["of"] else ""))
            else:
                print(f"   {k}: {v}")
    (OUT / "review_scores.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
