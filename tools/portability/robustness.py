"""The fourth plan (docs/portability/ROBUSTNESS.md): ablation, the share of cancer in the unlabelled pool, and a label-free
estimate of the method's own AUROC. Nothing in the frozen method changes; every set here has been scored before.

  python tools/portability/robustness.py            # all three parts on all seventeen sets
  python tools/portability/robustness.py report     # tables from work/portability/out/robustness.json

Expert models depend only on their teaching collection (features are standardised with the teacher's own statistics), so each
is trained once and reused for every set; the frozen figures are recomputed from them and checked against the evidence.
Writes work/portability/out/robustness.json.
"""
from __future__ import annotations

import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")       # one thread, as in benign_aware.py: figures do not move from run to run

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.stats import norm, spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.mixture import GaussianMixture

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402
from scoreboard import decision  # noqa: E402

warnings.filterwarnings("ignore")
SHARES = [0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.65, 0.80, 0.95]
DRAWINGS = 20
WARN_BELOW = 0.93
PRIMARY = ["tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid", "rahman100", "rahman400", "cptac", "alexandria100 kept aside",
           "alexandria400 unseen kept aside", "sinai normal", "gumed non-tumour"]       # thirteen: see the correction in ROBUSTNESS.md
WEAK = ["orchid_osmf", "gumed benign", "gumed all non-cancer", "sinai with benign"]
WITHIN = ["tcga", "ocdc", "ndbfine", "alexandria400", "cptac", "alexandria100 kept aside", "alexandria400 unseen kept aside", "sinai normal"]
FELL_SHORT = ["gumed non-tumour", "gumed benign", "gumed all non-cancer", "sinai with benign"]
PREVALENCE_SETS = PRIMARY + ["gumed benign"]

# Filled in the parent before the worker processes are forked.
VIEWS: list[dict] = []
SETS: dict[str, dict] = {}
EXPERTS: dict[tuple[int, str], object] = {}


# ---------------------------------------------------------------- test sets
def build_sets() -> tuple[list[dict], dict[str, dict]]:
    """name -> {"tests": [one dict per view], "lab": the lab excluded from teaching, "recorded": the frozen AUROC on record}."""
    import benign_aware as B
    from confirm_cptac import cptac
    from confirm_kept_aside import questions
    from stream_features import load_store
    views = L.align([L.load_collections(e, 2, s) for e, s in KEYS])
    sets: dict[str, dict] = {}
    for name, tests in zip(*_scoreboard(views, B)):
        sets[name] = {"tests": tests, "lab": L.LAB[name]}
    L.LAB["cptac"] = "cptac"
    sets["cptac"] = {"tests": [v["cptac"] for v in L.align([{"cptac": cptac(e, s)} for e, s in KEYS])], "lab": "cptac"}
    for coll, names in (("alexandria", ("alexandria100 kept aside", "alexandria400 unseen kept aside")), ("sinai", ("sinai normal", "sinai with benign"))):
        stores = {e: load_store(coll, pooled=False, preset="dense", encoder=e) for e in ("uni", "phikon")}
        rec = stores["uni"][0]
        for name, (q, picks) in zip(names, questions(coll, rec).items()):
            idx, y = [i for i, _ in picks], np.array([lab for _, lab in picks])
            tests = []
            for e, s in KEYS:
                r, feats = stores[e]
                pos = {x["name"]: n for n, x in enumerate(r)}
                tests.append({"bags": [feats[s][pos[rec[i]["name"]]] for i in idx], "y": y, "group": np.array([str(rec[i].get("case") or rec[i]["name"]) for i in idx]),
                              "stratum": np.array(["one"] * len(idx)), "id": np.array([rec[i]["name"] for i in idx])})
            sets[name] = {"tests": tests, "lab": coll, "question": q}
    from confirm_gumed import QUESTIONS
    gum = [B.gumed(e, s) for e, s in KEYS]
    for name, (q, neg) in zip(("gumed non-tumour", "gumed benign", "gumed all non-cancer"), QUESTIONS.items()):
        sets[name] = {"tests": [B.pick(t, np.isin(t["cls"], neg) | (t["y"] == 1)) for t in gum], "lab": "gumed", "question": q}
    for v in sets.values():
        v["tests"] = [{k: t[k] for k in ("bags", "y", "group", "stratum", "id")} for t in v["tests"]]
    return views, sets


def _scoreboard(views, B):
    tests = B.scoreboard_tests(views)
    names = [k for k in tests[0] if k not in L.TRAIN_ONLY]
    return names, [[t[n] for t in tests] for n in names]


def teachers(lab: str) -> list[str]:
    return [k for k in VIEWS[0] if L.LAB[k] != lab and k not in L.TEST_ONLY]


# ---------------------------------------------------------------- scores
def train_experts() -> None:
    for v, view in enumerate(VIEWS):
        for s in view:
            if s in L.TEST_ONLY:
                continue
            c = view[s]
            tr, _ = L.standardise([c], c, own=False)
            EXPERTS[(v, s)] = L.fit_select(tr[0], c["y"], L.bag_weights([c])[0])
        print(f"   experts of view {v + 1} trained", flush=True)


def expert_scores(name: str) -> tuple[np.ndarray, list[str]]:
    """Raw scores (pictures x experts) on the whole set, in the order portable.run uses."""
    st = SETS[name]
    cols, names = [], []
    for v, (view, t) in enumerate(zip(VIEWS, st["tests"])):
        for s in teachers(st["lab"]):
            _, te = L.standardise([view[s]], t, own=False)
            cols.append(L.score_bags(EXPERTS[(v, s)], te, "top"))
            names.append(s if v == 0 else f"{s}#{v + 1}")
    return np.stack(cols, axis=1), names


def pooled_scores(name: str) -> np.ndarray:
    st = SETS[name]
    out = []
    for view, t in zip(VIEWS, st["tests"]):
        train = [view[s] for s in teachers(st["lab"])]
        tr, te = L.standardise(train, t, own=False)
        model = L.fit_select([b for c in tr for b in c], np.concatenate([c["y"] for c in train]), np.concatenate(L.bag_weights(train)))
        out.append(P.ranks(L.score_bags(model, te, "top")))
    return np.mean(out, axis=0)


def own_features(tests: list[dict], idx: np.ndarray) -> list[np.ndarray]:
    parts = []
    for t in tests:
        sub = {"bags": [t["bags"][i] for i in idx]}
        parts.append([b.mean(0, keepdims=True) for b in L.standardise([sub], sub, own=True)[1]])
    return [np.concatenate(p, axis=1) for p in zip(*parts)]


def method(raw: np.ndarray, tests: list[dict], idx: np.ndarray) -> dict[str, np.ndarray]:
    """The frozen steps on the pictures `idx` of the set: ranks, agreement, adaptation; also the plain average and its adaptation."""
    s = np.stack([P.ranks(raw[idx, j]) for j in range(raw.shape[1])], axis=1)
    w = P.agreement_weights(s)
    ens = s @ w
    g = tests[0]["group"][idx]
    own = own_features(tests, idx)
    return {"s": s, "w": w, "agreement": ens, "average": s.mean(1), "adapted": P.adapt(own, ens, g), "own": own}


# ---------------------------------------------------------------- label-free estimates
def soft_auc(score: np.ndarray) -> tuple[float, float]:
    """AUROC with the mixture's posteriors as soft labels, and the mixture's share of cancer."""
    gm = GaussianMixture(2, random_state=0).fit(score.reshape(-1, 1))
    p = gm.predict_proba(score.reshape(-1, 1))[:, int(np.argmax(gm.means_.ravel()))]
    order = np.argsort(score)
    s, ps = score[order], p[order]
    q = 1 - ps
    # for each i, the sum of (1 - p_j) over j with s_j < s_i (ties count half)
    cq = np.concatenate([[0.0], np.cumsum(q)])
    lo = np.searchsorted(s, s, side="left")
    hi = np.searchsorted(s, s, side="right")
    below = cq[lo] + 0.5 * (cq[hi] - cq[lo] - q)
    num = float((ps * below).sum())
    den = float(ps.sum() * q.sum() - (ps * q).sum())
    return num / den, float(p.mean())


def spectral_auc(s: np.ndarray, w: np.ndarray, share: float) -> float:
    pq = max(share * (1 - share), 1e-3)
    delta = w / np.sqrt(pq)
    sig2 = np.clip(1 - pq * delta ** 2, 0.02, None)
    return float(np.mean(norm.cdf(delta / np.sqrt(sig2) / np.sqrt(2))))


def agreement_level(s: np.ndarray) -> float:
    c = np.corrcoef(s, rowvar=False)
    return float(c[np.triu_indices_from(c, 1)].mean())


def estimates(m: dict) -> dict:
    sa, share = soft_auc(m["agreement"])
    return {"mixture": round(sa, 4), "mixture_share": round(share, 4), "spectral": round(spectral_auc(m["s"], m["w"], share), 4), "agreement": round(agreement_level(m["s"]), 4)}


# ---------------------------------------------------------------- per set
def ci(y, z, g) -> dict:
    a, interval = L.auc_ci(y, z, g)
    return {"auroc": round(a, 3), "ci": [round(v, 3) for v in interval]}


def ablation(name: str) -> dict:
    st = SETS[name]
    t = st["tests"][0]
    y, g = t["y"], t["group"]
    raw, names = expert_scores(name)
    allidx = np.arange(len(y))
    m = method(raw, st["tests"], allidx)
    single = {n: float(roc_auc_score(y, raw[:, j])) for j, n in enumerate(names)}
    order = sorted(single, key=single.get)
    pooled = pooled_scores(name)
    pooled_adapted = P.adapt(m["own"], pooled, g)
    average_adapted = P.adapt(m["own"], m["average"], g)
    out = {"n": [int((y == 0).sum()), int((y == 1).sum())], "experts": len(names)}
    for label, j in (("best expert (picked with labels)", order[-1]), ("median expert", order[len(order) // 2]), ("worst expert", order[0])):
        out[label] = {**ci(y, raw[:, names.index(j)], g), "which": j}
    for label, z in (("plain average", m["average"]), ("pooled classifier", pooled), ("agreement", m["agreement"]), ("plain average, adapted", average_adapted),
                     ("pooled classifier, adapted", pooled_adapted), ("frozen method", m["adapted"])):
        out[label] = ci(y, z, g)
    sens, spec = decision(m["adapted"], y)
    out["frozen method"]["sensitivity_specificity_ten"] = [round(sens, 3), round(spec, 3)]
    out["label_free"] = estimates(m)
    out["true_share"] = round(float(y.mean()), 4)
    return out


def prevalence(name: str) -> dict:
    st = SETS[name]
    t = st["tests"][0]
    y = t["y"]
    raw, _ = expert_scores(name)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    rng = np.random.default_rng(0)
    out = {}
    for share in SHARES:
        n = int(np.floor(min(len(pos) / share, len(neg) / (1 - share))))
        n_pos = int(round(share * n))
        n_neg = n - n_pos
        if n_pos < 5 or n_neg < 5:
            out[f"{share:.2f}"] = {"skipped": [n_neg, n_pos]}
            continue
        rows = []
        for _ in range(DRAWINGS):
            idx = np.sort(np.concatenate([rng.choice(pos, n_pos, replace=False), rng.choice(neg, n_neg, replace=False)]))
            m = method(raw, st["tests"], idx)
            yy = y[idx]
            sens, spec = decision(m["adapted"], yy, repeats=50) if n_neg >= 20 else (float("nan"), float("nan"))
            # "combination" was first stored under the key "agreement", which estimates() then overwrote with its expert-agreement
            # level (fixed after the first run; the adapted figures were not affected). "plain_average" is a diagnostic added then.
            rows.append({**estimates(m), "combination": float(roc_auc_score(yy, m["agreement"])), "plain_average": float(roc_auc_score(yy, m["average"])),
                         "adapted": float(roc_auc_score(yy, m["adapted"])), "sens": sens, "spec": spec})
        r = {k: [x[k] for x in rows] for k in rows[0]}
        out[f"{share:.2f}"] = {"pictures": [n_neg, n_pos],
                               "combination_mean": round(float(np.mean(r["combination"])), 4), "combination_p10": round(float(np.percentile(r["combination"], 10)), 4),
                               "plain_average_mean": round(float(np.mean(r["plain_average"])), 4),
                               "adapted_mean": round(float(np.mean(r["adapted"])), 4), "adapted_p10": round(float(np.percentile(r["adapted"], 10)), 4),
                               "sensitivity": round(float(np.nanmean(r["sens"])), 3) if not np.all(np.isnan(r["sens"])) else None,
                               "specificity": round(float(np.nanmean(r["spec"])), 3) if not np.all(np.isnan(r["spec"])) else None,
                               "drawings": rows}
    return out


def work(name: str) -> tuple[str, dict]:
    res = {"ablation": ablation(name)}
    print(f"   {name}: ablation done, frozen method {res['ablation']['frozen method']['auroc']:.3f}", flush=True)
    if name in PREVALENCE_SETS:
        res["prevalence"] = prevalence(name)
        print(f"   {name}: prevalence done", flush=True)
    return name, res


# ---------------------------------------------------------------- recorded figures, to check the recomputation
def recorded() -> dict[str, float]:
    ev = Path(__file__).resolve().parents[2] / "docs" / "portability" / "evidence"
    out: dict[str, float] = {}
    cp = json.loads((ev / "confirm_cptac.json").read_text())
    out["cptac"] = cp["primary: UNI + Phikon-v2, 0.40 and 0.57"]["adapted"]["auroc"]
    al = json.loads((ev / "confirm_alexandria.json").read_text())
    qs = [k for k in al if isinstance(al[k], dict) and "inside" in al[k]]
    out["alexandria100 kept aside"], out["alexandria400 unseen kept aside"] = (al[q]["primary: UNI + Phikon-v2, 0.40 and 0.57"]["adapted"]["auroc"] for q in qs)
    si = json.loads((ev / "confirm_sinai.json").read_text())
    qs = [k for k in si if isinstance(si[k], dict) and "inside" in si[k]]
    out["sinai normal"], out["sinai with benign"] = (si[q]["primary: UNI + Phikon-v2, 0.40 and 0.57"]["adapted"]["auroc"] for q in qs)
    gu = json.loads((ev / "confirm_gumed.json").read_text())
    qs = [k for k in gu if isinstance(gu[k], dict) and "inside" in gu[k]]
    for n, q in zip(("gumed non-tumour", "gumed benign", "gumed all non-cancer"), qs):
        out[n] = gu[q]["primary: UNI + Phikon-v2, 0.40 and 0.57"]["adapted"]["auroc"]
    sb = json.loads((ev / "scoreboard.json").read_text())
    for k in ("tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid_osmf", "orchid", "rahman100", "rahman400"):
        out[k] = sb[k]["draw2_both_encoders_two_scales"]["auroc"]
    return out


def main() -> int:
    global VIEWS, SETS
    VIEWS, SETS = build_sets()
    print("sets: " + ", ".join(f"{k} ({int((v['tests'][0]['y'] == 0).sum())}/{int((v['tests'][0]['y'] == 1).sum())})" for k, v in SETS.items()), flush=True)
    assert set(PRIMARY + WEAK) == set(SETS) and len(SETS) == 17, sorted(SETS)
    train_experts()
    order = sorted(SETS, key=lambda k: -len(SETS[k]["tests"][0]["y"]))     # largest first, so the pool ends together
    import multiprocessing as mp
    with mp.get_context("fork").Pool(int(os.environ.get("ORALPATH_PROCS", "4"))) as pool:
        results = dict(pool.imap_unordered(work, order))
    rec = recorded()
    out = {"plan": "docs/portability/ROBUSTNESS.md", "shares": SHARES, "drawings": DRAWINGS, "sets": {k: results[k] for k in SETS}}
    out["reproduction"] = {k: {"recorded": rec.get(k), "recomputed": results[k]["ablation"]["frozen method"]["auroc"]} for k in SETS}
    (OUT / "robustness.json").write_text(json.dumps(out, indent=1))
    report(out)
    return 0


# ---------------------------------------------------------------- report
def report(out: dict | None = None) -> None:
    out = out or json.loads((OUT / "robustness.json").read_text())
    S = out["sets"]
    lines = ["## Reproduction of the frozen figures", "", "| Set | Recorded | Recomputed |", "|---|---|---|"]
    for k, v in out["reproduction"].items():
        lines.append(f"| {k} | {v['recorded']} | {v['recomputed']} |")
    cols = ["worst expert", "median expert", "best expert (picked with labels)", "plain average", "pooled classifier", "agreement", "plain average, adapted",
            "pooled classifier, adapted", "frozen method"]
    lines += ["", "## A. Ablation (AUROC)", "", "| Set | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for k in PRIMARY + WEAK + [x for x in S if x not in PRIMARY + WEAK]:
        a = S[k]["ablation"]
        lines.append(f"| {k} | " + " | ".join(f"{a[c]['auroc']:.3f}" for c in cols) + " |")
    diffs = {"agreement minus plain average": ("agreement", "plain average"), "adaptation (frozen method minus agreement)": ("frozen method", "agreement"),
             "frozen method minus pooled classifier": ("frozen method", "pooled classifier"), "frozen method minus pooled classifier, adapted": ("frozen method", "pooled classifier, adapted"),
             "frozen method minus plain average, adapted": ("frozen method", "plain average, adapted"), "frozen method minus median expert": ("frozen method", "median expert"),
             "frozen method minus best expert": ("frozen method", "best expert (picked with labels)")}
    lines += ["", "Over the thirteen primary sets:", "", "| Difference | Median | Range | Sets where positive |", "|---|---|---|---|"]
    summary = {}
    for label, (a_, b_) in diffs.items():
        d = np.array([S[k]["ablation"][a_]["auroc"] - S[k]["ablation"][b_]["auroc"] for k in PRIMARY])
        summary[label] = [float(np.median(d)), float(d.min()), float(d.max()), int((d > 0).sum())]
        lines.append(f"| {label} | {np.median(d):+.3f} | {d.min():+.3f} to {d.max():+.3f} | {(d > 0).sum()} of {len(d)} |")
    # B
    lines += ["", "## B. Share of cancer in the unlabelled pool (mean adapted AUROC over 20 drawings; 10th percentile in brackets)", "",
              "| Set | own share | " + " | ".join(f"{int(s * 100)} %" for s in out["shares"]) + " | robust 5-95 % |", "|---|---|" + "---|" * (len(out["shares"]) + 1)]
    robust = {}
    for k in PREVALENCE_SETS:
        p = S[k]["prevalence"]
        own = S[k]["ablation"]["frozen method"]["auroc"]
        cells, ok = [], True
        for s in out["shares"]:
            r = p[f"{s:.2f}"]
            if "skipped" in r:
                cells.append("–")
                if s >= 0.05:
                    ok = None if ok is not False else False
                continue
            cells.append(f"{r['adapted_mean']:.3f} [{r['adapted_p10']:.2f}]")
            if s >= 0.05 and r["adapted_mean"] < own - 0.03:
                ok = False
        robust[k] = ok
        lines.append(f"| {k} | {S[k]['ablation']['true_share']:.2f} | " + " | ".join(cells) + f" | {'yes' if ok else 'no' if ok is False else 'not every share testable'} |")
    lines += ["", "Mean AUROC of the combination before adaptation (and of the plain average, a diagnostic added after the first run):", "",
              "| Set | " + " | ".join(f"{int(s * 100)} %" for s in out["shares"]) + " |", "|---|" + "---|" * len(out["shares"])]
    for k in PREVALENCE_SETS:
        p = S[k]["prevalence"]
        lines.append(f"| {k} | " + " | ".join("–" if "skipped" in p[f"{s:.2f}"] else f"{p[f'{s:.2f}']['combination_mean']:.3f} ({p[f'{s:.2f}']['plain_average_mean']:.3f})" for s in out["shares"]) + " |")
    lines += ["", "Sensitivity / specificity, ten known non-cancer pictures of each drawing set the threshold:", "",
              "| Set | " + " | ".join(f"{int(s * 100)} %" for s in out["shares"]) + " |", "|---|" + "---|" * len(out["shares"])]
    for k in PREVALENCE_SETS:
        p = S[k]["prevalence"]
        lines.append(f"| {k} | " + " | ".join("–" if "skipped" in p[f"{s:.2f}"] or p[f"{s:.2f}"]["sensitivity"] is None else
                                               f"{p[f'{s:.2f}']['sensitivity']:.2f} / {p[f'{s:.2f}']['specificity']:.2f}" for s in out["shares"]) + " |")
    prim = [robust[k] for k in PRIMARY]
    lines += ["", f"Robust (mean adapted AUROC within 0.03 of its own-share value at every testable share from 5 % to 95 %): {sum(v is True for v in prim)} of {len(prim)} primary sets"
              f" ({sum(v is False for v in prim)} not, {sum(v is None for v in prim)} with a share that could not be drawn)."]
    for s in out["shares"]:
        vals = [S[k]["prevalence"][f"{s:.2f}"] for k in PRIMARY]
        ok = [r for r in vals if "skipped" not in r]
        worst = min((S[k]["prevalence"][f"{s:.2f}"]["adapted_mean"] - S[k]["ablation"]["frozen method"]["auroc"], k) for k in PRIMARY if "skipped" not in S[k]["prevalence"][f"{s:.2f}"])
        lines.append(f"- {int(s * 100)} %: {len(ok)} sets testable; largest fall from own share {worst[0]:+.3f} ({worst[1]})")
    # C
    est = {k: S[k]["ablation"]["label_free"] for k in S}
    true = {k: S[k]["ablation"]["frozen method"]["auroc"] for k in S}
    keys = list(S)
    lines += ["", "## C. Label-free estimates of the method's own AUROC", "", "| Set | True AUROC | Mixture estimate | Spectral estimate | Expert agreement | True share | Mixture share |",
              "|---|---|---|---|---|---|---|"]
    for k in PRIMARY + WEAK + [x for x in S if x not in PRIMARY + WEAK]:
        e = est[k]
        lines.append(f"| {k} | {true[k]:.3f} | {e['mixture']:.3f} | {e['spectral']:.3f} | {e['agreement']:.3f} | {S[k]['ablation']['true_share']:.2f} | {e['mixture_share']:.2f} |")
    res_c = {}
    for kind in ("mixture", "spectral", "agreement"):
        rho = spearmanr([est[k][kind] for k in keys], [true[k] for k in keys]).correlation
        mae = float(np.mean([abs(est[k][kind] - true[k]) for k in keys])) if kind != "agreement" else None
        draws = [(d[kind], d["adapted"]) for k in PREVALENCE_SETS for s in out["shares"] if "drawings" in S[k]["prevalence"][f"{s:.2f}"] for d in S[k]["prevalence"][f"{s:.2f}"]["drawings"]]
        rho_d = spearmanr([a for a, _ in draws], [b for _, b in draws]).correlation
        res_c[kind] = [rho, mae, rho_d]
        lines.append(f"- {kind}: Spearman over the seventeen sets {rho:.2f}" + (f", mean absolute error {mae:.3f}" if mae is not None else "") + f"; over all {len(draws)} drawings of part B {rho_d:.2f}")
    caught = [k for k in FELL_SHORT if est[k]["mixture"] < WARN_BELOW]
    false = [k for k in WITHIN if est[k]["mixture"] < WARN_BELOW]
    rho = res_c["mixture"][0]
    useful = rho >= 0.6 and len(caught) >= 2 and len(false) <= 3
    lines += [f"- Warning below {WARN_BELOW} (mixture estimate): caught {len(caught)} of 4 sets that fell short ({', '.join(caught) or 'none'}); raised on {len(false)} of 8 that passed ({', '.join(false) or 'none'})",
              f"- **Mark (Spearman >= 0.6, at least 2 of 4 caught, at most 3 of 8 false): {'met' if useful else 'not met'}**"]
    true_sh = [S[k]["ablation"]["true_share"] for k in keys]
    lines.append(f"- Share of cancer: mixture against true, mean absolute error {np.mean([abs(est[k]['mixture_share'] - S[k]['ablation']['true_share']) for k in keys]):.3f}, "
                 f"Spearman {spearmanr([est[k]['mixture_share'] for k in keys], true_sh).correlation:.2f}")
    text = "\n".join(lines) + "\n"
    (OUT / "robustness.md").write_text(text)
    print(text)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        report()
        raise SystemExit(0)
    raise SystemExit(main())
