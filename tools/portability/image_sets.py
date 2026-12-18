"""The image collections of the portability study, as flat lists of records.

Each record: path, collection, group (images taken the same way: same collection, magnification and image
size), label (0 normal, 1 cancer, None for other classes), grade (wd/md/pd or None), case (patient or case id
when the collection gives one, else None).
"""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image

from paths import MULTI_OSCC, ORCHID, RAHMAN

ORCHID_CLASSES = {"normal": (0, None), "osmf": (None, None), "wdoscc": (1, "wd"), "mdoscc": (1, "md"), "pdoscc": (1, "pd")}


def _size(path: Path) -> tuple[int, int] | None:
    try:
        with Image.open(path) as im:
            return im.size
    except Exception:                      # a file that is still being downloaded
        return None


def orchid() -> list[dict]:
    out = []
    for p in sorted(ORCHID.rglob("*.png")):
        cls = next((part for part in p.parts if part.lower() in ORCHID_CLASSES), None)
        if cls is None:
            continue
        label, grade = ORCHID_CLASSES[cls.lower()]
        size = _size(p)
        if size is None:
            continue
        w, h = size
        out.append({"path": str(p), "collection": "orchid", "group": f"orchid_{w}x{h}", "cls": cls.lower(),
                    "label": label, "grade": grade, "case": p.parent.name, "width": w, "height": h})
    return out


def rahman() -> list[dict]:
    out = []
    for p in sorted(RAHMAN.rglob("*.jpg")):
        m = re.match(r"(Normal|OSCC)_(100|400)x_", p.name)
        if not m:
            continue
        size = _size(p)
        if size is None:
            continue
        w, h = size
        out.append({"path": str(p), "collection": f"rahman{m.group(2)}", "group": f"rahman{m.group(2)}_{w}x{h}",
                    "cls": m.group(1).lower(), "label": 0 if m.group(1) == "Normal" else 1, "grade": None, "case": None,
                    "width": w, "height": h})
    return out


def multi_oscc() -> list[dict]:
    out = []
    for p in sorted(MULTI_OSCC.rglob("*.jpg")):
        m = re.match(r"(\d\d)_(\d+X)\.jpg", p.name)
        if not m:
            continue
        size = _size(p)
        if size is None:
            continue
        w, h = size
        out.append({"path": str(p), "collection": f"multioscc{m.group(2)}", "group": f"multioscc{m.group(2)}_{w}x{h}",
                    "cls": "oscc", "label": 1, "grade": None, "case": p.parent.name, "width": w, "height": h})
    return out


def everything() -> list[dict]:
    return orchid() + rahman() + multi_oscc()
