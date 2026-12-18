"""Paths for the portability study (one oral-cancer model across image collections).

Data and outputs live in work/portability, which git ignores. Set ORALPATH_WORK to move them.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
WORK = Path(os.environ.get("ORALPATH_WORK", REPO / "work")) / "portability"
LISTS = WORK / "lists"
ORCHID = WORK / "orchid"            # Kaggle mirror layout: ORCHID_test/test/<class>/<case>/<file>.png
RAHMAN = WORK / "rahman"            # "First Set" = 100x, "Second Set" = 400x; file names carry class and magnification
MULTI_OSCC = WORK / "multi_oscc"    # Multi-OSCCPI-Images/<patient id>/{01,02}_{2X,4X,10X}.jpg
NDB_UFES = WORK / "ndb_ufes"        # NDB-UFES/images/<n>.png and NDB-UFES/metadata.csv (Brazil; OSCC and leukoplakia)
ALEXANDRIA = WORK / "alexandria"    # "First set" = 400x, "Second set" = 100x; files are named "Case <n>. <k>.jpg"
UNI_WEIGHTS = Path(os.environ.get("ORALPATH_WORK", REPO / "work")) / "uni_b55a5ec6" / "pytorch_model.bin"
OUT = WORK / "out"
for d in (LISTS, ORCHID, RAHMAN, MULTI_OSCC, NDB_UFES, ALEXANDRIA, OUT):
    d.mkdir(parents=True, exist_ok=True)

ORCHID_KAGGLE = "nazmulxdxd/orchid-oscc-classification"
RAHMAN_KAGGLE = "arastuthakur/histopathological-imaging-oral-cancer-analysis"
NDB_UFES_KAGGLE = "avijit0001/ndb-ufes"   # exact copy of Mendeley Data bbmmm4wgr8 (237 images, 69 patients)
ALEXANDRIA_MENDELEY = "7m9zkcx539"   # Bahaa, Alexandria University, 2026: normal and OSCC at 100x and 400x, 115 cases
