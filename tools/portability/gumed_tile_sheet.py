"""A blinded sheet for a pathologist: the tile the method finds most suspicious in each of about sixty Gdańsk slides.

  python tools/portability/gumed_tile_sheet.py        # reads three small pictures per slide from the catalogue's viewer (light)

With 64 tiles and a slide scored by its highest tile (tiles_study.py), one tile stands for the slide. Nobody has looked at
those tiles. A pathologist's reading of them answers three things, fixed here before any tile was fetched:
  1. carcinoma slides the method calls cancer: how often is the tile that decided it carcinoma?
  2. carcinoma slides it does not call: does even their most suspicious tile show carcinoma (then the method failed to
     recognise it) or not (then the 64 tiles may simply have missed the tumour)?
  3. benign tumours and non-tumour lesions it calls cancer: what does the tile that decided it show?

Scores: the experts' combination with every expert's highest tile, then version 2, on all Gdańsk slides of the three classes
(as tiles_more.py; the ten known non-cancer slides are that script's first drawing and set the threshold). A slide's most
suspicious tile is the one with the highest agreement-weighted mean of the experts' standardised tile scores.

Slides on the sheet, drawn with a fixed seed, at most two per case, the ten known slides left out: 15 carcinoma slides
called cancer, 10 carcinoma slides not called, 15 benign-tumour slides called cancer, 10 non-tumour slides called cancer and
10 non-cancer slides not called (fewer where there are fewer). Only slides are eligible whose tiles' places can be recovered
without reading the slide again: those where no tile was turned down at either read (94 of the 445), since the store keeps a
tile's features and not its place. For each, the overview is fetched to rebuild the grid of tissue cells and the seeded order,
then the tile and its surroundings (three times as wide). The fetched tile is embedded again with UNI and compared with the
stored features of that tile; a slide whose tile does not match (cosine similarity below 0.98) is left out and reported.

Filled up on 21 December, after the first build and before anyone had read it: slides with no tile turned down gave only 33 of
the 60 items (carcinoma not called 3, benign tumours called cancer 1, non-tumour lesions called cancer 4). The items of that first
build are kept; each group short of its number is then filled from its other slides, drawn with a second fixed seed, each tile
found by reading the slide's tiles again in their seeded order, one request at a time, until the tile's place in the read order
is reached. The same feature check applies.

Corrected the same day: the first build kept its tiles on disk as JPEG, and read back that way 31 of its 33 tiles failed the
feature check (cosine 0.87 to 0.97) although every one had matched at 1.000 when fetched. The tiles are now kept losslessly
and those read from the old cache are fetched again from their recorded place (one request each).

Writes: work/portability/out/gumed_tile_review.pdf for the reviewer (kept out of the repository: the pictures are the
catalogue's, under the licence it stated on 19 December 2026, CC BY-NC-SA 4.0); docs/portability/gumed_tile_review_key.csv
(not for the reviewer) and gumed_tile_review_answers.csv (to fill in).
"""
from __future__ import annotations

import csv
import io
import json
import os
import random
import sys
import time
import warnings
import zlib
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapt2 as A  # noqa: E402
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from gumed_features import STD_UM, TILE_PX, Slide, load_gumed, more_path  # noqa: E402
from tiles import tissue_fraction  # noqa: E402
from paths import OUT, REPO  # noqa: E402

warnings.filterwarnings("ignore")
DOCS = REPO / "docs" / "portability"
CACHE = OUT / "gumed_tile_review"
WANT = (("carcinoma slide, called cancer", 15), ("carcinoma slide, not called", 10), ("benign tumour, called cancer", 15), ("non-tumour lesion, called cancer", 10), ("not cancer, not called", 10))
SEED, PER_CASE, LEAST_COSINE = 21, 2, 0.98


def scores():
    """Every Gdańsk slide of the three classes: its record, version 2's call, and its most suspicious tile."""
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    stores = {e: load_gumed(e, tiles=64) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    idx = [i for i, r in enumerate(rec) if r["cls"] in ("scc", "benign_tumour", "non_tumour")]
    rows = [rec[i] for i in idx]
    y = np.array([1 if r["cls"] == "scc" else 0 for r in rows])
    g = np.array([r["case"] for r in rows])
    tests = [{"bags": [stores[e][1][s][i][:64] for i in idx], "y": y, "group": g} for e, s in KEYS]
    tile_scores = []
    for v, (c, t) in enumerate(zip(views, tests)):
        for k, x in c.items():
            if k in L.TEST_ONLY:
                continue
            model, (m, sd) = B.expert(v, k, {k: x}, "frozen")
            tile_scores.append([model.decision_function((b - m) / sd) for b in t["bags"]])
    s_mat = np.stack([P.ranks(np.array([z.max() for z in expert])) for expert in tile_scores], axis=1)
    w = P.agreement_weights(s_mat)
    ens = s_mat @ w
    known = np.random.default_rng(1).choice(np.flatnonzero(y == 0), size=10, replace=False)      # the first drawing of tiles_more.py
    v2 = A.safe_adapt(B.own_features(tests), ens, g, known, soft=25.0)
    called = v2 > v2[known].mean() + 1.2816 * v2[known].std(ddof=1)
    tile = [np.zeros(len(b)) for b in tests[0]["bags"]]
    for e, expert in enumerate(tile_scores):
        every = np.concatenate(expert)
        mu, spread = every.mean(), every.std() + 1e-9
        for i, z in enumerate(expert):
            tile[i] += w[e] * (z - mu) / spread
    print(f"{len(rows)} slides; combination by slide {roc_auc_score(y, ens):.4f} (tiles_more.json: 0.9274); version 2 calls {int(called[y == 1].sum())} of {int((y == 1).sum())} carcinoma slides "
          f"and {int(called[y == 0].sum())} of {int((y == 0).sum())} others", flush=True)
    return rows, y, v2, called, known, [int(np.argmax(t)) for t in tile], [stores["uni"][1]["nd16"][i] for i in idx]


def choose(rows: list[dict], y: np.ndarray, called: np.ndarray, known: np.ndarray) -> list[tuple[int, str, bool]]:
    """(slide, group, whether its tile has to be found by reading the slide again)."""
    more = {r["id"]: r for r in json.loads((more_path("uni") / "index.json").read_text())}
    ok = [i for i, r in enumerate(rows) if i not in set(known.tolist()) and r["tried"] == r["n"] == 16 and r["id"] in more and more[r["id"]]["tried_more"] == more[r["id"]]["n_more"] == 48]
    rest = [i for i, r in enumerate(rows) if i not in set(known.tolist()) and i not in set(ok) and r["id"] in more]
    kind = {"carcinoma slide, called cancer": lambda i: y[i] == 1 and called[i], "carcinoma slide, not called": lambda i: y[i] == 1 and not called[i],
            "benign tumour, called cancer": lambda i: rows[i]["cls"] == "benign_tumour" and called[i], "non-tumour lesion, called cancer": lambda i: rows[i]["cls"] == "non_tumour" and called[i],
            "not cancer, not called": lambda i: y[i] == 0 and not called[i]}
    rng = random.Random(SEED)
    picks: list[tuple[int, str, bool]] = []
    seen: dict[str, dict[str, int]] = {why: {} for why, _ in WANT}
    print(f"{len(ok)} slides whose tiles can be placed without reading the slide again")
    for why, n in WANT:                                              # the first build, unchanged
        pool = [i for i in ok if kind[why](i)]
        rng.shuffle(pool)
        got = []
        for i in pool:
            if seen[why].get(rows[i]["case"], 0) < PER_CASE:
                got.append(i)
                seen[why][rows[i]["case"]] = seen[why].get(rows[i]["case"], 0) + 1
            if len(got) == n:
                break
        print(f"   {why}: {len(pool)} eligible, {len(got)} taken")
        picks += [(i, why, False) for i in got]
    fill = random.Random(SEED + 1)                                   # the fill-up, after the first build was seen to be short
    for why, n in WANT:
        have = sum(p[1] == why for p in picks)
        if have >= n:
            continue
        pool = [i for i in rest if kind[why](i)]
        fill.shuffle(pool)
        got = []
        for i in pool:
            if seen[why].get(rows[i]["case"], 0) < PER_CASE:
                got.append(i)
                seen[why][rows[i]["case"]] = seen[why].get(rows[i]["case"], 0) + 1
            if have + len(got) == n:
                break
        print(f"   fill-up, {why}: {len(pool)} further slides, {len(got)} taken")
        picks += [(i, why, True) for i in got]
    return picks


def fetch(row: dict, j: int, walk: bool = False, limit: int = 0) -> tuple[Image.Image, Image.Image, tuple[int, int]] | None:
    """The j-th tile of a slide (in the order it was read) and its surroundings. walk: some tiles of the slide were turned down
    when it was read, so the j-th accepted tile is found by reading the tiles again in their seeded order (at most `limit`)."""
    stem = CACHE / f"{row['id']}_{j}"
    if stem.with_suffix(".json").exists():
        meta = json.loads(stem.with_suffix(".json").read_text())
        png = Path(f"{stem}_tile.png")
        if not png.exists():                                         # an earlier cache kept the tile as JPEG, which moves its features: fetch it again from its place
            sl = Slide(row)
            sl.tile(*meta["xy"]).save(png)
            sl.close()
            time.sleep(0.3)
        return Image.open(png).convert("RGB"), Image.open(f"{stem}_around.jpg").convert("RGB"), tuple(meta["xy"])
    sl = Slide(row)
    cells = sl.cells()
    if len(cells) != row["tissue_cells"]:
        print(f"   {row['id']}: the overview gives {len(cells)} tissue cells now, {row['tissue_cells']} when it was read: left out")
        return None
    order = np.random.default_rng(zlib.crc32(row["id"].encode())).permutation(len(cells))
    if not walk:
        x, y = cells[order[j]]
        tile = sl.tile(x, y)
    else:
        accepted, k, tile = -1, 0, None
        while k < min(limit, len(order)):
            x, y = cells[order[k]]
            t = sl.tile(x, y)
            k += 1
            if t.size == (TILE_PX, TILE_PX) and tissue_fraction(t) >= 0.5:
                accepted += 1
                if accepted == j:
                    tile = t
                    break
            time.sleep(0.15)
        if tile is None:
            print(f"   {row['id']}: tile {j} not reached in {k} reads: left out")
            sl.close()
            return None
    x0, y0 = max(0, x - sl.cell), max(0, y - sl.cell)
    x1, y1 = min(sl.width, x + 2 * sl.cell), min(sl.height, y + 2 * sl.cell)
    r = sl._get(f"{sl.base}/{x0},{y0},{x1 - x0},{y1 - y0}/{int(round((x1 - x0) * TILE_PX / sl.cell))},/0/default.jpg")
    around = Image.open(io.BytesIO(r.content)).convert("RGB")
    box = [int(round((v - o) * TILE_PX / sl.cell)) for v, o in ((x, x0), (y, y0), (x + sl.cell, x0), (y + sl.cell, y0))]
    ImageDraw.Draw(around).rectangle([box[0], box[1], box[2], box[3]], outline=(0, 0, 0), width=3)
    sl.close()
    tile.save(f"{stem}_tile.png")                                     # lossless: the feature check compares this very tile with the stored one
    around.save(f"{stem}_around.jpg", quality=90)
    stem.with_suffix(".json").write_text(json.dumps({"xy": [int(x), int(y)], "cell": sl.cell}))
    time.sleep(0.3)                                                   # three requests a slide, one slide at a time: light on the catalogue's server
    return tile, around, (int(x), int(y))


def main() -> int:
    CACHE.mkdir(parents=True, exist_ok=True)
    rows, y, v2, called, known, top_tile, stored = scores()
    picks = choose(rows, y, called, known)
    import encoder as enc
    from encoder import embed
    uni = enc.load("uni")
    pct = np.array([100.0 * (v2 < v).mean() for v in v2])
    items = []
    more = {r["id"]: r for r in json.loads((more_path("uni") / "index.json").read_text())}
    for n_done, (i, why, walk) in enumerate(picks, 1):
        row, j = rows[i], top_tile[i]
        got = fetch(row, j, walk, row["tried"] + more[row["id"]]["tried_more"])
        if walk:
            print(f"   {n_done}/{len(picks)} {row['id']} ({why}) placed by reading again", flush=True)
        if got is None:
            continue
        tile, around, xy = got
        tile_um = row["mpp"] * row["cell"] / TILE_PX
        side = int(round(224 * STD_UM / tile_um))
        lo = (TILE_PX - side) // 2
        std = tile.crop((lo, lo, lo + side, lo + side)).resize((224, 224), Image.BICUBIC if side < 224 else Image.LANCZOS)
        items.append({"i": i, "why": why, "tile": tile, "around": around, "xy": xy, "feature": embed(uni, [std])[0].astype(np.float64), "j": j})
    return finish(items, rows, y, called, pct, stored)


def finish(items: list[dict], rows: list[dict], y: np.ndarray, called: np.ndarray, pct: np.ndarray, stored) -> int:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    kept = []
    for it in items:
        row = rows[it["i"]]
        ref = stored[it["i"]][it["j"]].astype(np.float64)
        cos = float(it["feature"] @ ref / (np.linalg.norm(it["feature"]) * np.linalg.norm(ref) + 1e-12))
        it["cosine"] = round(cos, 4)
        if cos < LEAST_COSINE:
            print(f"   {row['id']}: the fetched tile does not match the stored one (cosine {cos:.3f}): left out")
            continue
        kept.append(it)
    print(f"{len(kept)} of {len(items)} tiles match their stored features (lowest cosine {min(it['cosine'] for it in kept):.4f})")
    rng = random.Random(SEED)
    rng.shuffle(kept)
    for n, it in enumerate(kept, 1):
        it["number"] = n
    pdf = OUT / "gumed_tile_review.pdf"
    c = canvas.Canvas(str(pdf), pagesize=A4)
    w, h = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, h - 70, f"Review of {len(kept)} fields from whole slides")
    c.setFont("Helvetica", 11)
    text = ["These are H&E fields from whole slides of the mouth, throat, larynx, salivary glands and jaws",
            "(Medical University of Gdansk, open slide catalogue). Each item shows two pictures:",
            "",
            "    left:   a field about 0.37 mm across, with a square marked in it",
            "    right:  the marked square alone, enlarged (about 0.12 mm across)",
            "",
            "Please judge the marked square, using the left picture only to see where it lies:",
            "",
            "    C  = carcinoma is visible in the square",
            "    N  = no carcinoma in the square",
            "    ?  = cannot tell from these pictures",
            "",
            "and, where you can, say in a few words what the square shows (for example: normal epithelium,",
            "inflammation, lymphoid tissue, salivary gland, a benign tumour and which, keratin, necrosis).",
            "",
            "Answers go into gumed_tile_review_answers.csv or on the page. The items are in random order.",
            "There are no trick items and no expected number of each answer.",
            "",
            "Pictures: digital slide collection of the Medical University of Gdansk (ZMDL-GUMED), in the",
            "MOST Wiedzy Open Research Data Catalog; licence as the catalogue stated it on 19 December 2026:",
            "CC BY-NC-SA 4.0. For this review only; please do not pass the file on."]
    y0 = h - 110
    for line in text:
        c.drawString(50, y0, line)
        y0 -= 16
    c.showPage()
    per_page, side, gap = 3, 228, 16
    for k, it in enumerate(kept):
        slot = k % per_page
        if slot == 0 and k:
            c.showPage()
        top = h - 40 - slot * (side + 34)
        for col, im in enumerate((it["around"], it["tile"])):
            buf = io.BytesIO()
            f = 640 / max(im.size)                                     # proportions kept: near a slide's edge the surroundings are not square
            im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))), Image.LANCZOS).save(buf, format="JPEG", quality=85)
            buf.seek(0)
            dw, dh = side * im.width / max(im.size), side * im.height / max(im.size)
            c.drawImage(ImageReader(buf), 50 + col * (side + gap), top - side + (side - dh), width=dw, height=dh)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(50, top - side - 15, f"{it['number']}")
        c.setFont("Helvetica", 10)
        c.drawString(80, top - side - 15, "C  [  ]      N  [  ]      ?  [  ]        the square shows: ______________________________")
    c.save()
    with (DOCS / "gumed_tile_review_key.csv").open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["number", "slide", "doi", "class", "diagnosis", "why it is on the sheet", "called cancer by version 2", "version 2 percentile among the slides", "tile (order read)", "x", "y", "cell",
                     "cosine with the stored tile"])
        for it in sorted(kept, key=lambda r: r["number"]):
            row = rows[it["i"]]
            wr.writerow([it["number"], row["id"], row["doi"], row["cls"], row.get("diagnosis", ""), it["why"], int(called[it["i"]]), round(float(pct[it["i"]]), 1), it["j"], it["xy"][0], it["xy"][1], row["cell"], it["cosine"]])
    with (DOCS / "gumed_tile_review_answers.csv").open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["number", "answer (C, N or ?)", "the square shows", "comment"])
        wr.writerows([[it["number"], "", "", ""] for it in sorted(kept, key=lambda r: r["number"])])
    print(f"{len(kept)} items; {pdf} ({pdf.stat().st_size / 1e6:.1f} MB); key and answers file in {DOCS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
