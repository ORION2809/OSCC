"""Assemble the histology figure from the panels f1_crops.py wrote. python f1_figure.py [panel folder] [output]"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
src = Path(sys.argv[1]) if len(sys.argv) > 1 else H.parent / "source/figures/histology"
out = Path(sys.argv[2]) if len(sys.argv) > 2 else H.parent / "source/figures/fig_histology.png"
ch = json.loads((H / "results/f1_choice.json").read_text()); pa = json.loads((src / "panels.json").read_text())
order = sorted(range(6), key=lambda i: ({"normal": 0, "oral squamous cell carcinoma": 1}.get(ch[i]["cls"], 2) if ch[i]["rule"] == "median" else 3))
name = lambda c: {"odontogenic keratocyst": "odontogenic keratocyst"}.get(c, c)
fig, ax = plt.subplots(2, 3, figsize=(7.0, 5.35), dpi=300)
for k, (i, a) in enumerate(zip(order, ax.flat)):
    r, p = ch[i], pa[i]; assert p["name"] == r["name"]
    im = plt.imread(src / f"panel_{i+1}.jpg"); a.imshow(im); a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values(): s.set_linewidth(.5); s.set_color("#888")
    n = im.shape[1]; L = 100 / p["field_um"] * n
    a.plot([n*.95 - L, n*.95], [n*.95]*2, color="white", lw=4.2, solid_capstyle="butt"); a.plot([n*.95 - L, n*.95], [n*.95]*2, color="black", lw=2, solid_capstyle="butt")
    t = name(r["cls"]); t = t[0].upper() + t[1:]
    if t.startswith("Oral squamous"): t = "OSCC" + (", lowest score" if r["rule"] != "median" else "")
    a.set_title(f"{'ABCDEF'[k]}  {t}", fontsize=8, loc="left", pad=3, fontweight="bold")
    a.set_xlabel(f"called carcinoma in {100*r['called']:.0f}% of draws", fontsize=7.5, labelpad=3)
fig.subplots_adjust(left=.01, right=.99, top=.955, bottom=.045, wspace=.04, hspace=.2); fig.savefig(out); print(out)
