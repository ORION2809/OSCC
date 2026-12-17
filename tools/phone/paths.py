"""Where the phone tools find things. Everything is relative to the repository, so a fresh clone works.

Large downloads and outputs go in work/ at the repository root, which git ignores. Set ORALPATH_WORK
to put them somewhere else.
"""
import os
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WORK = Path(os.environ.get("ORALPATH_WORK", REPO / "work"))

RUN_B = REPO / "trained_models" / "stage2_run_b"            # head, fine-tuned layers, metadata, loader
UNI_REVISION = "b55a5ec6cade1a39edfe6534189a9b8ca7a022f0"    # the UNI revision Run B was trained on
UNI = WORK / "uni_b55a5ec6"                                  # stock UNI: config.json + pytorch_model.bin (fetch_uni.py)
PHONE_MODEL_DIR = WORK / "phone_model"                       # convert_run_b.py writes the ONNX files here
MODEL_PARTS = REPO / "trained_models" / "phone_model"        # the tested phone model, kept in git in parts
APP_ASSET = REPO / "android" / "app" / "src" / "main" / "assets" / "oralpath_run_b_int8.onnx"

RELEASE = REPO / "releases" / "v1.0"
SAMPLE_IMAGES = RELEASE / "sample-images"                    # nine ORCHID test images, named orchid_<class>_<file>.png
FROZEN_RESULTS = RELEASE / "test-results" / "phone_quality_results.json"

TEST_IMAGES = WORK / "orchid_test_images"                    # fetch_test_images.py: the 70 other clean test images
QUALITY_SETS = WORK / "quality_sets"                         # make_quality_sets.py
PHONE_RESULTS = WORK / "phone_test" / "phone_quality_results.json"

PKG = "com.oralpath"
ADB = os.environ.get("ADB") or shutil.which("adb") or str(Path.home() / "Library/Android/sdk/platform-tools/adb")
