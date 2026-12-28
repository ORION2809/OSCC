"""The test of PLAN_DERMPATH.md: does knowing benign tumors from other laboratories help to rank squamous cell carcinoma above benign gland and
hair type tumors, in pictures cut from published articles (DermpathNet, Zenodo record 17650963)?

  python tools/portability/dermpath.py list <folder with the three tables>       # who is in which group, from tables and captions alone
  python tools/portability/dermpath.py panels <folder with the pictures>         # cuts figures into panels, keeps H&E ones
  python tools/portability/dermpath.py features                                  # scale of every panel, then encoder features
  python tools/portability/dermpath.py score                                     # one run; refused if a result exists

The list is made and committed before a picture is opened. Pictures, panels and captions stay out of the repository.
"""
from __future__ import annotations

import collections
import csv
import json
import os
import re
import sys
import zlib
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import OUT, REPO  # noqa: E402

LIST = REPO / "features" / "portability" / "lists" / "dermpath_articles.json"
STORE = OUT / "store_dermpath"
RANGE_UM = (0.1, 1.1)
LEAST_SIDE, MOST_TILES, LEAST_TILES = 224, 16, 2
SHORT = {("uni", "nd16"): "u16", ("uni", "nd11"): "u11", ("phikon", "nd16"): "p16", ("phikon", "nd11"): "p11"}

# ---- the list: words of the tables and captions, fixed before a picture is opened ----
I = re.I
BENIGN = {  # label in the tables: words that the caption or the article's title must hold
    "Adenoma, Sweat Gland": "adenoma", "Benign chondroid syringoma": "syringoma|mixed tumou?r", "Cylindroma of skin": "cylindroma", "Dermal duct tumor": "dermal duct|poroma",
    "Eccrine Poroma": "poroma", "Eccrine acrospiroma": "acrospiroma|hidradenoma", "Eccrine papillary adenoma": "papillary (eccrine )?adenoma|eccrine adenoma", "Eccrine spiradenoma": "spiradenoma",
    "Hidradenoma papilliferum": "hidradenoma", "Hidroacanthoma simplex": "hidroacanthoma|poroma", "Syringocystadenoma papilliferum": "syringocystadenoma", "Syringofibroadenoma": "syringofibroadenoma",
    "Syringoma": "syringoma", "Acanthoma, Pilar Sheath": "pilar sheath", "Cutaneous lymphadenoma": "lymphadenoma|trichoblastoma", "Desmoplastic Trichoepithelioma": "trichoepithelioma",
    "Desmoplastic trichilemmoma": "tric?h?ilemmoma|tricholemmoma", "Fibrofolliculoma": "fibrofolliculoma|trichodiscoma", "Pilomatricoma": "pilomatri", "Pilomatrixoma": "pilomatri",
    "Trichilemmoma": "trichilemmoma|tricholemmoma", "Trichoadenoma": "trichoadenoma", "Trichoepithelioma": "trichoepithelioma", "Trichofolliculoma": "trichofolliculoma",
    "Tumor of follicular infundibulum": "infundibul", "Sebaceoma": "sebaceoma|sebaceous epithelioma", "Sebaceous adenoma": "sebaceous adenoma"}
CYST = {"Dermoid cyst": "dermoid", "Epidermal inclusion cyst": "epiderm(al|oid)|inclusion", "Hidrocystoma": "hidrocystoma", "Median raphe cyst": "raphe", "Pilar cyst": "pilar|trichilemmal|tricholemmal",
        "Steatocystomas": "steatocystoma", "Vellus hair cyst": "vellus"}
CARCINOMA = {"Squamous cell carcinoma": r"squamous[- ]cell carcinoma|squamous carcinoma|epidermoid carcinoma|\bO?SCC\b|HNSCC"}
STAIN = re.compile(r"h\s*&(amp;)?\s*e\b|\bh\s*(and|/|\+|-)\s*e\b|\bHE\b|ha?ematoxylin|ha?ematein|\bHPS\b|\bHES\b", I)
OTHER_METHOD = re.compile(r"immuno|\bIHC\b|immunostain|\bCD ?\d|\bCK ?\d|\bCK\b|cytokeratin|\bS-?100|\bKi-?67|\bp ?(16|40|53|63)\b|\bEMA\b|\bCEA\b|\bSMA\b|\bPAS\b|alcian|mucicarmine|trichrome|giemsa|papanicolaou|\bFISH\b|"
                          r"in situ hybridi[sz]ation|dermoscop|dermatoscop|confocal|electron micro|ultraso|\bMRI\b|\bCT\b|tomograph|radiograph|x-ray|cytology|smear|fine[- ]needle|aspirat|clinical (photo|image|picture|appearance|presentation|view)|"
                          r"(?<!micro)(?<!micro-)(?<!micro )photograph|macroscop|gross (appearance|specimen|exam|patho)|western blot|cell line|xenograft|\bmice\b|\bmouse\b|\brats?\b|canine|\bdogs?\b|\bcats?\b|feline|hamster|expression", I)
NOT_CARCINOMA = re.compile(r"in[- ]situ|bowen|verrucous|keratoacanthoma|dysplasia|papilloma|adeno|basal[- ]cell|basaloid|sarcom|metasta|lymph node|spindle|melanoma|lymphoma|merkel|pseudoepithel|hyperplasia|mimic|leu[ck]oplaki|"
                           r"full[- ]thickness|lichen|normal|benign|keratosis|no evidence|without (evidence|malignan|tumou?r)|after (treatment|radio|chemo)", I)
NOT_BENIGN = re.compile(r"carcinoma|malignan|sarcom|melanoma|metasta|cancer|atypi|dysplasia", I)
DENIED = re.compile(r"\b(no|without|absence of|lack of|lacking)\b[^.;]{0,40}?(atypi\w*|malignan\w*|dysplasia|metasta\w*)", I)          # "no atypia" is not a cancer
MALIGNANT_TITLE = re.compile(r"porocarcinoma|hidradenocarcinoma|spiradenocarcinoma|syringocystadenocarcinoma|pilomatrix(oma)? carcinoma|malignant (transform|degenerat|change|poroma|cylindroma|pilomatri|prolif)|carcinoma (arising|in|ex|with)", I)
SITE = {"mouth or throat": re.compile(r"\boral|tongue|gingiv|buccal|\bmouth\b|palat|alveolar ridge|lar[iy]n|phar[iy]n|tonsil|mandib|maxill|\bOSCC\b|head and neck|HNSCC|\bjaw", I),
        "skin": re.compile(r"\bskin\b|cutaneous|epidermis|\bdermis|dermal|scalp|\bface\b|facial|\blips?\b|\bears?\b|auric|\bnose\b|\bhands?\b|\blegs?\b|\bfingers?\b|\btoes?\b|\bnails?\b|subungual|\bfoot\b|\bscar\b|burn|\bcheek|forehead|eyelid", I)}
ELSEWHERE = re.compile(r"\blungs?\b|pulmon|bronch|esophag|cervi(x|cal)|uter|endometr|vagin|bladder|kidney|renal|liver|hepat|pancrea|breast|thyroid|colon|rect(um|al)|stomach|gastric|ovar|prostat|thymus|thymic|urethr|conjunctiv|corneal?\b|nasal cavit|"
                       r"paranasal|sinus|parotid|salivary|gallbladder|testi", I)
CLOSED = re.compile(r"all rights reserved|©|copyright", I)


def group_of(row: dict, title: str, licence: str) -> tuple[str | None, str]:
    """Group of a picture, and the reason if it is left out."""
    d, cap = row["disease"], row["caption"] or ""
    both = f"{cap} {title}"
    kind = "carcinoma" if d in CARCINOMA else "benign" if d in BENIGN else "cyst" if d in CYST else None
    if kind is None:
        return None, "another diagnosis"
    if CLOSED.search(licence) and not re.search(r"creative ?commons|unrestricted", licence, I):
        return None, "licence unclear"
    if not re.search({**CARCINOMA, **BENIGN, **CYST}[d], both, I):
        return None, "the diagnosis is in neither caption nor title"
    if not STAIN.search(cap):
        return None, "caption does not name H&E"
    if OTHER_METHOD.search(cap):
        return None, "caption names another stain or method"
    if kind == "carcinoma":
        if NOT_CARCINOMA.search(cap):
            return None, "caption names another state of the tissue"
        if ELSEWHERE.search(both):
            return None, "another organ"
        site = [k for k, p in SITE.items() if p.search(both)]
        return ("site not named" if not site else site[0] if len(site) == 1 else "mouth or throat, and skin"), ""
    if NOT_BENIGN.search(DENIED.sub("", cap)) or MALIGNANT_TITLE.search(title):
        return None, "caption or title names a cancer"
    return kind, ""


def make_list(folder: Path) -> int:
    read = lambda n: list(csv.DictReader(open(folder / n, encoding="utf-8")))
    figures, articles = read("metadata_figures.csv"), {r["pmcid"]: r for r in read("metadata_articles.csv")}
    why, by = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    labels = collections.defaultdict(set)
    for r in figures:
        k = "carcinoma" if r["disease"] in CARCINOMA else "benign" if r["disease"] in BENIGN else "cyst" if r["disease"] in CYST else "other"
        labels[r["pmcid"]].add(k)
        a = articles[r["pmcid"]]
        g, reason = group_of(r, a["title"] or "", a["license"] or "")
        if k != "other":
            why[k][reason or "kept"] += 1
        if g:
            by[r["pmcid"]].append({"group": k, "site": g if k == "carcinoma" else "", "diagnosis": r["disease"], "picture": r["filename"]})
    owner, under = collections.defaultdict(set), collections.defaultdict(set)      # a file name in two articles cannot be told apart; one under two labels of the same article can
    for r in figures:
        owner[r["filename"]].add(r["pmcid"])
        under[r["filename"]].add(r["disease"])
    rows, dropped = [], collections.Counter()
    for a, ps in sorted(by.items()):
        if len(labels[a] - {"other"}) > 1:
            dropped["article in two of the groups"] += 1
            continue
        words = {**CARCINOMA, **BENIGN, **CYST}
        ps = [p for p in ps if len(owner[p["picture"]]) == 1 and all(d in words and ((d in CARCINOMA) == (p["group"] == "carcinoma")) for d in under[p["picture"]])]
        if not ps:
            dropped["picture shared with another article or another kind of diagnosis"] += 1
            continue
        d = collections.Counter(p["diagnosis"] for p in ps).most_common(1)[0][0]
        ps = [p for p in ps if p["diagnosis"] == d]
        rows.append({"id": a, "group": ps[0]["group"], "site": ps[0]["site"], "diagnosis": d, "pictures": sorted({p["picture"] for p in ps})})
    LIST.write_text(json.dumps(rows, indent=0))
    print(json.dumps({"pictures, by group and why left out": why, "articles left out": dropped, "articles kept": collections.Counter(q["group"] for q in rows), "carcinoma by site": collections.Counter(q["site"] for q in rows if q["site"]),
                      "benign by diagnosis": collections.Counter(q["diagnosis"] for q in rows if q["group"] == "benign")}, indent=1))
    return 0


# ---- panels ----
def gutters(a: np.ndarray, axis: int) -> list[tuple[int, int]]:
    """Runs of at least 3 even, near-white or near-black rows (axis 0) or columns (axis 1)."""
    m, s = a.mean(1 - axis), a.std(1 - axis)
    flat = (s < 9) & ((m > 238) | (m < 14))
    runs, start = [], None
    for i, f in enumerate([*flat, False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            if i - start >= 3:
                runs.append((start, i))
            start = None
    return runs


def boxes(gray: np.ndarray, x: int = 0, y: int = 0, depth: int = 0) -> list[tuple[int, int, int, int]]:
    """Panels of a figure as (left, top, right, bottom), cut again and again along its gutters."""
    h, w = gray.shape
    if min(h, w) < LEAST_SIDE:
        return []
    for axis in (0, 1):
        n, runs = gray.shape[axis], gutters(gray, axis)
        edges, at = [], 0
        for s, e in runs:
            edges.append((at, s))
            at = e
        edges.append((at, n))
        edges = [(s, e) for s, e in edges if e > s]
        if runs and depth < 6:
            out = []
            for s, e in edges:
                part = gray[s:e] if axis == 0 else gray[:, s:e]
                out += boxes(part, x + (0 if axis == 0 else s), y + (s if axis == 0 else 0), depth + 1)
            return out
    return [(x, y, x + w, y + h)]


def is_he(rgb: np.ndarray) -> bool:
    """In H&E green is the lowest of the three colors in most stained pixels; in brown stains, skin and paper it is not."""
    v = rgb.reshape(-1, 3).astype(int)
    c = v[(v.max(1) - v.min(1) > 20) & (v.max(1) > 40)]
    if len(c) < 0.25 * len(v):
        return False
    return bool((c.argmin(1) == 1).mean() >= 0.70)


def panels(folder: Path) -> int:
    from PIL import Image
    (STORE / "panels").mkdir(parents=True, exist_ok=True)
    at = {p.name: p for p in folder.rglob("*") if p.is_file()}
    rows, out, count, seen = json.loads(LIST.read_text()), [], collections.Counter(), {}
    for q in rows:
        for f in q["pictures"]:
            count["pictures listed"] += 1
            f_at = f if f in at else f"{q['id']}-{f}"                # the archive names a file "<pmcid>-<file name of the tables>"
            if f_at not in at:
                count["picture not in the archive"] += 1
                continue
            try:
                im = Image.open(at[f_at]).convert("RGB")
            except Exception:
                count["picture unreadable"] += 1
                continue
            bs = boxes(np.asarray(im.convert("L"), dtype=float))
            count["no panel of 224 pixels or more"] += not bs
            for k, b in enumerate(bs):
                part = im.crop(b)
                rgb = np.asarray(part)
                if not is_he(rgb):
                    count["panel not H&E by color"] += 1
                    continue
                print_ = np.asarray(part.convert("L").resize((17, 16), Image.LANCZOS), dtype=int)
                h = (print_[:, 1:] > print_[:, :-1]).ravel()
                twin = next((o for o, v in seen.items() if (v != h).sum() <= 12), None)
                if twin:                                             # the same panel met before: the first stays, unless another group shows it
                    count["panel seen before"] += 1
                    if twin[0] != q["id"] and twin[1] != q["group"]:
                        count["  of these, in another group"] += 1
                        out = [o for o in out if o["name"] != twin[2]]
                    continue
                name = f"{q['id']}__{zlib.crc32(f.encode()):08x}_{k}.png"
                seen[(q["id"], q["group"], name)] = h
                part.save(STORE / "panels" / name)
                out.append({"id": q["id"], "name": name, "side": min(part.size)})
                count["panels kept"] += 1
    (STORE / "panels.json").write_text(json.dumps(out))
    (STORE / "panels_count.json").write_text(json.dumps(count, indent=1))
    print(json.dumps(count, indent=1))
    return 0


def read_scales(names: list[str]) -> dict[str, float | None]:
    """The scale tool as frozen for panels of 448 pixels or more; smaller ones are read from six tiles at full size, because larger probes do not fit."""
    import random

    from PIL import Image

    import new_lab as N
    side = {p["name"]: p["side"] for p in json.loads((STORE / "panels.json").read_text())}
    large = [n for n in names if side[n] >= 448]
    read = dict(N.measure_scales(STORE / "panels", large, STORE))
    cache_file = STORE / "scale_small.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    todo = [n for n in names if side[n] < 448 and n not in cache]
    if todo:
        from encoder import embed, load_uni
        from paths import UNI_WEIGHTS
        from scale_regressor import crop_at
        from scale_tool import ScaleReader, rahman_bank, tcga_bank
        rx, ry, _ = rahman_bank()
        if (OUT / "store_tcga" / "index.json").exists():
            tx, ty, _ = tcga_bank()
            rx, ry = np.concatenate([rx, tx]), np.concatenate([ry, ty])
        reader, model = ScaleReader(rx, ry), load_uni(UNI_WEIGHTS)
        for i, n in enumerate(todo):
            rng = random.Random(zlib.crc32(n.encode()))
            img = Image.open(STORE / "panels" / n).convert("RGB")
            tiles = [t for t in (crop_at(img, 1.0, rng) for _ in range(6)) if t is not None]
            cache[n] = round(float(reader.picture(embed(model, tiles), np.ones(len(tiles)))), 4) if len(tiles) >= 4 else None
            if (i + 1) % 50 == 0 or i + 1 == len(todo):
                cache_file.write_text(json.dumps(cache))
                print(f"   small panels: scale read on {i + 1} of {len(todo)}", flush=True)
    return {n: read[n] if n in read else cache.get(n) for n in names}


def features() -> int:
    import new_lab as N
    rows = {q["id"]: q for q in json.loads(LIST.read_text())}
    names = [p["name"] for p in json.loads((STORE / "panels.json").read_text())]
    read = read_scales(names)
    um = {n: float(v) for n, v in read.items() if v and RANGE_UM[0] <= v <= RANGE_UM[1]}
    count = {"panels": len(names), "no scale": sum(v is None for v in read.values()), f"outside {RANGE_UM}": sum(bool(v) for v in read.values()) - len(um)}
    kept, bags = N.features(STORE / "panels", [n for n in names if n in um], um, STORE)
    of = collections.defaultdict(list)
    for i, n in enumerate(kept):
        of[n.split("__")[0]].append(i)
    out, done = {}, []
    for a, i in sorted(of.items()):
        x = {k: np.concatenate([bags[k][j] for j in i]) for k in SHORT}
        if min(len(v) for v in x.values()) < LEAST_TILES:
            continue
        for k, v in x.items():
            o = np.random.default_rng(zlib.crc32(f"{a}|{k[1]}".encode())).permutation(len(v))[:MOST_TILES]
            out[f"{SHORT[k]}|{a}"] = v[o].astype(np.float16)
        done.append({k: rows[a][k] for k in ("id", "group", "site", "diagnosis")} | {"panels": len(i), "um": [um[kept[j]] for j in i], "tiles": int(min(len(x[k]) for k in x))})
    np.savez(STORE / "articles.npz", **out)
    (STORE / "articles.json").write_text(json.dumps(done, indent=0))
    count |= {"articles usable": dict(collections.Counter(q["group"] for q in done)), "carcinoma by site": dict(collections.Counter(q["site"] for q in done if q["site"]))}
    (STORE / "features_count.json").write_text(json.dumps(count, indent=1))
    print(json.dumps(count, indent=1))
    return 0


# ---- the one scoring run ----
def arms(m: dict, n: int, g: np.ndarray) -> dict:
    import portable as P
    import second_test as Q
    import steady as S
    r = P.ranks
    s = np.stack([r(c) for c in m[f"experts {n}"].T], axis=1)
    mean = lambda a: r(np.mean([r(c) for c in a.T], axis=0))
    e, j = r(s @ P.agreement_weights(s)), r((mean(m[f"judge own {n}"]) + mean(m[f"judge pool {n}"])) / 2)
    return {"P": e, "Q": r(np.minimum(e, j)), "judges alone": j, "A": Q.self_taught(S.compact(m[f"own {n}"]), g, s @ P.agreement_weights(s))}


def verdict(info: dict, m: dict, bags: list, resamples: int = 5000) -> dict:
    """Everything the plan asks for, from the classifiers' answers. One row an article."""
    from sklearn.metrics import roc_auc_score as auc

    import tiles_more as T
    s = arms(m, 16, info["id"])
    c, b, k = (info["group"] == v for v in ("carcinoma", "benign", "cyst"))
    f = lambda v: round(float(v), 4)

    def compare(pos: np.ndarray, neg: np.ndarray) -> dict | None:
        p, q = np.flatnonzero(pos), np.flatnonzero(neg)
        if min(len(p), len(q)) < 10:
            return None
        rng, y = np.random.default_rng(1), np.r_[np.ones(len(p)), np.zeros(len(q))]
        a = {n: auc(y, v[np.r_[p, q]]) for n, v in s.items()}
        d = []
        for _ in range(resamples):
            i = np.r_[rng.choice(p, len(p)), rng.choice(q, len(q))]
            d.append({n: auc(y, v[i]) for n, v in s.items()})
        iv = lambda v: [f(x) for x in np.percentile(v, [2.5, 97.5])]
        return {"articles": [len(p), len(q)], "auroc": {n: [f(a[n]), *iv([x[n] for x in d])] for n in s},
                "Q minus P": [f(a["Q"] - a["P"]), *iv([x["Q"] - x["P"] for x in d])], "judges alone minus P": [f(a["judges alone"] - a["P"]), *iv([x["judges alone"] - x["P"] for x in d])]}

    out = {"articles": {n: int(v.sum()) for n, v in (("carcinoma", c), ("benign", b), ("cyst", k))}, "carcinoma against benign": compare(c, b), "carcinoma against cysts": compare(c, k)}
    skin, mouth = c & (info["site"] == "skin"), c & (info["site"] == "mouth or throat")
    out["skin carcinoma against benign"], out["mouth or throat carcinoma against benign"] = compare(skin, b), compare(mouth, b)
    out["by diagnosis"] = {d: compare(c, b & (info["diagnosis"] == d)) for d in np.unique(info["diagnosis"][b])}
    fine = np.array([np.median(u) <= 0.6 for u in info["um"]])
    out["median scale at most 0.6 um per pixel"] = compare(c & fine, b & fine)
    w = c | b
    inside = max(auc(c[w][ok], z[ok]) for v in range(2) for z in [T.inside({"y": c[w].astype(int), "group": info["id"][w], "bags": [x for x, o in zip(bags[v]["bags"], w) if o]}, lambda t: np.sort(t)[-max(1, int(np.ceil(0.3 * len(t)))):].mean())] for ok in [~np.isnan(z)])
    out["auroc of a model trained inside, carcinoma against benign"] = f(inside)
    main_, cyst, own = out["carcinoma against benign"], out["carcinoma against cysts"], out["skin carcinoma against benign"]
    conditions = {"1. Q above P, interval above zero": bool(main_ and main_["Q minus P"][1] > 0), "2. by at least 0.03": bool(main_ and main_["Q minus P"][0] >= 0.03)}
    if k.sum() >= 40:
        conditions["3. against cysts, Q no more than 0.03 below P"] = bool(cyst["Q minus P"][0] >= -0.03)
    if skin.sum() >= 30:
        conditions["4. with skin carcinomas alone, Q still above P"] = bool(own["Q minus P"][0] > 0)
    able = c.sum() >= 80 and b.sum() >= 60 and inside >= 0.80
    out["mark S"] = {**conditions, "able to tell": bool(able), "result": "not informative" if not able else "met" if all(conditions.values()) else "not met"}
    return out


def score() -> int:
    import second_test as Q
    target = OUT / "dermpath.json"
    if target.exists():
        print(f"{target} exists: the plan allows one run")
        return 2
    rows = json.loads((STORE / "articles.json").read_text())
    with np.load(STORE / "articles.npz") as z:
        bags = [{"bags": [z[f"{SHORT[k]}|{q['id']}"].astype(np.float32) for q in rows]} for k in Q.KEYS]
    info = {k: np.array([q[k] for q in rows]) for k in ("id", "group", "site", "diagnosis")} | {"um": [q["um"] for q in rows]}
    m = Q.margins({16: bags}, ("sinai", "gumed"))
    out = verdict(info, m, bags)
    target.write_text(json.dumps(out, indent=1))
    np.savez(target.with_suffix(".npz"), **{k: info[k] for k in ("id", "group", "site", "diagnosis")}, **arms(m, 16, info["id"]))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "list":
        raise SystemExit(make_list(Path(sys.argv[2])))
    if step == "panels":
        raise SystemExit(panels(Path(sys.argv[2])))
    if step in ("features", "score"):
        raise SystemExit({"features": features, "score": score}[step]())
    print(__doc__)
