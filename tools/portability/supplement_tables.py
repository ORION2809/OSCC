"""The supplement's tables, generated from the evidence files (docs/portability/evidence/*.json).

Used by build_manuscript.py: every {{NAME}} in docs/portability/SUPPLEMENT.src.md is replaced by the table of that name.
"""
from __future__ import annotations

import json
from pathlib import Path

EV = Path(__file__).resolve().parents[2] / "docs" / "portability" / "evidence"
PRIMARY = "primary: UNI + Phikon-v2, 0.40 and 0.57"
NAMES = {"rahman100": "Rahman 100×", "rahman400": "Rahman 400×", "orchid": "ORCHID, normal against carcinoma", "orchid_osmf": "ORCHID, OSMF against carcinoma", "tcga": "TCGA",
         "ndbfine": "NDB-UFES, fine", "ndbcoarse": "NDB-UFES, coarse", "alexandria400": "Alexandria 400× (development subset)", "ocdc": "OCDC", "cptac": "CPTAC",
         "alexandria 100x": "Alexandria 100× (held out)", "alexandria 400x": "Alexandria 400×, unseen OSCC images (held out)", "sinai, normal against OSCC": "SinaiU-OMP, normal against OSCC",
         "gumed, non-tumour against carcinoma": "Gdańsk, non-neoplastic against carcinoma", "sinai, normal and benign lesions against OSCC": "SinaiU-OMP, normal and benign against OSCC",
         "gumed, benign tumours against carcinoma": "Gdańsk, benign tumours against carcinoma", "gumed, all non-cancer against carcinoma": "Gdańsk, all non-malignant against carcinoma"}
KINDS = {"benign jaw tumour": "Benign odontogenic or jaw tumour", "benign salivary tumour": "Benign salivary gland tumour", "other benign tumour": "Other benign tumour", "papilloma": "Papilloma", "cyst": "Cyst",
         "inflamed tonsil or throat": "Inflamed tonsil or pharynx", "other non-tumour lesion": "Other non-neoplastic lesion"}


def load(name: str):
    return json.loads((EV / name).read_text())


def table(header: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def ablation() -> str:
    ab = load("ablation.json")
    cols = [("one pooled model, pooled standardisation", "Pooled"), ("one pooled model, then frozen self-training", "Pooled + ST"),
            ("single experts, mean", "Single, mean"), ("single experts, lowest", "Single, low"), ("single experts, highest", "Single, high"), ("plain average", "Average"),
            ("combination", "Ensemble"), ("frozen method", "Ensemble + ST"), ("version 2", "Ensemble + anchored ST")]
    cols = [(k.replace("self-training", "self-teaching") if k.replace("self-training", "self-teaching") in next(iter(ab["as_it_is"].values())) else k, h) for k, h in cols]
    out = []
    for key, mean_key, title in (("as_it_is", "mean_as_it_is", "At the datasets' own prevalence"), ("cancer_a_tenth", "mean_cancer_a_tenth", "Carcinoma subsampled to 10%")):
        rows = [[NAMES.get(n, n)] + [f"{r[k]:.3f}" for k, _ in cols] for n, r in ab[key].items()]
        rows.append(["**Mean**"] + [f"**{ab[mean_key][k]:.3f}**" for k, _ in cols])
        out.append(f"*{title}.*\n\n" + table(["Test setting"] + [h for _, h in cols], rows))
    return "\n\n".join(out)


def prevalence() -> str:
    pv = load("prevalence_dev.json")
    shares = [("own", "own"), ("0.50", "1/2"), ("0.25", "1/4"), ("0.10", "1/10"), ("0.05", "1/20"), ("0.02", "1/50")]
    rows = []
    for n, r in pv.items():
        if n == "summary":
            continue
        cells = []
        for s, _ in shares:
            c = r["cells"].get(s)
            cells.append("" if c is None else f"{c['agreement']:.3f} / {c['frozen adaptation']:.3f} / {c['anchored, soft']:.3f}")
        rows.append([f"{NAMES.get(n, n)} ({r['own_share']:.2f})"] + cells)
    m = pv["summary"]["mean_by_share"]
    rows.append(["**Mean**"] + [f"**{m[s]['agreement']:.3f} / {m[s]['frozen adaptation']:.3f} / {m[s]['anchored, soft']:.3f}**" for s, _ in shares])
    return table(["Test setting (own prevalence)"] + [h for _, h in shares], rows)


def benign() -> str:
    sb, ba = load("scoreboard.json"), load("confirm_gumed_benign_aware.json")["all non-cancer slides against squamous cell carcinoma"]
    g = sb["gumed_confirmation"]
    rows = []
    for q in ("benign tumours against squamous cell carcinoma", "non-tumour tissue against squamous cell carcinoma"):
        for k, r in g[q]["by_kind_of_non_cancer_slide"].items():
            a = r["auroc_against_cancer"]
            aux = ba["two judges teach"]["by_kind"].get(k, {}).get("auroc_against_cancer", [None])[0]
            base = ba["frozen"]["by_kind"].get(k, {}).get("auroc_against_cancer", [None])[0]
            rows.append([f"Gdańsk: {KINDS.get(k, k)}", f"{r['slides']} ({r['cases']} cases)", f"{a[0]:.3f} [{a[1][0]:.3f}–{a[1][1]:.3f}]", f"{r['share_called_cancer']:.2f}",
                         "" if aux is None else f"{base:.3f} to {aux:.3f}"])
    for k, r in sb["sinai_confirmation"]["normal and benign lesions against OSCC"]["extra_not_in_the_plan"].items():
        if isinstance(r, dict) and "auroc_against_cancer" in r:
            a = r["auroc_against_cancer"]
            rows.append([f"SinaiU-OMP: {k}", r["pictures"], f"{a[0]:.3f} [{a[1][0]:.3f}–{a[1][1]:.3f}]", f"{r['share_called_cancer']:.2f}", ""])
    return table(["Type of negative image", "Images", "AUROC against carcinoma, pre-specified method", "Proportion called positive", "With auxiliary classifier (run on all negatives)"], rows)


def zero_shot() -> str:
    z = load("zero_shot_plip.json")
    return table(["Test set", "Short prompts", "Sentence prompts"], [[NAMES.get(k, k.replace("ndbcoarse", "NDB-UFES, coarse").replace("ndbfine", "NDB-UFES, fine")), f"{v['short']['auroc']:.3f}", f"{v['sentences']['auroc']:.3f}"]
                                                                       for k, v in z.items()])


def self_check() -> str:
    sc = load("self_check.json")
    rows = [[NAMES.get(n, n), f"{r['auroc_combination']:.3f}", f"{r['agreement']:.3f}", f"{r['leading']:.3f}", f"{r['two groups']:.2f}", f"{r['cancer_share']:.2f}"]
            for n, r in sorted(sc["collections"].items(), key=lambda kv: kv[1]["auroc_combination"])]
    s = sc["summary"]
    rows.append(["**Spearman correlation with AUROC**", "", f"**{s['agreement']['spearman_with_auroc']:+.2f}**", f"**{s['leading']['spearman_with_auroc']:+.2f}**", f"**{s['two groups']['spearman_with_auroc']:+.2f}**", ""])
    t = sc["summary_cancer_a_tenth"]
    rows.append(["Same, carcinoma subsampled to 10%", "", f"{t['agreement']['spearman_with_auroc']:+.2f}", f"{t['leading']['spearman_with_auroc']:+.2f}", f"{t['two groups']['spearman_with_auroc']:+.2f}", ""])
    return table(["Test setting", "AUROC of the ensemble", "Mean pairwise correlation", "Leading-component share", "Mixture separation (Ashman's D)", "Prevalence"], rows)


def resolution() -> str:
    st = load("scale_tool_check.json")
    rows = [[f"Multi-OSCC, ratio {k} magnification", f"{v['true']:.2f}", f"{v['read']:.2f}", f"{v['within_10']:.0%} / {v['within_25']:.0%} of sections within 10% / 25%"]
            for k, v in st["Rahman + TCGA"].items() if isinstance(v, dict) and "true" in v]
    rows.append(["Rahman 100×, no Rahman tile in the bank (µm per pixel)", "0.64", f"{st['TCGA only']['rahman100']:.3f}", ""])
    rows.append(["Rahman 400×, no Rahman tile in the bank (µm per pixel)", "0.16", f"{st['TCGA only']['rahman400']:.3f}", "the bank then holds nothing finer than 0.25 µm per pixel"])
    h = st["tcga_hospitals_held_out"]
    rows.append(["TCGA tiles from hospitals held out of the bank", "stated in the file", f"typical error factor {h['typical_error_factor']:.2f}", f"{h['within_25']:.0%} of single tiles within 25%"])
    return table(["Check", "True", "Estimated", "Note"], rows)


def tool() -> str:
    nl = load("new_lab_check_scores.json")
    rows = [["CPTAC, stored features: maximum difference from the pre-specified method, per slide", f"{nl['largest_difference_between_the_tool_and_the_frozen_method']:g}", "", ""]]
    order = ["sinai_normal_and_oscc_ten_normal_scales_as_stored", "sinai_whole_ten_normal_scales_as_stored", "sinai_whole_ten_of_all_non_cancer_scales_as_stored",
             "sinai_normal_and_oscc_ten_normal_scale_read_by_the_tool", "sinai_whole_ten_normal_scale_read_by_the_tool"]
    label = {order[0]: "SinaiU-OMP, normal and OSCC; resolution as stored; ten normal reference images", order[1]: "SinaiU-OMP, all images; resolution as stored; ten normal reference images",
             order[2]: "SinaiU-OMP, all images; resolution as stored; ten reference images from all negatives", order[3]: "SinaiU-OMP, normal and OSCC; resolution estimated by the tool",
             order[4]: "SinaiU-OMP, all images; resolution estimated by the tool"}
    files = {f.stem.replace("new_lab_check_evaluate_", ""): f for f in EV.glob("new_lab_check_evaluate_*.json")}
    for tag in order + sorted(t for t in files if t not in order):
        if tag in files:
            r = load(files[tag].name)
            rows.append([label.get(tag, tag.replace("_", " ")), " / ".join(f"{r[m]['auroc_all_pictures']:.3f}" for m in ("combination", "frozen", "version2")),
                         " / ".join(f"{r[m]['sensitivity']:.2f}" for m in ("combination", "frozen", "version2")), " / ".join(f"{r[m]['specificity']:.2f}" for m in ("combination", "frozen", "version2"))])
    return table(["Run from original image files", "AUROC: ensemble / + self-training / + anchored", "Sensitivity", "Specificity"], rows)


def grading() -> str:
    sb = load("scoreboard.json")
    label = {"orchid_clean": "ORCHID, 1280×960 images (India)", "tcga": "TCGA (mostly USA)", "multioscc": "Multi-OSCC (China)"}
    rows = [[label[k], f"{r['held_out'][0]:.2f} [{r['held_out'][1][0]:.2f}–{r['held_out'][1][1]:.2f}]", f"{r['inside'][0]:.2f} [{r['inside'][1][0]:.2f}–{r['inside'][1][1]:.2f}]"] for k, r in sb["grading_by_patient"].items()]
    c = sb["grading_confirmation"]
    ch = c["candidates"][c["choice"]["chosen"]]["adapted"]["by_patient"]
    rows.append([f"CPTAC, held out; resolution chosen beforehand ({c['choice']['chosen']} µm per pixel)", f"{ch[0]:.2f} [{ch[1][0]:.2f}–{ch[1][1]:.2f}]", ""])
    return table(["Dataset held out", "Other datasets only", "In-domain reference"], rows)


def orchid_patient() -> str:
    pl = load("patient_level.json")
    rows = []
    for q, r in pl.items():
        d = r["draw2"]
        h, i = d["held_out_clean_camera"], d["inside_clean_camera"]
        rows.append([q[0].upper() + q[1:], f"{h['patients'][0]} / {h['patients'][1]}", f"{h['by_picture'][0]:.3f}", f"{h['by_patient'][0]:.3f} [{h['by_patient'][1][0]:.3f}–{h['by_patient'][1][1]:.3f}]",
                     f"{i['by_patient'][0]:.3f} [{i['by_patient'][1][0]:.3f}–{i['by_patient'][1][1]:.3f}]"])
    return table(["Question (1280×960 images)", "Patients, negative / positive", "Method, by image", "Method, by patient", "In-domain, by patient"], rows)


def variants() -> str:
    va = load("variants_draw2.json")
    cols = [("uni 0.40", "UNI, 0.40"), ("uni both", "UNI, 0.40 + 0.57"), ("phikon both", "Phikon-v2, 0.40 + 0.57"), ("uni+phikon 0.40", "Both encoders, 0.40"), ("uni+phikon both", "Both encoders, 0.40 + 0.57 (final)")]
    rows = [[NAMES.get(n, n)] + [f"{r[k][1]:.3f}" for k, _ in cols] for n, r in va.items()]
    rows.append(["**Mean**"] + [f"**{sum(r[k][1] for r in va.values()) / len(va):.3f}**" for k, _ in cols])
    return table(["Test set"] + [h for _, h in cols], rows)


def uda() -> str:
    """Published label-free adaptation methods beside this study's rows, on the same pools (uda_baselines.py and ablation.py)."""
    ub, ab = load("uda_baselines.json"), load("ablation.json")
    rows_ub = [("pooled model", "Pooled classifier, no adaptation"), ("test-time normalisation", "Test-time normalisation (AdaBN)"), ("CORAL", "CORAL"), ("T3A, M = 20", "T3A, M = 20"),
               ("T3A, M = 100", "T3A, M = 100"), ("T3A, no filter", "T3A, no filter"), ("Tent, online", "Tent, online"), ("Tent, offline", "Tent, offline"), ("SHOT", "SHOT"), ("DANN", "DANN")]
    rows_ab = [("one pooled model, then frozen self-teaching", "Pooled classifier + self-training (this study's step)"), ("combination", "Ensemble (this study)"),
               ("frozen method", "Ensemble + self-training (this study, pre-specified)"), ("version 2", "Ensemble + anchored self-training (this study)")]
    sources = [(ub, k, label) for k, label in rows_ub]
    extra = EV / "uda_baselines_extra.json"
    if extra.exists():                                               # the row added after the comparison was read, placed under the row it repeats
        at = next(i for i, (_, k, _) in enumerate(sources) if k == "SHOT") + 1
        sources.insert(at, (load(extra.name), "SHOT, learning rate 0.001", "SHOT, learning rate 0.001 (added afterwards)"))
    sources += [(ab, k, label) for k, label in rows_ab]
    out = []
    for src, key, label in sources:
        cells = [label]
        for block in ("as_it_is", "cancer_a_tenth"):
            names = list(ub[block])
            vals = [src[block][n][key] for n in names]
            base = [ub[block][n]["pooled model"] for n in names]
            cells += [f"{sum(vals) / len(vals):.3f} ({min(vals):.3f})", "" if key == "pooled model" else f"{sum(v > b for v, b in zip(vals, base))} of {len(vals)}"]
        out.append(cells)
    return table(["Method", "Own prevalence: mean (lowest)", "Above pooled", "Carcinoma 10%: mean (lowest)", "Above pooled"], out)


SUBGROUP_SETS = (("tcga", "TCGA-HNSC, by WSI (leave-one-dataset-out)", "frozen method"), ("cptac", "CPTAC-HNSCC, by WSI (held out)", "frozen method"),
                 ("gumed, non-tumour against carcinoma", "Gdańsk, non-neoplastic against carcinoma, by WSI (held out)", "frozen method"),
                 ("gumed, non-tumour against carcinoma", "Gdańsk, non-neoplastic against carcinoma, by case (held out)", "frozen method, by case"))


def who() -> str:
    """Age and sex of the patients or cases behind the positive and the negative images, where a dataset publishes them."""
    sg = load("subgroups.json")
    rows = []
    for key, title in (("tcga", "TCGA-HNSC"), ("cptac", "CPTAC-HNSCC"), ("gumed, non-tumour against carcinoma", "Gdańsk")):
        for side, label in (("cancer", "carcinoma"), ("not_cancer", "normal tissue" if key != "gumed, non-tumour against carcinoma" else "non-neoplastic")):
            w = sg[key]["who"][side]
            rows.append([f"{title}, {label}", w["pictures"], w["patients_or_cases"], f"{w['age_median']:.0f} ({w['age_range'][0]}–{w['age_range'][1]})" + (f"; {w['age_missing']} not stated" if w["age_missing"] else ""),
                         f"{w['female']} / {w['male']}" + (f"; {w['sex_missing']} not stated" if w["sex_missing"] else "")])
    return table(["Dataset and class", "WSIs", "Patients or cases", "Age in years, median (range)", "Female / male"], rows)


def subgroups() -> str:
    sg = load("subgroups.json")
    cols = ("all", "female", "male", "under 60", "60 or over")
    rows = []
    for key, title, method in SUBGROUP_SETS:
        cells = []
        for c in cols:
            r = sg[key][method][c]
            n = f"{r['patients_or_cases'][0]} / {r['patients_or_cases'][1]}"
            cells.append(f"too few ({n})" if r["auroc"] is None else f"{r['auroc']:.3f} [{r['ci'][0]:.3f}–{r['ci'][1]:.3f}] ({n})")
        rows.append([title] + cells)
    return table(["Dataset and unit", "All", "Female", "Male", "Under 60 years", "60 years or over"], rows)


def by_site() -> str:
    sg = load("subgroups.json")
    rows = []
    for key, title in (("tcga", "TCGA-HNSC (leave-one-dataset-out)"), ("cptac", "CPTAC-HNSCC (held out)")):
        cells = []
        for site in ("mouth", "larynx", "throat"):
            r = sg[key]["frozen method, by site"][site]
            n = f"{r['patients_or_cases'][0]} / {r['patients_or_cases'][1]}"
            cells.append(f"too few ({n})" if r["auroc"] is None else f"{r['auroc']:.3f} [{r['ci'][0]:.3f}–{r['ci'][1]:.3f}] ({n})")
        rows.append([title] + cells)
    return table(["Dataset", "Oral cavity", "Larynx", "Oropharynx or hypopharynx"], rows)


TILE_QUESTIONS = (("non-tumour slides against carcinoma", "Non-neoplastic"), ("benign tumours against carcinoma", "Benign tumours"), ("all non-cancer slides against carcinoma", "All non-malignant"))
TILE_SUMMARY = {"top 30%": "mean of top 30%", "top 10%": "mean of top 10%", "top 5 tiles": "mean of top 5", "highest tile": "maximum"}


def tiles_grid() -> str:
    """The twelve pairs of the tile study: the ensemble by WSI and by case on the three Gdańsk questions, and the rule."""
    ts = load("tiles_study.json")
    rows = []
    for pair, res in ts["pairs"].items():
        n, summary = pair.split(" tiles | ")
        cells = [n, TILE_SUMMARY[summary]]
        for q, _ in TILE_QUESTIONS:
            c = res[q]["combination"]
            cells.append(f"{c['by_slide']:.3f} / {c['by_case']:.3f}")
        mean = f"{ts['mean_by_slide_combination'][pair]:.3f}"
        mark = "tested setting" if pair == "16 tiles | top 30%" else "yes" if ts["qualifies"][pair] else "no"
        if pair == ts["chosen_by_the_rule"]:
            cells, mean, mark = [f"**{c}**" for c in cells], f"**{mean}**", "**yes: selected**"
        rows.append(cells + [mean, mark])
    return table(["Tiles", "Summary of tile scores"] + [f"{t}: by WSI / by case" for _, t in TILE_QUESTIONS] + ["Mean by WSI", "Meets the rule"], rows)


def tiles_more() -> str:
    """The tested and the selected pair beside a like-for-like in-domain reference (tiles_more.py): one table per question."""
    tm = load("tiles_more.json")["gumed"]
    methods = (("combination", "ensemble"), ("frozen self-teaching", "+ self-training"), ("version 2", "+ anchored self-training"), ("trained inside", "in-domain reference"))
    iv = lambda v: f"{v[0]:.3f} [{v[1]:.3f}–{v[2]:.3f}]"
    blocks = []
    for q, title in TILE_QUESTIONS:
        rows = []
        for pair, label in (("16 tiles, top 30%", "16 tiles, top 30%"), ("64 tiles, highest tile", "64 tiles, maximum")):
            for key, name in methods:
                r = tm[q][pair][key]
                gap = "" if key == "trained inside" else f"{r['minus_trained_inside_by_case'][0]:+.3f} [{r['minus_trained_inside_by_case'][1]:+.3f} to {r['minus_trained_inside_by_case'][2]:+.3f}]".replace("-", "−")
                rows.append([f"{label}: {name}", iv(r["by_slide"]), iv(r["by_case"]), gap, f"{r['sensitivity_specificity_ten_slides'][0]:.2f} / {r['sensitivity_specificity_ten_slides'][1]:.2f}"])
        n = tm[q]["64 tiles, highest tile"]
        title = {"Benign tumours": "Benign-tumour"}.get(title, title)
        blocks.append(f"*{title} WSIs against carcinoma ({n['slides'][0]} / {n['slides'][1]} WSIs; {n['cases'][0]} / {n['cases'][1]} cases).*\n\n" +
                      table(["Setting and method", "AUROC by WSI", "AUROC by case", "Difference from in-domain, by case", "Sens. / spec."], rows))
    return "\n\n".join(blocks)


def tiles_tcga() -> str:
    tm = load("tiles_more.json")["tcga_slide_files"]
    rows = []
    for pair, label in (("16 tiles, top 30%", "16, mean of top 30%"), ("64 tiles, highest tile", "64, maximum")):
        for key, name in (("combination", "Ensemble"), ("frozen self-teaching", "Ensemble + self-training"), ("version 2", "Ensemble + anchored self-training")):
            r = tm[pair][key]
            rows.append([label, name, f"{r['by_slide']:.3f}", f"{r['sensitivity_specificity_ten_slides'][0]:.2f} / {r['sensitivity_specificity_ten_slides'][1]:.2f}"])
    return table(["Tiles, summary", "Method", "AUROC by WSI", "Sensitivity / specificity"], rows)


def tiles_rare() -> str:
    tr = load("tiles_rare.json")
    rows = []
    for q, title in TILE_QUESTIONS:
        r = tr[q]
        for pair, label in (("16 tiles, top 30%", "16 tiles, top 30%"), ("64 tiles, highest tile", "64 tiles, maximum")):
            rows.append([f"{title} ({r['pools_not_cancer_cancer'][0][0]} / {r['pools_not_cancer_cancer'][0][1]})", label] + [f"{r[pair][m]['by_slide']:.3f}" for m in ("combination", "frozen self-teaching", "version 2")] +
                        [f"{r[pair]['version 2']['sensitivity_specificity_ten_slides'][0]:.2f} / {r[pair]['version 2']['sensitivity_specificity_ten_slides'][1]:.2f}"])
    return table(["Negative WSIs (negative / positive WSIs per subsample)", "Setting", "Ensemble", "Ensemble + self-training", "Ensemble + anchored self-training", "Sens. / spec., anchored"], rows)


TABLES = {"TILES_RARE": tiles_rare, "UDA": uda, "WHO": who, "SUBGROUPS": subgroups, "BY_SITE": by_site, "TILES_GRID": tiles_grid, "TILES_MORE": tiles_more, "TILES_TCGA": tiles_tcga, "ABLATION": ablation, "PREVALENCE": prevalence, "BENIGN": benign, "ZERO_SHOT": zero_shot, "SELF_CHECK": self_check, "RESOLUTION": resolution, "TOOL": tool, "GRADING": grading,
          "ORCHID_PATIENT": orchid_patient, "VARIANTS": variants}
