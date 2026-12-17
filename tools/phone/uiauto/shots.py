"""Walks through every screen of the app on the connected phone and saves a screenshot of each.

Needs the phone test images in the app's files folder (see RESUME.md, "Test on a phone").
  python tools/phone/uiauto/shots.py
"""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui import *
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import FROZEN_RESULTS, PHONE_RESULTS
R = json.loads((PHONE_RESULTS if PHONE_RESULTS.exists() else FROZEN_RESULTS).read_text())["INT8"]["results"]
clean = {n: r for n, r in R.items() if n.startswith("eval_")}
good = sorted([n for n, r in clean.items() if n.split("_")[1] == r["label"] and max(r["probs"].values()) >= 0.6], key=lambda n: (n.split("_")[1] not in ("pdoscc", "mdoscc", "wdoscc"), -max(clean[n]["probs"].values())))
low = sorted([n for n, r in clean.items() if 0.35 <= max(r["probs"].values()) < 0.5 and n.split("_")[1] == r["label"] and r["label"] != "normal"], key=lambda n: max(clean[n]["probs"].values()))
ring = sorted(n for n in R if n.startswith("var_eyepiece_"))[0]
warm = sorted(n for n, r in R.items() if n.startswith("var_warm_") and r["warnings"])[0]
print("picked:", good[0], "|", low[0], "|", ring, "|", warm)

print("deleted old test cases:", delete_all_cases())
adb("shell", "pm", "grant", PKG, "android.permission.CAMERA")
adb("shell", "am", "force-stop", PKG); adb("logcat", "-c"); start(); time.sleep(6)
shot("01_home"); r = dump(); print("HOME:", texts(r)[:3])
tap(by(r, lambda t: t == "Settings")[0]); time.sleep(2); shot("02_settings"); r = dump()
tap(by(r, lambda t: t == "Cancel")[0]); time.sleep(1)

# Camera: preview, then capture and check the photo reaches the Check-the-image screen.
r = dump(); tap(by(r, lambda t: t == "Take photo")[0]); time.sleep(4); shot("03_camera"); r = dump()
print("CAMERA:", texts(r))
sh = by(r, lambda t: t == "●")
if sh:
    tap(sh[0]); time.sleep(6); r = dump(); print("AFTER SHUTTER:", texts(r)[:4], "| retake button:", bool(by(r, lambda t: t == "Retake")))
    back()
else:
    print("no shutter button found"); back()

# A clean slide image, with details filled in.
start("--es", "review", good[0]); time.sleep(4); shot("04_review_ok")
fill("Patient ID", "P-0153"); fill("Specimen", "S-2026-0412-A2"); fill("Biopsy site", "Left buccal mucosa")
r, n = find_scrolling(lambda t: t == "400×")
if n is not None: tap(n)
fill("Photographed by", "Dr Rao"); fill("Notes", "Non-healing ulcer for 3 weeks")
r, n = find_scrolling(lambda t: t == "Analyse"); shot("05_review_details")
adb("logcat", "-c"); tap(n); time.sleep(7); shot("06_result"); r = dump(); print("RESULT:", texts(r)[:4])
swipe_up(900); shot("07_result_more")
start("--es", "export_report", "latest"); print("REPORT:", (wait_log("BENCH report", 30) or "none")[-90:])
back()

# A low-certainty result.
start("--es", "review", low[0]); time.sleep(4); r, n = find_scrolling(lambda t: t == "Analyse"); tap(n); time.sleep(7); shot("08_result_low"); r = dump(); print("LOW:", texts(r)[:3]); back()

# Photos the guard should stop.
start("--es", "review", ring); time.sleep(4); shot("09_review_ring"); r = dump(); print("RING:", texts(r)[:5]); back()
start("--es", "review", warm); time.sleep(4); shot("10_review_colour"); r = dump(); print("WARM:", texts(r)[:5]); back()
start("--es", "review", "junk_photo1.jpg"); time.sleep(4); shot("11_review_not_slide"); r = dump(); print("NOT SLIDE:", texts(r)[:5])
r, n = find_scrolling(lambda t: t == "Analyse"); tap(n); time.sleep(7); shot("12_result_unreliable"); r = dump(); print("UNRELIABLE:", texts(r)[:3]); back()

# Home with cases, history, delete dialog.
adb("shell", "am", "force-stop", PKG); start(); time.sleep(6); shot("13_home_cases"); r = dump()
a = by(r, lambda t: t.startswith("All "))
if a:
    tap(a[0]); time.sleep(3); shot("14_history"); r = dump()
    rows = by(r, lambda t: re.search(r" · \d+%$", t) is not None)
    tap(rows[0]); time.sleep(3)
    r, b = find_scrolling(lambda t: t == "Delete case"); tap(b); time.sleep(2); shot("15_delete"); r = dump()
    tap(by(r, lambda t: t == "Cancel")[0]); time.sleep(1)
print("crash buffer:", adb("logcat", "-d", "-b", "crash").strip()[-300:] or "empty")
