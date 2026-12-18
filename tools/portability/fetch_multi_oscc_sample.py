"""Fetch a few Multi-OSCC patients straight out of the 34.6 GB Zenodo archive, using HTTP range requests.

The archive holds Multi-OSCCPI-Images/<patient>/{01,02}_{2X,4X,10X}.jpg: two tissue sections per patient,
each photographed at x200, x400 and x1000, plus all_metadata.json with the six labels.
  python tools/portability/fetch_multi_oscc_sample.py [patients per differentiation class, default 4]
"""
import json
import random
import sys
from pathlib import Path

from remotezip import RemoteZip

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import MULTI_OSCC  # noqa: E402

URL = "https://zenodo.org/api/records/16842637/files/Multi-OSCCPI-Dataset.zip/content"
ROOT = "Multi-OSCCPI-Dataset/"


def main() -> int:
    per_class = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    with RemoteZip(URL) as z:
        for name in ("all_metadata.json", "split_seed=2024.json"):
            if not (MULTI_OSCC / name).exists():
                (MULTI_OSCC / name).write_bytes(z.read(ROOT + name))
        meta = json.loads((MULTI_OSCC / "all_metadata.json").read_text())
        items = meta["datainfo"] if isinstance(meta, dict) else meta
        print("metadata entries:", len(items), "| example:", json.dumps(items[0])[:200])
        rng = random.Random(5)
        chosen = []
        for td in (0, 1, 2):
            pool = sorted(str(i["pid"]) for i in items if int(i["TD"]) == td)
            chosen += rng.sample(pool, per_class)
        names = set(z.namelist())
        got = 0
        for pid in chosen:
            for sec in ("01", "02"):
                for mag in ("2X", "4X", "10X"):
                    rel = f"Multi-OSCCPI-Images/{pid}/{sec}_{mag}.jpg"
                    out = MULTI_OSCC / rel
                    if out.exists() and out.stat().st_size > 0:
                        got += 1
                        continue
                    if ROOT + rel not in names:
                        print("missing in archive:", rel)
                        continue
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(z.read(ROOT + rel))
                    got += 1
            print(f"patient {pid}: done ({got} images so far)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
