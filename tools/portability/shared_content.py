"""Are pictures of a new collection re-saved copies of pictures in the teacher collections?

  python tools/portability/shared_content.py sinai

The SHA-256 check (fetch_parallel.py, PLAN.md) only finds byte-identical files. A picture saved again in another
format or size would pass it. Here every picture is reduced to a 32 x 32 grey thumbnail (mean removed, unit
length) and compared with every picture of Rahman and NDB-UFES (read from their Kaggle archives, nothing kept on
disk) and with the Alexandria pictures on disk. A correlation of 0.95 or more between two thumbnails is listed;
unrelated tissue pictures stay far below that. Crops of a picture are not found by this.
Writes work/portability/out/shared_content_<name>.json; thumbnails of the reference collections are kept in
work/portability/out/thumbs_<collection>.npz so that a second run does not read them again.
"""
from __future__ import annotations

import io
import json
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_parallel import RemoteArchive, kaggle_url  # noqa: E402
from paths import ALEXANDRIA, NDB_UFES_KAGGLE, OUT, RAHMAN_KAGGLE, SINAI  # noqa: E402

warnings.filterwarnings("ignore")
Image.MAX_IMAGE_PIXELS = None
SUFFIXES = (".gif", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp")
LIMIT = 0.95


def thumb(src) -> np.ndarray | None:
    try:
        with Image.open(src) as im:
            im.draft("L", (128, 128))
            a = np.asarray(im.convert("L").resize((32, 32), Image.BILINEAR), dtype=np.float32).ravel()
    except Exception:
        return None
    a -= a.mean()
    n = np.linalg.norm(a)
    return a / n if n > 0 else None


def local(root: Path) -> tuple[list[str], np.ndarray]:
    names, rows = [], []
    for p in sorted(q for q in root.rglob("*") if q.suffix.lower() in SUFFIXES):
        t = thumb(p)
        if t is not None:
            names.append(str(p.relative_to(root)))
            rows.append(t)
    return names, np.array(rows)


def remote(tag: str, dataset: str) -> tuple[list[str], np.ndarray]:
    cache = OUT / f"thumbs_{tag}.npz"
    if cache.exists():
        z = np.load(cache, allow_pickle=False)
        return list(z["names"]), z["thumbs"]
    arc = RemoteArchive(lambda: kaggle_url(dataset))
    todo = sorted(n for n in arc.infos if n.lower().endswith(SUFFIXES))

    def one(n: str):
        try:
            return thumb(io.BytesIO(arc.read(n)))
        except Exception:
            return None

    with ThreadPoolExecutor(10) as pool:
        got = list(pool.map(one, todo))
    names = [n for n, t in zip(todo, got) if t is not None]
    rows = np.array([t for t in got if t is not None])
    np.savez_compressed(cache, names=np.array(names), thumbs=rows)
    print(f"   {tag}: {len(names)} of {len(todo)} pictures read", flush=True)
    return names, rows


def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else "sinai"
    new_names, new = local({"sinai": SINAI}[name])
    print(f"{name}: {len(new_names)} pictures")
    out: dict = {"pictures": len(new_names), "limit": LIMIT, "against": {}}
    refs = {"rahman": lambda: remote("rahman", RAHMAN_KAGGLE), "ndb": lambda: remote("ndb", NDB_UFES_KAGGLE), "alexandria (pictures on disk)": lambda: local(ALEXANDRIA),
            name + " itself": lambda: (new_names, new)}
    for tag, load in refs.items():
        ref_names, ref = load()
        if not len(ref):
            continue
        c = new @ ref.T
        if tag.endswith("itself"):
            c = np.triu(c, 1)
        pairs = [(new_names[i], ref_names[j], float(c[i, j])) for i, j in zip(*np.where(c >= LIMIT))]
        best = float(np.max(c))
        out["against"][tag] = {"pictures": len(ref_names), "highest_correlation": round(best, 3), "pairs": [[a, b, round(v, 3)] for a, b, v in sorted(pairs, key=lambda x: -x[2])]}
        print(f"   against {tag}: {len(ref_names)} pictures, highest correlation {best:.3f}, pairs at {LIMIT} or more: {len(pairs)}")
        for a, b, v in sorted(pairs, key=lambda x: -x[2])[:8]:
            print(f"      {v:.3f}  {a}  ~  {b}")
    (OUT / f"shared_content_{name}.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
