"""Keep the tested phone model in git as parts small enough for GitHub, and put it back together.

GitHub refuses files over 100 MB and the phone model is 309 MB, so it is stored in
trained_models/phone_model as numbered parts with a checksum of the whole file.
  python tools/phone/model_parts.py join     # parts -> android/app/src/main/assets/ (Gradle also does this)
  python tools/phone/model_parts.py split    # work/phone_model/oralpath_run_b_int8.onnx -> parts (after a new conversion)
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import APP_ASSET, MODEL_PARTS, PHONE_MODEL_DIR  # noqa: E402

NAME = "oralpath_run_b_int8.onnx"
PART_BYTES = 24 * 1024 * 1024


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def split(source: Path) -> None:
    MODEL_PARTS.mkdir(parents=True, exist_ok=True)
    for old in MODEL_PARTS.glob(NAME + ".part-*"):
        old.unlink()
    count = 0
    with source.open("rb") as f:
        while True:
            block = f.read(PART_BYTES)
            if not block:
                break
            (MODEL_PARTS / f"{NAME}.part-{count:02d}").write_bytes(block)
            count += 1
    (MODEL_PARTS / (NAME + ".sha256")).write_text(f"{sha256(source)}  {NAME}\n")
    print(f"wrote {count} parts of {source.stat().st_size / 1e6:.0f} MB to {MODEL_PARTS}")


def join(target: Path) -> None:
    parts = sorted(MODEL_PARTS.glob(NAME + ".part-*"))
    if not parts:
        raise SystemExit(f"No model parts in {MODEL_PARTS}")
    want = (MODEL_PARTS / (NAME + ".sha256")).read_text().split()[0]
    if target.exists() and sha256(target) == want:
        print(f"{target} is already complete")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as out:
        for p in parts:
            out.write(p.read_bytes())
    got = sha256(target)
    if got != want:
        target.unlink()
        raise SystemExit(f"Joined file does not match its checksum ({len(parts)} parts found); some parts are missing or damaged")
    print(f"wrote {target} ({target.stat().st_size / 1e6:.0f} MB), checksum OK")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "split":
        split(PHONE_MODEL_DIR / NAME)
    elif action == "join":
        join(APP_ASSET)
    else:
        raise SystemExit(__doc__)
