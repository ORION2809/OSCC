"""How far can ORCHID's classes be told apart from image size alone (that is, from which camera took the picture)?

  python tools/portability/orchid_confound.py

Reads work/portability/lists/orchid_sizes.json (made by orchid_image_sizes.py) and prints:
  - images and case folders per class and image size
  - the accuracy of a rule that never looks at the tissue: "2048 px wide = not cancer, 2592 or 2880 px wide =
    cancer, 1280 px wide = the commoner answer"
Writes work/portability/out/orchid_confound.json.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS, OUT  # noqa: E402

CLASSES = ("normal", "osmf", "wdoscc", "mdoscc", "pdoscc")
CANCER = {"wdoscc", "mdoscc", "pdoscc"}


def main() -> int:
    sizes = json.loads((LISTS / "orchid_sizes.json").read_text())
    rows = []
    for name, size in sizes.items():
        parts = name.split("/")
        cls = next((p.lower() for p in parts if p.lower() in CLASSES), None)
        if cls is None or not size:
            continue
        rows.append({"cls": cls, "size": f"{size[0]}x{size[1]}", "width": size[0], "case": parts[-2], "split": parts[0]})
    print(f"{len(rows)} images read of {len(sizes)} listed")
    all_sizes = sorted({r["size"] for r in rows}, key=lambda s: int(s.split("x")[0]))
    images: dict[str, Counter] = defaultdict(Counter)
    cases: dict[tuple[str, str], set] = defaultdict(set)
    case_sizes: dict[str, set] = defaultdict(set)
    for r in rows:
        images[r["cls"]][r["size"]] += 1
        cases[(r["cls"], r["size"])].add(r["case"])
        case_sizes[r["case"]].add(r["size"])
    print("\nimages per class and image size")
    print(f"{'class':8s}" + "".join(f"{s:>12s}" for s in all_sizes) + f"{'total':>9s}")
    for c in CLASSES:
        print(f"{c:8s}" + "".join(f"{images[c][s]:12d}" for s in all_sizes) + f"{sum(images[c].values()):9d}")
    print("\ncase folders per class and image size")
    for c in CLASSES:
        print(f"{c:8s}" + "".join(f"{len(cases[(c, s)]):12d}" for s in all_sizes))
    mixed = {k: sorted(v) for k, v in case_sizes.items() if len(v) > 1}
    print(f"\ncase folders holding more than one image size: {len(mixed)} of {len(case_sizes)}")

    def rule(tasks_neg: set, tasks_pos: set) -> dict:
        sub = [r for r in rows if r["cls"] in tasks_neg | tasks_pos]
        shared = [r for r in sub if r["width"] == 1280]
        shared_pos = sum(r["cls"] in tasks_pos for r in shared)
        shared_guess = shared_pos * 2 >= len(shared)                       # the commoner answer on the shared camera
        tp = tn = fp = fn = 0
        for r in sub:
            truth = r["cls"] in tasks_pos
            guess = True if r["width"] >= 2592 else False if r["width"] == 2048 else shared_guess
            tp += truth and guess
            tn += (not truth) and (not guess)
            fp += (not truth) and guess
            fn += truth and (not guess)
        sens, spec = tp / max(1, tp + fn), tn / max(1, tn + fp)
        decided = sum(r["width"] != 1280 for r in sub)
        return {"images": len(sub), "accuracy": (tp + tn) / len(sub), "balanced_accuracy": (sens + spec) / 2, "sensitivity": sens,
                "specificity": spec, "share_of_images_on_a_one_class_camera": decided / len(sub)}

    out = {"images": {c: dict(images[c]) for c in CLASSES}, "cases": {f"{c}|{s}": len(cases[(c, s)]) for c in CLASSES for s in all_sizes},
           "cases_with_mixed_sizes": len(mixed),
           "size_only_rule": {"normal_vs_cancer": rule({"normal"}, CANCER), "noncancer_vs_cancer": rule({"normal", "osmf"}, CANCER)}}
    print("\nA rule that only looks at image size (never at the tissue):")
    for k, v in out["size_only_rule"].items():
        print(f"  {k:22s} accuracy {v['accuracy']:.3f}   balanced accuracy {v['balanced_accuracy']:.3f}   "
              f"(sensitivity {v['sensitivity']:.3f}, specificity {v['specificity']:.3f}; {v['share_of_images_on_a_one_class_camera']:.0%} of images sit on a camera used for one side only)")
    (OUT / "orchid_confound.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
