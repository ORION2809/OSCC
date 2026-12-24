"""The steadier form of the two judges, chosen on 24 December 2026 (paper/analysis/PLAN_24DEC.md, R39), for a new laboratory.

What the laboratory hands over: its images, and ten of them known to be non-neoplastic. No carcinoma label.
Three changes against benign_aware.two_judges:
  1. the mixture that decides which images teach is anchored on the ten known images (adapt2.anchored_sure), and the new classifier's say
     shrinks with the number of images that surely are carcinoma (adapt2.safe_adapt, soft weight 25), so that it holds when carcinoma is rare;
  2. the self-taught classifier's score and the previous score are averaged as they are (standardized), not as ranks, which keeps the gap
     between the groups;
  3. the threshold is the mean plus 1.2816 SD of the ten known images or, where the point at which a two-group mixture of the scores is even
     lies higher, the middle between the two.
Development only (Gdansk, SinaiU-OMP, COBRA): steadier between draws of the ten images and far better with 5 to 10% carcinoma; no fewer false alarms
on benign tumors than two_judges.
"""
from __future__ import annotations

import numpy as np
from sklearn.mixture import GaussianMixture

import adapt2 as A
import portable as P

SOFT = 25.0


def z(v: np.ndarray) -> np.ndarray:
    return (v - v.mean()) / (v.std() + 1e-9)


def compact(x: np.ndarray) -> np.ndarray:
    """The images' own features, standardized, turned into at most n columns with the same inner products: a ridge logistic model on them is the same."""
    x = (x - x.mean(0)) / (x.std(0) + 1e-6)
    w, u = np.linalg.eigh(x @ x.T)
    k = w > 1e-8 * w.max()
    return u[:, k] * np.sqrt(w[k])


def _mix(x, pseudo, groups, cur):
    n = int((pseudo == 1).sum())
    if n < 3:
        return None
    w = 0.5 * n / (n + SOFT)
    return w * z(A.crossfit(x, pseudo, groups, cur)) + (1 - w) * z(cur)


def score(own: np.ndarray, ensemble: np.ndarray, judge: np.ndarray | None, groups: np.ndarray, known: np.ndarray) -> np.ndarray:
    """own: images x features (every view's mean feature side by side). ensemble: the experts' combination. judge: the benign-aware
    classifier's score (None: carcinoma against normal tissue only). known: positions of the ten known non-neoplastic images."""
    x, cur = compact(np.asarray(own, dtype=float)), z(P.ranks(ensemble))
    for _ in range(2):
        ps = A.anchored_sure(cur, known)
        ps[known] = 0
        new = _mix(x, ps, groups, cur)
        if new is None:
            break
        cur = new
    if judge is None:
        return cur
    a, m = P.ranks(cur), P.ranks(judge)
    s_t, s_m = A.anchored_sure(a, known), A.anchored_sure(m, known)
    ps = np.full(len(a), -1)
    ps[(s_t == 0) | (s_m == 0)] = 0
    ps[(s_t == 1) & (s_m == 1)] = 1
    ps[(s_t == 0) & (s_m == 1)] = -1
    ps[known] = 0
    cur = P.ranks(np.minimum(a, m))
    for step in range(2):
        new = _mix(x, ps, groups, cur)
        if new is None:
            break
        cur = new
        if step == 0:
            ps = A.anchored_sure(cur, known)
            ps[known] = 0
    return cur


def even_point(s: np.ndarray) -> float:
    gm = GaussianMixture(2, random_state=0).fit(s.reshape(-1, 1))
    means = gm.means_.ravel()
    hi = int(np.argmax(means))
    p = gm.predict_proba(s.reshape(-1, 1))[:, hi]
    c = s[(p >= 0.5) & (s > means[1 - hi])]
    return float(c.min()) - 1e-9 if len(c) else float("inf")


def reference_threshold(s: np.ndarray, known: np.ndarray) -> float:
    return float(s[known].mean() + 1.2816 * s[known].std(ddof=1))


def threshold(s: np.ndarray, known: np.ndarray) -> float:
    ref, even = reference_threshold(s, known), even_point(s)
    return ref if ref >= even or not np.isfinite(even) else (ref + even) / 2
