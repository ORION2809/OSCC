# Phone model

`oralpath_run_b_int8.onnx` is Stage 2 Run B converted for the phone (ONNX, weights quantised to
8 bits, 309 MB). It is the model inside the version 1.0 app and the one every phone test used.

GitHub refuses files over 100 MB, so it is stored here as 13 parts. You do not need to join them by
hand: building the app (`cd android && ./gradlew assembleRelease`) joins them and checks the result.
To join them without building:

```bash
python tools/phone/model_parts.py join
```

It was made by `tools/phone/convert_run_b.py` from the head and fine-tuned layers in
`../stage2_run_b` and stock UNI. Input `pixel_values` (1×3×224×224, ImageNet-normalised), output
`probs` (1×5: normal, osmf, wdoscc, mdoscc, pdoscc).
