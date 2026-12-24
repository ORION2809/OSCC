"""Encoder features of the second COBRA list (PLAN_SECOND.md): cobra_features.py unchanged, with its own list and stores.

  ORALPATH_ENCODERS=uni,phikon python tools/portability/cobra2_features.py [slides at once, default 3]
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cobra_features as C  # noqa: E402
from paths import LISTS, OUT, REPO  # noqa: E402


class _Lists:
    """cobra_features asks its folder of lists for cobra_slides.json; here that name leads to the second list."""

    def __truediv__(self, name: str) -> Path:
        return LISTS / "cobra2_slides.json" if name == "cobra_slides.json" else LISTS / name


if __name__ == "__main__":
    if not (LISTS / "cobra2_slides.json").exists():
        shutil.copy(REPO / "features" / "portability" / "lists" / "cobra2_slides.json", LISTS)
    C.LISTS = _Lists()
    C.store_path = lambda e="uni": OUT / ("store_cobra2" if e == "uni" else f"store_cobra2__{e}")
    raise SystemExit(C.main())
