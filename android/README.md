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
ImageNet-normalised. The model is kept in git as parts in `trained_models/phone_model`; the build
joins them into `app/src/main/assets`. It is made from Run B by `tools/phone/convert_run_b.py`.

## Build and install

```bash
cd android
./gradlew assembleRelease
adb install -r app/build/outputs/apk/release/app-release.apk
```

The model is inside the APK, so nothing else has to be copied to the phone. Requires an arm64
phone, Android 10 or later. A model file pushed to `/sdcard/Android/data/com.oralpath/files/`
takes priority over the built-in one, which is how the exact (`_fp32`) model can be tried.

## Testing from a computer

```bash
# Reload with another model file or thread count
adb shell am start -n com.oralpath/.MainActivity --es variant FP32 --es threads 8
# Classify a test image; the result is logged, not saved. Push the image next to the model files
# (not into a subfolder made over adb: the app cannot open folders that the adb shell created).
adb push x.png /sdcard/Android/data/com.oralpath/files/
adb shell am start -n com.oralpath/.MainActivity --es analyze x.png
adb logcat -s OralPath:I
```

The full phone test (clean, altered and non-tissue images, with summary tables) is in
`tools/phone/`; see `RESUME.md`, section 5.

## Not built yet

Multi-photo cases, heatmap overlay, Hindi/Telugu UI, server inference path, Stage 3 segmentation.
The plan is in `releases/v1.0/NEXT_STAGE_PLAN.md`.
