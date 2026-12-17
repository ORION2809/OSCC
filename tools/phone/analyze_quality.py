"""Summarise the phone test results.

Reads work/phone_test/phone_quality_results.json (made by phone_quality_run.py). If that does not exist
yet, it reads the frozen version 1.0 results in releases/v1.0/test-results, so this runs on a fresh clone.
  python tools/phone/analyze_quality.py [INT8] [FP32]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import FROZEN_RESULTS, PHONE_RESULTS  # noqa: E402

SOURCE = PHONE_RESULTS if PHONE_RESULTS.exists() else FROZEN_RESULTS
print("results file:", SOURCE)
R = json.loads(SOURCE.read_text())
CLASSES = ["normal", "osmf", "wdoscc", "mdoscc", "pdoscc"]
CANCER = {"wdoscc", "mdoscc", "pdoscc"}


def parse(name):
    stem = name.rsplit(".", 1)[0]
    p = stem.split("_")
    if p[0] in ("eval", "orchid"):
        return {"kind": "orig", "cls": p[1], "id": "_".join(p[2:])}
    if p[0] == "var":
        return {"kind": "var", "variant": p[1], "cls": p[2], "id": "_".join(p[3:])}
    return {"kind": "junk", "id": "_".join(p[1:])}


def group3(c):
    return "oscc" if c in CANCER else c


def report(variant):
    res = R[variant]["results"]
    print(f"\n######## {variant}: {len(res)} images, {R[variant]['seconds']} s total, app memory {R[variant]['pss_mb']} MB, "
          f"failures {len(R[variant]['failures'])}, missing {len(R[variant]['missing'])}")
    orig = {n: (parse(n), r) for n, r in res.items() if parse(n)["kind"] == "orig"}
    if orig:
        n = len(orig)
        ms = sorted(r["ms"] for _, r in orig.values())
        print(f"\nSLIDE IMAGES AS SCANNED ({n} images, patients spread)   median {ms[len(ms) // 2]} ms per image")
        cm = defaultdict(Counter)
        for meta, r in orig.values():
            cm[meta["cls"]][r["label"]] += 1
        print("  truth -> predicted      " + " ".join(f"{c[:6]:>7}" for c in CLASSES) + "   recall")
        for c in CLASSES:
            tot = sum(cm[c].values())
            print(f"  {c:22s}  " + " ".join(f"{cm[c][p]:7d}" for p in CLASSES) + f"   {cm[c][c] / max(tot, 1):.2f}  (n={tot})")
        exact = sum(m["cls"] == r["label"] for m, r in orig.values())
        g3 = sum(group3(m["cls"]) == group3(r["label"]) for m, r in orig.values())
        tp = sum(m["cls"] in CANCER and r["label"] in CANCER for m, r in orig.values())
        fn = sum(m["cls"] in CANCER and r["label"] not in CANCER for m, r in orig.values())
        tn = sum(m["cls"] not in CANCER and r["label"] not in CANCER for m, r in orig.values())
        fp = sum(m["cls"] not in CANCER and r["label"] in CANCER for m, r in orig.values())
        print(f"  exact class: {exact}/{n} = {exact / n:.2f}   normal/OSMF/cancer: {g3}/{n} = {g3 / n:.2f}")
        print(f"  cancer vs not: cancers caught {tp}/{tp + fn} = {tp / max(tp + fn, 1):.2f}, non-cancer cleared {tn}/{tn + fp} = {tn / max(tn + fp, 1):.2f}")
        canc = [(m, r) for m, r in orig.values() if m["cls"] in CANCER and r["label"] in CANCER]
        if canc:
            order = ["wdoscc", "mdoscc", "pdoscc"]
            ex = sum(m["cls"] == r["label"] for m, r in canc)
            far = sum(abs(order.index(m["cls"]) - order.index(r["label"])) == 2 for m, r in canc)
            print(f"  grade, among cancers called cancer: exact {ex}/{len(canc)} = {ex / len(canc):.2f}, WD<->PD swaps {far}")
        print("  is the confidence number meaningful?")
        for lo, hi in ((0.0, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 1.01)):
            b = [(m, r) for m, r in orig.values() if lo <= max(r["probs"].values()) < hi]
            if b:
                print(f"    confidence {int(lo * 100):>2}-{int(min(hi, 1) * 100)}%: {len(b):2d} images, exact class right {sum(m['cls'] == r['label'] for m, r in b) / len(b):.2f}")
        warn = [n_ for n_, (m, r) in orig.items() if r["warnings"]]
        print(f"  photo-quality check raised a warning on {len(warn)}/{n} good scans (false alarms)")
        for w in warn[:6]:
            r = orig[w][1]
            print(f"     {w}: sharp={r['sharp']:.0f} bright={r['bright']:.0f} dark={r['dark']:.2f} blank={r['blank']:.2f}")
    var = defaultdict(list)
    for n_, r in res.items():
        m = parse(n_)
        if m["kind"] == "var":
            base = res.get(f"eval_{m['cls']}_{m['id']}.png")
            if base:
                var[m["variant"]].append((m, r, base))
    if var:
        print("\nSAME 15 IMAGES, ALTERED LIKE A PHONE PHOTO")
        print("  change           same answer   exact right   was right   mean confidence   quality check warned")
        base_right = None
        for v in ("portrait", "rot180", "mirror", "zoom2x", "warm", "dark", "washedout", "lowres", "blurmild", "blurstrong", "eyepiece", "eyepiecesmall"):
            rows = var.get(v, [])
            if not rows:
                continue
            same = sum(r["label"] == b["label"] for m, r, b in rows)
            right = sum(r["label"] == m["cls"] for m, r, b in rows)
            base_right = sum(b["label"] == m["cls"] for m, r, b in rows)
            conf = sum(max(r["probs"].values()) for m, r, b in rows) / len(rows)
            warned = sum(r["warnings"] > 0 for m, r, b in rows)
            print(f"  {v:15s}  {same:2d}/{len(rows):<2d}         {right:2d}/{len(rows):<2d}         {base_right:2d}/{len(rows):<2d}       {conf:.2f}              {warned:2d}/{len(rows)}")
    junk = {n_: r for n_, r in res.items() if parse(n_)["kind"] == "junk"}
    if junk:
        print("\nNOT TISSUE AT ALL")
        for n_, r in sorted(junk.items()):
            print(f"  {parse(n_)['id']:10s} -> {r['label']:7s} {max(r['probs'].values()) * 100:3.0f}%   quality warnings: {r['warnings']}  (sharp={r['sharp']:.0f} bright={r['bright']:.0f} dark={r['dark']:.2f} blank={r['blank']:.2f})")
        print(f"  flagged by the quality check: {sum(r['warnings'] > 0 for r in junk.values())}/{len(junk)};  called cancer: {sum(r['label'] in CANCER for r in junk.values())}/{len(junk)}")


for v in (sys.argv[1:] or list(R)):
    report(v)
if "INT8" in R and "FP32" in R:
    a, b = R["INT8"]["results"], R["FP32"]["results"]
    common = [n for n in a if n in b]
    print(f"\n######## small vs exact model on the same {len(common)} images: same answer on {sum(a[n]['label'] == b[n]['label'] for n in common)}")
