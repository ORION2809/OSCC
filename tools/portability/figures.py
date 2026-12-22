"""The paper's figures, drawn from the evidence files alone (docs/portability/evidence/*.json): no feature store is needed.

  python tools/portability/figures.py              # all of them
  python tools/portability/figures.py transfer     # one of: method, transfer, ablation, share, benign, tiles

  fig_transfer      every collection: the method with no label from it, beside a model trained inside it
                    (scoreboard.json)
  fig_ablation      what each part of the method is worth, as the collections are and with cancer thinned to a tenth
                    (ablation.json)
  fig_cancer_share  what the self-teaching step adds to or takes from the experts' combination as cancer gets rarer
                    (prevalence_dev.json)
  fig_benign        the Gdańsk slides by kind of non-cancer slide: the frozen method and the second judge
                    (confirm_gumed_benign_aware.json)
  fig_tiles         whole slides: the ensemble by WSI against the number of tiles read, for three summaries of the tile scores
                    (tiles_study.json, tiles_more.json)
Written to docs/portability/figures/ as PNG (200 dpi) and PDF.

Colours: one blue in two steps for pairs of the same thing measured two ways, two categorical hues for two lines, grey for
context; the steps were checked with a colour-blindness simulation. All text is in ink colours, never in a data colour.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
EVIDENCE = REPO / "docs" / "portability" / "evidence"
FIGURES = REPO / "docs" / "portability" / "figures"
INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
DARK, LIGHT = "#1b64be", "#84b9f3"            # one hue, two steps (after / before; the method / its yardstick)
SLOT1, SLOT2, SLOT3 = "#257de0", "#f47230", "#00b894"            # categorical hues, in fixed order
PRIMARY = "primary: UNI + Phikon-v2, 0.40 and 0.57"

plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 8.5, "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "pdf.fonttype": 42})


def load(name: str) -> dict:
    return json.loads((EVIDENCE / name).read_text())


def clean(ax, grid: str = "x") -> None:
    for side in ("top", "right", "left" if grid == "x" else "bottom"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def save(fig, name: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png", dpi=200)
    fig.savefig(FIGURES / f"{name}.pdf", metadata={"CreationDate": None})             # no date inside the file: the same figure gives the same bytes
    plt.close(fig)
    print("written:", FIGURES / f"{name}.png")


def dot(ax, x: float, y: float, colour: str, size: float = 42, z: int = 3) -> None:
    ax.scatter([x], [y], s=size, color=colour, edgecolor=SURFACE, linewidth=1.2, zorder=z)


def fig_transfer() -> None:
    sb = load("scoreboard.json")
    best = lambda d: max(d.values(), key=lambda v: v[0])[0]                       # the yardstick: the better of the two scales
    turn = [("tcga", "TCGA frozen-section WSIs (mostly USA)"), ("ocdc", "OCDC patches, same slides (Brazil)"), ("ndbfine", "NDB-UFES, fine images (Brazil)"),
            ("ndbcoarse", "NDB-UFES, coarse images (Brazil)"), ("alexandria400", "Alexandria 400×, development subset (Egypt)"), ("orchid_osmf", "ORCHID, OSMF against carcinoma (India)"),
            ("orchid", "ORCHID, normal against carcinoma (India)"), ("rahman100", "Rahman 100× (India)"), ("rahman400", "Rahman 400× (India)")]
    rows: list = [("Leave-one-dataset-out validation (development)", None)]
    for key, label in turn:
        r = sb[key]
        rows.append((label, r["draw2_both_encoders_two_scales"]["auroc"], r["draw2_both_encoders_two_scales"]["ci"], r["inside"][0], r["n"], None))
    rows.append(("Held-out external validation: plan and criterion fixed beforehand, each tested once", None))
    c = sb["cptac_confirmation"]
    rows.append(("CPTAC WSIs (USA and eastern Europe)", c[PRIMARY]["adapted"]["auroc"], c[PRIMARY]["adapted"]["ci"], best(c["inside"]), c["slides"], c["passed"]))
    kept = [("alexandria_confirmation", "100x, normal against OSCC (nothing of it seen before)", "Alexandria 100×, normal against OSCC (Egypt)"),
            ("alexandria_confirmation", "400x, unseen cancer pictures against the normal pictures", "Alexandria 400×, unseen OSCC images (Egypt)"),
            ("sinai_confirmation", "normal against OSCC", "SinaiU-OMP, normal against OSCC (Egypt)"),
            ("sinai_confirmation", "normal and benign lesions against OSCC", "SinaiU-OMP, normal and benign against OSCC"),
            ("gumed_confirmation", "non-tumour tissue against squamous cell carcinoma", "Gdańsk (Poland), non-neoplastic against carcinoma"),
            ("gumed_confirmation", "benign tumours against squamous cell carcinoma", "Gdańsk, benign tumours against carcinoma"),
            ("gumed_confirmation", "all non-cancer slides against squamous cell carcinoma", "Gdańsk, all non-malignant against carcinoma")]
    for block, q, label in kept:
        r = sb[block][q]
        n = r.get("pictures") or r.get("slides")
        rows.append((label, r[PRIMARY]["adapted"]["auroc"], r[PRIMARY]["adapted"]["ci"], best(r["inside"]), n, r.get("passed")))
    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    fig.subplots_adjust(left=0.372, right=0.69, top=0.875, bottom=0.085)
    side = ax.get_yaxis_transform()                                             # x in axes fractions, y in rows
    y = len(rows)
    for row in rows:
        y -= 1
        if row[1] is None:
            ax.text(0.015, y - 0.05, row[0], transform=matplotlib.transforms.blended_transform_factory(fig.transFigure, ax.transData), ha="left", va="center", fontsize=8.5, fontweight="bold", color=INK)
            continue
        label, a_, ci, inside, n, passed = row
        ax.plot(ci, [y, y], color=DARK, linewidth=1.3, solid_capstyle="round", zorder=2)
        dot(ax, inside, y, LIGHT, z=3)
        dot(ax, a_, y, DARK, z=4)
        ax.text(-0.03, y, label, transform=side, ha="right", va="center", fontsize=7.8, color=INK)
        ax.text(1.04, y, f"{a_:.3f}", transform=side, ha="left", va="center", fontsize=7.8, color=INK)
        ax.text(1.50, y, f"{n[0]} / {n[1]}", transform=side, ha="right", va="center", fontsize=7.8, color=INK2)
        if passed is not None:
            ax.text(1.56, y, "met" if passed else "not met", transform=side, ha="left", va="center", fontsize=7.8, color=INK if passed else INK2, fontweight="normal" if passed else "bold")
    top = len(rows) - 0.25
    for x, text, ha in ((1.04, "AUROC", "left"), (1.50, "negative\n/ positive", "right"), (1.56, "criterion:\nwithin 0.03", "left")):
        ax.text(x, top, text, transform=side, ha=ha, va="bottom", fontsize=7.2, color=INK2, linespacing=1.15)
    ax.set_xlim(0.75, 1.004)
    ax.set_ylim(-0.7, len(rows) - 0.4)
    ax.set_yticks([])
    ax.set_xticks([0.75, 0.80, 0.85, 0.90, 0.95, 1.00])
    ax.set_xticklabels(["0.75", "0.80", "0.85", "0.90", "0.95", "1.00"])
    ax.set_xlabel("AUROC, carcinoma against negatives\n(0.5 = chance, 1 = perfect)")
    clean(ax)
    handles = [plt.Line2D([], [], marker="o", color=DARK, markerfacecolor=DARK, markeredgecolor=SURFACE, markersize=6.5, linewidth=1.3, label="Method without target labels (95% interval)"),
               plt.Line2D([], [], marker="o", color="none", markerfacecolor=LIGHT, markeredgecolor=SURFACE, markersize=6.5, label="In-domain reference model (patient-grouped cross-validation)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 1.0), frameon=False, fontsize=7.8, ncol=1, handletextpad=0.5, labelcolor=INK2)
    save(fig, "fig_transfer")


def fig_ablation() -> None:
    ab = load("ablation.json")
    methods = [("one pooled model, pooled standardisation", "One classifier on all\nsource datasets pooled"), ("single experts, mean", "Single base classifier\n(mean over classifiers)"),
               ("plain average", "All base classifiers,\nunweighted average"), ("combination", "Spectral ensemble\n(agreement-weighted)"),
               ("frozen method", "+ self-training\n(pre-specified method)"), ("version 2", "+ anchored\nself-training")]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5), sharey=True)
    fig.subplots_adjust(left=0.245, right=0.945, top=0.86, bottom=0.14, wspace=0.2)
    for ax, key, mean_key, title in ((axes[0], "as_it_is", "mean_as_it_is", "Datasets at their own prevalence"), (axes[1], "cancer_a_tenth", "mean_cancer_a_tenth", "Carcinoma subsampled to 10%")):
        cells = ab[key]
        for i, (m, _) in enumerate(methods):
            yy = len(methods) - 1 - i
            vals = np.array([row[m] for row in cells.values()])
            jitter = (np.random.default_rng(i).random(len(vals)) - 0.5) * 0.36
            ax.scatter(vals, yy + jitter, s=13, color=AXIS, linewidth=0, zorder=2)
            dot(ax, ab[mean_key][m], yy, SLOT1, size=52, z=4)
            ax.text(1.02, yy, f"{ab[mean_key][m]:.3f}", ha="left", va="center", fontsize=8, color=INK, clip_on=False)
        ax.set_xlim(0.5, 1.004)
        ax.set_ylim(-0.6, len(methods) - 0.4)
        ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
        ax.set_title(f"{title} ({len(cells)})", fontsize=8.5, color=INK, loc="left", pad=6)
        ax.set_xlabel("AUROC")
        clean(ax)
    axes[0].set_yticks(range(len(methods)))
    axes[0].set_yticklabels([lab for _, lab in methods][::-1], fontsize=7.8, color=INK)
    handles = [plt.Line2D([], [], marker="o", color="none", markerfacecolor=SLOT1, markeredgecolor=SURFACE, markersize=7, label="mean over test settings (value at right)"),
               plt.Line2D([], [], marker="o", color="none", markerfacecolor=AXIS, markeredgecolor="none", markersize=4, label="one test setting")]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.985, 1.0), frameon=False, fontsize=7.8, ncol=2, handletextpad=0.3, columnspacing=1.2, labelcolor=INK2)
    save(fig, "fig_ablation")


def fig_share() -> None:
    p = load("prevalence_dev.json")
    shares = ["own", "0.50", "0.25", "0.10", "0.05", "0.02"]
    names = ["own", "1/2", "1/4", "1/10", "1/20", "1/50"]
    panels = [("Mean over datasets", None), ("CPTAC WSIs", "cptac"), ("SinaiU-OMP, normal against OSCC", "sinai, normal against OSCC"), ("Gdańsk, non-neoplastic\nagainst carcinoma", "gumed, non-tumour against carcinoma")]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.9), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.78, bottom=0.2, wspace=0.12)
    for ax, (title, key) in zip(axes, panels):
        cells = p["summary"]["mean_by_share"] if key is None else p[key]["cells"]
        have = [s for s in shares if s in cells]
        xs = [shares.index(s) for s in have]
        base = np.array([cells[s]["agreement"] for s in have])
        ax.axhline(0, color=INK2, linewidth=1.1, dashes=(5, 3.5), zorder=1)
        for m, colour in (("frozen adaptation", SLOT2), ("anchored, soft", SLOT1)):
            d = np.array([cells[s][m] for s in have]) - base
            ax.plot(xs, d, color=colour, linewidth=1.6, solid_capstyle="round", solid_joinstyle="round", zorder=3)
            ax.scatter(xs, d, s=26, color=colour, edgecolor=SURFACE, linewidth=1.0, zorder=4)
        ax.set_xticks(range(len(shares)))
        ax.set_xticklabels(names, fontsize=6.6, rotation=0)
        ax.set_xlim(-0.4, len(shares) - 0.6)
        ax.set_title(title if (len(title) < 30 or "\n" in title) else title.replace(", ", ",\n"), fontsize=7.8, color=INK, loc="left", pad=5)
        ax.text(0.03, 0.02, f"ensemble alone:\n{base[0]:.2f} at own, {base[-1]:.2f} at {names[shares.index(have[-1])]}", transform=ax.transAxes, fontsize=6.6, color=INK2, va="bottom", zorder=5,
                bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5})
        clean(ax, "y")
    axes[0].set_ylabel("Change in AUROC from self-training")
    axes[0].set_ylim(-0.45, 0.08)
    axes[0].set_yticks([-0.3, -0.2, -0.1, 0.0])
    fig.text(0.535, 0.035, "prevalence of carcinoma in the target dataset", ha="center", fontsize=8.5, color=INK2)
    handles = [plt.Line2D([], [], marker="o", color=SLOT2, markeredgecolor=SURFACE, markersize=5.5, linewidth=1.6, label="self-training (pre-specified)"),
               plt.Line2D([], [], marker="o", color=SLOT1, markeredgecolor=SURFACE, markersize=5.5, linewidth=1.6, label="anchored self-training"),
               plt.Line2D([], [], color=INK2, linewidth=1.1, dashes=(5, 3.5), label="unsupervised ensemble, no self-training (0)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.075, 1.0), frameon=False, fontsize=7.8, ncol=3, handletextpad=0.5, columnspacing=1.6, labelcolor=INK2)
    save(fig, "fig_cancer_share")


def fig_benign() -> None:
    b = load("confirm_gumed_benign_aware.json")["all non-cancer slides against squamous cell carcinoma"]
    order = [("benign jaw tumour", "Benign jaw tumour"), ("benign salivary tumour", "Benign salivary tumour"), ("other benign tumour", "Other benign tumour"), ("papilloma", "Papilloma"),
             ("cyst", "Cyst"), ("inflamed tonsil or throat", "Inflamed tonsil or pharynx"), ("other non-tumour lesion", "Other non-neoplastic lesion")]
    before, after = b["frozen"]["by_kind"], b["two judges teach"]["by_kind"]
    order = [(k, lab) for k, lab in order if k in before and k in after]
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    fig.subplots_adjust(left=0.30, right=0.90, top=0.84, bottom=0.16)
    for i, (k, lab) in enumerate(order):
        y = len(order) - 1 - i
        x0, x1 = before[k]["auroc_against_cancer"][0], after[k]["auroc_against_cancer"][0]
        ax.plot([x0, x1], [y, y], color=AXIS, linewidth=2.0, solid_capstyle="round", zorder=2)
        dot(ax, x0, y, LIGHT, z=3)
        dot(ax, x1, y, DARK, z=4)
        ax.text(-0.02, y, f"{lab}  ·  {before[k]['pictures']}", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=8, color=INK)
        ax.text(1.012, y, f"{x1 - x0:+.2f}", ha="left", va="center", fontsize=8, color=INK, clip_on=False)
    ax.set_xlim(0.5, 1.004)
    ax.set_ylim(-0.6, len(order) - 0.15)
    ax.set_yticks([])
    ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.set_xlabel("AUROC against the 151 carcinoma slides")
    ax.text(-0.02, len(order) - 0.42, "type of non-malignant slide  ·  n", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.2, color=INK2)
    ax.text(1.012, len(order) - 0.42, "change", ha="left", va="center", fontsize=7.2, color=INK2, clip_on=False)
    clean(ax)
    handles = [plt.Line2D([], [], marker="o", color="none", markerfacecolor=LIGHT, markeredgecolor=SURFACE, markersize=6.5, label="pre-specified method"),
               plt.Line2D([], [], marker="o", color="none", markerfacecolor=DARK, markeredgecolor=SURFACE, markersize=6.5, label="with benign-aware auxiliary classifier (recipe fixed beforehand, tested once)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.02, 1.0), frameon=False, fontsize=7.8, ncol=2, handletextpad=0.3, columnspacing=1.4, labelcolor=INK2)
    save(fig, "fig_benign")


def fig_method() -> None:
    """A diagram of the method: what comes from the teaching collections, what from the new laboratory."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 54)
    ax.axis("off")
    PLANE, WASH = "#f9f9f9", "#e8f1fd"

    def box(x, y, w, h, title, body="", fill=PLANE, edge=AXIS):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", facecolor=fill, edgecolor=edge, linewidth=0.8))
        if body:
            ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=8, fontweight="bold", color=INK)
            ax.text(x + w / 2, y + h - 5.2, body, ha="center", va="top", fontsize=7.2, color=INK2, linespacing=1.35)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=7.2, color=INK, linespacing=1.3)

    def arrow(x0, y0, x1, y1, colour=INK2, style="-|>"):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=9, linewidth=1.0, color=colour, shrinkA=0, shrinkB=0))

    ax.text(1, 52.5, "Eight source datasets (labels used)", fontsize=8, color=INK2, va="center")
    names = ["Rahman 100×", "Rahman 400×", "ORCHID,\none camera", "TCGA\nWSIs", "NDB-UFES\nfine", "NDB-UFES\ncoarse", "Alexandria\n400×", "OCDC\npatches"]
    for i, name in enumerate(names):
        box(1 + i * 12.35, 42.5, 11.2, 7.2, name)
        arrow(1 + i * 12.35 + 5.6, 42.5, 1 + i * 12.35 + 5.6, 39.6)
    box(1, 31, 98, 8.6, "One source classifier per dataset, encoder and resolution: 8 × 2 × 2 = 32",
        "tiles at about 0.40 and 0.57 µm per pixel  ·  two frozen encoders (UNI, Phikon-v2)  ·  tile-level logistic regression, each trained on one dataset alone")
    ax.text(1, 27.3, "Target laboratory (no carcinoma labels)", fontsize=8, color=INK2, va="center")
    box(1, 12.5, 21, 12.5, "Target images", "unlabelled, resampled to\nthe same two resolutions", fill=WASH, edge=SLOT1)
    box(27.5, 12.5, 21.5, 12.5, "Unsupervised ensemble", "32 source classifiers weighted\nby their mutual agreement\non the target images")
    box(54, 12.5, 21.5, 12.5, "Self-training", "confidently scored images\ntrain a classifier on the\ntarget's own features")
    box(80.5, 12.5, 18.5, 12.5, "Score and call", "one score per image;\npositive above threshold")
    arrow(22, 18.75, 27.5, 18.75)
    arrow(49, 18.75, 54, 18.75)
    arrow(75.5, 18.75, 80.5, 18.75)
    arrow(44, 31, 44, 25)
    box(54, 1.5, 45, 7, "Ten target images known to be non-malignant (reference images)", "", fill=WASH, edge=SLOT1)
    arrow(89.75, 8.5, 89.75, 12.5, colour=SLOT1)
    arrow(64.75, 8.5, 64.75, 12.5, colour=SLOT1)
    ax.text(88.5, 10.4, "set the threshold", fontsize=6.8, color=INK2, va="center", ha="right")
    ax.text(63.5, 10.4, "anchor (variant)", fontsize=6.8, color=INK2, va="center", ha="right")
    save(fig, "fig_method")


def fig_tiles() -> None:
    """Whole slides: the ensemble by WSI against the number of tiles, for three summaries of the tile scores (tiles_study.json),
    with the in-domain reference given the same tiles and summary at the tested and at the selected setting (tiles_more.json)."""
    ts, tm = load("tiles_study.json"), load("tiles_more.json")["gumed"]
    panels = [("non-tumour slides against carcinoma", "Non-neoplastic WSIs\nagainst carcinoma"), ("benign tumours against carcinoma", "Benign-tumour WSIs\nagainst carcinoma"),
              ("all non-cancer slides against carcinoma", "All non-malignant WSIs\nagainst carcinoma")]
    series = [("top 30%", "mean of the top 30% of tiles (as tested)", SLOT1), ("top 10%", "mean of the top 10%", SLOT2), ("highest tile", "maximum (selected)", SLOT3)]
    tiles = [16, 32, 64]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.0), sharey=True)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.74, bottom=0.17, wspace=0.1)
    for ax, (q, title) in zip(axes, panels):
        for key, _, colour in series:
            ys = [ts["pairs"][f"{n} tiles | {key}"][q]["combination"]["by_slide"] for n in tiles]
            ax.plot(range(3), ys, color=colour, linewidth=1.6, solid_capstyle="round", solid_joinstyle="round", zorder=3)
            ax.scatter(range(3), ys, s=30, color=colour, edgecolor=SURFACE, linewidth=1.0, zorder=4)
        for x, pair in ((0, "16 tiles, top 30%"), (2, "64 tiles, highest tile")):          # the in-domain reference on the same tiles and summary
            ref = tm[q][pair]["trained inside"]["by_slide"][0]
            ax.plot([x - 0.16, x + 0.16], [ref, ref], color=INK2, linewidth=1.4, solid_capstyle="butt", zorder=2)
        first = ts["pairs"]["16 tiles | top 30%"][q]["combination"]["by_slide"]
        last = ts["pairs"]["64 tiles | highest tile"][q]["combination"]["by_slide"]
        ax.annotate(f"{first:.3f}", (0, first), xytext=(0, -11), textcoords="offset points", ha="center", fontsize=7, color=INK)
        ax.annotate(f"{last:.3f}", (2, last), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=7, color=INK)
        ax.set_xticks(range(3))
        ax.set_xticklabels([str(n) for n in tiles])
        ax.set_xlim(-0.35, 2.35)
        ax.set_title(title, fontsize=7.8, color=INK, loc="left", pad=5)
        clean(ax, "y")
    axes[0].set_ylabel("AUROC of the ensemble, by WSI")
    axes[0].set_ylim(0.80, 1.005)
    axes[0].set_yticks([0.80, 0.85, 0.90, 0.95, 1.00])
    fig.text(0.535, 0.03, "tiles read per WSI", ha="center", fontsize=8.5, color=INK2)
    handles = [plt.Line2D([], [], marker="o", color=c, markeredgecolor=SURFACE, markersize=5.5, linewidth=1.6, label=label) for _, label, c in series]
    handles.append(plt.Line2D([], [], color=INK2, linewidth=1.4, label="in-domain reference, same tiles and summary"))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.075, 1.0), frameon=False, fontsize=7.8, ncol=2, handletextpad=0.5, columnspacing=1.6, labelcolor=INK2)
    save(fig, "fig_tiles")


ALL = {"method": fig_method, "transfer": fig_transfer, "ablation": fig_ablation, "share": fig_share, "benign": fig_benign, "tiles": fig_tiles}


def main() -> int:
    for name in (sys.argv[1:] or list(ALL)):
        ALL[name]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
