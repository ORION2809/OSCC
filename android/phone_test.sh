#!/bin/zsh
# Pushes the Run B ONNX files to the connected phone, then classifies every image in the app's
# files folder on the phone (push test images there, next to the model files) and prints the app's own timing/result log lines.
#   ./phone_test.sh [folder with oralpath_run_b_int8.onnx / _fp32.onnx]
set -u
ADB=~/Library/Android/sdk/platform-tools/adb
PKG=com.oralpath
DEST=/sdcard/Android/data/$PKG/files
SRC="${1:-/Users/shreyass/Desktop/untitled folder/oralpath-convert/out}"

logs() { $ADB logcat -d -s OralPath:I 2>/dev/null; }

wait_for() {  # wait_for <pattern> <seconds>
  local t=0
  while (( t < $2 )); do
    logs | grep -q -- "$1" && return 0
    logs | grep -q "analyze failed" && { logs | grep "analyze failed" | tail -1 | sed 's/.*BENCH/  !!/'; return 1; }
    [[ -z "$($ADB shell pidof $PKG | tr -d '\r')" ]] && { echo "  !! app process died"; $ADB logcat -d -b crash | tail -5; return 1; }
    sleep 2; (( t += 2 ))
  done
  echo "  !! timed out waiting for: $1"; return 1
}

$ADB shell input keyevent KEYCODE_WAKEUP
for f in oralpath_run_b_int8.onnx oralpath_run_b_fp32.onnx; do
  want=$(stat -f %z "$SRC/$f")
  have=$($ADB shell stat -c %s "$DEST/$f" 2>/dev/null | tr -d '\r')
  if [[ "$have" != "$want" ]]; then echo "pushing $f ($(( want / 1000000 )) MB)"; $ADB push "$SRC/$f" "$DEST/$f" | tail -1; fi
done
samples=(${(f)"$($ADB shell ls $DEST | tr -d '\r' | grep -E '\.(png|jpg)$')"})
echo "samples on phone: ${#samples}"

run() {  # run <variant> <threads> <how many samples>
  echo "== $1, $2 threads"
  $ADB shell input keyevent KEYCODE_WAKEUP
  $ADB shell am force-stop $PKG; $ADB logcat -c; sleep 1
  $ADB shell am start -n $PKG/.MainActivity --es variant $1 --es threads $2 >/dev/null
  wait_for "BENCH load variant=$1 threads=$2" 240 || return
  logs | grep "BENCH load variant=$1 threads=$2" | tail -1 | sed 's/.*BENCH/  /'
  for s in ${samples[1,$3]}; do
    $ADB shell am start -n $PKG/.MainActivity --es analyze "$s" >/dev/null 2>&1
    wait_for "BENCH analyze image=$s" 90 || return
    logs | grep "BENCH analyze image=$s" | tail -1 | sed 's/.*BENCH analyze/  /'
  done
  $ADB shell dumpsys meminfo $PKG | grep -E "TOTAL PSS" | head -1 | sed 's/^ */  memory: /'
}

run INT8 4 ${#samples}
run FP32 4 ${#samples}
run INT8 2 2
run INT8 8 2
run FP32 8 2
echo PHONE_TEST_DONE
