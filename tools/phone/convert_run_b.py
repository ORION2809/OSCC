"""Convert OralPath Stage 2 Run B to ONNX for the Android app.

Inputs:
  trained_models/stage2_run_b: head.pt, the fine-tuned UNI layers, metadata.json, load_run_b.py (in git)
  work/uni_b55a5ec6: stock UNI at the revision Run B trained on (run fetch_uni.py first)
Outputs, in work/phone_model: oralpath_run_b_fp32.onnx, oralpath_run_b_int8.onnx, conversion_report.json
The checks at the end use the nine sample images in releases/v1.0/sample-images.

  python tools/phone/convert_run_b.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import PHONE_MODEL_DIR as OUT, REPO, RUN_B as LAYERS, SAMPLE_IMAGES as SAMPLES, UNI  # noqa: E402

if not (UNI / "pytorch_model.bin").exists():
    raise SystemExit(f"Stock UNI not found in {UNI}. Run: python tools/phone/fetch_uni.py")
OUT.mkdir(parents=True, exist_ok=True)

# The training code loads UNI with AutoModel.from_pretrained("mahmoodlab/UNI"); point that at the local copy.
import transformers  # noqa: E402

_orig = transformers.AutoModel.from_pretrained
transformers.AutoModel.from_pretrained = lambda name, *a, **k: _orig(str(UNI) if str(name).lower() == "mahmoodlab/uni" else name, *a, **k)

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "trained_models" / "stage2_run_b"))
from load_run_b import build_model, predict  # noqa: E402

torch.set_num_threads(8)
model, meta, cfg = build_model(LAYERS, "cpu")
names = meta["class_names"]
keys = ["normal", "osmf", "wdoscc", "mdoscc", "pdoscc"]

# 1. Same answer as on Lightning for the image tested there.
ref_img = SAMPLES / "orchid_mdoscc_o-3-00-19-040.png"
lightning = {"normal": 0.05496392771601677, "osmf": 0.011369227431714535, "wdoscc": 0.28744301199913025,
             "mdoscc": 0.30126526951789856, "pdoscc": 0.3449585735797882}
local = predict(model, meta, cfg, ref_img, "cpu")["class_probabilities"]
max_diff = max(abs(local[k] - lightning[k]) for k in keys)
print(f"[CHECK] Mac vs Lightning on {ref_img.name}: max prob diff {max_diff:.2e}", flush=True)
if max_diff > 1e-3:
    raise SystemExit("Rebuilt model does not match the Lightning result; stopping.")


class Probs(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, pixel_values):
        return torch.softmax(self.m(pixel_values), dim=1)


wrapped = Probs(model).eval()
fp32 = OUT / "oralpath_run_b_fp32.onnx"
dummy = torch.randn(1, 3, 224, 224)
t = time.time()
try:
    torch.onnx.export(wrapped, (dummy,), str(fp32), input_names=["pixel_values"], output_names=["probs"],
                      opset_version=18, dynamo=True, external_data=False)
    how = "dynamo"
except Exception as exc:
    print("[EXPORT] dynamo failed, using TorchScript exporter:", repr(exc)[:300], flush=True)
    torch.onnx.export(wrapped, (dummy,), str(fp32), input_names=["pixel_values"], output_names=["probs"],
                      opset_version=17, dynamo=False)
    how = "torchscript"
print(f"[EXPORT] {how}: {time.time() - t:.0f}s, {fp32.stat().st_size / 1e6:.0f} MB", flush=True)

from onnxruntime.quantization import QuantType, quantize_dynamic  # noqa: E402

int8 = OUT / "oralpath_run_b_int8.onnx"
t = time.time()
quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8, per_channel=True)
print(f"[QUANT] int8: {time.time() - t:.0f}s, {int8.stat().st_size / 1e6:.0f} MB", flush=True)

import onnxruntime as ort  # noqa: E402

so = ort.SessionOptions()
so.intra_op_num_threads = 4
s32 = ort.InferenceSession(str(fp32), so, providers=["CPUExecutionProvider"])
s8 = ort.InferenceSession(str(int8), so, providers=["CPUExecutionProvider"])
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)


def android_like(img: Image.Image) -> np.ndarray:
    """What the app does: turn portrait sideways, halve while >= 2x target, bilinear to 224x224, normalise."""
    if img.height > img.width:
        img = img.rotate(90, expand=True)
    while img.width // 2 >= 224 and img.height // 2 >= 224:
        img = img.reduce(2)
    x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255.0).permute(2, 0, 1).unsqueeze(0)
    x = F.interpolate(x, size=(224, 224), mode="bilinear", align_corners=False, antialias=False).numpy()
    return ((x - MEAN) / STD).astype(np.float32)


rows = []
for f in sorted(SAMPLES.glob("orchid_*.png")):
    true = f.name.split("_")[1]
    img = Image.open(f).convert("RGB")
    pt = predict(model, meta, cfg, f, "cpu")["class_probabilities"]
    pt_vec = np.array([pt[k] for k in keys])
    x_app = android_like(img)
    a = time.time(); p32 = s32.run(None, {"pixel_values": x_app})[0][0]; ms32 = 1000 * (time.time() - a)
    a = time.time(); p8 = s8.run(None, {"pixel_values": x_app})[0][0]; ms8 = 1000 * (time.time() - a)
    rows.append({
        "image": f.name, "true": true,
        "pytorch": keys[int(pt_vec.argmax())], "onnx_fp32_app_preproc": keys[int(p32.argmax())], "onnx_int8_app_preproc": keys[int(p8.argmax())],
        "max_diff_fp32_vs_pytorch": float(np.abs(p32 - pt_vec).max()), "max_diff_int8_vs_pytorch": float(np.abs(p8 - pt_vec).max()),
        "int8_probs": {k: round(float(v), 4) for k, v in zip(keys, p8)},
        "mac_ms_fp32": round(ms32), "mac_ms_int8": round(ms8),
    })
    r = rows[-1]
    print(f"{f.name:28s} true={true:7s} torch={r['pytorch']:7s} fp32={r['onnx_fp32_app_preproc']:7s} int8={r['onnx_int8_app_preproc']:7s} "
          f"dfp32={r['max_diff_fp32_vs_pytorch']:.3f} dint8={r['max_diff_int8_vs_pytorch']:.3f}", flush=True)

report = {
    "export": how, "fp32_mb": round(fp32.stat().st_size / 1e6), "int8_mb": round(int8.stat().st_size / 1e6),
    "mac_vs_lightning_max_diff": max_diff,
    "agree_fp32_vs_pytorch": sum(r["pytorch"] == r["onnx_fp32_app_preproc"] for r in rows) / len(rows),
    "agree_int8_vs_pytorch": sum(r["pytorch"] == r["onnx_int8_app_preproc"] for r in rows) / len(rows),
    "rows": rows,
}
(OUT / "conversion_report.json").write_text(json.dumps(report, indent=2))
print("[REPORT]", json.dumps({k: v for k, v in report.items() if k != "rows"}), flush=True)
print("CONVERT_DONE", flush=True)
