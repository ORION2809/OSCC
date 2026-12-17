"""Download stock UNI, at the revision Run B was trained on, into work/uni_b55a5ec6.

Needs a Hugging Face login that has accepted the terms of MahmoodLab/UNI
(run `huggingface-cli login` once, or set HF_TOKEN). About 1.2 GB.
  python tools/phone/fetch_uni.py
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import UNI, UNI_REVISION  # noqa: E402

WEIGHTS_SHA256 = "56ef09b44a25dc5c7eedc55551b3d47bcd17659a7a33837cf9abc9ec4e2ffb40"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    weights = UNI / "pytorch_model.bin"
    if not (weights.exists() and (UNI / "config.json").exists()):
        from huggingface_hub import hf_hub_download

        UNI.mkdir(parents=True, exist_ok=True)
        for name in ("config.json", "pytorch_model.bin"):
            hf_hub_download("MahmoodLab/UNI", name, revision=UNI_REVISION, local_dir=UNI)
    got = sha256(weights)
    if got != WEIGHTS_SHA256:
        print(f"UNI weights in {weights} do not match the copy Run B was trained on (sha256 {got}).")
        return 1
    print(f"UNI is ready in {UNI} and matches the copy Run B was trained on.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
