"""A baseline that is trained on none of these collections: a pathology vision-language model asked in words.

  python tools/portability/zero_shot.py [plip]

PLIP (vinid/plip, open) scores each tile against sentences describing cancer and sentences describing tissue
that is not cancer. No oral cancer label is used anywhere, so no lab's habits can be learned. Tiles are cut
at the standard scale (about 0.4 um per pixel). A picture scores as the mean over its tiles.

Collections with pictures on disk: Rahman (all), the ORCHID pictures still on disk, NDB-UFES.
Writes work/portability/out/zero_shot_<model>.json.
"""
from __future__ import annotations

import json
import random
import sys
import warnings
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from confirm import rahman_keep  # noqa: E402
from image_sets import orchid, rahman  # noqa: E402
from paths import NDB_UFES, OUT  # noqa: E402
from stream_features import STANDARD_UM, ndb_plan  # noqa: E402
from tiles import tiles_at_factor  # noqa: E402

warnings.filterwarnings("ignore")
PROMPTS = {
    "short": (["squamous cell carcinoma", "carcinoma", "malignant tumor"],
              ["normal squamous epithelium", "normal oral mucosa", "connective tissue", "benign tissue"]),
    "sentences": (["an H&E image of oral squamous cell carcinoma", "an H&E image of invasive carcinoma with nuclear atypia", "an H&E image of malignant tumor cells",
                   "an H&E image of keratinizing squamous cell carcinoma"],
                  ["an H&E image of normal stratified squamous epithelium", "an H&E image of normal oral mucosa", "an H&E image of fibrous connective tissue",
                   "an H&E image of skeletal muscle", "an H&E image of benign hyperkeratosis", "an H&E image of adipose tissue"]),
}


def load_plip():
    from transformers import CLIPModel, CLIPProcessor
    dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model = CLIPModel.from_pretrained("vinid/plip").eval().to(dev)
    proc = CLIPProcessor.from_pretrained("vinid/plip")
    return model, proc, dev


@torch.no_grad()
def embed_tiles(model, proc, dev, tiles: list[Image.Image]) -> np.ndarray:
    out = []
    for i in range(0, len(tiles), 64):
        px = proc(images=tiles[i:i + 64], return_tensors="pt")["pixel_values"].to(dev)
        f = model.get_image_features(pixel_values=px)
        f = f if isinstance(f, torch.Tensor) else f.pooler_output
        out.append(torch.nn.functional.normalize(f, dim=-1).float().cpu().numpy())
    return np.concatenate(out)


@torch.no_grad()
def embed_text(model, proc, dev, texts: list[str]) -> np.ndarray:
    tok = proc(text=texts, return_tensors="pt", padding=True).to(dev)
    f = model.get_text_features(**tok)
    f = f if isinstance(f, torch.Tensor) else f.pooler_output
    return torch.nn.functional.normalize(f, dim=-1).float().cpu().numpy()


def main() -> int:
    table = json.loads((OUT / "scale_table.json").read_text())
    group_d = {g: v["median_px"] for g, v in table["groups"].items()}
    sets: dict[str, list[dict]] = {}

    def nucleus_px(group: str) -> float:                         # an unusual image size takes its magnification's usual value
        if group in group_d:
            return group_d[group]
        return float(np.median([v for k, v in group_d.items() if k.split("_")[0] == group.split("_")[0]]))

    R = rahman()
    keep = rahman_keep([{"name": Path(r["path"]).name} for r in R])
    for r, k in zip(R, keep):
        if k:
            sets.setdefault(r["collection"], []).append({"path": r["path"], "y": r["label"], "factor": 16.0 / nucleus_px(r["group"]), "stratum": "one", "group": r["path"]})
    for r in orchid():
        if r["label"] is not None and r["group"] in group_d:
            sets.setdefault("orchid", []).append({"path": r["path"], "y": r["label"], "factor": 16.0 / group_d[r["group"]], "stratum": str(r["width"]), "group": r["case"]})
    for r in ndb_plan():
        base = {"path": str(NDB_UFES / r["name"]), "factor": r["um"] / STANDARD_UM, "stratum": "one", "group": r["name"]}
        if r["label"] is not None:
            sets.setdefault(f"ndb{r['split']}", []).append({**base, "y": r["label"]})
        if r["cls"] != "Leukoplakia without dysplasia":
            sets.setdefault(f"ndb{r['split']} (dysplasia vs OSCC)", []).append({**base, "y": 1 if r["cls"] == "OSCC" else 0})
    rng = random.Random(0)
    for k in sets:                                               # cap the work per collection
        if len(sets[k]) > 500:
            sets[k] = rng.sample(sets[k], 500)
    model, proc, dev = load_plip()
    text = {name: (embed_text(model, proc, dev, pos), embed_text(model, proc, dev, neg)) for name, (pos, neg) in PROMPTS.items()}
    out: dict = {}
    for name, rows in sets.items():
        scores = {p: [] for p in PROMPTS}
        for r in rows:
            tiles, _ = tiles_at_factor(Image.open(r["path"]).convert("RGB"), r["factor"], max_tiles=8)
            f = embed_tiles(model, proc, dev, tiles)
            for p, (tp, tn) in text.items():
                s = np.log(np.exp(100 * f @ tp.T).sum(1)) - np.log(np.exp(100 * f @ tn.T).sum(1))
                scores[p].append(float(s.mean()))
        y = np.array([r["y"] for r in rows])
        stratum = np.array([r["stratum"] for r in rows])
        line = f"{name:32s} {int((y == 0).sum()):4d} not cancer, {int((y == 1).sum()):4d} cancer |"
        out[name] = {}
        for p in PROMPTS:
            z = np.array(scores[p])
            a = roc_auc_score(y, z)
            out[name][p] = {"auroc": round(float(a), 3)}
            line += f" {p}: {a:.2f}"
            if name == "orchid":
                k = stratum == "1280"
                out[name][p]["clean_camera"] = round(float(roc_auc_score(y[k], z[k])), 3)
                line += f" (1280 camera only {out[name][p]['clean_camera']:.2f})"
        print(line, flush=True)
    (OUT / "zero_shot_plip.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
