"""A self-teaching step that does not break when cancer is rare in the new lab (candidate replacement for portable.adapt).

The frozen adaptation fits a two-group mixture to the combined scores and lets the pictures it is surest about teach a
classifier on the new lab's own features. prevalence.py shows what that costs when cancer is a tenth or less of the lab's
pictures: there is no cancer group for the mixture to find, a fallback takes the top and bottom tenth instead, a classifier
is trained on a handful of pictures, and the result falls far below the experts' plain combination (CPTAC 0.995 to 0.83).

The candidates here use what a new lab hands over anyway, its ten known non-cancer pictures:
  anchored_sure   the non-cancer group is not fitted but fixed: its centre and spread are those of the known non-cancer
                  pictures (with the allowance a sample of ten needs, a Student-t with nine degrees of freedom); only the
                  cancer group's share, centre and spread are fitted. A picture is surely cancer if its probability of
                  belonging to that group is 0.9 or more, surely not if 0.1 or less. No fallback.
  safe_adapt      the frozen adaptation with anchored_sure in place of the mixture; the known non-cancer pictures teach
                  "not cancer"; if fewer than `least` pictures are surely cancer the step is skipped (hard) or the new
                  classifier's say shrinks with the number of surely-cancer pictures (soft).
  smooth          no classifier at all: every picture's combined score is averaged with those of the pictures most like
                  it in the new lab's own features (label spreading on a nearest-neighbour graph).
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, t as student_t
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from portable import ranks


def anchored_sure(score: np.ndarray, normals: np.ndarray, conf: float = 0.9, iters: int = 300) -> np.ndarray:
    """1 = surely cancer, 0 = surely not, -1 = neither; the non-cancer group is fixed by the known non-cancer pictures."""
    s = np.asarray(score, dtype=float)
    n = len(normals)
    z = (s - s[normals].mean()) / (s[normals].std(ddof=1) + 1e-9)
    null = student_t.pdf(z / np.sqrt(1 + 1 / n), df=n - 1) / np.sqrt(1 + 1 / n)       # where a new non-cancer picture is expected, given n seen
    share, centre, spread = 0.1, max(3.0, float(np.quantile(z, 0.9))), 1.0
    r = np.zeros(len(z))
    for _ in range(iters):
        p1 = share * norm.pdf(z, centre, spread)
        r = p1 / ((1 - share) * null + p1 + 1e-300)
        r[z < 0] = 0.0                                                # the cancer group lies above the non-cancer centre
        if r.sum() < 1e-6:
            break
        new = (float(np.clip(r.mean(), 1e-4, 0.999)), max(float((r * z).sum() / r.sum()), 1.0), 0.0)
        new = (new[0], new[1], max(float(np.sqrt((r * (z - new[1]) ** 2).sum() / r.sum())), 0.5))
        if max(abs(new[0] - share), abs(new[1] - centre), abs(new[2] - spread)) < 1e-6:
            share, centre, spread = new
            break
        share, centre, spread = new
    return np.where(r >= conf, 1, np.where(r <= 1 - conf, 0, -1))


def crossfit(x: np.ndarray, pseudo: np.ndarray, groups: np.ndarray, prev: np.ndarray, c: float = 0.01) -> np.ndarray:
    new = np.zeros(len(prev))
    for tr, te in GroupKFold(n_splits=min(5, len(np.unique(groups)))).split(x, pseudo, groups):
        k = tr[pseudo[tr] >= 0]
        if len(np.unique(pseudo[k])) < 2:
            new[te] = prev[te]
            continue
        new[te] = LogisticRegression(C=c, max_iter=2000, class_weight="balanced").fit(x[k], pseudo[k]).decision_function(x[te])
    return new


def own_matrix(bags: list[np.ndarray]) -> np.ndarray:
    x = np.stack([b.mean(0) for b in bags])
    return (x - x.mean(0)) / (x.std(0) + 1e-6)


def safe_adapt(bags: list[np.ndarray], score: np.ndarray, groups: np.ndarray, normals: np.ndarray, rounds: int = 2, least: int = 15, soft: float = 0.0,
               notes: dict | None = None) -> np.ndarray:
    """bags: the new lab's own features per picture (as portable.adapt takes them). normals: positions of the known non-cancer pictures.
    notes, if given, is filled with what each round did (how many pictures were surely cancer and surely not, the classifier's say)."""
    x = own_matrix(bags)
    cur = ranks(score)
    for _ in range(rounds):
        pseudo = anchored_sure(cur, normals)
        pseudo[normals] = 0
        n_pos = int((pseudo == 1).sum())
        if notes is not None:
            notes.setdefault("surely_cancer", []).append(n_pos)
            notes.setdefault("surely_not", []).append(int((pseudo == 0).sum()))
        if soft <= 0 and (n_pos < least or (pseudo == 0).sum() < least):
            break
        if n_pos < 3:
            break
        w = 0.5 if soft <= 0 else 0.5 * n_pos / (n_pos + soft)
        if notes is not None:
            notes.setdefault("weight", []).append(round(float(w), 3))
        cur = w * ranks(crossfit(x, pseudo, groups, cur)) + (1 - w) * ranks(cur)
    return cur


def smooth(bags: list[np.ndarray], score: np.ndarray, k: int = 10, alpha: float = 0.8) -> np.ndarray:
    """Label spreading (Zhou et al. 2004) of the ranked score over the k-nearest-neighbour graph of the lab's own features."""
    x = own_matrix(bags)
    x = x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-9)
    sim = x @ x.T
    np.fill_diagonal(sim, -np.inf)
    n = len(sim)
    k = min(k, n - 1)
    nearest = np.argpartition(-sim, k, axis=1)[:, :k]
    w = np.zeros((n, n))
    rows = np.repeat(np.arange(n), k)
    w[rows, nearest.ravel()] = np.clip(sim[rows, nearest.ravel()], 0, None)
    w = np.maximum(w, w.T)
    d = w.sum(1) + 1e-9
    s_norm = w / np.sqrt(d[:, None] * d[None, :])
    return np.linalg.solve(np.eye(n) - alpha * s_norm, (1 - alpha) * ranks(score))


def judges_adapt(bags: list[np.ndarray], t_score: np.ndarray, m_score: np.ndarray, groups: np.ndarray, normals: np.ndarray, soft: float = 25.0) -> np.ndarray:
    """benign_aware.two_judges with both judges' sure pictures anchored on the known non-cancer pictures and the soft weight.
    t_score: the first judge (tumour or normal tissue); m_score: the second judge (carcinoma or not)."""
    x = own_matrix(bags)
    t_score, m_score = ranks(t_score), ranks(m_score)
    s_t, s_m = anchored_sure(t_score, normals), anchored_sure(m_score, normals)
    pseudo = np.full(len(t_score), -1)
    pseudo[(s_t == 0) | (s_m == 0)] = 0
    pseudo[(s_t == 1) & (s_m == 1)] = 1
    pseudo[(s_t == 0) & (s_m == 1)] = -1
    pseudo[normals] = 0
    cur = ranks(np.minimum(t_score, m_score))
    for step in range(2):
        n_pos = int((pseudo == 1).sum())
        if n_pos < 3:
            break
        w = 0.5 * n_pos / (n_pos + soft)
        cur = w * ranks(crossfit(x, pseudo, groups, cur)) + (1 - w) * ranks(cur)
        if step == 0:
            pseudo = anchored_sure(cur, normals)
            pseudo[normals] = 0
    return cur
