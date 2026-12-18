"""Measure the physical scale of a histology image from the image itself, using cell nuclei as a ruler.

Camera-on-microscope datasets rarely record microns per pixel. Nuclei are dark blobs of a known rough size,
so the blob scale at which the haematoxylin channel responds most strongly gives the nuclear diameter in
pixels. Scale-normalised determinant-of-Hessian is used (it responds to blobs and ignores ridges and edges),
computed on an image pyramid so that large nuclei cost no more than small ones.
"""
from __future__ import annotations

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

# Ruifrok & Johnston stain vectors (haematoxylin, eosin, residual), rows normalised.
_M = np.array([[0.650, 0.704, 0.286], [0.072, 0.990, 0.105], [0.268, 0.570, 0.776]], dtype=np.float64)
_M /= np.linalg.norm(_M, axis=1, keepdims=True)
_M_INV = np.linalg.inv(_M)

SIGMAS = 1.2 * 2.0 ** (np.arange(0, 29) / 4.0)          # 1.2 ... 154 px, four steps per octave


def haematoxylin(rgb: np.ndarray) -> np.ndarray:
    od = -np.log10((rgb.astype(np.float64) + 1.0) / 256.0)
    h = (od.reshape(-1, 3) @ _M_INV)[:, 0].reshape(rgb.shape[:2])
    return np.clip(h, 0, None).astype(np.float32)


def darkness(rgb: np.ndarray) -> np.ndarray:
    """Total optical density: a stain-agnostic alternative to the haematoxylin channel."""
    return (-np.log10((rgb.astype(np.float64) + 1.0) / 256.0)).sum(axis=2).astype(np.float32)


def _shrink(img: np.ndarray, f: int) -> np.ndarray:
    if f == 1:
        return img
    h, w = (img.shape[0] // f) * f, (img.shape[1] // f) * f
    return img[:h, :w].reshape(h // f, f, w // f, f).mean(axis=(1, 3))


def blob_signature(channel: np.ndarray, sigmas: np.ndarray = SIGMAS) -> np.ndarray:
    """Strength of bright blobs in `channel` at each scale (scale-normalised determinant of Hessian)."""
    out = np.zeros(len(sigmas))
    for i, s in enumerate(sigmas):
        f = 2 ** max(0, int(np.floor(np.log2(s / 2.0))))
        img = _shrink(channel, f)
        if min(img.shape) < 24:
            break
        sp = s / f
        lxx = ndi.gaussian_filter(img, sp, order=(0, 2))
        lyy = ndi.gaussian_filter(img, sp, order=(2, 0))
        lxy = ndi.gaussian_filter(img, sp, order=(1, 1))
        doh = (sp ** 4) * (lxx * lyy - lxy ** 2)
        doh[(lxx + lyy) > 0] = 0                           # keep bright blobs only (dark nuclei are bright in OD)
        peaks = doh[(doh == ndi.maximum_filter(doh, size=5)) & (doh > 0)]
        if peaks.size:
            k = max(5, peaks.size // 20)                    # the strongest 5% of blob centres at this scale
            out[i] = np.sort(peaks)[-k:].mean()
    return out


def nuclear_diameter(rgb: np.ndarray, channel: str = "h", max_side: int = 2048) -> dict:
    """Characteristic nuclear diameter in pixels of the image as given."""
    f = 1.0
    if max(rgb.shape[:2]) > max_side:
        f = max(rgb.shape[:2]) / max_side
        rgb = np.asarray(Image.fromarray(rgb).resize((round(rgb.shape[1] / f), round(rgb.shape[0] / f)), Image.BILINEAR))
    ch = haematoxylin(rgb) if channel == "h" else darkness(rgb)
    sig = blob_signature(ch)
    logs = np.log(SIGMAS)
    best = int(np.argmax(sig))
    lo, hi = max(0, best - 1), min(len(sig) - 1, best + 1)        # refine the peak with its neighbours
    w = sig[lo:hi + 1]
    sigma = float(np.exp((w * logs[lo:hi + 1]).sum() / w.sum())) if w.sum() > 0 else float("nan")
    return {"diameter_px": 2 * np.sqrt(2) * sigma * f, "sigma": sigma * f, "signature": sig}


def load_rgb(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))
