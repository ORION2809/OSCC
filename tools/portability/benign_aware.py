"""Teaching the method benign tumours (docs/portability/CONFIRMATION.md, third plan, part B).

  python tools/portability/benign_aware.py develop     # round 1: the three planned candidates on SinaiU-OMP; the guard on the nine scoreboard sets
  python tools/portability/benign_aware.py develop2    # round 2: a second judge beside the frozen ensemble (designed after round 1 failed)
  python tools/portability/benign_aware.py confirm     # the chosen recipe on the Gdańsk slides, once

The frozen method (portable.py) has one expert per teaching collection, and no teaching collection holds a benign
tumour: every expert learned cancer against normal tissue. Three collections with benign tumours now exist:
  SinaiU-OMP (Egypt, camera pictures)     normal mucosa, OSCC, keratocyst, ameloblastoma, pleomorphic adenoma
  Gdańsk (Poland, scanned slides)         squamous cell carcinoma, benign tumours, cysts and inflammation
  DOLCHID (Wuhan, camera pictures)        ameloblastoma, keratocyst, radicular and dentigerous cyst; no cancer
A collection is never its own teacher. In a benign teacher, every non-cancer picture (normal, cyst, inflammation,
benign tumour) is "not cancer" and every squamous cell carcinoma is "cancer".

Round 1, the candidates of the plan (everything after the experts is the frozen method: agreement weights, adaptation):
  one more expert        the frozen experts as they are, plus one expert per benign teacher that has both classes
  benign-aware experts   every expert is trained on its own collection and on the benign teachers together (each
                         collection and, inside it, each class carrying the same weight); a benign teacher that has
                         both classes is an expert too, trained with the other benign teachers
  the same, each lab standardised by itself
                         as above, but every collection's features (the new lab's too) are standardised by that
                         collection's own mean and spread before training and scoring
None helped (the first changes nothing, the other two lose 3 to 8 points): with the same benign pictures in every
expert the experts stop being independent, and the method lives on their independence.

Round 2, "two judges teach". The frozen ensemble is left exactly as it is and becomes the first judge, T: tumour or
normal tissue. A second judge, M, answers carcinoma or not: one expert per benign teacher that has both classes,
trained on that teacher alone, UNI at 0.40 and at 0.57 um per pixel, their ranked scores averaged. Then, in the new
lab, with no label:
  - a picture both judges are sure is cancer teaches "cancer"; a picture either judge is sure is not cancer teaches
    "not cancer"; a picture T is sure is normal and M is sure is cancer teaches nothing ("sure" as in the frozen
    adaptation: 0.9 in a two-group mixture of that judge's scores)
  - a classifier on the new lab's own features learns from those pictures, every picture scored by a model that did
    not see its case, and is mixed half and half by rank with min(T, M): cancer only if both judges say so
  - a second round as in the frozen adaptation
"develop2" also records what else was tried in round 2. "confirm" reads the choice from lists/benign_aware_choice.json
(committed before "confirm" is run) and writes work/portability/out/confirm_gumed_benign_aware.json.

The confirmation on Gdańsk (once): benign tumours against carcinoma 0.841 to 0.945, but non-tumour slides against carcinoma
0.898 to 0.846. The second judge, with one teacher, is "sure" a carcinoma is not cancer when it is unlike its teacher's.

Round 3 (python tools/portability/benign_aware.py develop3), development in both directions, since both collections have now
been scored: SinaiU-OMP with Gdańsk as benign teacher, and Gdańsk with SinaiU-OMP. The second judge becomes the average of two:
  the own-teacher judge  as in round 2: an expert trained on the benign teacher alone
  the pooled judge       one model on every teaching collection (cancer against normal tissue) and the benign teacher
                         together, where normal tissue, benign tumours and carcinoma weigh 1 : 1 : 2: it knows the carcinomas
                         of every lab, and benign tumours from the one that has them
Everything else stays as in round 2. "develop3" records every variant tried.

  python tools/portability/benign_aware.py safety      # the round 3 recipe on CPTAC and the rest of Alexandria, once
Those two collections hold no benign tumour and had no part in rounds 1 to 3; the check is that the second judge does no harm there.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")       # one thread, set before numpy loads: with several, a few figures on the largest set (ORCHID) move by 0.001 to 0.002 from run to run

import numpy as np  # noqa: E402

from sklearn.metrics import roc_auc_score  # noqa: E402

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
            single[name] = round(float(roc_auc_score(y, z)), 3) if len(np.unique(y)) == 2 else float("nan")
    s_mat = np.stack(scores, axis=1)
    w = P.agreement_weights(s_mat)
    ens = s_mat @ w
    own = [np.concatenate(parts, axis=1) for parts in zip(*[[bag.mean(0, keepdims=True) for bag in L.standardise([t], t, own=True)[1]] for t in tests])]
    final = P.adapt(own, ens, g)
    out = {"n": [int((y == 0).sum()), int((y == 1).sum())], "single": single, "weights": {n: round(float(x), 2) for n, x in zip(names, w)}, "_scores": final, "_combined": ens,
           "_average": s_mat.mean(1), "_experts": s_mat}
    for name, sc in (("agreement", ens), ("adapted", final)):
        if len(np.unique(y)) < 2:                                    # a lab without labels (new_lab.py): scores only
            continue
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


UNI_VIEWS = [i for i, (e, _) in enumerate(KEYS) if e == "uni"]      # the second judge uses UNI at both scales (Phikon-v2 judges were poor in development)
_judges: dict = {}


def judge_scores(name: str, lab: list[dict], tests: list[dict], which: str = "all") -> dict[int, np.ndarray]:
    """Per view, the ranked scores of an expert trained on one benign teacher alone. which: "all" = every non-cancer picture
    against its carcinomas; "tumours" = its benign tumours against its carcinomas (Gdańsk only, tried in round 2)."""
    out = {}
    for v in range(len(KEYS)):
        if (name, v, which) not in _judges:
            c = lab[v] if which == "all" else pick(lab[v], (lab[v]["cls"] == "benign_tumour") | (lab[v]["y"] == 1))
            x = np.concatenate(c["bags"])
            m, sd = x.mean(0), x.std(0) + 1e-6
            _judges[(name, v, which)] = (L.fit_select([(b - m) / sd for b in c["bags"]], c["y"], L.bag_weights([c])[0]), m, sd)
        model, m, sd = _judges[(name, v, which)]
        out[v] = P.ranks(L.score_bags(model, [(b - m) / sd for b in tests[v]["bags"]], "top"))
    return out


def second_judge(teachers: dict[str, list[dict]], tests: list[dict], view_ids: list[int] | None = None) -> np.ndarray:
    """M: the mean of the ranked scores of the benign-aware experts (one per teacher and per view in `view_ids`, default UNI's two)."""
    ids = UNI_VIEWS if view_ids is None else view_ids
    return P.ranks(np.mean([judge_scores(n, lab, tests)[v] for n, lab in teachers.items() for v in ids], axis=0))


def own_features(tests: list[dict]) -> list[np.ndarray]:
    """The new lab's own features, as the frozen adaptation uses them: every view standardised by itself, side by side."""
    return [np.concatenate(parts, axis=1) for parts in zip(*[[bag.mean(0, keepdims=True) for bag in L.standardise([t], t, own=True)[1]] for t in tests])]


def crossfit(x: np.ndarray, pseudo: np.ndarray, groups: np.ndarray, prev: np.ndarray, c: float = 0.01) -> np.ndarray:
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    new = np.zeros(len(prev))
    for tr, te in GroupKFold(n_splits=min(5, len(np.unique(groups)))).split(x, pseudo, groups):
        k = tr[pseudo[tr] >= 0]
        if len(np.unique(pseudo[k])) < 2:
            new[te] = prev[te]
            continue
        new[te] = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(x[k], pseudo[k]).decision_function(x[te])
    return new


def judges_pseudo(t_score: np.ndarray, m_score: np.ndarray, conf: float = 0.9, strict: bool = False) -> np.ndarray:
    """1 = teaches "cancer", 0 = teaches "not cancer", -1 = teaches nothing."""
    s_t, s_m = P.sure_ones(t_score, conf), P.sure_ones(m_score, conf)
    pseudo = np.full(len(t_score), -1)
    pseudo[(s_t == 0) | ((s_m == 0) & ((s_t == 1) | (not strict)))] = 0
    pseudo[(s_t == 1) & (s_m == 1)] = 1
    pseudo[(s_t == 0) & (s_m == 1)] = -1
    return pseudo


def two_judges(tests: list[dict], t_score: np.ndarray, m_score: np.ndarray, conf: float = 0.9, c: float = 0.01, start: str = "min", strict: bool = False) -> np.ndarray:
    """The recipe of round 2. t_score, m_score: ranked scores of the two judges on the new lab's pictures."""
    g = tests[0]["group"]
    x = np.stack([b.mean(0) for b in own_features(tests)])
    x = (x - x.mean(0)) / (x.std(0) + 1e-6)
    first = P.ranks({"min": np.minimum(t_score, m_score), "mean": (t_score + m_score) / 2, "M": m_score}[start])
    cur = 0.5 * P.ranks(crossfit(x, judges_pseudo(t_score, m_score, conf, strict), g, first, c)) + 0.5 * first
    return 0.5 * P.ranks(crossfit(x, P.sure_ones(cur, conf), g, cur, c)) + 0.5 * P.ranks(cur)


def auc_of(t: dict, z: np.ndarray) -> dict:
    a, ci = L.auc_ci(t["y"], z, t["group"])
    return {"auroc": round(a, 3), "ci": [round(v, 3) for v in ci]}


def develop2() -> int:
    """Round 2 on SinaiU-OMP (benign teacher: Gdańsk), and the guard on the nine scoreboard sets (benign teachers: SinaiU-OMP and Gdańsk)."""
    from scoreboard import BOTH2
    L.LAB["kept_aside"] = "sinai"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [LOADERS[n](e, s) for e, s in KEYS] for n in LOADERS}
    out: dict = {"second_judge": "one expert per benign teacher with both classes, trained on it alone, UNI at 0.40 and 0.57, ranked scores averaged"}
    full = labs["sinai"]
    questions = {"normal against OSCC": (full[0]["kind"] == "normal") | (full[0]["y"] == 1), "normal and benign lesions against OSCC": np.ones(len(full[0]["y"]), bool)}

    def joins(tests: list[dict], t1: np.ndarray, m: np.ndarray) -> dict[str, np.ndarray]:
        own, g = own_features(tests), tests[0]["group"]
        ad = lambda z: P.ranks(P.adapt(own, z, g))  # noqa: E731
        return {"frozen ensemble (T)": t1, "second judge alone (M)": m, "M, then the frozen adaptation": ad(m),
                "min(T, M), then the frozen adaptation": ad(P.ranks(np.minimum(t1, m))), "mean(T, M), then the frozen adaptation": ad(P.ranks((t1 + m) / 2)),
                "two judges teach, mixed with min(T, M)": P.ranks(two_judges(tests, t1, m)),
                "two judges teach, mixed with mean(T, M)": P.ranks(two_judges(tests, t1, m, start="mean")),
                "two judges teach, mixed with M": P.ranks(two_judges(tests, t1, m, start="M"))}

    for q, keep in questions.items():
        tests = [pick(t, keep) for t in full]
        y = tests[0]["y"]
        t1 = P.ranks(run_aware(views, tests, [{}] * len(KEYS), "frozen")["_scores"])
        res: dict = {"pictures": [int((y == 0).sum()), int((y == 1).sum())], "joins": {}, "judges_tried": {}, "settings_moved": {}}
        print(f"\nSinaiU-OMP, {q}: {res['pictures'][0]} not cancer, {res['pictures'][1]} cancer")
        m = second_judge({"gumed": labs["gumed"]}, tests)
        for name, z in joins(tests, t1, m).items():
            sens, spec = decision(z, y)
            res["joins"][name] = {**auc_of(tests[0], z), "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)], "by_kind": by_kind(z, tests[0])}
            print(f"   {name:44s} {res['joins'][name]['auroc']:.3f} [{res['joins'][name]['ci'][0]:.2f}-{res['joins'][name]['ci'][1]:.2f}]  sens/spec {sens:.2f}/{spec:.2f}   " +
                  "  ".join(f"{k[:6]} {v['auroc_against_cancer'][0]:.2f}/{v['share_called_cancer']:.2f}" for k, v in res["joins"][name]["by_kind"].items()))
        chosen = two_judges(tests, t1, m)
        res["gain_over_frozen"] = difference(y, tests[0]["group"], chosen, t1)
        pseudo = judges_pseudo(t1, m)
        res["teaching_pictures"] = {"cancer": [int((pseudo == 1).sum()), int(((pseudo == 1) & (y == 1)).sum())], "not_cancer": [int((pseudo == 0).sum()), int(((pseudo == 0) & (y == 0)).sum())],
                                    "none": int((pseudo == -1).sum())}
        # Other second judges that were tried: Phikon-v2 views, Gdańsk's tumours only, DOLCHID added as non-cancer pictures.
        g_all, g_tum = judge_scores("gumed", labs["gumed"], tests), judge_scores("gumed", labs["gumed"], tests, "tumours")
        with_d = {}
        for own_std in (False, True):
            zs = {}
            for v in range(len(KEYS)):
                model, stats = expert(v, "gumed", {"gumed": labs["gumed"][v], "dolchid": labs["dolchid"][v]}, RECIPES[2] if own_std else RECIPES[1])
                mm, sd = (np.concatenate(tests[v]["bags"]).mean(0), np.concatenate(tests[v]["bags"]).std(0) + 1e-6) if stats is None else stats
                zs[v] = P.ranks(L.score_bags(model, [(b - mm) / sd for b in tests[v]["bags"]], "top"))
            with_d[own_std] = zs
        tried = {"Gdańsk alone, UNI at both scales (chosen)": [g_all[v] for v in UNI_VIEWS], "Gdańsk alone, UNI and Phikon-v2": [g_all[v] for v in range(len(KEYS))],
                 "Gdańsk alone, Phikon-v2 at both scales": [g_all[v] for v in range(len(KEYS)) if v not in UNI_VIEWS],
                 "Gdańsk's benign tumours against its carcinomas, UNI": [g_tum[v] for v in UNI_VIEWS],
                 "Gdańsk with DOLCHID as non-cancer pictures, UNI": [with_d[False][v] for v in UNI_VIEWS],
                 "the same, each lab standardised by itself, UNI": [with_d[True][v] for v in UNI_VIEWS]}
        for name, zs in tried.items():
            mj = P.ranks(np.mean(zs, axis=0))
            res["judges_tried"][name] = {"alone": auc_of(tests[0], mj), "two_judges_teach": auc_of(tests[0], two_judges(tests, t1, mj))}
            print(f"      judge: {name:52s} alone {res['judges_tried'][name]['alone']['auroc']:.3f}, two judges teach {res['judges_tried'][name]['two_judges_teach']['auroc']:.3f}")
        for name, kw in {"sure at 0.8": {"conf": 0.8}, "sure at 0.95": {"conf": 0.95}, "C 0.003": {"c": 0.003}, "C 0.03": {"c": 0.03}, "stricter rule for not cancer": {"strict": True}}.items():
            res["settings_moved"][name] = auc_of(tests[0], two_judges(tests, t1, m, **kw))["auroc"]
        print("      settings moved: " + ", ".join(f"{k} {v:.3f}" for k, v in res["settings_moved"].items()))
        res["inside"] = {s: [round(a, 3), [round(x, 3) for x in ci]] for s, (a, ci) in {s: inside(t) for (e, s), t in zip(KEYS[:2], tests[:2])}.items()}
        out[q] = res
    L.LAB["orchid_osmf"] = "orchid"
    osmf = L.align([{"orchid_osmf": P.orchid_osmf(e, 2, s)} for e, s in BOTH2])
    tests_all = [{**{t: v[t] for t in v if t not in L.TRAIN_ONLY}, "orchid_osmf": o["orchid_osmf"]} for v, o in zip(views, osmf)]
    out["guard"] = {}
    print("\nguard, the nine held-out sets (benign teachers SinaiU-OMP and Gdańsk):")
    for tgt in tests_all[0]:
        vs = [{k: x for k, x in view.items() if L.LAB[k] != L.LAB[tgt]} for view in views]
        ts = [x[tgt] for x in tests_all]
        t1 = P.ranks(run_aware(vs, ts, [{}] * len(KEYS), "frozen")["_scores"])
        m = second_judge({"sinai": labs["sinai"], "gumed": labs["gumed"]}, ts)
        out["guard"][tgt] = {k: auc_of(ts[0], z)["auroc"] for k, z in joins(ts, t1, m).items()}
        print(f"   {tgt:14s} " + "  ".join(f"{v:.3f}" for v in out["guard"][tgt].values()), flush=True)
    names = list(next(iter(out["guard"].values())))
    out["guard_mean"] = {k: round(float(np.mean([r[k] for r in out["guard"].values()])), 4) for k in names}
    out["guard_largest_loss"] = {k: round(float(min(r[k] - r[names[0]] for r in out["guard"].values())), 3) for k in names}
    print("   columns: " + " | ".join(names))
    print("   mean           " + "  ".join(f"{v:.3f}" for v in out["guard_mean"].values()))
    print("   largest loss   " + "  ".join(f"{v:+.3f}" for v in out["guard_largest_loss"].values()))
    (OUT / "benign_aware_develop2.json").write_text(json.dumps(out, indent=1))
    return 0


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


def is_benign(name: str, c: dict) -> np.ndarray:
    """The benign-tumour pictures of a benign teacher (DOLCHID: all of them)."""
    if name == "sinai":
        return (c["y"] == 0) & (c["kind"] != "normal")
    if name == "gumed":
        return c["cls"] == "benign_tumour"
    return np.ones(len(c["y"]), bool)


_pooled: dict = {}


def pooled_judge(v: int, teachers: dict[str, dict], benign: dict[str, dict], own: bool = False, weighting: str = "thirds"):
    """One model on the teaching collections (cancer against normal tissue) and the benign teachers (their benign tumours are
    not cancer). weighting "thirds": normal tissue, benign tumours and carcinoma weigh 1 : 1 : 2, every collection the same
    inside its part; "collection": every collection and class the same weight."""
    key = (v, tuple(teachers), tuple(benign), own, weighting)
    if key not in _pooled:
        cols = list(teachers.values()) + list(benign.values())
        flags = [np.zeros(len(c["y"]), bool) for c in teachers.values()] + [is_benign(n, c) for n, c in benign.items()]
        if own:
            tr, stats = L.standardise(cols, cols[0], own=True)[0], None
        else:
            x = np.concatenate([b for c in cols for b in c["bags"]])
            stats = (x.mean(0), x.std(0) + 1e-6)
            tr = [[(b - stats[0]) / stats[1] for b in c["bags"]] for c in cols]
        y = np.concatenate([c["y"] for c in cols])
        if weighting == "collection":
            w = np.concatenate(L.bag_weights(cols))
        else:
            n_normal = sum(((c["y"] == 0) & ~f).any() for c, f in zip(cols, flags))
            n_benign, n_cancer = sum(f.any() for f in flags), sum((c["y"] == 1).any() for c in cols)
            parts = []
            for c, f in zip(cols, flags):
                w_c = np.zeros(len(c["y"]))
                for mask, share in (((c["y"] == 0) & ~f, 1.0 / n_normal), (f, 1.0 / max(n_benign, 1)), (c["y"] == 1, 2.0 / n_cancer)):
                    if mask.any():
                        w_c[mask] = share / mask.sum()
                parts.append(w_c)
            w = np.concatenate(parts)
        _pooled[key] = (L.fit_select([b for part in tr for b in part], y, w), stats)
    return _pooled[key]


def pooled_scores(views: list[dict], benign: dict[str, list[dict]], tests: list[dict], **kw) -> np.ndarray:
    """The pooled judge's ranked score: UNI at both scales, averaged. views: the teaching collections per (encoder, scale)."""
    zs = []
    for v in UNI_VIEWS:
        model, stats = pooled_judge(v, {k: x for k, x in views[v].items() if k not in L.TEST_ONLY}, {n: lab[v] for n, lab in benign.items()}, **kw)
        x = np.concatenate(tests[v]["bags"])
        m, sd = (x.mean(0), x.std(0) + 1e-6) if stats is None else stats
        zs.append(P.ranks(L.score_bags(model, [(b - m) / sd for b in tests[v]["bags"]], "top")))
    return P.ranks(np.mean(zs, axis=0))


def second_judge_v2(views: list[dict], benign: dict[str, list[dict]], tests: list[dict]) -> np.ndarray:
    """Round 3: the average of the own-teacher judge and the pooled judge."""
    return P.ranks((second_judge(benign, tests) + pooled_scores(views, benign, tests)) / 2)


def teach(tests: list[dict], t_score: np.ndarray, j_score: np.ndarray, rule: str = "round 2", start: str = "min") -> np.ndarray:
    """two_judges with the teaching rule as an option. "contradictions teach nothing": a picture one judge is sure is cancer and
    the other is sure is not teaches nothing, whichever way round (tried in round 3, not adopted)."""
    if rule == "round 2" and start in ("min", "mean", "M"):
        return two_judges(tests, t_score, j_score, start=start)
    g = tests[0]["group"]
    x = np.stack([b.mean(0) for b in own_features(tests)])
    x = (x - x.mean(0)) / (x.std(0) + 1e-6)
    s_t, s_j = P.sure_ones(t_score), P.sure_ones(j_score)
    if rule == "round 2":
        pseudo = judges_pseudo(t_score, j_score)
    else:
        pseudo = np.full(len(t_score), -1)
        pseudo[((s_t == 0) & (s_j != 1)) | ((s_j == 0) & (s_t != 1))] = 0
        pseudo[(s_t == 1) & (s_j != 0)] = 1
    first = P.ranks({"min": np.minimum(t_score, j_score), "mean": (t_score + j_score) / 2, "T": t_score}[start])
    cur = 0.5 * P.ranks(crossfit(x, pseudo, g, first)) + 0.5 * first
    return 0.5 * P.ranks(crossfit(x, P.sure_ones(cur), g, cur)) + 0.5 * P.ranks(cur)


def scoreboard_tests(views: list[dict]) -> list[dict]:
    from scoreboard import BOTH2
    L.LAB["orchid_osmf"] = "orchid"
    osmf = L.align([{"orchid_osmf": P.orchid_osmf(e, 2, s)} for e, s in BOTH2])
    return [{**{t: v[t] for t in v if t not in L.TRAIN_ONLY}, "orchid_osmf": o["orchid_osmf"]} for v, o in zip(views, osmf)]


def develop3() -> int:
    """Round 3, in both directions and on the nine scoreboard sets. Written before the run: among the variants that keep SinaiU-OMP's
    normal question at 0.980 or more, Gdańsk's non-tumour question at 0.888 or more and the nine-set mean at 0.924 or more (each
    0.01 below the frozen method), take the one whose smaller benign gain (SinaiU-OMP: normal and benign; Gdańsk: benign) is largest."""
    import itertools
    from sklearn.metrics import roc_auc_score
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [LOADERS[n](e, s) for e, s in KEYS] for n in LOADERS}
    out: dict = {"questions": {}, "guard": {}, "judges_alone": {}, "benign_detector": {}}

    def judge_set(vs: list[dict], benign: dict[str, list[dict]], tests: list[dict]) -> dict[str, np.ndarray]:
        own_teacher = second_judge(benign, tests)
        pooled = pooled_scores(vs, benign, tests)
        with_d = pooled_scores(vs, {**benign, "dolchid": labs["dolchid"]}, tests)
        return {"own-teacher judge (round 2)": own_teacher, "pooled judge": pooled, "mean of the two": P.ranks((own_teacher + pooled) / 2), "max of the two": P.ranks(np.maximum(own_teacher, pooled)),
                "pooled judge with DOLCHID": with_d, "mean of own-teacher and pooled with DOLCHID": P.ranks((own_teacher + with_d) / 2),
                "pooled, every collection and class the same weight": pooled_scores(vs, benign, tests, weighting="collection"),
                "pooled, each lab standardised by itself": pooled_scores(vs, benign, tests, own=True)}

    variants = list(itertools.product(("own-teacher judge (round 2)", "pooled judge", "mean of the two", "max of the two"), ("round 2", "contradictions teach nothing"), ("min", "mean", "T")))
    variants += [(j, "round 2", "min") for j in ("pooled judge with DOLCHID", "mean of own-teacher and pooled with DOLCHID", "pooled, every collection and class the same weight", "pooled, each lab standardised by itself")]

    def run_all(vs: list[dict], benign: dict[str, list[dict]], tests: list[dict]) -> tuple[dict, dict]:
        y = tests[0]["y"]
        t1 = P.ranks(run_aware(vs, tests, [{}] * len(KEYS), "frozen")["_scores"])
        judges = judge_set(vs, benign, tests)
        res = {"frozen": float(roc_auc_score(y, t1))}
        for j, rule, start in variants:
            res[f"{j} | {rule} | {start}"] = float(roc_auc_score(y, teach(tests, t1, judges[j], rule, start)))
        return res, {j: float(roc_auc_score(y, z)) for j, z in judges.items()}

    for target, teacher in (("sinai", "gumed"), ("gumed", "sinai")):
        L.LAB["kept_aside"] = target
        full = labs[target]
        if target == "sinai":
            qs = {"SinaiU-OMP, normal against OSCC": (full[0]["kind"] == "normal") | (full[0]["y"] == 1), "SinaiU-OMP, normal and benign lesions against OSCC": np.ones(len(full[0]["y"]), bool)}
        else:
            qs = {"Gdańsk, non-tumour slides against carcinoma": (full[0]["cls"] == "non_tumour") | (full[0]["y"] == 1),
                  "Gdańsk, benign tumours against carcinoma": (full[0]["cls"] == "benign_tumour") | (full[0]["y"] == 1), "Gdańsk, all non-cancer slides against carcinoma": np.ones(len(full[0]["y"]), bool)}
        for q, keep in qs.items():
            out["questions"][q], out["judges_alone"][q] = run_all(views, {teacher: labs[teacher]}, [pick(t, keep) for t in full])
            print(q, "done", flush=True)
        # A benign-tumour detector (the teacher's benign tumours against everything else in it): what does it recognise in the other lab?
        zs = []
        for v in UNI_VIEWS:
            c = labs[teacher][v]
            yb = is_benign(teacher, c).astype(int)
            x = np.concatenate(c["bags"])
            m, sd = x.mean(0), x.std(0) + 1e-6
            w = np.where(yb == 1, 1.0 / yb.sum(), 1.0 / (1 - yb).sum())
            model = L.fit_select([(b - m) / sd for b in c["bags"]], yb, w)
            zs.append(L.score_bags(model, [(b - m) / sd for b in full[v]["bags"]], "top"))
        z, flag, y = np.mean(zs, axis=0), is_benign(target, full[0]), full[0]["y"]
        out["benign_detector"][f"taught on {teacher}, read on {target}"] = {
            "benign_tumours_against_the_rest": round(float(roc_auc_score(flag, z)), 3), "benign_tumours_against_carcinoma": round(float(roc_auc_score(flag[flag | (y == 1)], z[flag | (y == 1)])), 3),
            "share_recognised": {"benign tumours": round(float((z[flag] > 0).mean()), 2), "carcinoma": round(float((z[y == 1] > 0).mean()), 2), "other non-cancer": round(float((z[(y == 0) & ~flag] > 0).mean()), 2)}}
    tests_all = scoreboard_tests(views)
    for tgt in tests_all[0]:
        vs = [{k: x for k, x in view.items() if L.LAB[k] != L.LAB[tgt]} for view in views]
        out["guard"][tgt], _ = run_all(vs, {"sinai": labs["sinai"], "gumed": labs["gumed"]}, [x[tgt] for x in tests_all])
        print("nine sets:", tgt, "done", flush=True)
    qn, qb, gn, gb = list(out["questions"])[:4]
    rows, best = {}, None
    for r in out["questions"][qn]:
        mean9 = float(np.mean([g[r] for g in out["guard"].values()]))
        worst = float(min(g[r] - g["frozen"] for g in out["guard"].values()))
        ok = bool(out["questions"][qn][r] >= 0.980 and out["questions"][gn][r] >= 0.888 and mean9 >= 0.924)
        gain = float(min(out["questions"][qb][r] - out["questions"][qb]["frozen"], out["questions"][gb][r] - out["questions"][gb]["frozen"]))
        rows[r] = {"nine_sets_mean": round(mean9, 4), "largest_loss_on_one_set": round(worst, 3), "keeps_what_was_there": ok, "smaller_benign_gain": round(gain, 3)}
        if ok and r != "frozen" and (best is None or gain > best[1]):
            best = (r, gain)
    out["summary"], out["chosen_by_the_rule"] = rows, best[0]
    print(f"\n{'second judge | teaching rule | mixed with':78s}" + "".join(f"{q.split(',')[0][:5] + q.split(',')[1][:14]:>20s}" for q in out["questions"]) + f"{'nine sets':>11s}{'worst':>8s}{'ok':>4s}{'gain':>8s}")
    for r, v in rows.items():
        print(f"{r:78s}" + "".join(f"{out['questions'][q][r]:20.3f}" for q in out["questions"]) + f"{v['nine_sets_mean']:11.3f}{v['largest_loss_on_one_set']:+8.3f}{'  y' if v['keeps_what_was_there'] else '  -'}{v['smaller_benign_gain']:+8.3f}")
    print("\nby the rule:", best[0])
    print("benign-tumour detector:", json.dumps(out["benign_detector"], ensure_ascii=False))
    (OUT / "benign_aware_develop3.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


def safety() -> int:
    """The round 3 recipe on the two kept-aside collections that hold no benign tumour and had no part in rounds 1 to 3: CPTAC-HNSCC
    and the rest of Alexandria. Benign teachers: SinaiU-OMP and Gdańsk. Mark: no question more than 0.01 below the frozen method."""
    from confirm_cptac import cptac
    from confirm_kept_aside import questions
    from stream_features import load_store
    choice = json.loads((LISTS / "benign_aware_choice_v2.json").read_text())
    assert choice["recipe"] == "two judges teach, second judge the mean of own-teacher and pooled", choice
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    benign = {n: [LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    sets: dict[str, tuple[list[dict], list[dict]]] = {}
    sets["CPTAC-HNSCC, normal against tumour slides"] = (views, [v["cptac"] for v in L.align([{"cptac": cptac(e, s)} for e, s in KEYS])])
    stores = {e: load_store("alexandria", pooled=False, preset="dense", encoder=e) for e in ("uni", "phikon")}
    rec = stores["uni"][0]
    no_alex = [{k: x for k, x in view.items() if L.LAB[k] != "alexandria"} for view in views]
    for q, picks in questions("alexandria", rec).items():
        idx, y = [i for i, _ in picks], np.array([lab for _, lab in picks])
        tests = []
        for e, s in KEYS:
            r, feats = stores[e]
            pos = {x["name"]: n for n, x in enumerate(r)}
            tests.append({"bags": [feats[s][pos[rec[i]["name"]]] for i in idx], "y": y, "group": np.array([str(rec[i].get("case") or rec[i]["name"]) for i in idx]),
                          "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["name"] for i in idx])})
        sets[f"Alexandria, {q}"] = (no_alex, tests)
    out: dict = {"choice": choice, "benign_teachers": ["sinai", "gumed"], "allowed_loss": 0.01}
    for name, (vs, tests) in sets.items():
        y, g = tests[0]["y"], tests[0]["group"]
        frozen = run_aware(vs, tests, [{}] * len(KEYS), "frozen")
        t1 = P.ranks(frozen["_scores"])
        j = second_judge_v2(vs, benign, tests)
        final = two_judges(tests, t1, j)
        res: dict = {"pictures": [int((y == 0).sum()), int((y == 1).sum())]}
        for label, z in (("frozen", t1), ("second judge alone", j), ("two judges teach", final)):
            sens, spec = decision(z, y)
            res[label] = {**auc_of(tests[0], z), "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)]}
        res["change"] = difference(y, g, final, t1)
        res["kept"] = bool(res["two judges teach"]["auroc"] >= res["frozen"]["auroc"] - 0.01)
        out[name] = res
        print(f"{name}: {res['pictures'][0]} / {res['pictures'][1]}\n   frozen {res['frozen']['auroc']:.3f} [{res['frozen']['ci'][0]:.2f}-{res['frozen']['ci'][1]:.2f}], second judge alone {res['second judge alone']['auroc']:.3f}, "
              f"two judges teach {res['two judges teach']['auroc']:.3f} [{res['two judges teach']['ci'][0]:.2f}-{res['two judges teach']['ci'][1]:.2f}], change {res['change'][0]:+.3f} [{res['change'][1]:+.3f} to {res['change'][2]:+.3f}], "
              f"sensitivity / specificity {res['frozen']['sensitivity_specificity_ten_pictures'][0]:.2f} / {res['frozen']['sensitivity_specificity_ten_pictures'][1]:.2f} then "
              f"{res['two judges teach']['sensitivity_specificity_ten_pictures'][0]:.2f} / {res['two judges teach']['sensitivity_specificity_ten_pictures'][1]:.2f}: {'kept' if res['kept'] else 'NOT kept'}", flush=True)
    (OUT / "benign_aware_safety.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


def confirm() -> int:
    """The chosen recipe ("two judges teach") on the Gdańsk slides. Benign teacher: SinaiU-OMP (DOLCHID has no cancer, so it
    cannot be a judge). The frozen ensemble is recomputed here; it must equal part A's figures."""
    from confirm_gumed import QUESTIONS
    choice = json.loads(CHOICE.read_text())
    assert choice["recipe"] == "two judges teach", choice
    name = choice["recipe"]
    L.LAB["kept_aside"] = "gumed"
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    labs = {n: [LOADERS[n](e, s) for e, s in KEYS] for n in ("sinai", "gumed")}
    out: dict = {"recipe": name, "choice": choice, "teachers": [k for k in views[0] if k not in L.TEST_ONLY], "benign_teachers": ["sinai"], "margin": MARGIN}
    for q, neg in QUESTIONS.items():
        tests = [pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in labs["gumed"]]
        y, g = tests[0]["y"], tests[0]["group"]
        res: dict = {"slides": [int((y == 0).sum()), int((y == 1).sum())], "cases": [int(len(np.unique(g[y == 0]))), int(len(np.unique(g[y == 1])))]}
        print(f"\nGdańsk, {q}: {res['slides'][0]} not cancer, {res['slides'][1]} cancer")
        frozen = run_aware(views, tests, [{}] * len(KEYS), "frozen")
        t1 = P.ranks(frozen["_scores"])
        m = second_judge({"sinai": labs["sinai"]}, tests)
        final = two_judges(tests, t1, m)
        pseudo = judges_pseudo(t1, m)
        for label, z in (("frozen", t1), ("second judge alone", m), (name, final)):
            sens, spec = decision(z, y)
            res[label] = {"adapted": auc_of(tests[0], z), "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)], "by_kind": by_kind(z, tests[0]),
                          "by_diagnosis": by_kind(z, tests[0], field="diagnosis")}
            print(f"   {label:24s} {res[label]['adapted']['auroc']:.3f} [{res[label]['adapted']['ci'][0]:.2f}-{res[label]['adapted']['ci'][1]:.2f}], sensitivity {sens:.2f} / specificity {spec:.2f}")
        res["frozen"]["combined"] = frozen["agreement"]
        res["gain_over_frozen"] = difference(y, g, final, t1)
        res["teaching_pictures"] = {"cancer": [int((pseudo == 1).sum()), int(((pseudo == 1) & (y == 1)).sum())], "not_cancer": [int((pseudo == 0).sum()), int(((pseudo == 0) & (y == 0)).sum())],
                                    "none": int((pseudo == -1).sum())}
        print(f"   gain over the frozen method {res['gain_over_frozen'][0]:+.3f} [{res['gain_over_frozen'][1]:+.3f} to {res['gain_over_frozen'][2]:+.3f}]")
        for field in ("by_kind", "by_diagnosis"):
            for k, v in res[name][field].items():
                f = res["frozen"][field][k]
                print(f"        {k[:34]:34s} {v['pictures']:3d} slides: against cancer {v['auroc_against_cancer'][0]:.3f} (frozen {f['auroc_against_cancer'][0]:.3f}), "
                      f"called cancer {v['share_called_cancer']:.2f} (frozen {f['share_called_cancer']:.2f})")
        yard = {s: inside(t) for (e, s), t in zip(KEYS[:2], tests[:2])}
        res["inside"] = {s: [round(a, 3), [round(x, 3) for x in ci]] for s, (a, ci) in yard.items()}
        bar = max(v[0] for v in res["inside"].values())
        res["passed"] = bool(res[name]["adapted"]["auroc"] >= bar - MARGIN)
        print(f"   trained inside: {bar:.3f}; within {MARGIN}? {'yes' if res['passed'] else 'no'}")
        out[q] = res
    (OUT / "confirm_gumed_benign_aware.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    MODES = {"develop": develop, "develop2": develop2, "develop3": develop3, "confirm": confirm, "safety": safety}
    raise SystemExit(MODES[sys.argv[1]]() if sys.argv[1:] and sys.argv[1] in MODES else print(__doc__) or 2)
