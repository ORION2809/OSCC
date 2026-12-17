import re, subprocess, time, xml.etree.ElementTree as ET
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import ADB, PKG, WORK  # noqa: E402

OUT = str(WORK / "screenshots")          # full-size screenshots; crop and resize them for a guide
Path(OUT).mkdir(parents=True, exist_ok=True)
def adb(*a, binary=False):
    r = subprocess.run([ADB, *a], capture_output=True, timeout=90)
    return r.stdout if binary else r.stdout.decode(errors="ignore")
def dump():
    for _ in range(4):
        adb("shell", "uiautomator", "dump", "/sdcard/ui.xml"); x = adb("shell", "cat", "/sdcard/ui.xml")
        try: return ET.fromstring(x[x.index("<?xml"):])
        except Exception: time.sleep(1)
    return None
def nodes(r): return list(r.iter("node")) if r is not None else []
def label(n): return (n.attrib.get("text") or n.attrib.get("content-desc") or "")
def by(r, f): return [n for n in nodes(r) if f(label(n))]
def texts(r): return [label(n) for n in nodes(r) if label(n)]
def pkgs(r): return {n.attrib.get("package") for n in nodes(r)}
def tap(n):
    a, b, c, d = map(int, re.findall(r"\d+", n.attrib["bounds"])); adb("shell", "input", "tap", str((a + c) // 2), str((b + d) // 2))
def shot(name): open(f"{OUT}/{name}.png", "wb").write(adb("exec-out", "screencap", "-p", binary=True))
def swipe_up(px=700): adb("shell", "input", "swipe", "360", "1250", "360", str(1250 - px), "300"); time.sleep(1)
def find_scrolling(pred, tries=6):
    r = dump()
    for _ in range(tries):
        b = by(r, pred)
        if b: return r, b[0]
        swipe_up(); r = dump()
    return r, None
def hide_keyboard():
    if "mInputShown=true" in adb("shell", "dumpsys", "input_method"): adb("shell", "input", "keyevent", "KEYCODE_BACK"); time.sleep(1)
def start(*extras):
    adb("shell", "input", "keyevent", "KEYCODE_WAKEUP"); adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity", *extras); time.sleep(1)
def back(): adb("shell", "input", "keyevent", "KEYCODE_BACK"); time.sleep(2)
def wait_log(pattern, seconds=60):
    t = time.time()
    while time.time() - t < seconds:
        m = [l for l in adb("logcat", "-d", "-s", "OralPath:I").splitlines() if pattern in l]
        if m: return m[-1]
        time.sleep(1.5)
    return None
def fill(name, value):
    r, n = find_scrolling(lambda t: t.startswith(name))
    if n is None: print("  field not found:", name); return
    tap(n); time.sleep(1)
    adb("shell", "input", "keyevent", "123"); adb("shell", "input", "keyevent", *(["67"] * 40))   # clear what is already there
    adb("shell", "input", "text", value.replace(" ", "%s")); time.sleep(1); hide_keyboard()
def delete_all_cases():
    n_deleted = 0
    for _ in range(12):
        adb("shell", "am", "force-stop", PKG); start(); time.sleep(5); r = dump()
        rows = by(r, lambda t: re.search(r" · \d+%$", t) is not None)
        if not rows: break
        tap(rows[0]); time.sleep(3)
        r, b = find_scrolling(lambda t: t == "Delete case")
        if b is None: break
        tap(b); time.sleep(2); r = dump(); d = by(r, lambda t: t == "Delete")
        if not d: break
        tap(d[0]); time.sleep(2); n_deleted += 1
    return n_deleted
