"""Does the method still work when cancer is rare among a new lab's unlabelled pictures?

  python tools/portability/prevalence.py

The frozen method reads its experts' weights from how they agree on the new lab's pictures and then teaches itself on the
pictures it is surest about, from a two-group mixture of its scores. Both steps lean on the new lab's pool holding cancer and
non-cancer pictures. In every result so far the pool was the whole collection, a third to nine tenths of it cancer. A published
method that uses known-normal pictures and an unlabelled pool fell from 0.91 to 0.57 when cancer became rare in the pool (Sumon
et al., Cancers 2026). This script makes cancer rare here: for each collection every non-cancer picture is kept and cancer
pictures are drawn, whole patients at a time, until they are a set share of the pool (a half, a quarter, a tenth, a twentieth,
a fiftieth); ten drawings per share. Shares that would need more cancer pictures than the collection has, or leave fewer than
five, are skipped. Reported per share, mean over the drawings: AUROC of the plain average of the experts, of the agreement-
weighted combination, and after adaptation (the frozen method); sensitivity and specificity with ten known non-cancer pictures
setting the threshold; and the same for the two-judge recipe of benign_aware.py (round 3).
Collections: the nine held-out sets of the scoreboard, CPTAC, the rest of Alexandria, SinaiU-OMP (normal against OSCC) and the
Gdańsk slides (non-tumour against carcinoma). Writes work/portability/out/prevalence.json.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import decision  # noqa: E402

warnings.filterwarnings("ignore")
SHARES, DRAWS = (0.5, 0.25, 0.10, 0.05, 0.02), 10


def draw(t: dict, share: float, rng: np.random.Generator) -> np.ndarray | None:
    """Positions of a pool with every non-cancer picture and cancer pictures (whole patients first) up to `share` of the pool."""
    y, g = t["y"], t["group"]
    neg = np.flatnonzero(y == 0)
    want = int(round(share / (1 - share) * len(neg)))
    pos = np.flatnonzero(y == 1)
    if want > len(pos) or want < 5:
        return None
    groups = rng.permutation(np.unique(g[pos]))
    take: list[int] = []
    for u in groups:
        take += list(pos[g[pos] == u])
        if len(take) >= want:
            break
    return np.sort(np.concatenate([neg, np.array(take[:want])]))


def collections() -> dict[str, tuple[list[dict], list[dict], dict[str, list[dict]]]]:
    """name -> (teaching collections per view, the collection per view, its benign teachers for the two-judge recipe)."""
    from confirm_cptac import cptac
    from confirm_kept_aside import questions
    from stream_features import load_store
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [B.LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    out = {}
    for tgt, ts in zip(B.scoreboard_tests(views)[0], zip(*[list(x.values()) for x in B.scoreboard_tests(views)])):
        out[tgt] = ([{k: x for k, x in v.items() if L.LAB[k] != L.LAB[tgt]} for v in views], list(ts), labs)
    out["cptac"] = (views, [v["cptac"] for v in L.align([{"cptac": cptac(e, s)} for e, s in KEYS])], labs)
    stores = {e: load_store("alexandria", pooled=False, preset="dense", encoder=e) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    no_alex = [{k: x for k, x in v.items() if L.LAB[k] != "alexandria"} for v in views]
    for q, picks in questions("alexandria", rec).items():
        idx, y = [i for i, _ in picks], np.array([lab for _, lab in picks])
        tests = []
        for e, s in KEYS:
            r, feats = stores[e]
            pos = {x["name"]: n for n, x in enumerate(r)}
            tests.append({"bags": [feats[s][pos[rec[i]["name"]]] for i in idx], "y": y, "group": np.array([str(rec[i].get("case") or rec[i]["name"]) for i in idx]),
                          "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["name"] for i in idx])})
        out["alexandria " + q.split(",")[0]] = (no_alex, tests, labs)
    s0 = labs["sinai"]
    keep = (s0[0]["kind"] == "normal") | (s0[0]["y"] == 1)
    out["sinai, normal against OSCC"] = (views, [B.pick(t, keep) for t in s0], {"gumed": labs["gumed"]})
    g0 = labs["gumed"]
    keep = (g0[0]["cls"] == "non_tumour") | (g0[0]["y"] == 1)
    out["gumed, non-tumour against carcinoma"] = (views, [B.pick(t, keep) for t in g0], {"sinai": labs["sinai"]})
    return out


def one(vs: list[dict], tests: list[dict], benign: dict[str, list[dict]]) -> dict[str, float]:
    y = tests[0]["y"]
    fr = B.run_aware(vs, tests, [{}] * len(KEYS), "frozen")
    t1 = P.ranks(fr["_scores"])
    two = B.two_judges(tests, t1, B.second_judge_v2(vs, benign, tests))
    out = {"plain average": float(roc_auc_score(y, fr["_average"])), "agreement": float(roc_auc_score(y, fr["_combined"])), "adapted (frozen method)": float(roc_auc_score(y, fr["_scores"])),
           "two judges": float(roc_auc_score(y, two))}
    for name, z in (("frozen", fr["_scores"]), ("two judges", two)):
        if (y == 0).sum() >= 20:
            sens, spec = decision(z, y)
            out[f"sensitivity, {name}"], out[f"specificity, {name}"] = float(sens), float(spec)
    return out


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    result: dict = {}
    for name, (vs, tests, benign) in collections().items():
        y = tests[0]["y"]
        natural = float((y == 1).mean())
        rows = {f"as it is ({natural:.2f})": [one(vs, tests, benign)]}
        rng = np.random.default_rng(0)
        for share in SHARES:
            runs = []
            for _ in range(DRAWS):
                idx = draw(tests[0], share, rng)
                if idx is None:
                    break
                keep = np.zeros(len(y), bool)
                keep[idx] = True
                runs.append(one(vs, [B.pick(t, keep) for t in tests], benign))
            if runs:
                rows[f"{share:.2f}"] = runs
        result[name] = {"not_cancer": int((y == 0).sum()), "cancer": int((y == 1).sum()),
                        "by_share": {k: {m: [round(float(np.mean([r[m] for r in v if m in r])), 3), round(float(np.min([r[m] for r in v if m in r])), 3)] for m in v[0]} for k, v in rows.items()}}
        print(f"\n{name}: {result[name]['not_cancer']} not cancer, {result[name]['cancer']} cancer", flush=True)
        for k, v in result[name]["by_share"].items():
            extra = f"   sens/spec frozen {v['sensitivity, frozen'][0]:.2f}/{v['specificity, frozen'][0]:.2f}, two judges {v['sensitivity, two judges'][0]:.2f}/{v['specificity, two judges'][0]:.2f}" if "sensitivity, frozen" in v else ""
            print(f"   cancer share {k:14s} average {v['plain average'][0]:.3f}  agreement {v['agreement'][0]:.3f}  adapted {v['adapted (frozen method)'][0]:.3f} (lowest drawing {v['adapted (frozen method)'][1]:.3f})"
                  f"  two judges {v['two judges'][0]:.3f} (lowest {v['two judges'][1]:.3f}){extra}", flush=True)
        (OUT / "prevalence.json").write_text(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
