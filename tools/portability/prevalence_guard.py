"""Fifth plan (docs/portability/ROBUSTNESS.md): an adaptation step that does not need cancer to be common.

  python tools/portability/prevalence_guard.py develop     # candidates on the nine scoreboard rows; writes the development figures
  python tools/portability/prevalence_guard.py confirm     # the committed choice (lists/prevalence_choice.json) on the kept-aside sets, once

On every drawing ten non-cancer pictures are drawn as the "known" ones (the ten that set the threshold). They may take part in the
adaptation as known non-cancer, and every AUROC, for every recipe, is computed on the other pictures of the drawing.
"""
from __future__ import annotations

import os

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import json
import multiprocessing as mp
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import portable as P  # noqa: E402
import robustness as R  # noqa: E402
from paths import LISTS, OUT  # noqa: E402

warnings.filterwarnings("ignore")
SHARES = [0.05, 0.10, 0.20, 0.35, 0.50, 0.65, 0.80, 0.95]
DEV = ["tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid", "orchid_osmf", "rahman100", "rahman400"]
KEPT_PRIMARY = ["cptac", "alexandria100 kept aside", "alexandria400 unseen kept aside", "sinai normal", "gumed non-tumour"]
KEPT_DESCRIPTIVE = ["gumed benign", "sinai with benign"]
KNOWN = 10
CHOICE = LISTS / "prevalence_choice.json"
MODE = {"drawings": 10}


def threshold(score: np.ndarray, known: np.ndarray) -> float:
    return float(score[known].mean() + 1.2816 * score[known].std(ddof=1))


def share_estimate(score: np.ndarray, known: np.ndarray, rest: np.ndarray) -> float:
    above = float((score[rest] > threshold(score, known)).mean())
    return float(np.clip((above - 0.1) / 0.9, 0.0, 1.0))


def crossfit(x: np.ndarray, pseudo: np.ndarray, groups: np.ndarray, cur: np.ndarray, c: float = 0.01) -> np.ndarray:
    new = np.zeros(len(cur))
    for tr, te in GroupKFold(n_splits=min(5, len(np.unique(groups)))).split(x, pseudo, groups):
        k = tr[pseudo[tr] >= 0]
        if len(np.unique(pseudo[k])) < 2:
            new[te] = cur[te]
            continue
        new[te] = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(x[k], pseudo[k]).decision_function(x[te])
    return new


def adapt_with(own: list[np.ndarray], score: np.ndarray, groups: np.ndarray, pseudo_fn, rounds: int = 2) -> np.ndarray:
    x = np.stack([b.mean(0) for b in own])
    x = (x - x.mean(0)) / (x.std(0) + 1e-6)
    cur = score.copy()
    for _ in range(rounds):
        pseudo = pseudo_fn(cur)
        if pseudo is None:
            return cur
        cur = 0.5 * P.ranks(crossfit(x, pseudo, groups, cur)) + 0.5 * P.ranks(cur)
    return cur


def anchored_pseudo(known: np.ndarray, rest: np.ndarray, share: float, use_known: bool = True):
    def fn(cur: np.ndarray):
        n = len(rest)
        n_c = int(round(share * n))
        k_c, k_n = n_c // 2, (n - n_c) // 2
        thr = threshold(cur, known)
        order = rest[np.argsort(cur[rest])]
        cancer = [i for i in order[::-1][:k_c] if cur[i] > thr]
        if len(cancer) < 3:
            return None
        pseudo = -np.ones(len(cur), dtype=int)
        pseudo[order[:k_n]] = 0
        if use_known:
            pseudo[known] = 0
        pseudo[cancer] = 1
        return pseudo
    return fn


def candidates(m: dict, g: np.ndarray, known: np.ndarray, rest: np.ndarray) -> dict[str, np.ndarray]:
    ens, own = m["agreement"], m["own"]
    share = share_estimate(ens, known, rest)
    out = {"frozen adaptation": m["adapted"], "no adaptation": ens}
    out["anchored"] = adapt_with(own, ens, g, anchored_pseudo(known, rest, share))
    out["anchored, skipped below 10 % or above 90 %"] = ens if not (0.10 <= share <= 0.90) else out["anchored"]
    out["counts from the estimated share, no anchors"] = adapt_with(own, ens, g, anchored_pseudo(known, rest, share, use_known=False))
    out["_share"] = np.array([share])
    return out


def one_set(name: str) -> tuple[str, dict]:
    st = R.SETS[name]
    t = st["tests"][0]
    y = t["y"]
    raw, _ = R.expert_scores(name)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    rng = np.random.default_rng(1)
    shares = [("own", float(y.mean()))] + [(f"{s:.2f}", s) for s in SHARES]
    res: dict = {}
    for label, share in shares:
        if label == "own":
            n_pos, n_neg = len(pos), len(neg)
        else:
            n = int(np.floor(min(len(pos) / share, len(neg) / (1 - share))))
            n_pos = int(round(share * n))
            n_neg = n - n_pos
        if n_pos < 5 or n_neg < KNOWN + 5:
            res[label] = {"skipped": [n_neg, n_pos]}
            continue
        rows: dict[str, list] = {}
        for _ in range(MODE["drawings"]):
            idx = np.sort(np.concatenate([rng.choice(pos, n_pos, replace=False), rng.choice(neg, n_neg, replace=False)]))
            m = R.method(raw, st["tests"], idx)
            yy = y[idx]
            known = rng.choice(np.flatnonzero(yy == 0), KNOWN, replace=False)
            rest = np.setdiff1d(np.arange(len(idx)), known)
            cands = candidates(m, t["group"][idx], known, rest)
            for k, z in cands.items():
                if k == "_share":
                    rows.setdefault("estimated share", []).append(float(z[0]))
                    continue
                rows.setdefault(k, []).append(float(roc_auc_score(yy[rest], z[rest])))
                thr = threshold(z, known)
                rows.setdefault(f"{k}|sens", []).append(float((z[rest][yy[rest] == 1] > thr).mean()))
                rows.setdefault(f"{k}|spec", []).append(float((z[rest][yy[rest] == 0] <= thr).mean()))
        res[label] = {"pictures": [n_neg, n_pos], **{k: round(float(np.mean(v)), 4) for k, v in rows.items()}, "true share": round(n_pos / (n_pos + n_neg), 4)}
    print(f"   {name} done", flush=True)
    return name, res


NAMES = ["frozen adaptation", "no adaptation", "anchored", "anchored, skipped below 10 % or above 90 %", "counts from the estimated share, no anchors"]


def table(results: dict, sets: list[str], names: list[str]) -> list[str]:
    lines = []
    for name in names:
        lines += ["", f"### {name}", "", "| Set | own | " + " | ".join(f"{int(s * 100)} %" for s in SHARES) + " | worst 5-95 % |", "|---|---|" + "---|" * (len(SHARES) + 1)]
        for k in sets:
            r = results[k]
            vals = [r[f"{s:.2f}"][name] for s in SHARES if name in r[f"{s:.2f}"]]
            lines.append(f"| {k} | {r['own'][name]:.3f} | " + " | ".join(f"{r[f'{s:.2f}'][name]:.3f}" if name in r[f"{s:.2f}"] else "–" for s in SHARES) + f" | {min(vals):.3f} |")
    lines += ["", "Estimated share of cancer (from the ten known pictures) against the true share:", "", "| Set | " + " | ".join(["own"] + [f"{int(s * 100)} %" for s in SHARES]) + " |",
              "|---|" + "---|" * (len(SHARES) + 1)]
    for k in sets:
        r = results[k]
        lines.append(f"| {k} | " + " | ".join(f"{r[s]['estimated share']:.2f} ({r[s]['true share']:.2f})" if "estimated share" in r[s] else "–" for s in ["own"] + [f"{x:.2f}" for x in SHARES]) + " |")
    return lines


def run_sets(sets: list[str]) -> dict:
    R.VIEWS, R.SETS = R.build_sets()
    R.train_experts()
    with mp.get_context("fork").Pool(int(os.environ.get("ORALPATH_PROCS", "4"))) as pool:
        return dict(pool.imap_unordered(one_set, sorted(sets, key=lambda k: -len(R.SETS[k]["tests"][0]["y"]))))


def develop() -> int:
    results = run_sets(DEV)
    score = {}
    for name in NAMES:
        worst = [min(results[k][f"{s:.2f}"][name] for s in SHARES if name in results[k][f"{s:.2f}"]) for k in DEV]
        own_gap = float(np.mean([results[k]["own"][name] - results[k]["own"]["frozen adaptation"] for k in DEV]))
        score[name] = {"mean worst over shares": round(float(np.mean(worst)), 4), "mean difference at own share from frozen": round(own_gap, 4), "eligible": own_gap >= -0.005}
    lines = ["# Fifth plan, development on the nine scoreboard rows (mean AUROC over 10 drawings, on the pictures other than the ten known)", "",
             "| Candidate | Mean over rows of the worst share 5-95 % | Mean difference from the frozen adaptation at own share | Eligible |", "|---|---|---|---|"]
    lines += [f"| {k} | {v['mean worst over shares']:.4f} | {v['mean difference at own share from frozen']:+.4f} | {'yes' if v['eligible'] else 'no'} |" for k, v in score.items()]
    best = max((k for k in score if score[k]["eligible"]), key=lambda k: score[k]["mean worst over shares"])
    lines += ["", f"Chosen by the rule: **{best}**"]
    lines += table(results, DEV, NAMES)
    text = "\n".join(lines) + "\n"
    (OUT / "prevalence_develop.md").write_text(text)
    (OUT / "prevalence_develop.json").write_text(json.dumps({"score": score, "chosen": best, "sets": results}, indent=1))
    print(text)
    return 0


def confirm() -> int:
    choice = json.loads(CHOICE.read_text())["recipe"]
    assert choice in NAMES, choice
    results = run_sets(KEPT_PRIMARY + KEPT_DESCRIPTIVE)
    rb = json.loads((Path(__file__).resolve().parents[2] / "docs" / "portability" / "evidence" / "robustness.json").read_text())
    lines = [f"# Fifth plan, confirmation on the kept-aside sets, run once. Chosen recipe: {choice}", ""]
    m1 = []
    for k in KEPT_PRIMARY:
        frozen_own = rb["sets"][k]["ablation"]["frozen method"]["auroc"]
        vals = [results[k][f"{s:.2f}"][choice] for s in SHARES if choice in results[k][f"{s:.2f}"]]
        ok1 = min(vals) >= frozen_own - 0.03
        ok2 = results[k]["own"][choice] >= results[k]["own"]["frozen adaptation"] - 0.01
        m1.append((k, ok1, ok2, min(vals), frozen_own))
        lines.append(f"- {k}: worst share {min(vals):.3f} against the frozen method's {frozen_own:.3f} at own share: {'within 0.03' if ok1 else 'NOT within 0.03'}; "
                     f"own share {results[k]['own'][choice]:.3f} against frozen adaptation {results[k]['own']['frozen adaptation']:.3f} (same drawings): {'ok' if ok2 else 'more than 0.01 below'}")
    mark1, mark2 = sum(v[1] for v in m1) >= 4, all(v[2] for v in m1)
    lines += ["", f"**Mark 1 (at least 4 of 5 robust): {'met' if mark1 else 'not met'} ({sum(v[1] for v in m1)} of 5). Mark 2 (no loss > 0.01 at own share): {'met' if mark2 else 'not met'}.**"]
    lines += table(results, KEPT_PRIMARY + KEPT_DESCRIPTIVE, NAMES)
    text = "\n".join(lines) + "\n"
    (OUT / "prevalence_confirm.md").write_text(text)
    (OUT / "prevalence_confirm.json").write_text(json.dumps({"choice": choice, "mark1": mark1, "mark2": mark2, "per_set": m1, "sets": results}, indent=1, default=str))
    print(text)
    return 0


if __name__ == "__main__":
    modes = {"develop": develop, "confirm": confirm}
    raise SystemExit(modes[sys.argv[1]]() if sys.argv[1:] and sys.argv[1] in modes else print(__doc__) or 2)
