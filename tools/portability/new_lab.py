"""The method on a new lab's own pictures, in one command. No cancer label is asked for.

  python tools/portability/new_lab.py <folder of pictures> --normal <text file or sub-folder>
         [--um 0.25 | --um-table scales.csv | --mixed] [--case '<regular expression>'] [--out <folder>]
         [--method version2|frozen|combination] [--force]

What the lab hands over
  the folder     H&E pictures of its usual material (jpg, png, tif, bmp, gif; sub-folders are read too). Fifty or more
                 is sensible; fewer than twenty is refused. Scanned slides stored as SVS or another tiled pyramidal
                 TIFF are read too: up to 64 tissue tiles of each at random positions, of which --tiles (16) are used.
  --normal       ten or more of those pictures that are known to hold no cancer: a text file with one file name per
                 line, or the name of a sub-folder that holds them. They fix what "not cancer" looks like on this
                 microscope and set the decision threshold. Nothing else is labelled.
  --um           microns per pixel of the pictures, if the lab knows it (one objective, one camera setting).
  --um-table     a CSV file "file name,microns per pixel" when it differs by picture.
                 With neither, the scale tool reads the scale from the pictures themselves: one value per image size,
                 or with --mixed one per picture (for folders that mix objectives at one image size).
  --case         a regular expression whose first group, found in the file path, names the patient or slide, so that
                 one patient's pictures stay together when the method teaches itself. Without it every picture counts
                 as its own patient.
What comes back (in --out, default <folder>/oralpath)
  scores.csv     one row per picture: file, case, microns per pixel, tiles used, the three scores, and for the chosen
                 method whether the picture is above the threshold ("flagged": looks like cancer to the method)
  report.json    what was read, the threshold, the experts' weights, what the self-teaching step did, and every warning
The three scores (higher = more like cancer; each is a ranking of this folder's pictures, not a probability)
  combination    one expert per teaching collection, encoder and scale (32), combined by how they agree on this folder
  frozen         the combination followed by the self-teaching step as frozen on 18 December (docs/portability/
                 CONFIRMATION.md): the method that was confirmed on the collections kept aside. It breaks when cancer
                 is rare in the folder (a tenth of the pictures or fewer), CONFIRMATION.md section 15
  version2       the combination followed by the anchored self-teaching step (adapt2.py), which leans on the known
                 non-cancer pictures and does not break when cancer is rare. Chosen in development; default here
Threshold: the mean of the known non-cancer pictures' scores plus 1.2816 standard deviations, so that about nine in ten
pictures like them fall below it (the rule of scoreboard.py).

What it was proven on, and where it is known to fall short, is in docs/portability/NEW_LAB.md. In short: cancer against
normal or non-tumour tissue carried to labs never seen (0.92 to 1.00); benign tumours are still called cancer too often;
pictures coarser than about 0.6 microns per pixel and whole slides read from 16 tiles score lower. The tool cannot tell
a lab how well it does there (self_check.py): a lab that has the answer for some of its pictures can check with
new_lab_check.py evaluate. Research use only; nothing leaves the machine it runs on.

The teachers' features must be on disk: python tools/portability/sync_stores.py restore
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import warnings
import zlib
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")                           # the same arithmetic on every run (CONFIRMATION.md, section 10)

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))

warnings.filterwarnings("ignore")
KEYS = [("uni", "nd16"), ("uni", "nd11"), ("phikon", "nd16"), ("phikon", "nd11")]      # the frozen setting (confirm_cptac.py)
EXTENSIONS = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".gif", ".svs")
SLIDE_TILES = 64                 # tissue tiles read from a scanned slide; --tiles of them are used
METHODS = ("combination", "frozen", "version2")
LEAST_PICTURES, LEAST_NORMALS = 20, 10
PROVEN_UM = (0.05, 1.1)          # the middle scale of every collection the method was tested on lies between these (microns per pixel)
PICTURE_UM = (0.03, 1.7)         # and their single pictures between these; a picture outside is left out
COARSE_UM = 0.6                  # coarser than this, tiles are enlarged pictures; the held-out collections there scored 0.89 to 0.98
CHUNK = 40


def list_pictures(folder: Path, out: Path) -> list[str]:
    files = [p for p in sorted(folder.rglob("*")) if p.suffix.lower() in EXTENSIONS and p.is_file() and out not in p.parents and not p.name.startswith(".")]
    return [str(p.relative_to(folder)) for p in files]


def known_normals(arg: str, folder: Path, names: list[str]) -> list[str]:
    """--normal: a sub-folder (every picture in it) or a text file with one file name per line."""
    for d in (Path(arg), folder / arg):
        if d.is_dir():
            inside = [n for n in names if d.resolve() in (folder / n).resolve().parents]
            if inside:
                return inside
    if not Path(arg).is_file():
        raise SystemExit(f"--normal: {arg} is neither a text file nor a sub-folder with pictures in it")
    listed = [line.strip() for line in Path(arg).read_text().splitlines() if line.strip() and not line.startswith("#")]
    by_base: dict[str, list[str]] = {}
    for n in names:
        by_base.setdefault(Path(n).name, []).append(n)
    found, missing = [], []
    for item in listed:
        if item in names:
            found.append(item)
        elif len(by_base.get(Path(item).name, [])) == 1:
            found.append(by_base[Path(item).name][0])
        else:
            missing.append(item)
    if missing:
        raise SystemExit(f"--normal lists {len(missing)} file(s) that are not in the folder, or whose name occurs more than once there: {missing[:5]}")
    return sorted(set(found))


def measure_scales(folder: Path, names: list[str], out: Path) -> dict[str, float | None]:
    """The scale tool, one reading per picture (None where a picture is too small or too empty to read). Kept in scale_read.json."""
    cache_file = out / "scale_read.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    todo = [n for n in names if n not in cache]
    if todo:
        import random

        from PIL import Image

        from encoder import embed, load_uni
        from paths import OUT, UNI_WEIGHTS
        from scale_regressor import crop_at
        from scale_tool import PROBE_FACTORS, ScaleReader, rahman_bank, tcga_bank
        rx, ry, _ = rahman_bank()
        if (OUT / "store_tcga" / "index.json").exists():
            tx, ty, _ = tcga_bank()
            rx, ry = np.concatenate([rx, tx]), np.concatenate([ry, ty])
        reader = ScaleReader(rx, ry)
        model = load_uni(UNI_WEIGHTS)
        t0 = time.time()
        for i, n in enumerate(todo):
            rng = random.Random(zlib.crc32(n.encode()))          # the same tiles whatever the order of the pictures
            try:
                img = Image.open(folder / n).convert("RGB")
            except Exception:
                cache[n] = None
                continue
            tiles, factors = [], []
            for f in PROBE_FACTORS:
                for _ in range(3):
                    t = crop_at(img, f, rng)
                    if t is not None:
                        tiles.append(t)
                        factors.append(f)
            cache[n] = round(reader.picture(embed(model, tiles), np.array(factors)), 4) if len(tiles) >= 4 else None
            if (i + 1) % 50 == 0 or i + 1 == len(todo):
                cache_file.write_text(json.dumps(cache))
                print(f"   scale read on {i + 1} of {len(todo)} pictures, {time.time() - t0:.0f}s", flush=True)
        del model
    return {n: cache.get(n) for n in names}


def scales(args: argparse.Namespace, folder: Path, names: list[str], out: Path, notes: list[str]) -> tuple[dict[str, float], dict]:
    """Microns per pixel of every picture, and a note on where it came from."""
    if args.um:
        return {n: float(args.um) for n in names}, {"from": "stated by the lab", "um_per_pixel": float(args.um)}
    if args.um_table:
        rows = {r[0].strip(): float(r[1]) for r in csv.reader(Path(args.um_table).open(encoding="utf-8-sig")) if len(r) >= 2 and re.match(r"^[0-9.]+$", r[1].strip())}
        missing = [n for n in names if n not in rows]
        if len(missing) == len(names):
            raise SystemExit(f"--um-table has no row for any picture; its first column must hold file names as they are below the folder, such as {names[0]}")
        if missing:
            notes.append(f"--um-table has no row for {len(missing)} picture(s), such as {missing[0]}: left out")
        return {n: rows[n] for n in names if n in rows}, {"from": "table given by the lab"}
    from PIL import Image
    read = measure_scales(folder, names, out)
    sizes = {}
    for n in names:
        with Image.open(folder / n) as im:
            sizes[n] = f"{im.size[0]}x{im.size[1]}"
    um, groups = {}, {}
    for size in sorted(set(sizes.values())):
        mine = [n for n in names if sizes[n] == size]
        vals = np.array([read[n] for n in mine if read[n]])
        if not len(vals):
            notes.append(f"no picture of size {size} could be read for scale ({len(mine)} files): left out")
            continue
        med, p25, p75 = float(np.median(vals)), float(np.percentile(vals, 25)), float(np.percentile(vals, 75))
        groups[size] = {"pictures": len(mine), "read": int(len(vals)), "um_per_pixel": round(med, 4), "middle_half": [round(p25, 4), round(p75, 4)]}
        if not args.mixed and len(vals) >= 8 and p75 / p25 > 1.6:
            notes.append(f"pictures of size {size} read from {p25:.2f} to {p75:.2f} microns per pixel (middle half): they may be taken with more than one objective. "
                         "If so, run again with --mixed, or give the scales with --um-table")
        for n in mine:
            um[n] = float(read[n]) if (args.mixed and read[n]) else med
    return um, {"from": "read from the pictures by the scale tool, " + ("one value per picture" if args.mixed else "one value per image size"), "by_image_size": groups}


def features(folder: Path, names: list[str], um: dict[str, float], out: Path) -> tuple[list[str], dict[tuple[str, str], list[np.ndarray]]]:
    """Tile features of every picture for the two encoders at the two scales; kept in <out>/features so a second run is quick."""
    from stream_features import PRESETS, embed_images
    store = out / "features"
    store.mkdir(parents=True, exist_ok=True)
    index_file = store / "index.json"
    index = json.loads(index_file.read_text()) if index_file.exists() else []
    index = [r for r in index if r["name"] in um and abs(r["um"] - um[r["name"]]) < 1e-6]         # a picture whose scale changed is read again
    have = {r["name"] for r in index}
    todo = [n for n in names if n not in have]
    if todo:
        import encoder as enc
        models = {e: enc.load(e) for e in ("uni", "phikon")}
        part = max([r["part"] for r in index], default=-1) + 1
        t0 = time.time()
        for i in range(0, len(todo), CHUNK):
            chunk = todo[i:i + CHUNK]
            feats, recs = embed_images(models, [({"name": n, "group": "new_lab", "um": um[n]}, folder / n) for n in chunk], {}, PRESETS["dense"])
            np.savez(store / f"part_{part:04d}.tmp.npz", **{f"{e}|{k}": v for e in feats for k, v in feats[e].items()})
            (store / f"part_{part:04d}.tmp.npz").replace(store / f"part_{part:04d}.npz")
            index += [{"name": r["name"], "um": r["um"], "part": part, "sharp": r["sharp"], "mean_rgb": r["mean_rgb"]} for r in recs]
            (store / "index.json.tmp").write_text(json.dumps(index))
            (store / "index.json.tmp").replace(index_file)
            part += 1
            print(f"   features of {min(i + CHUNK, len(todo))} of {len(todo)} pictures, {time.time() - t0:.0f}s", flush=True)
        del models
    by_name = {r["name"]: r for r in index}
    kept = [n for n in names if n in by_name]
    parts: dict[int, dict] = {}
    bags: dict[tuple[str, str], list[np.ndarray]] = {k: [] for k in KEYS}
    for n in kept:
        p = by_name[n]["part"]
        if p not in parts:
            with np.load(store / f"part_{p:04d}.npz") as z:
                parts[p] = {k: z[k] for k in z.files}
        for e, s in KEYS:
            bags[(e, s)].append(parts[p][f"{e}|{s}|{n}"].astype(np.float32))
    return kept, bags


def slide_features(folder: Path, names: list[str], um_stated: float | None, out: Path, notes: list[str]) -> tuple[list[str], dict[tuple[str, str], list[np.ndarray]], dict[str, float]]:
    """Scanned slides (SVS and other tiled pyramidal TIFF files): up to SLIDE_TILES tissue tiles at random positions of each slide,
    cut at the two scales from the level of the file that fits, embedded with both encoders. Kept in <out>/slide_features. A
    slide whose file states no scale takes --um if it was given and is left out otherwise."""
    from tiff_slide import open_local, tissue_tiles
    store = out / "slide_features"
    store.mkdir(parents=True, exist_ok=True)
    index_file = store / "index.json"
    index = json.loads(index_file.read_text()) if index_file.exists() else []
    have = {r["name"] for r in index}
    todo = [n for n in names if n not in have]
    if todo:
        import encoder as enc
        from encoder import embed
        models = {e: enc.load(e) for e in ("uni", "phikon")}
        part = max([r["part"] for r in index], default=-1) + 1
        t0 = time.time()
        for i, n in enumerate(todo):
            try:
                sl = open_local(folder / n)
                from_file = sl.mpp is not None
                if not from_file:
                    if not um_stated:
                        notes.append(f"{n}: the file states no scale and --um was not given: left out")
                        sl.close()
                        continue
                    sl.mpp = float(um_stated)
                std, wide, info = tissue_tiles(sl, n, n_tiles=SLIDE_TILES)
                mpp = float(sl.mpp)
                sl.close()
            except Exception as exc:
                notes.append(f"{n}: could not be read as a slide ({type(exc).__name__}): left out")
                continue
            if len(std) < 3:
                notes.append(f"{n}: only {len(std)} tissue tiles found: left out")
                continue
            arrays = {}
            for e, model in models.items():
                emb = embed(model, std + wide)
                arrays[f"{e}|nd16|{n}"] = emb[:len(std)].astype(np.float16)
                arrays[f"{e}|nd11|{n}"] = emb[len(std):].astype(np.float16)
            np.savez(store / f"part_{part:04d}.tmp.npz", **arrays)
            (store / f"part_{part:04d}.tmp.npz").replace(store / f"part_{part:04d}.npz")
            index.append({"name": n, "um": round(mpp, 4), "scale_from": "file" if from_file else "stated", "part": part, **info})
            (store / "index.json.tmp").write_text(json.dumps(index))
            (store / "index.json.tmp").replace(index_file)
            part += 1
            if (i + 1) % 10 == 0 or i + 1 == len(todo):
                print(f"   slides read: {i + 1} of {len(todo)}, {time.time() - t0:.0f}s", flush=True)
        del models
    by_name = {r["name"]: r for r in index}
    kept = [n for n in names if n in by_name]
    bags: dict[tuple[str, str], list[np.ndarray]] = {k: [] for k in KEYS}
    for n in kept:
        with np.load(store / f"part_{by_name[n]['part']:04d}.npz") as z:
            for e, s in KEYS:
                bags[(e, s)].append(z[f"{e}|{s}|{n}"].astype(np.float32))
    return kept, bags, {n: by_name[n]["um"] for n in kept}


def score(bags: dict[tuple[str, str], list[np.ndarray]], groups: np.ndarray, normals: np.ndarray, without: tuple[str, ...] = (), highest: bool = False) -> dict:
    """The three scores. `without`: teaching collections to leave out (only for checks on a collection that is itself a teacher).
    `highest`: every expert scores a picture by its highest tile, not by the mean of its top 30% (scanned slides only; in development)."""
    import adapt2 as A
    import benign_aware as B
    import leave_one_out as L
    import portable as P
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    views = [{k: v for k, v in view.items() if k not in without} for view in views]
    n = len(groups)
    tests = [{"bags": bags[k], "y": np.full(n, -1), "group": groups, "stratum": np.array(["one"] * n), "id": np.arange(n)} for k in KEYS]
    own = B.own_features(tests)
    if highest:                                                      # as tiles_study.py: the experts are the same, only the summary of a slide's tiles differs
        cols, names = [], []
        for v, (c, t) in enumerate(zip(views, tests)):
            for k, x in c.items():
                if k in L.TEST_ONLY:
                    continue
                model, (m, sd) = B.expert(v, k, {k: x}, "frozen")
                cols.append(P.ranks(np.array([model.decision_function((b - m) / sd).max() for b in t["bags"]])))
                names.append(k if v == 0 else f"{k}#{v + 1}")
        s_mat = np.stack(cols, axis=1)
        w = P.agreement_weights(s_mat)
        r = {"_combined": s_mat @ w, "weights": {name: round(float(x), 2) for name, x in zip(names, w)}}
        r["_scores"] = P.adapt(own, r["_combined"], groups)
    else:
        r = B.run_aware(views, tests, [{}] * len(KEYS), "frozen")      # the frozen method itself; with no labels it returns scores only
    learned: dict = {}
    version2 = A.safe_adapt(own, r["_combined"], groups, normals, soft=25.0, notes=learned)
    return {"combination": np.asarray(r["_combined"], float), "frozen": np.asarray(r["_scores"], float), "version2": np.asarray(version2, float),
            "weights": r["weights"], "teachers": [k for k in views[0] if k not in L.TEST_ONLY], "self_teaching": learned}


def threshold(z: np.ndarray, normals: np.ndarray) -> float:
    return float(z[normals].mean() + 1.2816 * z[normals].std(ddof=1))


def main() -> int:
    ap = argparse.ArgumentParser(description="The method on a new lab's own pictures. No cancer label is asked for.", epilog="See docs/portability/NEW_LAB.md")
    ap.add_argument("folder")
    ap.add_argument("--normal", required=True, help="ten or more pictures known to hold no cancer: a text file (one file name per line) or a sub-folder")
    ap.add_argument("--um", type=float, help="microns per pixel of the pictures, if known")
    ap.add_argument("--um-table", help='CSV "file name,microns per pixel"')
    ap.add_argument("--mixed", action="store_true", help="read the scale of every picture by itself (mixed objectives)")
    ap.add_argument("--case", help="regular expression; its first group names the patient or slide of a picture")
    ap.add_argument("--out", help="where the results go (default: <folder>/oralpath)")
    ap.add_argument("--method", choices=METHODS, default="version2", help="the score that decides the flag (all three are written)")
    ap.add_argument("--tiles", type=int, default=16, help="tissue tiles of a scanned slide that are used (up to 64 are read and kept)")
    ap.add_argument("--slide-summary", choices=("top30", "highest"), default="top30",
                    help="how a scanned slide's tiles are summed up: the mean of the top 30%% (as tested) or the highest tile (in development; use with --tiles 64, slides only)")
    ap.add_argument("--without", default="", help="teaching collections to leave out, comma-separated (for checks only)")
    ap.add_argument("--force", action="store_true", help="go on where the tool would refuse (too few pictures, scale outside the tested range)")
    args = ap.parse_args()
    folder = Path(args.folder).resolve()
    out = Path(args.out).resolve() if args.out else folder / "oralpath"
    out.mkdir(parents=True, exist_ok=True)
    notes: list[str] = []
    refuse: list[str] = []

    names = list_pictures(folder, out)
    from tiff_slide import is_pyramid
    slide_names = [n for n in names if n.lower().endswith(".svs") or (n.lower().endswith((".tif", ".tiff")) and is_pyramid(folder / n))]
    names = [n for n in names if n not in set(slide_names)]
    print(f"{len(names)} pictures and {len(slide_names)} scanned slides in {folder.name}")
    if len(names) + len(slide_names) < LEAST_PICTURES:
        refuse.append(f"{len(names) + len(slide_names)} pictures: fewer than {LEAST_PICTURES}, too few to combine the experts on and to teach from")
    normal_names = known_normals(args.normal, folder, names + slide_names)
    if len(normal_names) < LEAST_NORMALS:
        refuse.append(f"{len(normal_names)} known non-cancer pictures: {LEAST_NORMALS} are needed to place the threshold")
    um, scale_note = scales(args, folder, names, out, notes) if names else ({}, {"from": "the slide files"})
    far = {n for n in um if not PICTURE_UM[0] <= um[n] <= PICTURE_UM[1]}
    if far:
        one = sorted(far)[0]
        notes.append(f"{len(far)} picture(s) at a scale outside {PICTURE_UM[0]} to {PICTURE_UM[1]} microns per pixel are left out (such as {one}: {um[one]:.3f}): no tested picture was that fine or that coarse")
    names = [n for n in names if n in um and n not in far]
    if not names and not slide_names:
        raise SystemExit("no picture with a usable scale")
    vals = np.array([um[n] for n in names]) if names else np.array([])
    if names:
        if not PROVEN_UM[0] <= float(np.median(vals)) <= PROVEN_UM[1]:
            refuse.append(f"the pictures' middle scale is {float(np.median(vals)):.3f} microns per pixel; every collection the method was tested on lies between {PROVEN_UM[0]} and {PROVEN_UM[1]}")
        if (vals > COARSE_UM).mean() > 0.5:
            notes.append(f"most pictures are coarser than {COARSE_UM} microns per pixel (low magnification): the held-out collections of that kind scored 0.89 to 0.98, lower than finer ones")
        print(f"scale: {scale_note['from']}; median {np.median(vals):.3f} microns per pixel (from {vals.min():.3f} to {vals.max():.3f})")
    if slide_names:
        if args.slide_summary == "highest":
            notes.append("slides scored by their highest tile: in development. On the one collection of whole surgical slides tested (and on which this setting was chosen) version2 scored 0.96 by slide "
                         "with 64 tiles, where a model trained inside on the same tiles scored 0.99; not yet confirmed on another collection")
        else:
            notes.append("scanned slides are read from a few tiles each: on the one collection of whole surgical slides tested, the method scored 0.90 by slide where a model trained inside scored 0.97. "
                         "For whole surgical specimens see --tiles 64 --slide-summary highest (in development)")
    if refuse and not args.force:
        print("\nNot run:")
        for r in refuse:
            print("  -", r)
        print("(--force goes on regardless)")
        (out / "report.json").write_text(json.dumps({"run": False, "refused_because": refuse, "notes": notes, "scale": scale_note}, indent=1))
        return 2
    notes += [f"forced past: {r}" for r in refuse]

    kept, bags = features(folder, names, um, out) if names else ([], {k: [] for k in KEYS})
    if len(kept) < len(names):
        notes.append(f"{len(names) - len(kept)} picture(s) could not be opened and are left out")
    if slide_names:
        s_kept, s_bags, s_um = slide_features(folder, slide_names, args.um, out, notes)
        kept = kept + s_kept
        bags = {k: bags[k] + [b[:args.tiles] for b in s_bags[k]] for k in KEYS}
        um = {**um, **s_um}
        vals = np.array([um[n] for n in kept])
        scale_note = {**scale_note, "slides": len(s_kept), "tiles_used_per_slide": args.tiles, "slide_summary": args.slide_summary}
    if len(kept) < LEAST_PICTURES and not args.force:
        raise SystemExit(f"only {len(kept)} pictures or slides could be read: fewer than {LEAST_PICTURES}")
    n_tiles = np.array([len(b) for b in bags[KEYS[0]]])
    pos = {n: i for i, n in enumerate(kept)}
    normals = np.array(sorted(pos[n] for n in normal_names if n in pos))
    if len(normals) < (3 if args.force else LEAST_NORMALS):
        raise SystemExit(f"only {len(normals)} of the known non-cancer pictures could be read: {LEAST_NORMALS} are needed to place the threshold")
    is_normal = np.zeros(len(kept), bool)
    is_normal[normals] = True
    if args.case:
        rx = re.compile(args.case)
        found = [rx.search(n) for n in kept]
        if sum(m is None for m in found):
            notes.append(f"--case did not match {sum(m is None for m in found)} file name(s): each of those counts as its own patient")
        groups = np.array([m.group(1) if m else n for m, n in zip(found, kept)])
    else:
        groups = np.array(kept)
    print(f"{len(kept)} pictures with features ({int(np.median(n_tiles))} tiles a picture in the middle), {len(np.unique(groups))} patients or slides, {len(normals)} known non-cancer pictures")

    if args.slide_summary == "highest" and names:
        raise SystemExit("--slide-summary highest was studied on scanned slides only: run it on a folder that holds slides and no other pictures")
    s = score(bags, groups, normals, tuple(w for w in args.without.split(",") if w), highest=args.slide_summary == "highest")
    thr = {m: threshold(s[m], normals) for m in METHODS}
    flagged = {m: s[m] > thr[m] for m in METHODS}
    learned = s["self_teaching"]
    rest = np.setdiff1d(np.arange(len(kept)), normals)
    if learned.get("surely_cancer", [0])[0] < 3:
        notes.append("no group of pictures stands clear of the known non-cancer ones: either this folder holds little or no cancer, or the method does not see it here. "
                     "The version2 score is then the experts' combination, unchanged")
    # No reading of the experts' agreement is reported as a sign of how well the method does here: three such readings were
    # tried on every scored collection and none follows the accuracy (self_check.py). A lab that wants to know checks the
    # scores against its own answers for some pictures (new_lab_check.py evaluate).

    with (out / "scores.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "case", "microns_per_pixel", "tiles", "known_non_cancer", "score_combination", "score_frozen", "score_version2", f"flagged_by_{args.method}"])
        for i in np.argsort(-s[args.method]):
            w.writerow([kept[i], groups[i], round(um[kept[i]], 4), int(n_tiles[i]), int(is_normal[i]), round(float(s["combination"][i]), 4), round(float(s["frozen"][i]), 4),
                        round(float(s["version2"][i]), 4), int(flagged[args.method][i])])
    report = {"run": True, "folder": folder.name, "pictures": len(kept), "patients_or_slides": int(len(np.unique(groups))), "known_non_cancer": int(len(normals)), "scale": scale_note,
              "microns_per_pixel": {"median": round(float(np.median(vals)), 4), "lowest": round(float(vals.min()), 4), "highest": round(float(vals.max()), 4)},
              "method_for_the_flag": args.method, "threshold": {m: round(thr[m], 4) for m in METHODS},
              "flagged": {m: {"pictures": int(flagged[m][rest].sum()), "of": int(len(rest)), "known_non_cancer_above_threshold": int(flagged[m][normals].sum())} for m in METHODS},
              "self_teaching_version2": learned, "teachers": s["teachers"], "experts": len(s["weights"]), "weights": s["weights"], "notes": notes}
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(f"\nflagged by {args.method} (looks like cancer to the method): {report['flagged'][args.method]['pictures']} of {len(rest)} pictures that were not handed over as non-cancer")
    for m in METHODS:
        if m != args.method:
            print(f"   by {m}: {report['flagged'][m]['pictures']}")
    if learned:
        print(f"self-teaching (version2): surely cancer {learned.get('surely_cancer')}, surely not {learned.get('surely_not')}, say of the folder's own classifier {learned.get('weight')}")
    for note in notes:
        print("note:", note)
    print(f"\nwritten: {out / 'scores.csv'} and {out / 'report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
