"""Figure for the manuscript: AUROC against the share of cancer in the new lab's unlabelled pictures, kept-aside sets.

  python tools/portability/figure_prevalence.py      # reads docs/portability/evidence/prevalence_confirm.json; writes docs/paper/fig_prevalence.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[2]
d = json.loads((REPO / "docs/portability/evidence/prevalence_confirm.json").read_text())
sets = [("cptac", "CPTAC-HNSCC (scanned slides)"), ("alexandria100 kept aside", "Alexandria 100x (camera)"), ("sinai normal", "SinaiU-OMP (camera)"),
        ("gumed non-tumour", "Gdańsk, non-tumour vs SCC (slides)"), ("gumed benign", "Gdańsk, benign tumours vs SCC (descriptive)"), ("sinai with benign", "SinaiU-OMP incl. benign lesions (descriptive)")]
recipes = [("frozen adaptation", "frozen method", "#b2182b", "-"), ("no adaptation", "combination, no adaptation", "#7f7f7f", ":"),
           (d["choice"], "anchored adaptation (chosen on development sets)", "#2166ac", "-")]
fig, axes = plt.subplots(2, 3, figsize=(11, 6.4), sharex=True, dpi=150)
for ax, (k, title) in zip(axes.ravel(), sets):
    r = d["sets"][k]
    shares = sorted(float(s) for s in r if s != "own" and "skipped" not in r[s])
    for key, label, col, ls in recipes:
        ax.plot([s * 100 for s in shares], [r[f"{s:.2f}"][key] for s in shares], ls, color=col, marker="o", ms=3, lw=1.6, label=label)
    ax.axvline(r["own"]["true share"] * 100, color="#bbbbbb", lw=0.8)
    ax.set_title(title, fontsize=9)
    ax.set_ylim(0.55, 1.005)
    ax.grid(alpha=0.25, lw=0.5)
for ax in axes[1]:
    ax.set_xlabel("cancer among the unlabelled pictures (%)", fontsize=8)
for ax in axes[:, 0]:
    ax.set_ylabel("AUROC", fontsize=8)
axes[0, 0].legend(fontsize=7, loc="lower right", frameon=False)
fig.suptitle("Kept-aside collections: AUROC as the share of cancer in the new lab varies (mean of 10 drawings; grey line: the collection's own share)", fontsize=9)
fig.tight_layout()
out = REPO / "docs/paper/fig_prevalence.png"
fig.savefig(out)
print(out)
