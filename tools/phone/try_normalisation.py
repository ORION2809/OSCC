"""Would fixing colour/brightness (and cropping the eyepiece circle) before the model restore its answers?

Runs the phone's int8 model on the Mac with the app's resizing, on the altered copies of 15 test images:
  as-is            what the app does today
  normalised       each colour channel's mean and spread matched to the training scans (Reinhard-style, RGB)
  crop+normalised  for round-field photos: cut the largest 4:3 rectangle out of the lit circle first
and counts how often the answer equals the answer on the unaltered image, and how often it is right.
"""
from collections import defaultdict
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
import torch.nn.functional as F
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import APP_ASSET, PHONE_MODEL_DIR, QUALITY_SETS as Q  # noqa: E402

MODEL = PHONE_MODEL_DIR / "oralpath_run_b_int8.onnx"
if not MODEL.exists():
    MODEL = APP_ASSET            # the model the app ships (./gradlew assembleModel puts it there)
KEYS = ["normal", "osmf", "wdoscc", "mdoscc", "pdoscc"]
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)
so = ort.SessionOptions()
so.intra_op_num_threads = 8
sess = ort.InferenceSession(str(MODEL), so, providers=["CPUExecutionProvider"])


def lit_mask(a):
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) >= 25


def channel_stats(a):
    m = lit_mask(a)
    px = a[m] if m.sum() > 100 else a.reshape(-1, 3)
    return px.mean(axis=0), px.std(axis=0) + 1e-3


# Reference colour statistics: the 70 unaltered training-style scans.
ref = np.array([np.concatenate(channel_stats(np.asarray(Image.open(p).convert("RGB").resize((256, 192)), dtype=np.float32)))
                for p in sorted(Q.glob("eval_*.png"))])
REF_MEAN, REF_STD = ref[:, :3].mean(axis=0), ref[:, 3:].mean(axis=0)
print("reference mean RGB", REF_MEAN.round(1), "std", REF_STD.round(1), flush=True)


def normalise(img):
    a = np.asarray(img, dtype=np.float32)
    mean, std = channel_stats(a)
    out = (a - mean) / std * REF_STD + REF_MEAN
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def crop_circle(img):
    a = np.asarray(img, dtype=np.float32)
    m = lit_mask(a)
    if m.mean() > 0.85:
        return img
    ys, xs = np.where(m)
    d = min(xs.max() - xs.min(), ys.max() - ys.min())
    cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
    w, h = 0.8 * d, 0.6 * d                      # largest 4:3 rectangle inside a circle of diameter d
    return img.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))


def predict(img):
    if img.height > img.width:
        img = img.rotate(-90, expand=True)
    while img.width // 2 >= 224 and img.height // 2 >= 224:
        img = img.reduce(2)
    x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0)
    x = F.interpolate(x, size=(224, 224), mode="bilinear", align_corners=False, antialias=False).numpy()
    p = sess.run(None, {"pixel_values": ((x - MEAN) / STD).astype(np.float32)})[0][0]
    return KEYS[int(p.argmax())], float(p.max())


rows = defaultdict(lambda: defaultdict(list))
base_pred = {}
for p in sorted(Q.glob("var_*")):
    _, variant, cls, stem = p.stem.split("_", 3)
    base = Q / f"eval_{cls}_{stem}.png"
    if base not in base_pred:
        b = Image.open(base).convert("RGB")
        base_pred[base] = (predict(b)[0], predict(normalise(b))[0])
    img = Image.open(p).convert("RGB")
    for mode, im in (("as-is", img), ("normalised", normalise(img)), ("crop+normalised", normalise(crop_circle(img)))):
        lab, conf = predict(im)
        rows[variant][mode].append((lab == base_pred[base][0], lab == cls, conf))

# Does normalising hurt good scans?  (79 phone-test originals are the eval_ files here: 70)
agree = right_raw = right_norm = 0
for p in sorted(Q.glob("eval_*.png")):
    cls = p.stem.split("_")[1]
    b = Image.open(p).convert("RGB")
    a, n = predict(b)[0], predict(normalise(b))[0]
    agree += a == n; right_raw += a == cls; right_norm += n == cls
print(f"good scans (70): as-is right {right_raw}, normalised right {right_norm}, same answer {agree}", flush=True)

print(f"{'change':15s} | {'as-is':>21s} | {'normalised':>21s} | {'crop+normalised':>21s}      (same answer as unaltered / exact right, of 15)")
for v in ("warm", "dark", "washedout", "eyepiece", "eyepiecesmall", "zoom2x", "rot180", "mirror", "blurstrong", "lowres"):
    cells = []
    for mode in ("as-is", "normalised", "crop+normalised"):
        r = rows[v][mode]
        cells.append(f"same {sum(x[0] for x in r):2d}  right {sum(x[1] for x in r):2d}")
    print(f"{v:15s} | {cells[0]:>21s} | {cells[1]:>21s} | {cells[2]:>21s}")
print("NORMALISATION_TEST_DONE")
