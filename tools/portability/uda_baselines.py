"""Published label-free adaptation methods on the same features, pools and pictures as ablation.py (a comparison; nothing new is scored).

  python tools/portability/uda_baselines.py check     # identity checks of the code, without any AUROC of a new lab
  python tools/portability/uda_baselines.py           # every collection; writes work/portability/out/uda_baselines.json
  python tools/portability/uda_baselines.py resume    # the same, keeping the collections a run that was cut short had finished
  python tools/portability/uda_baselines.py extra     # one row added after the run was read (see the end of this note)

Added on 21 December, after the ablation: development collections and collections already scored only. The settings below are
those of the papers named or, where a paper is silent, of its authors' code; they were checked against both before the script was
run (docs/portability/evidence/reference_checks/verify_refs_D.md). They were written down and pushed before the script was run on
any collection, and none of them was chosen by looking at a result here (no label of a new lab can be used to tune them: that is
the setting).

Starting point, as in ablation.py: one pooled model. For each encoder and scale, one tile-level classifier on all the teaching
collections together (leave_one_out.fit_select: logistic regression, C = 0.01, four rounds, the top 30% of tiles of a cancer picture
kept; every collection and class the same weight), features standardised over the pooled teaching tiles; a picture is scored by the
mean of its top 30% of tiles; the four ranked picture scores are averaged. Each method changes only what that method changes, in
every one of the four views, and then goes through the same picture score and the same averaging. None of them sees a label of the
new lab or is told which pictures are its ten known non-cancer pictures.

  pooled model               No adaptation. The same row as in ablation.py: it has to reproduce ablation.json, which shows that the
                             pools and the known pictures are the same ones.
  test-time normalisation    The new lab's tiles standardised by their own mean and spread, taken over all of them, not by the
                             teaching tiles' (the idea of AdaBN, Li et al. 2018). The classifier is the pooled model.
  CORAL                      Sun, Feng and Saenko 2016. Teaching tiles (standardised over the teaching tiles) are whitened and
                             re-coloured with the covariance of the new lab's tiles (standardised by themselves, as the authors'
                             code standardises each domain): A = (Cs + I)^(-1/2) (Ct + I)^(1/2), the paper's regularisation of 1.
                             The classifier is fitted again, same recipe, on the aligned teaching tiles; the new lab's tiles are
                             left as they are.
  T3A                        Iwasawa and Matsuo 2021, as in the authors' code. The pooled classifier's two weight vectors (+w/2 and
                             -w/2) start the support sets; every tile of the new lab joins the set of the class the classifier gives
                             it; the M supports of lowest prediction entropy are kept per class; a tile is scored by its inner
                             product with the difference of the two class centroids (normalised sums of normalised supports). All
                             tiles are seen before any is scored. The paper picks M among 1, 5, 20, 50, 100 and no filter on
                             held-out data of the training domains; here three of them are shown: 20, 100 and no filter (which
                             keeps every support).
  Tent                       Wang et al. 2021. On the new lab's tiles standardised by themselves, a scale and a shift per feature
                             (start: 1 and 0) are updated to lower the entropy of the pooled classifier's predictions: Adam,
                             learning rate 0.001, batches of 128 tiles (the paper's settings for every dataset but ImageNet), one
                             pass. Two rows, both schemes of the paper: online, a batch is scored before the update it causes (its
                             default); offline, every tile is scored again after the pass (what the paper uses when it compares
                             with methods that see all the data first, as every other row here does). The paper re-estimates the
                             statistics on every batch; here they are taken once over all the new lab's tiles.
  SHOT                       Liang, Hu and Feng 2020. The classifier is kept; a linear layer in front of it (start: identity) is
                             trained on the new lab's tiles (standardised by themselves) for 15 passes: entropy of the predictions
                             minus entropy of their batch mean, plus 0.3 times cross-entropy to pseudo-labels from the paper's
                             centroid procedure, renewed every pass. SGD, momentum 0.9, weight decay 0.001, batches of 64, learning
                             rate 0.01 falling as (1 + 10 p)^(-0.75): the paper's settings for its object-recognition experiments;
                             Nesterov momentum and the 1e-5 inside the logarithms are from the authors' code.
  DANN                       Ganin et al. 2016. One hidden layer (256 units, ReLU) on the tiles, a label output and a domain
                             classifier (256 units, ReLU) behind a gradient-reversal layer. Teaching tiles: those the pooled model
                             kept in its last round, drawn by the pooled model's weights; the new lab's tiles drawn evenly; both
                             standardised over the teaching tiles. Batches of 64 + 64, 20 passes over the kept teaching tiles; SGD,
                             momentum 0.9, learning rate 0.01 / (1 + 10 p)^0.75 and reversal strength 2 / (1 + exp(-10 p)) - 1,
                             the schedules of the paper's image experiments. The reversal strength scales only the gradient that
                             reaches the hidden layer; the domain classifier itself learns at full strength, as in the paper.

Tent, SHOT and DANN were built to adapt a whole network. Here, as for the study's own method, only what comes after the frozen
encoder can change: that is the comparison made, and it says nothing about these methods with the encoder set free.

Where a method has random parts (order of batches, first weights) the seed is fixed (0). Pools, thinned pools and the drawings of
ten known non-cancer pictures are drawn exactly as in ablation.py, with the same generator, so every row here can be set beside
the rows of ablation.json (combination, frozen method, version 2). The scores are AUROC on the pool's other pictures.

Added after the run above had been read (21 December; writes uda_baselines_extra.json, the first file is not touched). SHOT as set
above fell far below the pooled model it starts from (mean 0.806 against 0.913) and turned the ranking over in one collection. Its
paper gives two learning rates: 0.01 for layers that start untrained and a tenth of that for the pre-trained network. The layer
used here starts as the identity, which is closer to the second case, so SHOT is run again with 0.001 and everything else as
before. This row was chosen with the first result in view and in the method's favour; both rows are reported.
"""
from __future__ import annotations

import json
import math
import os
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from ablation import pooled as pooled_model  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import OUT  # noqa: E402
from prevalence import collections, draw  # noqa: E402

warnings.filterwarnings("ignore")
T3A_M = (20, 100, None)
ROWS = ("pooled model", "test-time normalisation", "CORAL") + tuple(f"T3A, {'no filter' if m is None else f'M = {m}'}" for m in T3A_M) + ("Tent, online", "Tent, offline", "SHOT", "DANN")
SEED = 0


def torch_():
    import torch
    torch.set_num_threads(1)
    return torch


def top(z: np.ndarray, bags: list[np.ndarray]) -> np.ndarray:
    """Tile scores (in the order of the bags laid end to end) to picture scores: the mean of a picture's top 30% (as L.score_bags)."""
    out, i = [], 0
    for b in bags:
        s = np.sort(np.nan_to_num(z[i:i + len(b)]))
        i += len(b)
        out.append(s[-max(1, int(np.ceil(0.3 * len(s)))):].mean())
    return np.array(out)


def last_round(bags: list[np.ndarray], y: np.ndarray, w: np.ndarray, c: float = 0.01, rounds: int = 4, keep: float = 0.3):
    """leave_one_out.fit_select again, also returning the tiles, labels and weights of its last round."""
    owner = np.concatenate([[i] * len(b) for i, b in enumerate(bags)])
    x = np.concatenate(bags)
    ty = y[owner]
    tw = (w / np.array([len(b) for b in bags]))[owner]
    use = np.ones(len(x), bool)
    model = None
    for r in range(rounds):
        model = LogisticRegression(C=c, max_iter=2000).fit(x[use], ty[use], sample_weight=tw[use] / tw[use].sum() * use.sum())
        if r == rounds - 1:
            break
        z = model.decision_function(x)
        use = ty == 0
        for i in np.flatnonzero(y == 1):
            idx = np.flatnonzero(owner == i)
            k = max(1, int(np.ceil(keep * len(idx))))
            use[idx[np.argsort(z[idx])[-k:]]] = True
    return model, x[use], ty[use], tw[use]


def power(m: np.ndarray, p: float) -> np.ndarray:
    vals, vecs = np.linalg.eigh(m)
    return (vecs * np.maximum(vals, 1e-12) ** p) @ vecs.T


_source: dict = {}


def source(v: int, c: dict) -> dict:
    """What one view's teaching side needs, kept while its collection is being worked on."""
    teachers = {k: x for k, x in c.items() if k not in L.TEST_ONLY}
    key = (v, tuple(teachers))
    if key not in _source:
        model, stats = B.expert(v, "all teachers pooled", teachers, "frozen")
        cols = list(teachers.values())
        bags = [(b - stats[0]) / stats[1] for x in cols for b in x["bags"]]             # the arrays the pooled model was fitted on
        y = np.concatenate([x["y"] for x in cols])
        w = np.concatenate(L.bag_weights(cols))
        x_all = np.concatenate(bags).astype(np.float64)
        _source[key] = {"model": model, "stats": stats, "bags": bags, "y": y, "w": w, "whiten": power(np.cov(x_all, rowvar=False) + np.eye(x_all.shape[1]), -0.5)}
    return _source[key]


def coral(src: dict, own: list[np.ndarray]):
    """The pooled classifier fitted again on teaching tiles aligned to the new lab's covariance."""
    xt = np.concatenate(own).astype(np.float64)
    a = src["whiten"] @ power(np.cov(xt, rowvar=False) + np.eye(xt.shape[1]), 0.5)
    return L.fit_select([b.astype(np.float64) @ a for b in src["bags"]], src["y"], src["w"]), a


def entropy2(logit: np.ndarray) -> np.ndarray:
    p = 1.0 / (1.0 + np.exp(-np.clip(logit, -50, 50)))
    return -(p * np.log(p + 1e-12) + (1 - p) * np.log(1 - p + 1e-12))


def t3a(model, bags: list[np.ndarray], m: int | None) -> np.ndarray:
    w, b = model.coef_[0].astype(np.float64), float(model.intercept_[0])
    x = np.concatenate(bags).astype(np.float64)
    supports = np.concatenate([np.stack([-w / 2, w / 2]), x])
    logit = supports @ w + b
    label, ent = (logit > 0).astype(int), entropy2(logit)
    cents = []
    for k in (0, 1):
        idx = np.flatnonzero(label == k)
        if m is not None:
            idx = idx[np.argsort(ent[idx], kind="stable")[:m]]
        s = supports[idx]
        total = (s / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-12)).sum(0) if len(idx) else np.zeros(x.shape[1])
        cents.append(total / max(float(np.linalg.norm(total)), 1e-12))
    return x @ (cents[1] - cents[0])


def tent(model, bags: list[np.ndarray], lr: float = 1e-3, batch: int = 128) -> tuple[np.ndarray, np.ndarray]:
    """Tile scores online (each batch before the update it causes) and offline (every tile again after the pass)."""
    torch = torch_()
    gen = torch.Generator().manual_seed(SEED)
    x = torch.tensor(np.concatenate(bags), dtype=torch.float32)
    w, b = torch.tensor(model.coef_[0], dtype=torch.float32), float(model.intercept_[0])
    scale, shift = torch.ones(x.shape[1], requires_grad=True), torch.zeros(x.shape[1], requires_grad=True)
    opt = torch.optim.Adam([scale, shift], lr=lr, betas=(0.9, 0.999))
    out = torch.empty(len(x))
    order = torch.randperm(len(x), generator=gen)
    for i in range(0, len(x), batch):
        k = order[i:i + batch]
        logit = (x[k] * scale + shift) @ w + b
        out[k] = logit.detach()
        loss = -(torch.sigmoid(logit) * torch.nn.functional.logsigmoid(logit) + torch.sigmoid(-logit) * torch.nn.functional.logsigmoid(-logit)).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        after = (x * scale + shift) @ w + b
    return out.numpy().astype(np.float64), after.numpy().astype(np.float64)


def shot(model, bags: list[np.ndarray], epochs: int = 15, batch: int = 64, lr: float = 1e-2, beta: float = 0.3) -> np.ndarray:
    torch = torch_()
    torch.manual_seed(SEED)
    gen = torch.Generator().manual_seed(SEED)
    x = torch.tensor(np.concatenate(bags), dtype=torch.float32)
    n, d = x.shape
    w, b = torch.tensor(model.coef_[0], dtype=torch.float32), float(model.intercept_[0])
    layer = torch.nn.Linear(d, d)
    with torch.no_grad():
        layer.weight.copy_(torch.eye(d))
        layer.bias.zero_()
    opt = torch.optim.SGD(layer.parameters(), lr=lr, momentum=0.9, weight_decay=1e-3, nesterov=True)
    steps, step = max(1, epochs * math.ceil(n / batch)), 0
    for _ in range(epochs):
        with torch.no_grad():                                        # pseudo-labels: the paper's two rounds of nearest centroid (cosine)
            f = layer(x)
            p1 = torch.sigmoid(f @ w + b)
            fe = torch.cat([f, torch.ones(n, 1)], 1)
            fe = fe / fe.norm(dim=1, keepdim=True).clamp_min(1e-12)
            aff = torch.stack([1 - p1, p1], 1)
            for _round in range(2):
                cent = aff.T @ fe / (1e-8 + aff.sum(0)[:, None])
                pred = (fe @ (cent / cent.norm(dim=1, keepdim=True).clamp_min(1e-12)).T).argmax(1)
                aff = torch.eye(2)[pred]
            pseudo = pred.float()
        order = torch.randperm(n, generator=gen)
        for i in range(0, n, batch):
            k = order[i:i + batch]
            for group in opt.param_groups:
                group["lr"] = lr * (1 + 10 * step / steps) ** -0.75
            logit = layer(x[k]) @ w + b
            p1 = torch.sigmoid(logit)
            prob = torch.stack([1 - p1, p1], 1)
            ent = -(prob * torch.log(prob + 1e-5)).sum(1).mean()
            mean = prob.mean(0)
            div = -(mean * torch.log(mean + 1e-5)).sum()
            loss = ent - div + beta * torch.nn.functional.binary_cross_entropy_with_logits(logit, pseudo[k])
            opt.zero_grad()
            loss.backward()
            opt.step()
            step += 1
    with torch.no_grad():
        return (layer(x) @ w + b).numpy().astype(np.float64)


def dann(src: dict, bags: list[np.ndarray], epochs: int = 20, batch: int = 64, hidden: int = 256, lr: float = 1e-2, reverse: bool = True, tell: dict | None = None) -> np.ndarray:
    torch = torch_()
    torch.manual_seed(SEED)
    gen = torch.Generator().manual_seed(SEED)
    if "last" not in src:
        src["last"] = last_round(src["bags"], src["y"], src["w"])
    _, xs, ys, ws = src["last"]
    xs, ys = torch.tensor(xs, dtype=torch.float32), torch.tensor(ys, dtype=torch.float32)
    ws = torch.tensor(ws / ws.sum(), dtype=torch.float64)
    xt = torch.tensor(np.concatenate(bags), dtype=torch.float32)
    d = xs.shape[1]
    feat = torch.nn.Sequential(torch.nn.Linear(d, hidden), torch.nn.ReLU())
    label = torch.nn.Linear(hidden, 1)
    domain = torch.nn.Sequential(torch.nn.Linear(hidden, hidden), torch.nn.ReLU(), torch.nn.Linear(hidden, 1))
    opt = torch.optim.SGD([*feat.parameters(), *label.parameters(), *domain.parameters()], lr=lr, momentum=0.9)
    bce = torch.nn.functional.binary_cross_entropy_with_logits
    steps = epochs * math.ceil(len(xs) / batch)
    for step in range(steps):
        p = step / steps
        lam = (2.0 / (1.0 + math.exp(-10 * p)) - 1.0) if reverse else 0.0
        for group in opt.param_groups:
            group["lr"] = lr / (1 + 10 * p) ** 0.75
        ks = torch.multinomial(ws, batch, replacement=True, generator=gen)
        kt = torch.randint(len(xt), (batch,), generator=gen)
        hs, ht = feat(xs[ks]), feat(xt[kt])
        h = torch.cat([hs, ht])
        rev = -lam * h + ((1 + lam) * h).detach()                    # gradient reversal: the value of h, minus lam times its gradient
        loss = bce(label(hs).squeeze(1), ys[ks]) + bce(domain(rev).squeeze(1), torch.cat([torch.zeros(batch), torch.ones(batch)]))
        opt.zero_grad()
        loss.backward()
        opt.step()
    with torch.no_grad():
        if tell is not None:                                         # for the check: how well the label output separates the teaching tiles it was trained on
            tell["teaching_tiles_auroc"] = float(roc_auc_score(ys.numpy(), label(feat(xs)).squeeze(1).numpy(), sample_weight=ws.numpy()))
        return label(feat(xt)).squeeze(1).numpy().astype(np.float64)


def scores(vs: list[dict], tests: list[dict]) -> dict[str, np.ndarray]:
    """Every method's picture scores on one pool: per view, then the views' ranked scores averaged."""
    per: dict[str, list[np.ndarray]] = {k: [] for k in ROWS[1:]}
    for v, (c, t) in enumerate(zip(vs, tests)):
        src = source(v, c)
        mean, spread = src["stats"]
        std = [((bag - mean) / spread).astype(np.float64) for bag in t["bags"]]          # by the teaching tiles' statistics
        own = [bag.astype(np.float64) for bag in L.standardise([t], t, own=True)[1]]     # by the new lab's own
        per["test-time normalisation"].append(P.ranks(L.score_bags(src["model"], own, "top")))
        per["CORAL"].append(P.ranks(L.score_bags(coral(src, own)[0], own, "top")))
        for m, name in zip(T3A_M, ROWS[3:6]):
            per[name].append(P.ranks(top(t3a(src["model"], std, m), std)))
        online, offline = tent(src["model"], own)
        per["Tent, online"].append(P.ranks(top(online, own)))
        per["Tent, offline"].append(P.ranks(top(offline, own)))
        per["SHOT"].append(P.ranks(top(shot(src["model"], own), own)))
        per["DANN"].append(P.ranks(top(dann(src, std), std)))
    out = {"pooled model": pooled_model(vs, tests, False)}
    out.update({k: np.mean(z, axis=0) for k, z in per.items()})
    return out


EXTRA_ROWS = ("pooled model", "SHOT, learning rate 0.001")


def scores_extra(vs: list[dict], tests: list[dict]) -> dict[str, np.ndarray]:
    """The row added after the first run: SHOT with the paper's learning rate for a pre-trained network."""
    per = []
    for v, (c, t) in enumerate(zip(vs, tests)):
        own = [bag.astype(np.float64) for bag in L.standardise([t], t, own=True)[1]]
        per.append(P.ranks(top(shot(source(v, c)["model"], own, lr=1e-3), own)))
    return {"pooled model": pooled_model(vs, tests, False), "SHOT, learning rate 0.001": np.mean(per, axis=0)}


def pool(vs: list[dict], tests: list[dict], normal_sets: int, rng: np.random.Generator, extra: bool = False) -> dict[str, list[float]]:
    """As ablation.pool: the same drawings of ten known non-cancer pictures; AUROC on the pool's other pictures."""
    y = tests[0]["y"]
    fixed = scores_extra(vs, tests) if extra else scores(vs, tests)
    out: dict[str, list[float]] = {k: [] for k in fixed}
    neg = np.flatnonzero(y == 0)
    for _ in range(normal_sets):
        known = rng.choice(neg, size=10, replace=False)
        rest = np.setdiff1d(np.arange(len(y)), known)
        if len(np.unique(y[rest])) < 2:
            continue
        for k, z in fixed.items():
            out[k].append(float(roc_auc_score(y[rest], z[rest])))
    return out


def show(title: str, cells: dict[str, dict[str, float]], rows: tuple[str, ...] = ROWS) -> dict[str, float]:
    print(f"\n{title}")
    short = ("pooled", "test norm", "CORAL", "T3A 20", "T3A 100", "T3A all", "Tent on", "Tent off", "SHOT", "DANN") if rows == ROWS else ("pooled", "SHOT 0.001")
    print(f"   {'':40s}" + "".join(f"{s:>11s}" for s in short))
    for name, row in cells.items():
        print(f"   {name[:40]:40s}" + "".join(f"{row[k]:11.3f}" for k in rows))
    mean = {k: float(np.mean([row[k] for row in cells.values()])) for k in rows}
    print(f"   {'mean over the collections':40s}" + "".join(f"{mean[k]:11.3f}" for k in rows))
    return {k: round(v, 4) for k, v in mean.items()}


def check() -> int:
    """Identity checks of the code on one collection. No label of the new lab is read; no AUROC of a new lab is computed."""
    name = "cptac"
    vs, tests, _ = collections()[name]
    v, c, t = 0, vs[0], tests[0]
    src = source(v, c)
    own = [bag.astype(np.float64) for bag in L.standardise([t], t, own=True)[1]]
    std = [((bag - src["stats"][0]) / src["stats"][1]).astype(np.float64) for bag in t["bags"]]
    x_own = np.concatenate(own)
    base = src["model"].decision_function(x_own)
    ok = []

    import time
    clock = [time.time()]

    def say(what: str, passed: bool, detail: str) -> None:
        ok.append(passed)
        print(f"   {'ok ' if passed else 'NOT OK'}  {what}: {detail}  [{time.time() - clock[0]:.1f} s]", flush=True)
        clock[0] = time.time()

    print(f"checks on one view of {name} (no label of {name} is read):")
    again = last_round(src["bags"], src["y"], src["w"])[0]
    say("the copy of fit_select gives the pooled model", bool(np.allclose(again.coef_, src["model"].coef_, atol=1e-9)), f"largest difference of a weight {np.abs(again.coef_ - src['model'].coef_).max():.2e}")
    _, a = coral(src, own)
    cs, ct = np.cov(np.concatenate(src["bags"]).astype(np.float64), rowvar=False), np.cov(x_own, rowvar=False)
    before, after = float(np.linalg.norm(cs - ct)), float(np.linalg.norm(a.T @ cs @ a - ct))
    say("CORAL moves the teaching covariance towards the new lab's", after < before, f"distance {before:.1f} before, {after:.1f} after")
    z, z_after = tent(src["model"], own, lr=0.0)
    say("Tent with learning rate 0 is the pooled model on the new lab's own standardisation, online and offline", bool(np.allclose(z, base, atol=1e-3) and np.allclose(z_after, base, atol=1e-3)),
        f"largest difference {max(np.abs(z - base).max(), np.abs(z_after - base).max()):.2e}")
    z, z_after = tent(src["model"], own)
    say("Tent's pass changes the scores, and both schemes still rank the pictures in the pooled model's direction", bool(np.abs(z_after - base).max() > 1e-6 and spearmanr(top(z, own), top(base, own))[0] > 0 and spearmanr(top(z_after, own), top(base, own))[0] > 0),
        f"largest change of a tile score {np.abs(z_after - base).max():.3f}; rank correlations with the unadapted scores {spearmanr(top(z, own), top(base, own))[0]:+.2f} online, {spearmanr(top(z_after, own), top(base, own))[0]:+.2f} offline")
    z = shot(src["model"], own, epochs=0)
    say("SHOT with no pass is the same", bool(np.allclose(z, base, atol=1e-3)), f"largest difference {np.abs(z - base).max():.2e}")
    plain = L.score_bags(src["model"], std, "top")
    for m in T3A_M:
        rho = float(spearmanr(top(t3a(src["model"], std, m), std), plain)[0])
        say(f"T3A (M = {m}) ranks the pictures in the pooled model's direction", rho > 0, f"rank correlation with the pooled model {rho:+.2f}")
    for reverse in (False, True):
        tell: dict = {}
        z = top(dann(src, std, reverse=reverse, tell=tell), std)
        rho = float(spearmanr(z, plain)[0])
        say(f"DANN {'with' if reverse else 'without'} gradient reversal learns the teaching tiles", tell["teaching_tiles_auroc"] > 0.9 and rho > 0,
            f"AUROC on its own teaching tiles {tell['teaching_tiles_auroc']:.3f}; rank correlation with the pooled model on the new lab {rho:+.2f}")
    print("all checks passed" if all(ok) else "SOME CHECKS FAILED")
    return 0 if all(ok) else 1


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        return check()
    extra = "extra" in sys.argv[1:]
    rows = EXTRA_ROWS if extra else ROWS
    natural: dict[str, dict[str, float]] = {}
    tenth: dict[str, dict[str, float]] = {}
    saved = OUT / ("uda_baselines_extra.json" if extra else "uda_baselines.json")
    if "resume" in sys.argv[1:] and saved.exists():                   # a run that was cut short: the collections it finished are kept (each has its own generator)
        before = json.loads(saved.read_text())
        natural, tenth = before["as_it_is"], before["cancer_a_tenth"]
    for name, (vs, tests, _) in collections().items():
        if name in natural:
            continue
        y = tests[0]["y"]
        rng = np.random.default_rng(1)
        natural[name] = {k: round(float(np.mean(v)), 4) for k, v in pool(vs, tests, 5, rng, extra).items()}
        acc: dict[str, list[float]] = {k: [] for k in rows}
        for _ in range(5):
            idx = draw(tests[0], 0.10, rng)
            if idx is None:
                break
            keep = np.zeros(len(y), bool)
            keep[idx] = True
            for k, v in pool(vs, [B.pick(t, keep) for t in tests], 2, rng, extra).items():
                acc[k] += v
        if acc[rows[0]]:
            tenth[name] = {k: round(float(np.mean(v)), 4) for k, v in acc.items()}
        _source.clear()
        print(f"done: {name}", flush=True)
        saved.write_text(json.dumps({"as_it_is": natural, "cancer_a_tenth": tenth}, indent=1))
    out = {"as_it_is": natural, "mean_as_it_is": show("Every collection as it is", natural, rows),
           "cancer_a_tenth": tenth, "mean_cancer_a_tenth": show("Cancer thinned to a tenth of each collection", tenth, rows)}
    saved.write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
