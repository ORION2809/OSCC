"""Age and sex of the TCGA-HNSC and CPTAC-HNSCC patients, from the public case records of the Genomic Data Commons.

  python tools/portability/fetch_demographics.py     # writes work/portability/lists/gdc_demographics.json (kept in git by sync_stores.py)

Open-access fields only, and only two are kept: sex (the record's sex at birth) and age in whole years (age at index; where the
record has none, the age at the earliest diagnosis, which the record gives in days). The patients are those of the two slide
lists already in the repository. Used by subgroups.py.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import LISTS  # noqa: E402

API = "https://api.gdc.cancer.gov/cases"
FIELDS = "submitter_id,project.project_id,demographic.sex_at_birth,demographic.age_at_index,diagnoses.age_at_diagnosis"


def ask(ids: list[str]) -> list[dict]:
    body = json.dumps({"filters": {"op": "in", "content": {"field": "submitter_id", "value": ids}}, "fields": FIELDS, "size": len(ids) + 10, "format": "JSON"}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json", "User-Agent": "research-reader/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["data"]["hits"]


def main() -> int:
    tcga = {c["submitter_id"] for f in json.loads((LISTS / "tcga_hnsc_slides.json").read_text()) for c in f["cases"]}
    cptac = {s["patient"] for s in json.loads((LISTS / "cptac_hnscc_slides.json").read_text())}
    ids = sorted(tcga | cptac)
    out: dict[str, dict] = {}
    for i in range(0, len(ids), 200):
        for hit in ask(ids[i:i + 200]):
            project = hit.get("project", {}).get("project_id", "")
            if not (project == "TCGA-HNSC" or project.startswith("CPTAC")):       # a patient number can exist in another project
                continue
            demo = hit.get("demographic") or {}
            age = demo.get("age_at_index")
            if age is None:
                days = [d["age_at_diagnosis"] for d in hit.get("diagnoses") or [] if d.get("age_at_diagnosis") is not None]
                age = int(min(days) // 365.25) if days else None
            out[hit["submitter_id"]] = {"sex": (demo.get("sex_at_birth") or "").lower() or None, "age": age, "project": project}
    (LISTS / "gdc_demographics.json").write_text(json.dumps(dict(sorted(out.items())), indent=0))
    for name, group in (("TCGA-HNSC", tcga), ("CPTAC-HNSCC", cptac)):
        got = [out[i] for i in group if i in out]
        print(f"{name}: {len(group)} patients in the slide list, {len(got)} found; sex missing {sum(g['sex'] is None for g in got)}, age missing {sum(g['age'] is None for g in got)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
