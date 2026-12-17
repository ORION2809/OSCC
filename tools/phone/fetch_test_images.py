"""Download the 70 clean ORCHID test images used in the version 1.0 phone test.

They come from the Kaggle mirror of ORCHID and need the kaggle command-line tool, logged in.
The list of images is read from the frozen results in releases/v1.0/test-results.
  python tools/phone/fetch_test_images.py [--limit N]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import FROZEN_RESULTS, TEST_IMAGES  # noqa: E402

DATASET = "nazmulxdxd/orchid-oscc-classification"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=None, help="Only fetch the first N images (for a quick check)")
    args = parser.parse_args()
    names = sorted(n for n in json.loads(FROZEN_RESULTS.read_text())["INT8"]["results"] if n.startswith("eval_"))
    TEST_IMAGES.mkdir(parents=True, exist_ok=True)
    done = 0
    for name in names[: args.limit]:
        _, cls, file = name.split("_", 2)                 # eval_<class>_<case>-<number>.png
        case = file.rsplit("-", 1)[0]
        remote = f"ORCHID_test/test/{cls}/{case}/{file}"
        if not (TEST_IMAGES / remote).exists():
            subprocess.run(["kaggle", "datasets", "download", DATASET, "-f", remote, "-p", str(TEST_IMAGES)], capture_output=True)
        if (TEST_IMAGES / remote).exists():
            done += 1
        else:
            print("could not download", remote)
    print(f"{done} of {len(names[: args.limit])} images are in {TEST_IMAGES}")
    return 0 if done == len(names[: args.limit]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
