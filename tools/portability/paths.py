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
OCDC = WORK / "ocdc"                # OCDC/<training|testing>/tumor/patch/640x640/<slide>/<01-roi|02-non_roi>/<01-original|02-mask>/
ALEXANDRIA = WORK / "alexandria"    # "First set" = 400x, "Second set" = 100x; files are named "Case <n>. <k>.jpg"
SINAI = WORK / "sinai"              # "SinaiU-OMP Dataset/Images/Class_<n> <name>/img<nnn>.gif" (kept aside for confirmation)
DOLCHID = WORK / "dolchid"          # <folders>/hist_image/<AME|KCOT|RC|DC>_<n>_HIST_Image.png (Wuhan: jaw cysts and ameloblastoma, one picture per patient)
UNI_WEIGHTS = Path(os.environ.get("ORALPATH_WORK", REPO / "work")) / "uni_b55a5ec6" / "pytorch_model.bin"
OUT = WORK / "out"
for d in (LISTS, ORCHID, RAHMAN, MULTI_OSCC, NDB_UFES, OCDC, ALEXANDRIA, SINAI, DOLCHID, OUT):
    d.mkdir(parents=True, exist_ok=True)

ORCHID_KAGGLE = "nazmulxdxd/orchid-oscc-classification"
RAHMAN_KAGGLE = "arastuthakur/histopathological-imaging-oral-cancer-analysis"
NDB_UFES_KAGGLE = "avijit0001/ndb-ufes"   # exact copy of Mendeley Data bbmmm4wgr8 (237 images, 69 patients)
OCDC_KAGGLE = "baivabmukherjee/ocdc-oral-cancer"   # copy of Mendeley Data 9bsc36jyrt: patches with and without tumour from the same slides
ALEXANDRIA_MENDELEY = "7m9zkcx539"   # Bahaa, Alexandria University, 2026: normal and OSCC at 100x and 400x, 115 cases
ALEXANDRIA_KAGGLE = "shuvoalok/duplicate-aware-oscc-datset"   # a combined dataset; its folder "Alexandria OSCC" holds Mendeley Data 7m9zkcx539 under other folder names
SINAI_KAGGLE = "radwahashiesh/sinaiu-omp-dataset"   # copy of Mendeley Data y9cjhmf8rz; checked file by file against Mendeley's checksums
SINAI_MENDELEY = "y9cjhmf8rz"        # SinaiU-OMP, Sinai University (Egypt), January 2026: normal mucosa, OSCC and three benign lesions, 300 pictures
DOLCHID_URL = "https://ndownloader.figshare.com/files/58072198"   # DOLCHID.zip (42.6 GB, nearly all of it CBCT scans): Figshare 30156622, Wuhan University, 2026, CC BY 4.0
