"""HISTAI: the cases a confirmation would use, chosen by a rule on the final conclusion alone, before any slide could be opened.

  python tools/portability/histai_cases.py <metadata file> [list to write, default work/portability/lists/histai_mixed_cases.json]

HISTAI (hist.ai; Hugging Face histai/HISTAI-*; CC BY-NC 4.0) is about 112,800 scanned slides of 47,300 cases. Its slide
repositories are released on request; its case list (clinical notes, final conclusion, ICD-10 code where given, the
repository and case folder) is a 61 MB JSON file that the dataset's page links on Google Drive. This script reads that file.
Rule: cases of HISTAI-mixed whose final conclusion names a site of the mouth, jaws, salivary glands, throat or larynx;
class from the conclusion, first match in the order of RULES. Cases with a metastasis, with a conclusion in several
numbered parts (the slides cannot be told apart), with carcinoma in situ or dysplasia, or with another malignant tumour
are listed and not used. Slides: the case folder's files named slide_H&E_<n>.tiff (or slide_<magnification>_H&E_<n>.tiff).
The list holds case folder, class, kind, the site word and the slide names: none of the clinical text.
"""
import collections, json, re, sys
from huggingface_hub import HfApi
rows = json.load(open(sys.argv[1], encoding="utf-8"))
C = collections.Counter
SITE = re.compile(r"\b(oral cavity|oral mucosa|mouth|tongue|lingual|buccal|cheek mucosa|gingiv|gum\b|palat|lower lip|upper lip|vermilion|mandib|maxill|\bjaw|parotid|salivary|submandibular gland|sublingual|tonsil|oropharyn|laryn|vocal (cord|fold)|epiglott|nasopharyn|hypopharyn)")
RULES = [("metastasis", r"metasta"), ("several specimens", r"(^|\s)2[.)]\s"),
         ("precancer", r"in situ|dysplasia|leukoplakia"),
         ("scc", r"squamous cell carcinoma|squamous carcinoma"),
         ("other_cancer", r"carcinoma|lymphoma|melanoma|sarcoma|leukemia|leukaemia|plasmacytoma|myeloma|malignan|lymphoproliferative|blastoma(?<!ameloblastoma)"),
         ("benign_tumour", r"pleomorphic adenoma|warthin|adenolymphoma|basal cell adenoma|myoepithelioma|oncocytoma|cystadenoma|ameloblastoma|odontoma|papilloma|fibroma|hemangioma|haemangioma|lipoma|schwannoma|neurofibroma|neuroma|granular cell tumou?r|nevus|naevus|adenoma"),
         ("non_tumour", r"tonsillitis|hyperplasia|cyst|sialadenitis|sialoadenitis|inflammat|granuloma|polyp|keratosis|ulcer|mucocele|fibrosis|hypertrophy|abscess|necrosis|reactive")]
def classify(text):
    for name, pat in RULES:
        if re.search(pat, text):
            return name
    return "unclassified"
KINDS = [("pleomorphic adenoma", r"pleomorphic adenoma"), ("other benign salivary tumour", r"warthin|adenolymphoma|basal cell adenoma|myoepithelioma|oncocytoma|cystadenoma|adenoma"), ("benign jaw tumour", r"ameloblastoma|odontoma"),
         ("papilloma", r"papilloma"), ("tonsillitis or lymphoid hyperplasia", r"tonsillitis|lymphoid hyperplasia|follicular hyperplasia|hyperplasia of the (palatine |lymphoid )"), ("cyst", r"cyst")]
def kind(cls, text):
    if cls in ("benign_tumour", "non_tumour"):
        for name, pat in KINDS:
            if re.search(pat, text):
                return name
        return "other benign tumour" if cls == "benign_tumour" else "other non-tumour lesion"
    return cls
api = HfApi()
files = [f.rfilename for f in (api.dataset_info("histai/HISTAI-mixed", files_metadata=False).siblings or [])]
by_case = collections.defaultdict(list)
for f in files:
    if f.startswith("case_") and "/" in f:
        by_case[f.split("/")[0]].append(f.split("/")[1])
out = []
for r in rows:
    cm = str(r.get("case_mapping") or "")
    if "/HISTAI-mixed/" not in cm:
        continue
    t = str(r.get("conclusion") or "").lower()
    m = SITE.search(t)
    if not m:
        continue
    case = cm.split("/")[-1]
    he = sorted(s for s in by_case.get(case, []) if re.match(r"slide_(\d+X_)?H&E_\d+\.tiff$", s))
    cls = classify(t)
    out.append({"case": case, "cls": cls, "kind": kind(cls, t), "site": m.group(1), "he_slides": he, "other_slides": len(by_case.get(case, [])) - len(he)})
print("cases of HISTAI-mixed whose conclusion names a site of mouth, jaws, salivary glands, throat or larynx:", len(out))
for cls, n in C(r["cls"] for r in out).most_common():
    k = [r for r in out if r["cls"] == cls]
    print(f"   {cls:18s} {n:4d} cases, {sum(len(r['he_slides']) for r in k):4d} H&E slides, {sum(1 for r in k if r['he_slides']):4d} cases with at least one H&E slide; kinds {dict(C(r['kind'] for r in k).most_common(7))}")
use = [r for r in out if r["cls"] in ("scc", "benign_tumour", "non_tumour") and r["he_slides"]]
print("to be used:", len(use), "cases,", sum(len(r["he_slides"]) for r in use), "H&E slides; sites of the carcinomas:", dict(C(r["site"] for r in use if r["cls"] == "scc")))
print("H&E slides per case among those:", dict(sorted(C(len(r["he_slides"]) for r in use).items())))
target = sys.argv[2] if len(sys.argv) > 2 else str(__import__("pathlib").Path(__file__).resolve().parents[2] / "work" / "portability" / "lists" / "histai_mixed_cases.json")
json.dump(out, open(target, "w"), indent=0)
