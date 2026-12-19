"""Teaching the method benign tumours (docs/portability/CONFIRMATION.md, third plan, part B).

  python tools/portability/benign_aware.py develop     # the candidates on SinaiU-OMP; the guard on the nine scoreboard sets
  python tools/portability/benign_aware.py confirm     # the chosen recipe on the Gdańsk slides, once

The frozen method (portable.py) has one expert per teaching collection, and no teaching collection holds a benign
tumour: every expert learned cancer against normal tissue. Three collections with benign tumours now exist:
  SinaiU-OMP (Egypt, camera pictures)     normal mucosa, OSCC, keratocyst, ameloblastoma, pleomorphic adenoma
  Gdańsk (Poland, scanned slides)         squamous cell carcinoma, benign tumours, cysts and inflammation
  DOLCHID (Wuhan, camera pictures)        ameloblastoma, keratocyst, radicular and dentigerous cyst; no cancer
A collection is never its own teacher. On SinaiU-OMP the benign teachers are Gdańsk and DOLCHID; on Gdańsk they are
SinaiU-OMP and DOLCHID. In a benign teacher, every non-cancer picture (normal, cyst, inflammation, benign tumour)
is "not cancer" and every squamous cell carcinoma is "cancer".

Candidates (everything after the experts is the frozen method: agreement weights, then adaptation):
  one more expert        the frozen experts as they are, plus one expert per benign teacher that has both classes
  benign-aware experts   every expert is trained on its own collection and on the benign teachers together (each
                         collection and, inside it, each class carrying the same weight); a benign teacher that has
                         both classes is an expert too, trained with the other benign teachers
  the same, each lab standardised by itself
                         as above, but every collection's features (the new lab's too) are standardised by that
                         collection's own mean and spread before training and scoring, so that an expert cannot tell
                         its own pictures from the borrowed ones by the lab they come from
"develop" writes work/portability/out/benign_aware_develop.json; "confirm" reads the choice from
lists/benign_aware_choice.json (written by hand after "develop", committed before "confirm" is run) and writes
work/portability/out/confirm_gumed_benign_aware.json.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS, MARGIN  # noqa: E402
from paths import LISTS, OUT, REPO  # noqa: E402
from scoreboard import decision, inside  # noqa: E402

warnings.filterwarnings("ignore")
RECIPES = ("one more expert", "benign-aware experts", "benign-aware experts, each lab standardised by itself")
CHOICE = LISTS / "benign_aware_choice.json"
_models: dict = {}


def sinai(encoder: str, scale: str) -> dict:
    """SinaiU-OMP with the scale read for each picture; normal mucosa and the three benign lesions are not cancer."""
    from stream_features import load_store
    rec, feats = load_store("sinai_each", pooled=False, preset="dense", encoder=encoder)
    return {"bags": list(feats[scale]), "y": np.array([1 if r["label"] == 1 else 0 for r in rec]), "group": np.array([r["name"] for r in rec]),
            "stratum": np.array(["one"] * len(rec)), "id": np.array([r["name"] for r in rec]), "kind": np.array([r["cls"] for r in rec])}


def dolchid(encoder: str, scale: str) -> dict:
    from stream_features import load_store
    rec, feats = load_store("dolchid", pooled=False, preset="dense", encoder=encoder)
    return {"bags": list(feats[scale]), "y": np.zeros(len(rec), dtype=int), "group": np.array([r["case"] for r in rec]),
            "stratum": np.array(["one"] * len(rec)), "id": np.array([r["name"] for r in rec]), "kind": np.array([r["cls"] for r in rec])}


def gumed(encoder: str, scale: str) -> dict:
    """The Gdańsk slides of the three planned classes (the other malignant tumours are left out)."""
    from confirm_gumed import kind
    from gumed_features import load_gumed
    rec, feats = load_gumed(encoder)
    idx = [i for i, r in enumerate(rec) if r["cls"] in ("scc", "benign_tumour", "non_tumour")]
    return {"bags": [feats[scale][i] for i in idx], "y": np.array([1 if rec[i]["cls"] == "scc" else 0 for i in idx]), "group": np.array([rec[i]["case"] for i in idx]),
            "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["id"] for i in idx]), "kind": np.array([kind(rec[i]) for i in idx]),
            "cls": np.array([rec[i]["cls"] for i in idx]), "diagnosis": np.array([rec[i]["diagnosis"] for i in idx])}


LOADERS = {"sinai": sinai, "dolchid": dolchid, "gumed": gumed}


def pick(c: dict, keep: np.ndarray) -> dict:
    idx = list(np.flatnonzero(keep))
    return {k: ([v[i] for i in idx] if isinstance(v, list) else v[idx]) for k, v in c.items()}


def expert(view: int, name: str, train: dict[str, dict], recipe: str):
    """One expert: fitted once per (view, collections it is trained on, recipe); it does not depend on the lab it will score."""
    key = (view, name, tuple(train), recipe)
    if key not in _models:
        own = recipe == RECIPES[2]
        cols = list(train.values())
        if own:
            tr = L.standardise(cols, cols[0], own=True)[0]
            stats = None
        else:
            x = np.concatenate([b for c in cols for b in c["bags"]])
            stats = (x.mean(0), x.std(0) + 1e-6)
            tr = [[(b - stats[0]) / stats[1] for b in c["bags"]] for c in cols]
        bags = [b for part in tr for b in part]
        y = np.concatenate([c["y"] for c in cols])
        w = np.concatenate(L.bag_weights(cols))
        _models[key] = (L.fit_select(bags, y, w), stats)
    return _models[key]


def run_aware(views: list[dict], tests: list[dict], benign: list[dict], recipe: str) -> dict:
    """portable.run with the experts of `recipe`. views: the frozen teachers per (encoder, scale); tests: the new lab per
    (encoder, scale); benign: the benign teachers per (encoder, scale). recipe "frozen" ignores `benign`."""
    y, g = tests[0]["y"], tests[0]["group"]
    scores, names, single = [], [], {}
    for v, (c, t) in enumerate(zip(views, tests)):
        b = benign[v] if recipe != "frozen" else {}
        teachers = {k: x for k, x in c.items() if k not in L.TEST_ONLY}
        both = {k: x for k, x in b.items() if (x["y"] == 1).sum() >= 5 and (x["y"] == 0).sum() >= 5}
        if recipe in ("frozen", RECIPES[0]):
            plan = [(k, {k: x}) for k, x in {**teachers, **both}.items()]
        else:
            plan = [(k, {k: x, **b}) for k, x in teachers.items()] + [(k, {k: x, **{n: o for n, o in b.items() if n != k}}) for k, x in both.items()]
        for k, train in plan:
            model, stats = expert(v, k, train, recipe)
            if stats is None:
                m, s = np.concatenate(t["bags"]).mean(0), np.concatenate(t["bags"]).std(0) + 1e-6
            else:
                m, s = stats
            z = L.score_bags(model, [(bag - m) / s for bag in t["bags"]], "top")
            scores.append(P.ranks(z))
            name = k if v == 0 else f"{k}#{v + 1}"
            names.append(name)
            single[name] = round(float(L.auc_ci(y, z, g, n=1)[0]), 3)
    s_mat = np.stack(scores, axis=1)
    w = P.agreement_weights(s_mat)
    ens = s_mat @ w
    own = [np.concatenate(parts, axis=1) for parts in zip(*[[bag.mean(0, keepdims=True) for bag in L.standardise([t], t, own=True)[1]] for t in tests])]
    final = P.adapt(own, ens, g)
    out = {"n": [int((y == 0).sum()), int((y == 1).sum())], "single": single, "weights": {n: round(float(x), 2) for n, x in zip(names, w)}, "_scores": final, "_combined": ens}
    for name, sc in (("agreement", ens), ("adapted", final)):
        a, ci = L.auc_ci(y, sc, g)
        out[name] = {"auroc": round(a, 3), "ci": [round(x, 3) for x in ci]}
    return out


def by_kind(z: np.ndarray, t: dict, field: str = "kind", least: int = 8) -> dict:
    """Each kind of non-cancer picture against the cancer pictures, and the share of it called cancer at the ten-picture threshold."""
    from confirm_gumed import called_cancer
    y, g, kinds = t["y"], t["group"], t[field]
    which = [k for k in sorted(set(kinds[y == 0])) if (kinds[y == 0] == k).sum() >= least]
    share = called_cancer(z, y, np.where(y == 0, kinds, "cancer"), which)
    out = {}
    for k in which:
        m = ((kinds == k) & (y == 0)) | (y == 1)
        a, ci = L.auc_ci(y[m], z[m], g[m])
        out[k] = {"pictures": int(((kinds == k) & (y == 0)).sum()), "auroc_against_cancer": [round(a, 3), [round(x, 3) for x in ci]], "share_called_cancer": share.get(k)}
    return out


def difference(y: np.ndarray, g: np.ndarray, new: np.ndarray, old: np.ndarray, n: int = 1000) -> list[float]:
    """AUROC of `new` minus AUROC of `old` on the same pictures, with a 95% interval (cases resampled, both scored on each draw)."""
    from sklearn.metrics import roc_auc_score
    rng, uniq = np.random.default_rng(0), np.unique(g)
    index = {u: np.flatnonzero(g == u) for u in uniq}
    vals = []
    for _ in range(n):
        p = np.concatenate([index[u] for u in rng.choice(uniq, size=len(uniq), replace=True)])
        if len(np.unique(y[p])) == 2:
            vals.append(roc_auc_score(y[p], new[p]) - roc_auc_score(y[p], old[p]))
    d = float(roc_auc_score(y, new) - roc_auc_score(y, old))
    return [round(d, 3), round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)]


def report(r: dict, t: dict) -> dict:
    sens, spec = decision(r["_scores"], t["y"])
    return {"combined": r["agreement"], "adapted": r["adapted"], "experts_alone": r["single"], "weights": r["weights"], "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)]}


def develop() -> int:
    L.LAB["kept_aside"] = "sinai"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [LOADERS[n](e, s) for e, s in KEYS] for n in LOADERS}
    out: dict = {"teachers": [k for k in views[0] if k not in L.TEST_ONLY], "benign_teachers_for_sinai": ["gumed", "dolchid"], "recipes": list(RECIPES)}
    benign = [{"gumed": labs["gumed"][v], "dolchid": labs["dolchid"][v]} for v in range(len(KEYS))]
    questions = {"normal against OSCC": lambda t: (t["kind"] == "normal") | (t["y"] == 1), "normal and benign lesions against OSCC": lambda t: np.ones(len(t["y"]), bool)}
    for q, keep in questions.items():
        tests = [pick(t, keep(t)) for t in labs["sinai"]]
        res: dict = {"pictures": [int((tests[0]["y"] == 0).sum()), int((tests[0]["y"] == 1).sum())]}
        print(f"\nSinaiU-OMP, {q}: {res['pictures'][0]} not cancer, {res['pictures'][1]} cancer")
        frozen = run_aware(views, tests, benign, "frozen")
        check = P.run(views[0], "kept_aside", verbose=False, test=tests[0], more=views[1:], more_tests=tests[1:], keep_scores=True)
        assert np.allclose(frozen["_scores"], check["_scores"]), "the frozen path of this script does not reproduce portable.run"
        res["frozen"] = report(frozen, tests[0])
        res["frozen"]["by_kind"] = by_kind(frozen["_scores"], tests[0])
        print(f"   {'frozen':56s} combined {frozen['agreement']['auroc']:.3f}, adapted {frozen['adapted']['auroc']:.3f} [{frozen['adapted']['ci'][0]:.2f}-{frozen['adapted']['ci'][1]:.2f}]")
        for recipe in RECIPES:
            r = run_aware(views, tests, benign, recipe)
            res[recipe] = report(r, tests[0])
            res[recipe]["by_kind"] = by_kind(r["_scores"], tests[0])
            res[recipe]["gain_over_frozen"] = difference(tests[0]["y"], tests[0]["group"], r["_scores"], frozen["_scores"])
            print(f"   {recipe:56s} combined {r['agreement']['auroc']:.3f}, adapted {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}], "
                  f"gain {res[recipe]['gain_over_frozen'][0]:+.3f} [{res[recipe]['gain_over_frozen'][1]:+.3f} to {res[recipe]['gain_over_frozen'][2]:+.3f}]")
            for k, v in res[recipe]["by_kind"].items():
                print(f"        {k:28s} against cancer {v['auroc_against_cancer'][0]:.3f} (frozen {res['frozen']['by_kind'][k]['auroc_against_cancer'][0]:.3f}), "
                      f"called cancer {v['share_called_cancer']:.2f} (frozen {res['frozen']['by_kind'][k]['share_called_cancer']:.2f})")
        yard = {s: inside(t) for (e, s), t in zip(KEYS[:2], tests[:2])}
        res["inside"] = {s: [round(a, 3), [round(x, 3) for x in ci]] for s, (a, ci) in yard.items()}
        out[q] = res
    # The guard: the nine held-out sets of the scoreboard have no benign tumour. With every benign teacher added
    # (SinaiU-OMP, Gdańsk, DOLCHID) they must not lose what they had.
    from scoreboard import BOTH2
    L.LAB["orchid_osmf"] = "orchid"
    osmf = L.align([{"orchid_osmf": P.orchid_osmf(e, 2, s)} for e, s in BOTH2])
    tests_all = [{**{t: v[t] for t in v if t not in L.TRAIN_ONLY}, "orchid_osmf": o["orchid_osmf"]} for v, o in zip(views, osmf)]
    every = [{n: labs[n][v] for n in LOADERS} for v in range(len(KEYS))]
    out["guard"] = {}
    print("\nguard, the nine held-out sets (adapted AUROC):")
    for tgt in tests_all[0]:
        vs = [{k: x for k, x in view.items() if L.LAB[k] != L.LAB[tgt]} for view in views]
        ts = [x[tgt] for x in tests_all]
        row = {"frozen": run_aware(vs, ts, every, "frozen")["adapted"]["auroc"]}
        for recipe in RECIPES:
            row[recipe] = run_aware(vs, ts, every, recipe)["adapted"]["auroc"]
        out["guard"][tgt] = row
        print(f"   {tgt:14s} " + "  ".join(f"{k[:22]} {v:.3f}" for k, v in row.items()), flush=True)
    out["guard_mean"] = {k: round(float(np.mean([row[k] for row in out["guard"].values()])), 4) for k in ("frozen",) + RECIPES}
    print("   mean           " + "  ".join(f"{k[:22]} {v:.3f}" for k, v in out["guard_mean"].items()))
    (OUT / "benign_aware_develop.json").write_text(json.dumps(out, indent=1))
    return 0


def confirm() -> int:
    from confirm_gumed import QUESTIONS
    recipe = json.loads(CHOICE.read_text())["recipe"]
    assert recipe in RECIPES, recipe
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [LOADERS[n](e, s) for e, s in KEYS] for n in LOADERS}
    benign = [{"sinai": labs["sinai"][v], "dolchid": labs["dolchid"][v]} for v in range(len(KEYS))]
    out: dict = {"recipe": recipe, "teachers": [k for k in views[0] if k not in L.TEST_ONLY], "benign_teachers": ["sinai", "dolchid"], "margin": MARGIN}
    for q, neg in QUESTIONS.items():
        tests = [pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in labs["gumed"]]
        y, g = tests[0]["y"], tests[0]["group"]
        res: dict = {"slides": [int((y == 0).sum()), int((y == 1).sum())], "cases": [int(len(np.unique(g[y == 0]))), int(len(np.unique(g[y == 1])))]}
        print(f"\nGdańsk, {q}: {res['slides'][0]} not cancer, {res['slides'][1]} cancer")
        frozen = run_aware(views, tests, benign, "frozen")
        aware = run_aware(views, tests, benign, recipe)
        for name, r in (("frozen", frozen), (recipe, aware)):
            res[name] = report(r, tests[0])
            res[name]["by_kind"] = by_kind(r["_scores"], tests[0])
            res[name]["by_diagnosis"] = by_kind(r["_scores"], tests[0], field="diagnosis")
            print(f"   {name:56s} combined {r['agreement']['auroc']:.3f}, adapted {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}], "
                  f"sensitivity {res[name]['sensitivity_specificity_ten_pictures'][0]:.2f} / specificity {res[name]['sensitivity_specificity_ten_pictures'][1]:.2f}")
        res["gain_over_frozen"] = difference(y, g, aware["_scores"], frozen["_scores"])
        print(f"   gain over the frozen method {res['gain_over_frozen'][0]:+.3f} [{res['gain_over_frozen'][1]:+.3f} to {res['gain_over_frozen'][2]:+.3f}]")
        for field in ("by_kind", "by_diagnosis"):
            for k, v in res[recipe][field].items():
                f = res["frozen"][field][k]
                print(f"        {k[:34]:34s} {v['pictures']:3d} slides: against cancer {v['auroc_against_cancer'][0]:.3f} (frozen {f['auroc_against_cancer'][0]:.3f}), "
                      f"called cancer {v['share_called_cancer']:.2f} (frozen {f['share_called_cancer']:.2f})")
        yard = {s: inside(t) for (e, s), t in zip(KEYS[:2], tests[:2])}
        res["inside"] = {s: [round(a, 3), [round(x, 3) for x in ci]] for s, (a, ci) in yard.items()}
        bar = max(v[0] for v in res["inside"].values())
        res["passed"] = bool(aware["adapted"]["auroc"] >= bar - MARGIN)
        print(f"   trained inside: {bar:.3f}; within {MARGIN}? {'yes' if res['passed'] else 'no'}")
        out[q] = res
    (OUT / "confirm_gumed_benign_aware.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(develop() if sys.argv[1:] == ["develop"] else confirm() if sys.argv[1:] == ["confirm"] else print(__doc__) or 2)
