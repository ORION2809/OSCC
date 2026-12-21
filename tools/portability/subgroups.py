"""Age and sex of the patients where a collection publishes them, and the method's AUROC within each group.

  python tools/portability/subgroups.py        # writes work/portability/out/subgroups.json

Added on 21 December, after every run it describes: descriptive, no mark attached, nothing scored again with other settings.
Three collections give age and sex per patient or case: TCGA-HNSC and CPTAC-HNSCC (public case records, fetch_demographics.py)
and the Gdańsk slides (the catalogue's own fields, already in features/portability/lists/gumed_slides.json). The scores are those
of the frozen method exactly as on the scoreboard (TCGA held out in turn; CPTAC and the Gdańsk slides kept aside), and of the
combination before self-teaching.

Groups, fixed before any figure was computed: sex as recorded (female, male); age under 60 years and 60 or over (one split for
all three collections, close to the usual age at diagnosis of these cancers). The AUROC of a group uses only that group's
pictures, cancer and non-cancer alike; a group with fewer than five patients or cases on either side is reported as too small.
Intervals: patients (TCGA, CPTAC) or cases (Gdańsk) resampled. For the Gdańsk slides the figures are also given by case (a case's
score is the mean of its slides), which is how section 12 of CONFIRMATION.md read them.

Added later the same day (21 December, after the figures above had been read): TCGA and CPTAC by the site of the tumour, since
both collections cover the whole head and neck and the study is about the mouth. Mouth, larynx and throat (tonsil, base of tongue,
oropharynx, hypopharynx), grouped for CPTAC exactly as confirm_cptac.py grouped them on 19 December and for TCGA by the same
rule applied to its "primary site" field; a patient's normal slide is counted with that patient's site.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")

import numpy as np  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import benign_aware as B  # noqa: E402
import leave_one_out as L  # noqa: E402
from confirm_cptac import KEYS  # noqa: E402
from paths import LISTS, OUT  # noqa: E402
from prevalence import collections  # noqa: E402

warnings.filterwarnings("ignore")
SETS = {"tcga": "TCGA-HNSC (held out in turn)", "cptac": "CPTAC-HNSCC (kept aside)", "gumed, non-tumour against carcinoma": "Gdańsk slides, non-tumour against carcinoma (kept aside)"}
AGE_SPLIT = 60
LEAST = 5


def people(name: str, t: dict) -> tuple[np.ndarray, np.ndarray]:
    """Sex and age for every picture of the collection (None where the record has none)."""
    if name.startswith("gumed"):
        rec = {r["id"]: r for r in json.loads((LISTS / "gumed_slides.json").read_text())}
        sex = [(rec[i].get("sex") or "").lower() for i in t["id"]]
        age = [int(rec[i]["age"]) if str(rec[i].get("age") or "").isdigit() else None for i in t["id"]]
    else:
        rec = json.loads((LISTS / "gdc_demographics.json").read_text())
        sex = [rec.get(g, {}).get("sex") for g in t["group"]]
        age = [rec.get(g, {}).get("age") for g in t["group"]]
    sex = np.array([s if s in ("female", "male") else None for s in sex], dtype=object)      # "unknown" and "not available" count as missing
    age = np.array(age, dtype=object)
    for u in np.unique(t["group"]):                                  # a patient or case takes the first value stated on any of its pictures
        k = np.flatnonzero(t["group"] == u)
        for values in (sex, age):
            stated = [values[i] for i in k if values[i] is not None]
            values[k] = stated[0] if stated else None
    return sex, age


MOUTH_CPTAC = ("tongue, nos", "floor of mouth", "lip", "gum", "cheek mucosa", "palate", "mouth", "overlapping lesion of lip, oral cavity and pharynx")      # as in confirm_cptac.py
SITES_TCGA = {"mouth": ("other and unspecified parts of tongue", "floor of mouth", "other and unspecified parts of mouth", "gum", "lip", "palate",
                        "other and ill-defined sites in lip, oral cavity and pharynx"),
              "larynx": ("larynx",), "throat": ("tonsil", "base of tongue", "oropharynx", "hypopharynx")}


def sites(name: str, t: dict) -> np.ndarray | None:
    """mouth, larynx, throat or other for every picture (by its patient); None for a collection without the field."""
    if name == "cptac":
        site = {k: (v.get("site") or "").lower() for k, v in json.loads((LISTS / "cptac_hnscc_clinical.json").read_text()).items()}
        return np.array(["mouth" if site.get(p, "").startswith(MOUTH_CPTAC) else "larynx" if site.get(p, "").startswith("larynx") else
                         "throat" if site.get(p, "").startswith(("tonsil", "base of tongue", "oropharynx", "hypopharynx")) else "other" for p in t["group"]])
    if name == "tcga":
        site = {c["submitter_id"]: (c.get("primary_site") or "").lower() for f in json.loads((LISTS / "tcga_hnsc_slides.json").read_text()) for c in f["cases"]}
        return np.array([next((k for k, names in SITES_TCGA.items() if site.get(p, "") in names), "other") for p in t["group"]])
    return None


def describe(y: np.ndarray, g: np.ndarray, sex: np.ndarray, age: np.ndarray) -> dict:
    """Patients or cases behind the cancer pictures and behind the non-cancer pictures (one patient can be on both sides)."""
    out = {}
    for label, cls in (("cancer", 1), ("not_cancer", 0)):
        units = np.unique(g[y == cls])
        first = {u: int(np.flatnonzero(g == u)[0]) for u in units}
        s = [sex[i] for i in first.values()]
        a = [age[i] for i in first.values() if age[i] is not None]
        out[label] = {"pictures": int((y == cls).sum()), "patients_or_cases": int(len(units)), "female": int(sum(x == "female" for x in s)), "male": int(sum(x == "male" for x in s)),
                      "sex_missing": int(sum(x is None for x in s)), "age_median": float(np.median(a)) if a else None, "age_range": [int(min(a)), int(max(a))] if a else None,
                      "age_missing": int(len(units) - len(a)), "under_60": int(sum(x < AGE_SPLIT for x in a)), "60_or_over": int(sum(x >= AGE_SPLIT for x in a))}
    return out


def auc(y: np.ndarray, z: np.ndarray, g: np.ndarray, keep: np.ndarray, cases: bool = False) -> dict:
    y, z, g = y[keep], z[keep], g[keep]
    units = [int(len(np.unique(g[y == c]))) for c in (0, 1)]
    out = {"pictures": [int((y == 0).sum()), int((y == 1).sum())], "patients_or_cases": units}
    if min(units) < LEAST:
        out["auroc"] = None
        return out
    if cases:                                                        # one row per case: the interval as in gumed_by_case.py (1,000 resamples of cases)
        rng, vals = np.random.default_rng(0), []
        for _ in range(1000):
            k = rng.integers(0, len(y), len(y))
            if len(np.unique(y[k])) == 2:
                vals.append(roc_auc_score(y[k], z[k]))
        a, ci = float(roc_auc_score(y, z)), [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]
    else:
        a, ci = L.auc_ci(y, z, g)
    out["auroc"], out["ci"] = round(a, 3), [round(x, 3) for x in ci]
    return out


def by_case(y: np.ndarray, z: np.ndarray, g: np.ndarray, sex: np.ndarray, age: np.ndarray):
    units = np.unique(g)
    first = [int(np.flatnonzero(g == u)[0]) for u in units]
    return np.array([int(y[g == u].max()) for u in units]), np.array([float(z[g == u].mean()) for u in units]), units, sex[first], age[first]


def groups(sex: np.ndarray, age: np.ndarray) -> dict[str, np.ndarray]:
    known = np.array([a is not None for a in age])
    years = np.array([a if a is not None else -1 for a in age])
    return {"all": np.ones(len(sex), bool), "female": sex == "female", "male": sex == "male", "under 60": known & (years < AGE_SPLIT), "60 or over": known & (years >= AGE_SPLIT)}


def main() -> int:
    L.LAB["kept_aside"], L.LAB["cptac"] = "kept_aside", "cptac"
    cols = collections()
    out: dict = {"age_split": AGE_SPLIT, "least_patients_or_cases_per_side": LEAST}
    for name, title in SETS.items():
        vs, tests, _ = cols[name]
        y, g = tests[0]["y"], tests[0]["group"]
        fr = B.run_aware(vs, tests, [{}] * len(KEYS), "frozen")
        sex, age = people(name, tests[0])
        block = {"who": describe(y, g, sex, age), "whole_collection": {"frozen method": round(float(roc_auc_score(y, fr["_scores"])), 3), "combination": round(float(roc_auc_score(y, fr["_combined"])), 3)}}
        print(f"\n{title}: {block['who']}")
        for method, z in (("frozen method", fr["_scores"]), ("combination", fr["_combined"])):
            block[method] = {k: auc(y, z, g, keep) for k, keep in groups(sex, age).items()}
            where = sites(name, tests[0])
            if where is not None:
                block[method + ", by site"] = {k: auc(y, z, g, where == k) for k in ("mouth", "larynx", "throat", "other")}
            if name.startswith("gumed"):
                yc, zc, gc, sc, ac = by_case(y, z, g, sex, age)
                block[method + ", by case"] = {k: auc(yc, zc, gc, keep, cases=True) for k, keep in groups(sc, ac).items()}
        for method in [k for k in block if k not in ("who", "whole_collection")]:
            print(f"   {method}")
            for k, r in block[method].items():
                shown = "too small" if r["auroc"] is None else f"{r['auroc']:.3f} [{r['ci'][0]:.3f}-{r['ci'][1]:.3f}]"
                print(f"      {k:12s} {shown:24s} pictures {r['pictures'][0]} / {r['pictures'][1]}; patients or cases {r['patients_or_cases'][0]} / {r['patients_or_cases'][1]}")
        out[name] = block
    (OUT / "subgroups.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
