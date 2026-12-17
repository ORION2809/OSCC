"""Run every image in the app's files folder through the OralPath app on the connected phone.

Uses the app's own test hook (same classifier and preprocessing as the Analyse button) and
collects the result lines the app logs. Results: out/phone_quality_results.json
  python3 phone_quality_run.py INT8            # everything, small model
  python3 phone_quality_run.py FP32 eval_ orchid_   # only names with these prefixes, exact model
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ADB = "/Users/shreyass/Library/Android/sdk/platform-tools/adb"
PKG = "com.oralpath"
DEST = f"/sdcard/Android/data/{PKG}/files"
OUT = Path("/Users/shreyass/Desktop/untitled folder/oralpath-convert/out/phone_quality_results.json")
LINE = re.compile(r"BENCH analyze image=(\S+) variant=(\w+) threads=(\d+) inference_ms=(\d+) label=(\w+) (.*)$")


def adb(*a):
    return subprocess.run([ADB, *a], capture_output=True, timeout=120).stdout.decode(errors="ignore")


def read_log():
    done, failed = {}, {}
    for line in adb("logcat", "-d", "-s", "OralPath:I").splitlines():
        m = LINE.search(line)
        if m:
            kv = dict(p.split("=") for p in m.group(6).split())
            done[m.group(1)] = {"label": m.group(5), "ms": int(m.group(4)),
                                "probs": {k: float(kv[k]) for k in ("normal", "osmf", "wdoscc", "mdoscc", "pdoscc")},
                                "warnings": int(kv["warnings"]), "sharp": float(kv["sharp"]), "bright": float(kv["bright"]),
                                "dark": float(kv["dark"]), "blank": float(kv["blank"]),
                                "stain": float(kv["stain"]) if "stain" in kv else None, "cast": kv.get("cast")}
        elif "analyze failed image=" in line:
            name = line.split("analyze failed image=")[1].split(":")[0]
            failed[name] = line.split("analyze failed image=")[1][:160]
    return done, failed


def main():
    variant = sys.argv[1]
    prefixes = tuple(sys.argv[2:])
    names = [n for n in adb("shell", "ls", DEST).split() if n.lower().endswith((".png", ".jpg"))]
    if prefixes:
        names = [n for n in names if n.startswith(prefixes)]
    print(f"{variant}: {len(names)} images", flush=True)
    adb("shell", "input", "keyevent", "KEYCODE_WAKEUP")
    adb("shell", "am", "force-stop", PKG)
    adb("logcat", "-G", "8M")
    adb("logcat", "-c")
    adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity", "--es", "variant", variant, "--es", "threads", "4")
    t = time.time()
    while f"BENCH load variant={variant} threads=4" not in adb("logcat", "-d", "-s", "OralPath:I"):
        if time.time() - t > 90:
            raise SystemExit("model did not load")
        time.sleep(2)
    results, failures, t0 = {}, {}, time.time()
    for i in range(0, len(names), 10):
        batch = names[i:i + 10]
        for n in batch:
            adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity", "--es", "analyze", n)
        deadline = time.time() + 20 + 6 * len(batch)
        while time.time() < deadline:
            done, failed = read_log()
            results.update(done)
            failures.update(failed)
            if all(n in results or n in failures for n in batch):
                break
            if not adb("shell", "pidof", PKG).strip():
                raise SystemExit(f"app died during batch starting at {batch[0]}")
            time.sleep(2)
        print(f"  {min(i + 10, len(names))}/{len(names)} done, {len(failures)} failed, {time.time() - t0:.0f}s", flush=True)
    missing = [n for n in names if n not in results and n not in failures]
    mem = re.search(r"TOTAL PSS:\s+(\d+)", adb("shell", "dumpsys", "meminfo", PKG))
    allres = json.loads(OUT.read_text()) if OUT.exists() else {}
    allres[variant] = {"results": {n: results[n] for n in names if n in results}, "failures": failures, "missing": missing,
                       "seconds": round(time.time() - t0), "pss_mb": int(mem.group(1)) // 1024 if mem else None}
    OUT.write_text(json.dumps(allres, indent=1))
    print(f"{variant}: {len(results)} results, {len(failures)} failures, {len(missing)} missing -> {OUT.name}")


if __name__ == "__main__":
    main()
