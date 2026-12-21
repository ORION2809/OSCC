"""Encoder features from the mouth, throat, salivary-gland and jaw slides of the Medical University of Gdańsk.

  python tools/portability/gumed_features.py list              # write the slide list from the public catalogue
  python tools/portability/gumed_features.py [parallel slides, default 5]
  python tools/portability/gumed_features.py more [parallel slides, default 4]   # 48 further tiles per slide (not the other malignant tumours)

The collection ("ZMDL-GUMED"): about 19,800 scanned slides of every organ, published one by one, each with a DOI,
in the open research data catalogue of Gdańsk University of Technology (mostwiedzy.pl, "Bridge of Data" project),
licence CC BY-NC-SA 4.0, ethics approval NKBBN/421-306/2020. Each record gives the diagnosis (ICD-O), the organ,
the stain, the patient's age and sex, and the scanner (nearly all 3DHistech Pannoramic 250, "20x"). There are no
patient numbers. It is the first public collection found that holds benign tumours of the
salivary glands, jaws and mouth next to squamous cell carcinoma of the same region.

Which slides (fixed by rule, from the catalogue text alone, before any slide was read):
  stain H&E, material FFPE, and the site is one of
    - topography "LIP, ORAL CAVITY AND PHARYNX" (mouth, tongue, gum, palate, lip, tonsil, pharynx, salivary glands)
    - organ "LARYNX"
    - tissue mandible, maxilla or jaw, or an odontogenic diagnosis wherever it was filed
  class, from the diagnosis text (the lists are below):
    scc            squamous cell carcinoma of any kind                               -> cancer
    benign_tumour  benign tumours of salivary gland, jaw and soft tissue             -> not cancer
    non_tumour     cysts, inflammation and reactive lesions                           -> not cancer
    other_cancer   every other malignant tumour (salivary carcinomas, lymphomas, melanoma, sarcomas):
                   read and stored, in no planned question
  left out: slides with no diagnosis, with a site name in place of a diagnosis, or with a tumour of uncertain behaviour.
  case: the virtual microscope lists, for every slide, the other slides of the same case; linked slides form one case.
  (The catalogue has no patient numbers; age, sex and diagnosis together are kept as "group", a coarser stand-in.)

No slide is downloaded (they are 0.5 to 13 GB each). The catalogue's virtual microscope serves any region of a slide
(IIIF image interface) and a small record per slide. Per slide:
  - the size in pixels and in millimetres, which give the scale. It is not the same on every slide: most are at
    0.243 um per pixel, others at 0.27, 0.39 or 0.50, whatever the "20x" of the catalogue text says
  - a 1024-pixel overview, from which the cells of a grid that are at least half tissue are found; a cell is the
    square that covers 124 um (512 scan pixels at 0.243)
  - 16 of those cells, drawn at random (seeded by the slide's id), each fetched as one 256-pixel tile, so at 0.486 um
    per pixel (the layout of the CPTAC slides, which were 240-pixel tiles at 0.49). A fetched tile that is less
    than half tissue is replaced by the next cell; at most 48 fetches.
The slide file itself is never requested: its download address sends a whole multi-gigabyte archive, and a request
that is cut short keeps the catalogue's server busy for minutes (found the hard way on the first trial).
From each tile, as for CPTAC:
  std     the central 184 pixels resized to 224: 0.40 um per pixel, the first standard scale
  um57    the whole tile resized to 224: 0.556 um per pixel, the nearest this layout gives to the second (0.57)
Requests are kept light for the catalogue's server: 5 slides at a time, one request each at any moment.
Store: work/portability/out/store_gumed[__encoder]/ (index.json and part files), nothing but features.
"more" continues each slide's random order of tissue cells where the first read stopped and stores up to 48 further tiles in
store_gumed_more[__encoder]/, so that the first 16, 32 or 64 tiles of a slide can be compared (load_gumed(encoder, tiles=64)).
It was added on 19 December after the first results: on whole surgical slides the tumour fills a minority of sixteen random tiles.
ORALPATH_ENCODERS=uni,phikon computes a second encoder in the same pass.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402
from tiles import tissue_fraction  # noqa: E402

ENCODERS = [e for e in os.environ.get("ORALPATH_ENCODERS", "uni").split(",") if e]
SLIDES = LISTS / "gumed_slides.json"
DATACITE = "https://api.datacite.org/dois"
IIIF = "https://wirtualnymikroskop.mostwiedzy.pl/image/iiif/"
AGENT = {"User-Agent": "research-reader/1.0"}
N_TILES, MAX_FETCH, STD_UM, TILE_UM, TILE_PX = 16, 48, 0.40, 0.486, 256

FIELDS = ["Age", "Clinical description", "Gender", "Classification", "Classification code", "Diagnosis", "Result of the histopathological examination",
          "Material", "Collecting method", "Topography", "Organ", "Tissue", "Type of staining", "Staining", "Antibody", "Equipment", "Lens", "Source"]
HEADINGS = re.compile(r"(Patient:|Diagnosis:|Sample:|Technology:|Organization:)\s*$")
ORAL = "LIP, ORAL CAVITY AND PHARYNX"
ODONTOGENIC = re.compile(r"amelobl|odontog|odontoma|dentiger|radicular|keratocyst", re.I)
BENIGN = {"Warthin tumor", "Pleomorphic adenoma", "Myoepithelioma, NOS", "Basal cell adenoma", "Oncocytoma", "Acidophil adenoma", "Cystadenoma, NOS",
          "Sialadenoma papilliferum", "Ameloblastoma, NOS", "Ameloblastic fibro-odontoma", "Odontogenic myxoma", "Myxoma, NOS", "Odontoma, NOS",
          "Squamous cell papilloma, NOS", "Squamous papilloma", "Granular cell tumor, NOS", "Fibroma, NOS", "Fibrolipoma", "Leiomyoma, NOS",
          "Cavernous hemangioma", "Adult rhabdomyoma", "Angiofibroma, NOS", "Juvenile angiofibroma", "Chondroid syringoma, NOS"}
NON_TUMOUR = {"Radicular cyst", "Developmental odontogenic cysts", "Mucocele of salivary gland", "Chronic tonsillitis", "Chronic diseases of tonsils and adenoids",
              "Chronic disease of tonsils and adenoids, unspecified", "Acute tonsillitis, unspecified", "Chronic pharyngitis", "Sialoadenitis", "Sialolithiasis",
              "Other diseases of jaws", "Diseases of pulp and periapical tissues", "Foreign body granuloma of soft tissue, not elsewhere classified",
              "Epidermal thickening, unspecified", "Amyloidosis", "Giant cell granuloma, central", "Pyogenic granuloma", "Nodules of vocal cords",
              "Acute epiglottitis", "Sinus, fistula and cyst of branchial cleft"}
MALIGNANT = re.compile(r"carcinoma|lymphoma|leukemia|melanoma|sarcoma|plasmacytoma|chordoma|burkitt", re.I)
# Kinds of benign tumour, for reading the results: salivary gland, jaw (odontogenic), lining and soft tissue.
KIND = {**{d: "benign salivary tumour" for d in ("Warthin tumor", "Pleomorphic adenoma", "Myoepithelioma, NOS", "Basal cell adenoma", "Oncocytoma", "Acidophil adenoma",
                                                 "Cystadenoma, NOS", "Sialadenoma papilliferum")},
        **{d: "benign jaw tumour" for d in ("Ameloblastoma, NOS", "Ameloblastic fibro-odontoma", "Odontogenic myxoma", "Myxoma, NOS", "Odontoma, NOS")},
        **{d: "papilloma" for d in ("Squamous cell papilloma, NOS", "Squamous papilloma")}}


def store_path(encoder: str = "uni") -> Path:
    return OUT / ("store_gumed" if encoder == "uni" else f"store_gumed__{encoder}")


def parse(description: str) -> dict:
    """The catalogue's description is one run of "Label: value" pairs in a fixed order."""
    marks, start = [], 0
    for label in FIELDS:
        i = description.find(label + ": ", start)
        if i >= 0:
            marks.append((label, i, i + len(label) + 2))
            start = i + len(label) + 2
    out = {}
    for k, (label, _, b) in enumerate(marks):
        end = marks[k + 1][1] if k + 1 < len(marks) else len(description)
        out[label] = HEADINGS.sub("", description[b:end]).strip()
    return out


def classify(p: dict) -> str | None:
    """scc, benign_tumour, non_tumour, other_cancer, or None for a slide that is left out."""
    if p.get("Type of staining") != "positive/HE" or p.get("Material") != "FFPE":
        return None
    d, tissue = p.get("Diagnosis") or "", p.get("Tissue") or ""
    site = p.get("Topography") == ORAL or p.get("Organ") == "LARYNX" or tissue in ("Mandible", "Maxilla", "Jaw, NOS") or bool(ODONTOGENIC.search(d))
    if not site or not d:
        return None
    if re.search(r"squamous cell carcinoma", d, re.I):
        return "scc"
    if d in BENIGN:
        return "benign_tumour"
    if d in NON_TUMOUR:
        return "non_tumour"
    if MALIGNANT.search(d):
        return "other_cancer"
    return None                                                  # a site name in place of a diagnosis, or uncertain behaviour


def catalogue() -> list[dict]:
    """Every tissue-slide record of the collection, from DataCite (the DOI registry): about 22,300 records, a quarter of an hour.
    The registry's text search cannot do the selecting: the description runs its fields together without spaces
    ("...positive/HEStaining..."), so words at the joins are not found. The list is kept in lists/gumed_catalogue.json."""
    cache = LISTS / "gumed_catalogue.json"
    if cache.exists():
        return json.loads(cache.read_text())
    url, rows = None, []
    while True:
        r = requests.get(url or DATACITE, params=None if url else {"client-id": "psnc.mw", "query": 'titles.title:"Tissue image"', "page[cursor]": "1", "page[size]": "1000"},
                         headers=AGENT, timeout=300)
        r.raise_for_status()
        d = r.json()
        for x in d["data"]:
            a = x["attributes"]
            rows.append({"doi": a["doi"], "url": a.get("url") or "", "title": (a.get("titles") or [{}])[0].get("title", ""),
                         "description": (a.get("descriptions") or [{}])[0].get("description", "")})
        print(f"  catalogue: {len(rows)} of {d['meta'].get('total')} records", flush=True)
        url = d.get("links", {}).get("next")
        if not url or not d["data"]:
            break
    cache.write_text(json.dumps(rows))
    return rows


def slide_uuid(page_url: str, session: requests.Session) -> str | None:
    for _ in range(3):
        try:
            r = session.get(page_url, headers=AGENT, timeout=60)
            m = re.search(r"/image/iiif/([0-9a-f-]{36})/", r.text) or re.search(r"show-image/([0-9a-f-]{36})", r.text)
            if m:
                return m.group(1)
        except requests.RequestException:
            time.sleep(2)
    return None


def write_list() -> int:
    rows, seen = [], set()
    for r in catalogue():
        m = re.search(r"\[(\d+)\]", r["title"])
        key = m.group(1) if m else r["doi"]
        if key in seen:                                          # a slide has two DOIs (the record and its version): keep one
            continue
        p = parse(r["description"])
        cls = classify(p)
        if cls is None:
            continue
        seen.add(key)
        rows.append({"id": key, "doi": r["doi"], "url": r["url"], "cls": cls, "diagnosis": p.get("Diagnosis"), "organ": p.get("Organ"), "tissue": p.get("Tissue"),
                     "topography": p.get("Topography"), "age": p.get("Age"), "sex": p.get("Gender"), "collected": p.get("Collecting method"), "scanner": p.get("Equipment"),
                     "source": p.get("Source"), "group": f"{p.get('Age')}|{p.get('Gender')}|{p.get('Diagnosis')}"})
    rows.sort(key=lambda r: (r["cls"], r["diagnosis"], r["id"]))
    old = {r["id"]: r for r in json.loads(SLIDES.read_text())} if SLIDES.exists() else {}
    cache_file = LISTS / "gumed_viewer_records.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    session = requests.Session()
    for k, r in enumerate(rows):                                 # one page at a time: the catalogue answers several at once with errors
        r["uuid"] = old.get(r["id"], {}).get("uuid") or slide_uuid(r["url"], session)
        if r["uuid"] and r["id"] not in cache:
            cache[r["id"]] = viewer_record(r["uuid"], session)
            time.sleep(0.2)
        if (k + 1) % 100 == 0:
            print(f"  viewer records: {k + 1} of {len(rows)}", flush=True)
            cache_file.write_text(json.dumps(cache))
    cache_file.write_text(json.dumps(cache))
    # Case: slides the viewer lists as related belong to one case. Linked sets are merged (union-find over slide addresses).
    parent: dict[str, str] = {}

    def find(a: str) -> str:
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for r in rows:
        v = cache.get(r["id"]) or {}
        for other in v.get("related") or []:
            parent[find(other)] = find(r["uuid"])
    members: dict[str, list[str]] = {}
    for r in rows:
        members.setdefault(find(r["uuid"]), []).append(r["id"])
    for r in rows:
        v = cache.get(r["id"]) or {}
        r["case"] = "case-" + min(members[find(r["uuid"])])
        r["width"], r["height"] = v.get("width_px"), v.get("height_px")
        r["mpp"] = round(v["width_mm"] * 1000.0 / v["width_px"], 4) if v.get("width_mm") and v.get("width_px") else None
    SLIDES.write_text(json.dumps(rows, indent=0))
    for cls in ("scc", "benign_tumour", "non_tumour", "other_cancer"):
        k = [r for r in rows if r["cls"] == cls]
        print(f"{cls:14s} {len(k):4d} slides, {len({r['case'] for r in k}):3d} cases ({len({r['group'] for r in k})} by age, sex and diagnosis)")
    ok = [r for r in rows if r["uuid"] and r["mpp"] and 0.1 < r["mpp"] < 0.7]
    print(f"{len(rows)} slides in all; {len(rows) - len(ok)} without a viewer address or a usable scale")
    return 0


def viewer_record(uuid: str, session: requests.Session) -> dict:
    """What the virtual microscope knows of a slide and this study needs: its size in pixels and in millimetres (hence its
    scale) and the slides of the same case. The clinical notes and findings in the same record are not kept."""
    def get(url: str) -> dict:
        for attempt in range(4):
            try:
                r = session.get(url, headers=AGENT, timeout=60)
                if r.status_code == 200:
                    return r.json()
            except requests.RequestException:
                pass
            time.sleep(2 + 2 * attempt)
        return {}

    root = "https://wirtualnymikroskop.mostwiedzy.pl/repository/slides/" + uuid
    d = get(root + "/description/").get("description") or {}
    rel = get(root + "/related")
    info = get(IIIF + uuid + "/info.json")
    return {"width_mm": d.get("width"), "height_mm": d.get("height"),
            "related": [x["id"] for grp in rel.get("slides", []) for x in grp if x.get("id")], "related_total": rel.get("total_count"),
            "width_px": info.get("width"), "height_px": info.get("height")}


class Slide:
    """One slide of the catalogue, read through its IIIF address."""

    def __init__(self, row: dict):
        self.session = requests.Session()
        self.base = IIIF + row["uuid"]
        self.fetched = 0
        self.width, self.height, self.mpp = int(row["width"]), int(row["height"]), float(row["mpp"])
        self.cell = int(round(TILE_PX * TILE_UM / self.mpp))      # side, in scan pixels, of the square that becomes one 256-pixel tile

    def _get(self, url: str) -> requests.Response:
        for attempt in range(4):
            try:
                r = self.session.get(url, headers=AGENT, timeout=180)
                if r.status_code == 200:
                    self.fetched += len(r.content)
                    return r
            except requests.RequestException:
                pass
            time.sleep(2 + 3 * attempt)
        raise OSError(f"failed: {url[-70:]}")

    def cells(self) -> list[tuple[int, int]]:
        """Top-left corners of the grid cells that are at least half tissue on the overview."""
        thumb = Image.open(io.BytesIO(self._get(self.base + "/full/!1024,1024/0/default.jpg").content)).convert("RGB")
        a = np.asarray(thumb, dtype=np.float32)
        tissue = (-np.log10((a + 1.0) / 256.0).sum(axis=2) > 0.25) & (a.max(axis=2) > 40)      # stained, and not the black of a slide edge
        fx, fy = thumb.width / self.width, thumb.height / self.height
        out = []
        for y in range(0, self.height - self.cell + 1, self.cell):
            for x in range(0, self.width - self.cell + 1, self.cell):
                block = tissue[int(y * fy):max(int((y + self.cell) * fy), int(y * fy) + 1), int(x * fx):max(int((x + self.cell) * fx), int(x * fx) + 1)]
                if block.size and block.mean() >= 0.5:
                    out.append((x, y))
        return out

    def tile(self, x: int, y: int) -> Image.Image:
        r = self._get(f"{self.base}/{x},{y},{self.cell},{self.cell}/{TILE_PX},/0/default.jpg")
        return Image.open(io.BytesIO(r.content)).convert("RGB")

    def close(self) -> None:
        self.session.close()


def read(row: dict) -> dict:
    try:
        sl = Slide(row)
        cells = sl.cells()
        rng = np.random.default_rng(zlib.crc32(row["id"].encode()))
        order = rng.permutation(len(cells))
        tiles, tried = [], 0
        for k in order[:MAX_FETCH]:
            if len(tiles) >= N_TILES:
                break
            t = sl.tile(*cells[k])
            tried += 1
            if t.size == (TILE_PX, TILE_PX) and tissue_fraction(t) >= 0.5:
                tiles.append(t)
        tile_um = sl.mpp * sl.cell / TILE_PX
        info = {**row, "cell": sl.cell, "tissue_cells": len(cells), "tried": tried, "n": len(tiles),
                "tile_um": round(tile_um, 4), "um57_actual": round(tile_um * TILE_PX / 224, 4), "fetched_mb": round(sl.fetched / 1e6, 2)}
        sl.close()
        side = int(round(224 * STD_UM / tile_um))
        lo = (TILE_PX - side) // 2
        std = [t.crop((lo, lo, lo + side, lo + side)).resize((224, 224), Image.BICUBIC if side < 224 else Image.LANCZOS) for t in tiles]
        wide = [t.resize((224, 224), Image.LANCZOS) for t in tiles]
        return {"info": info, "std": std, "um57": wide}
    except Exception as exc:
        return {"error": f"{row['id']}: {type(exc).__name__}: {str(exc)[:90]}"}


MORE_TILES, MORE_FETCH = 48, 120


def more_path(encoder: str = "uni") -> Path:
    return OUT / ("store_gumed_more" if encoder == "uni" else f"store_gumed_more__{encoder}")


def read_more(row: dict) -> dict:
    """Further tiles of a slide already in the store: the same random order of tissue cells, from where the first read stopped."""
    try:
        sl = Slide(row)
        cells = sl.cells()
        if len(cells) != row["tissue_cells"]:
            return {"error": f"{row['id']}: the overview gives {len(cells)} tissue cells now, {row['tissue_cells']} at the first read"}
        order = np.random.default_rng(zlib.crc32(row["id"].encode())).permutation(len(cells))
        tiles, tried = [], 0
        for k in order[row["tried"]:row["tried"] + MORE_FETCH]:
            if len(tiles) >= MORE_TILES:
                break
            t = sl.tile(*cells[k])
            tried += 1
            if t.size == (TILE_PX, TILE_PX) and tissue_fraction(t) >= 0.5:
                tiles.append(t)
        sl.close()
        tile_um = sl.mpp * sl.cell / TILE_PX
        side = int(round(224 * STD_UM / tile_um))
        lo = (TILE_PX - side) // 2
        std = [t.crop((lo, lo, lo + side, lo + side)).resize((224, 224), Image.BICUBIC if side < 224 else Image.LANCZOS) for t in tiles]
        wide = [t.resize((224, 224), Image.LANCZOS) for t in tiles]
        return {"info": {"id": row["id"], "n_more": len(tiles), "tried_more": tried, "fetched_mb": round(sl.fetched / 1e6, 2)}, "std": std, "um57": wide}
    except Exception as exc:
        return {"error": f"{row['id']}: {type(exc).__name__}: {str(exc)[:90]}"}


def load_gumed(encoder: str = "uni", tiles: int = 16) -> tuple[list[dict], dict[str, list[np.ndarray]]]:
    """Slide records and, per scale ("nd16", "nd11"), the tile features of every slide. tiles > 16 adds the further tiles of
    store_gumed_more (slides without further tiles keep their sixteen), cut to `tiles` in the order they were drawn."""
    store = store_path(encoder)
    index = json.loads((store / "index.json").read_text()) if (store / "index.json").exists() else []
    parts: dict[int, dict] = {}
    feats: dict[str, list[np.ndarray]] = {"nd16": [], "nd11": []}
    for r in index:
        if r["part"] not in parts:
            with np.load(store / f"part_{r['part']:04d}.npz") as z:
                parts[r["part"]] = {k: z[k] for k in z.files}
        feats["nd16"].append(parts[r["part"]][f"std|{r['id']}"].astype(np.float32))
        feats["nd11"].append(parts[r["part"]][f"um57|{r['id']}"].astype(np.float32))
    more = more_path(encoder)
    if tiles > 16 and (more / "index.json").exists():
        extra_index = {r["id"]: r for r in json.loads((more / "index.json").read_text())}
        extra_parts: dict[int, dict] = {}
        for i, r in enumerate(index):
            e = extra_index.get(r["id"])
            if e is None or e["n_more"] == 0:
                continue
            if e["part"] not in extra_parts:
                with np.load(more / f"part_{e['part']:04d}.npz") as z:
                    extra_parts[e["part"]] = {k: z[k] for k in z.files}
            for scale, key in (("nd16", "std"), ("nd11", "um57")):
                feats[scale][i] = np.concatenate([feats[scale][i], extra_parts[e["part"]][f"{key}|{r['id']}"].astype(np.float32)])[:tiles]
    return index, feats


def main_more(workers: int) -> int:
    base = json.loads((store_path(ENCODERS[0]) / "index.json").read_text())
    rows = [r for r in base if r["cls"] != "other_cancer"]
    stores = {e: more_path(e) for e in ENCODERS}
    for st in stores.values():
        st.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["id"] for r in index}
    todo = [r for r in rows if r["id"] not in have]
    print(f"gumed, further tiles ({', '.join(ENCODERS)}): {len(have)} slides done, {len(todo)} to read", flush=True)
    if not todo:
        return 0
    import encoder as enc
    from encoder import embed
    models = {e: enc.load(e) for e in ENCODERS}
    part = max([r["part"] for r in index], default=-1) + 1
    buf: dict[str, dict[str, np.ndarray]] = {e: {} for e in ENCODERS}
    new, done, t0 = [], 0, time.time()

    def flush() -> None:
        nonlocal part, buf, new, index
        if not new:
            return
        index += [{**r, "part": part} for r in new]
        for e, store in stores.items():
            np.savez(store / f"part_{part:04d}.tmp.npz", **buf[e])
            (store / f"part_{part:04d}.tmp.npz").replace(store / f"part_{part:04d}.npz")
            (store / "index.json.tmp").write_text(json.dumps(index))
            (store / "index.json.tmp").replace(store / "index.json")
        part, buf, new = part + 1, {e: {} for e in ENCODERS}, []

    with ThreadPoolExecutor(workers) as pool:
        for fut in as_completed([pool.submit(read_more, r) for r in todo]):
            res = fut.result()
            done += 1
            if "error" in res:
                print("  skipped:", res["error"], flush=True)
                continue
            if res["std"]:
                for name, model in models.items():
                    e = embed(model, res["std"] + res["um57"])
                    buf[name][f"std|{res['info']['id']}"] = e[:len(res["std"])].astype(np.float16)
                    buf[name][f"um57|{res['info']['id']}"] = e[len(res["std"]):].astype(np.float16)
            new.append(res["info"])
            if len(new) >= 20:
                flush()
                print(f"  {done}/{len(todo)} slides read, {len(index)} done, {time.time() - t0:.0f}s", flush=True)
    flush()
    print(f"done: further tiles for {len(index)} slides", flush=True)
    return 0


def main() -> int:
    if sys.argv[1:] == ["list"]:
        return write_list()
    if sys.argv[1:2] == ["more"]:
        return main_more(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    rows = [r for r in json.loads(SLIDES.read_text()) if r.get("uuid") and r.get("mpp") and 0.1 < r["mpp"] < 0.7]
    if len(sys.argv) > 2:                                         # a first few slides only, to try the reader
        rows = rows[::max(1, len(rows) // int(sys.argv[2]))][:int(sys.argv[2])]
    stores = {e: store_path(e) for e in ENCODERS}
    for s in stores.values():
        s.mkdir(parents=True, exist_ok=True)
    first = stores[ENCODERS[0]]
    index = json.loads((first / "index.json").read_text()) if (first / "index.json").exists() else []
    have = {r["id"] for r in index}
    todo = [r for r in rows if r["id"] not in have]
    print(f"gumed ({', '.join(ENCODERS)}): {len(have)} slides in the store, {len(todo)} to read", flush=True)
    if not todo:
        return 0
    import encoder as enc
    from encoder import embed
    models = {e: enc.load(e) for e in ENCODERS}
    part = max([r["part"] for r in index], default=-1) + 1
    buf: dict[str, dict[str, np.ndarray]] = {e: {} for e in ENCODERS}
    new, done, t0 = [], 0, time.time()

    def flush() -> None:
        nonlocal part, buf, new, index
        if not new:
            return
        index += [{**r, "part": part} for r in new]
        for e, store in stores.items():
            np.savez(store / f"part_{part:04d}.tmp.npz", **buf[e])
            (store / f"part_{part:04d}.tmp.npz").replace(store / f"part_{part:04d}.npz")
            (store / "index.json.tmp").write_text(json.dumps(index))
            (store / "index.json.tmp").replace(store / "index.json")
        part, buf, new = part + 1, {e: {} for e in ENCODERS}, []

    with ThreadPoolExecutor(workers) as pool:
        for fut in as_completed([pool.submit(read, r) for r in todo]):
            res = fut.result()
            done += 1
            if "error" in res:
                print("  skipped:", res["error"], flush=True)
                continue
            if len(res["std"]) < 3:
                print(f"  skipped: {res['info']['id']}: only {len(res['std'])} tissue tiles found", flush=True)
                continue
            for name, model in models.items():
                e = embed(model, res["std"] + res["um57"])
                buf[name][f"std|{res['info']['id']}"] = e[:len(res["std"])].astype(np.float16)
                buf[name][f"um57|{res['info']['id']}"] = e[len(res["std"]):].astype(np.float16)
            new.append(res["info"])
            if len(new) >= 20:
                flush()
                print(f"  {done}/{len(todo)} slides read, {len(index)} in the store, {time.time() - t0:.0f}s", flush=True)
    flush()
    print(f"done: {len(index)} slides in the store", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
