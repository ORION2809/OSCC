# OralPath — Android app (Level 1)

Research test build. Classifies an H&E oral histopathology image into normal / OSMF /
WD-OSCC / MD-OSCC / PD-OSCC with the Stage 2 Run B model, entirely on the phone.

## What it does

| Screen | Features |
|---|---|
| Home | Model status (variant, threads, load time), Take photo, Choose image, recent cases |
| Camera | CameraX 4:3 preview for shooting through the eyepiece, framing guide, zoom and exposure sliders, tap to focus |
| Check image | Photo quality check (sharpness, exposure, dark eyepiece edge, blank area), optional patient ID, biopsy site, magnification, notes |
| Result | Predicted class, confidence, plain-language summary with referral wording, probability bar for all 5 classes, on-phone inference time, research-use disclaimer |
| Case history | Every analysis saved on the phone (image + JSON in app storage), open, delete |
| PDF report | A4 report with image, case details, result, probabilities and disclaimer, shared through the Android share sheet |
| Settings | Model file (int8 fast / fp32 exact) and CPU threads (2/4/6/8) |

Nothing is uploaded. The app has no network permission: the manifest removes the internet
permission and the telemetry start-up component that the ONNX Runtime library adds.

## How the model runs

`Classifier.kt` runs `oralpath_run_b_int8.onnx` (or `_fp32`) with ONNX Runtime on the CPU.
Preprocessing matches training: portrait photos are turned sideways, the whole image is
squashed to 224×224 (as `Resize((224, 224))` did to the 1280×960 ORCHID patches) and
ImageNet-normalised. The ONNX files are made from Run B by
`oralpath-convert/convert_run_b.py` and are not in git.

## Build and install

```bash
cd android
./gradlew assembleRelease
adb install -r app/build/outputs/apk/release/app-release.apk
adb push oralpath_run_b_int8.onnx /sdcard/Android/data/com.oralpath/files/
```

Open the app once before pushing so its files folder exists. Requires an arm64 phone,
Android 10 or later.

## Testing from a computer

```bash
# Reload with another model file or thread count
adb shell am start -n com.oralpath/.MainActivity --es variant FP32 --es threads 8
# Classify a test image; the result is logged, not saved. Push the image next to the model files
# (not into a subfolder made over adb: the app cannot open folders that the adb shell created).
adb push x.png /sdcard/Android/data/com.oralpath/files/
adb shell am start -n com.oralpath/.MainActivity --es analyze x.png
adb logcat -s OralPath:I

# Or run every test image on the phone with both model files and several thread counts
./phone_test.sh
```

## Not built yet

Heatmap overlay, Hindi/Telugu UI, server inference path, Stage 3 segmentation.
