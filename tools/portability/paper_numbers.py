"""Every number the manuscript quotes, pulled from the evidence files by this script, with the file and field it came from.

  python tools/portability/paper_numbers.py        # writes docs/portability/PAPER_NUMBERS.md

The manuscript (docs/portability/MANUSCRIPT.md) refers to the item numbers of this sheet. Nothing here is typed by
hand: if an evidence file changes, run this again and compare.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
EV = REPO / "docs" / "portability" / "evidence"
PRIMARY = "primary: UNI + Phikon-v2, 0.40 and 0.57"
rows: list[str] = []
count = {"n": 0}


def load(name: str):
    return json.loads((EV / name).read_text())


def section(title: str) -> None:
    count["title"] = title                                           # written with its first item, so that a section without items leaves no heading


def item(what: str, value, source: str) -> None:
    if count.get("title"):
        rows.append(f"\n## {count.pop('title')}\n\n| Item | What | Value | Evidence file and field |\n|---|---|---|---|")
    count["n"] += 1
    rows.append(f"| N{count['n']} | {what} | {value} | `{source}` |")


def ci(a: float, c: list[float]) -> str:
    return f"{a:.3f} [{c[0]:.3f}-{c[1]:.3f}]"


def main() -> int:
    sb = load("scoreboard.json")
    best = lambda d: max(d.values(), key=lambda v: v[0])

    section("ORCHID: class and camera; scale; the overlapping test set")
    oc = load("orchid_class_by_camera.json")
    total = sum(sum(v.values()) for v in oc["images"].values())
    item("ORCHID images counted", total, "orchid_class_by_camera.json: images")
    for cls, sizes in oc["images"].items():
        item(f"ORCHID {cls}: images by image size", ", ".join(f"{k} {v}" for k, v in sorted(sizes.items())), f"orchid_class_by_camera.json: images.{cls}")
    item("Rule that looks only at image size", json.dumps(oc["size_only_rule"]), "orchid_class_by_camera.json: size_only_rule")
    se = load("scale_effect.json")
    item("Rahman pictures used after removing duplicates", se["n"], "scale_effect.json: n")
    for prep, name in (("whole", "whole image squashed to 224 px"), ("nd11d", "nuclei at 11 px, up to 16 tiles"), ("nd16d", "nuclei at 16 px, up to 16 tiles")):
        a, b = se["across"][prep]["400x_to_100x"], se["across"][prep]["100x_to_400x"]
        item(f"Rahman 400x to 100x / 100x to 400x, {name}", f"{ci(a[0], a[1])} / {ci(b[0], b[1])}", f"scale_effect.json: across.{prep}")
        item(f"Rahman inside one magnification, {name}", f"400x {se['inside'][prep]['400x']:.3f}, 100x {se['inside'][prep]['100x']:.3f}", f"scale_effect.json: inside.{prep}")
    for k, v in se["to_orchid"].items():
        for src, r in v.items():
            if isinstance(r, dict) and "clean_camera" in r:
                item(f"Rahman {src} to ORCHID, {k}: clean camera / all cameras", f"{ci(r['clean_camera'][0], r['clean_camera'][1])} / {r['all_cameras']:.3f}", f"scale_effect.json: to_orchid.{k}.{src}")
    lin = load("lineage_oscc_normal_vs_rahman_archives.json")
    kag = {(Path(n).name, size, crc) for n, size, crc in lin["oscc_normal"]}
    rah = [(Path(n).name, size, crc) for n, size, crc in lin["rahman"]]
    inside = sum(1 for r in rah if r in kag)
    aug = sum(1 for n, _, _ in lin["oscc_normal"] if Path(n).name.startswith("aug_"))
    item("Files in the Kaggle set oscc-normal / of them named aug_*", f"{len(lin['oscc_normal'])} / {aug}", "lineage_oscc_normal_vs_rahman_archives.json: oscc_normal")
    item("Rahman repository files found in it with the same name, size and CRC-32", f"{inside} of {len(rah)}", "lineage_oscc_normal_vs_rahman_archives.json")
    ry = load("rahman_yardstick.json")
    for mag in ("100x", "400x"):
        r = ry[mag]["inside"]
        item(f"Rahman {mag}, trained inside: single pictures held out / a fifth of the numbering held out",
             f"{ci(*r['single pictures held out'])} / {ci(*r['a fifth of the numbering held out'])}", f"rahman_yardstick.json: {mag}.inside")

    section("Each collection held out in turn (frozen setting, second draw)")
    for key in ("tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid_osmf", "orchid", "rahman100", "rahman400"):
        r = sb[key]
        f = r["draw2_both_encoders_two_scales"]
        item(f"{key}: not cancer / cancer", f"{r['n'][0]} / {r['n'][1]}", f"scoreboard.json: {key}.n")
        item(f"{key}: the method, no label", ci(f["auroc"], f["ci"]), f"scoreboard.json: {key}.draw2_both_encoders_two_scales")
        item(f"{key}: combination before self-teaching", ci(r["combined_only_draw2_frozen"]["auroc"], r["combined_only_draw2_frozen"]["ci"]), f"scoreboard.json: {key}.combined_only_draw2_frozen")
        item(f"{key}: trained inside", ci(r["inside"][0], r["inside"][1]), f"scoreboard.json: {key}.inside")
        item(f"{key}: sensitivity / specificity, ten non-cancer pictures", " / ".join(f"{v:.3f}" for v in r["sensitivity_specificity_ten_pictures"]), f"scoreboard.json: {key}.sensitivity_specificity_ten_pictures")
        if "same_camera" in f:
            item(f"{key}: within one camera or hospital", f"{f['same_camera']:.3f}", f"scoreboard.json: {key}.draw2_both_encoders_two_scales.same_camera")
    gaps = [sb[k]["inside"][0] - sb[k]["draw2_both_encoders_two_scales"]["auroc"] for k in ("tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid_osmf", "orchid", "rahman100", "rahman400")]
    item("Nine sets: inside minus method, smallest / largest / mean", f"{min(gaps):+.3f} / {max(gaps):+.3f} / {np.mean(gaps):+.3f}", "scoreboard.json (computed)")
    pl = load("patient_level.json")
    for q, r in pl.items():
        d = r["draw2"]
        item(f"ORCHID by patient, {q}: held out, clean camera / trained inside, clean camera",
             f"{ci(*d['held_out_clean_camera']['by_patient'])} / {ci(*d['inside_clean_camera']['by_patient'])} (patients {d['held_out_clean_camera']['patients'][0]} / {d['held_out_clean_camera']['patients'][1]})",
             f"patient_level.json: {q}.draw2")

    section("Collections kept aside (settings fixed beforehand, each run once)")
    c = sb["cptac_confirmation"]
    item("CPTAC: slides not cancer / cancer; patients", f"{c['slides'][0]} / {c['slides'][1]}; {c['patients']}", "scoreboard.json: cptac_confirmation")
    item("CPTAC: the method", ci(c[PRIMARY]["adapted"]["auroc"], c[PRIMARY]["adapted"]["ci"]), f"scoreboard.json: cptac_confirmation.{PRIMARY}.adapted")
    item("CPTAC: combination before self-teaching", ci(c[PRIMARY]["combined"]["auroc"], c[PRIMARY]["combined"]["ci"]), f"scoreboard.json: cptac_confirmation.{PRIMARY}.combined")
    item("CPTAC: trained inside (better scale)", ci(*best(c["inside"])), "scoreboard.json: cptac_confirmation.inside")
    item("CPTAC: sensitivity / specificity, ten normal slides", " / ".join(f"{v:.3f}" for v in c[PRIMARY]["sensitivity_specificity_ten_slides"]), "scoreboard.json: cptac_confirmation")
    for name, r in c["extra_not_in_the_plan"].items():
        item(f"CPTAC, added after the run: {name}", ci(r["adapted"]["auroc"], r["adapted"]["ci"]), f"scoreboard.json: cptac_confirmation.extra_not_in_the_plan.{name}")
    for block, label in (("alexandria_confirmation", "Alexandria"), ("sinai_confirmation", "SinaiU-OMP"), ("sinai_each_extra", "SinaiU-OMP, scale read per picture (added after the run)"), ("gumed_confirmation", "Gdańsk")):
        for q, r in sb[block].items():
            if not isinstance(r, dict) or PRIMARY not in r:
                continue
            n = r.get("pictures") or r.get("slides")
            item(f"{label}, {q}: not cancer / cancer", f"{n[0]} / {n[1]}", f"scoreboard.json: {block}.{q}")
            item(f"{label}, {q}: the method", ci(r[PRIMARY]["adapted"]["auroc"], r[PRIMARY]["adapted"]["ci"]), f"scoreboard.json: {block}.{q}.{PRIMARY}.adapted")
            item(f"{label}, {q}: combination before self-teaching", ci(r[PRIMARY]["combined"]["auroc"], r[PRIMARY]["combined"]["ci"]), f"scoreboard.json: {block}.{q}.{PRIMARY}.combined")
            item(f"{label}, {q}: trained inside (better scale)", ci(*best(r["inside"])), f"scoreboard.json: {block}.{q}.inside")
            ss = r[PRIMARY].get("sensitivity_specificity_ten_pictures") or r[PRIMARY].get("sensitivity_specificity_ten_slides")
            if ss:
                item(f"{label}, {q}: sensitivity / specificity", " / ".join(f"{v:.3f}" for v in ss), f"scoreboard.json: {block}.{q}.{PRIMARY}")
            item(f"{label}, {q}: passed (within 0.03 of inside)", r.get("passed"), f"scoreboard.json: {block}.{q}.passed")
            earlier = r.get("UNI, 0.40 (earlier setting)")
            if earlier:
                item(f"{label}, {q}: one encoder, one scale (earlier setting)", ci(earlier["adapted"]["auroc"], earlier["adapted"]["ci"]), f"scoreboard.json: {block}.{q}.UNI, 0.40 (earlier setting)")
    g = sb["gumed_confirmation"]
    item("Gdańsk slides by class", json.dumps(g["slides_by_class"]), "scoreboard.json: gumed_confirmation.slides_by_class")
    for q in ("non-tumour tissue against squamous cell carcinoma", "benign tumours against squamous cell carcinoma"):
        for k, r in g[q]["by_kind_of_non_cancer_slide"].items():
            item(f"Gdańsk, {q.split(' against')[0]}, {k}: AUROC against carcinoma; share called cancer; slides",
                 f"{ci(*r['auroc_against_cancer'])}; {r.get('share_called_cancer')}; {r['slides']} slides of {r['cases']} cases", f"scoreboard.json: gumed_confirmation.{q}.by_kind_of_non_cancer_slide.{k}")
    for k, r in g["non-tumour tissue against squamous cell carcinoma"]["by_site_of_the_cancer"].items():
        item(f"Gdańsk, carcinoma of the {k} against the non-tumour slides: AUROC; slides and cases", f"{ci(*r['auroc_against_non_cancer'])}; {r['slides']} slides of {r['cases']} cases",
             f"scoreboard.json: gumed_confirmation.non-tumour tissue against squamous cell carcinoma.by_site_of_the_cancer.{k}")
    gc = load("gumed_by_case.json")
    for q, r in gc.items():
        item(f"Gdańsk by case (added after), {q}: frozen / round 2 / round 3 / inside",
             " / ".join(f"{r[m]['by_case_mean'][0]:.3f}" for m in ("frozen method", "two judges teach, round 2", "two judges teach, round 3", "trained inside Gdańsk")) + f" (cases {r['cases'][0]} / {r['cases'][1]})",
             f"gumed_by_case.json: {q}")

    section("Benign tumours and the second judge")
    ba = load("confirm_gumed_benign_aware.json")
    item("Recipe fixed before the run", ba["choice"]["written"], "confirm_gumed_benign_aware.json: choice.written")
    for q in ("non-tumour tissue against squamous cell carcinoma", "benign tumours against squamous cell carcinoma", "all non-cancer slides against squamous cell carcinoma"):
        r = ba[q]
        item(f"Gdańsk, {q}: frozen / second judge alone / two judges",
             " / ".join(ci(r[m]["adapted"]["auroc"], r[m]["adapted"]["ci"]) for m in ("frozen", "second judge alone", "two judges teach")), f"confirm_gumed_benign_aware.json: {q}")
        item(f"Gdańsk, {q}: gain of two judges over frozen", f"{r['gain_over_frozen'][0]:+.3f} [{r['gain_over_frozen'][1]:+.3f} to {r['gain_over_frozen'][2]:+.3f}]", f"confirm_gumed_benign_aware.json: {q}.gain_over_frozen")
        item(f"Gdańsk, {q}: sensitivity / specificity frozen; two judges",
             "; ".join(" / ".join(f"{v:.3f}" for v in r[m]["sensitivity_specificity_ten_pictures"]) for m in ("frozen", "two judges teach")), f"confirm_gumed_benign_aware.json: {q}")
        item(f"Gdańsk, {q}: teaching pictures", json.dumps(r["teaching_pictures"]), f"confirm_gumed_benign_aware.json: {q}.teaching_pictures")
    r = ba["all non-cancer slides against squamous cell carcinoma"]
    for k in r["frozen"]["by_kind"]:
        item(f"Gdańsk, all non-cancer run, {k}: frozen to two judges (slides)",
             f"{r['frozen']['by_kind'][k]['auroc_against_cancer'][0]:.3f} to {r['two judges teach']['by_kind'][k]['auroc_against_cancer'][0]:.3f} ({r['frozen']['by_kind'][k]['pictures']})",
             f"confirm_gumed_benign_aware.json: all non-cancer.by_kind.{k}")
    d3 = load("benign_aware_develop3.json")
    item("Round 3, chosen by the rule", d3["chosen_by_the_rule"], "benign_aware_develop3.json: chosen_by_the_rule")
    ch = d3["chosen_by_the_rule"]
    for q, r in d3["questions"].items():
        item(f"Round 3 (development), {q}: frozen to chosen", f"{r['frozen']:.3f} to {r[ch]:.3f}", f"benign_aware_develop3.json: questions.{q}")
    item("Round 3 (development): nine-set mean frozen / chosen; largest loss on one set", f"{d3['summary']['frozen']['nine_sets_mean']:.3f} / {d3['summary'][ch]['nine_sets_mean']:.3f}; {d3['summary'][ch]['largest_loss_on_one_set']:+.3f}",
         "benign_aware_develop3.json: summary")
    item("A benign-tumour detector carried between the two labs", json.dumps({k: v["benign_tumours_against_the_rest"] for k, v in d3["benign_detector"].items()}), "benign_aware_develop3.json: benign_detector")
    sf = load("benign_aware_safety.json")
    for q, r in sf.items():
        if isinstance(r, dict) and "frozen" in r:
            item(f"Safety check (run once), {q}: frozen to two judges (round 3)", f"{ci(r['frozen']['auroc'], r['frozen']['ci'])} to {ci(r['two judges teach']['auroc'], r['two judges teach']['ci'])}", f"benign_aware_safety.json: {q}")
            ch_key = next((k for k in r if k.startswith("cha")), None)
            if ch_key:
                item(f"Safety check, {q}: change", json.dumps(r[ch_key]), f"benign_aware_safety.json: {q}.{ch_key}")

    section("What each part is worth (ablation, 14 scored collections)")
    ab = load("ablation.json")
    for key, label in (("mean_as_it_is", "as they are"), ("mean_cancer_a_tenth", "cancer a tenth")):
        for m in ("one pooled model, pooled standardisation", "one pooled model, own standardisation", "single experts, mean", "single experts, lowest", "single experts, highest",
                  "plain average", "combination", "frozen method", "version 2"):
            item(f"Mean over the collections, {label}: {m}", f"{ab[key][m]:.3f}", f"ablation.json: {key}.{m}")
    for k, v in ab["steps_as_it_is"].items():
        item(f"Step, as they are: {k}", f"{v:+.3f}", f"ablation.json: steps_as_it_is.{k}")
    d = {n: r["combination"] - r["one pooled model, pooled standardisation"] for n, r in ab["as_it_is"].items()}
    lo, hi = min(d, key=d.get), max(d, key=d.get)
    item("Combination minus one pooled model, per collection: lowest / highest", f"{d[lo]:+.3f} ({lo}) / {d[hi]:+.3f} ({hi})", "ablation.json: as_it_is (computed)")
    d = {n: r["version 2"] - r["one pooled model, pooled standardisation"] for n, r in ab["as_it_is"].items()}
    lo, hi = min(d, key=d.get), max(d, key=d.get)
    item("Version 2 minus one pooled model, per collection: lowest / highest", f"{d[lo]:+.3f} ({lo}) / {d[hi]:+.3f} ({hi})", "ablation.json: as_it_is (computed)")
    item("Collections with cancer thinned to a tenth", len(ab["cancer_a_tenth"]), "ablation.json: cancer_a_tenth")
    fp = load("few_pictures.json")
    worst10 = min(r["10"]["19_of_20"] - r["all"] for r in fp.values())
    mean10 = float(np.mean([r["10"]["mean"] - r["all"] for r in fp.values()]))
    item("Weights read from ten pictures: mean change of the combination / worst 19-of-20 drawing, over the collections", f"{mean10:+.3f} / {worst10:+.3f}", "few_pictures.json (computed)")

    section("When cancer is rare")
    pv = load("prevalence_dev.json")
    s = pv["summary"]
    for share, row in s["mean_by_share"].items():
        item(f"Mean over collections at share {share}: combination / frozen self-teaching / anchored (version 2)", f"{row['agreement']:.3f} / {row['frozen adaptation']:.3f} / {row['anchored, soft']:.3f}", f"prevalence_dev.json: summary.mean_by_share.{share}")
    for m in ("frozen adaptation", "anchored, soft", "anchored, at least 15", "smoothing"):
        item(f"Largest loss against the combination in one cell: {m}", f"{s['largest_loss_against_agreement_in_one_cell'][m]:+.3f}", f"prevalence_dev.json: summary.largest_loss_against_agreement_in_one_cell.{m}")
        item(f"Mean over all cells: {m}", f"{s['mean_over_all_cells'][m]:.3f}", f"prevalence_dev.json: summary.mean_over_all_cells.{m}")
    item("Chosen by the rule written before the run", s["chosen"], "prevalence_dev.json: summary.chosen")
    for name in ("cptac", "sinai, normal against OSCC", "gumed, non-tumour against carcinoma", "ocdc"):
        cells = pv[name]["cells"]
        for share in ("own", "0.10", "0.02"):
            if share in cells:
                item(f"{name} at share {share}: combination / frozen / anchored", f"{cells[share]['agreement']:.3f} / {cells[share]['frozen adaptation']:.3f} / {cells[share]['anchored, soft']:.3f}", f"prevalence_dev.json: {name}.cells.{share}")
    p2 = load("prevalence_dev2.json")
    for name in ("sinai, normal and benign against OSCC", "gumed, benign tumours against carcinoma"):
        for share, row in p2[name]["cells"].items():
            item(f"{name} at share {share}: frozen / version 2 / two judges round 3 / two judges anchored", " / ".join(f"{row[m]:.3f}" for m in ("frozen method", "first judge, version 2", "two judges, round 3", "two judges, anchored")), f"prevalence_dev2.json: {name}.cells.{share}")

    section("Can the method tell how well it does? and the tool")
    sc = load("self_check.json")
    for k, v in sc["summary"].items():
        item(f"Label-free reading '{k}': Spearman with AUROC over {len(sc['collections'])} settings; useful by the rule", f"{v['spearman_with_auroc']:+.2f}; {v['useful']}", f"self_check.json: summary.{k}")
    for k, v in sc["summary_cancer_a_tenth"].items():
        item(f"The same with cancer a tenth, '{k}'", f"{v['spearman_with_auroc']:+.2f}", f"self_check.json: summary_cancer_a_tenth.{k}")
    nl = load("new_lab_check_scores.json")
    item("new_lab.py against the frozen method on CPTAC: largest difference, slide for slide", nl["largest_difference_between_the_tool_and_the_frozen_method"], "new_lab_check_scores.json")
    for m in ("combination", "frozen", "version2"):
        item(f"new_lab.py on CPTAC, {m}: AUROC; sensitivity / specificity at its threshold", f"{nl[m]['auroc_all_slides']:.3f}; {nl[m]['sensitivity']:.2f} / {nl[m]['specificity']:.2f}", f"new_lab_check_scores.json: {m}")
    # Items added later go below, so that the numbers above keep their place.
    section("Further items: the camera link in training, kinds of picture, counts")
    cf = load("confirm.json")
    for prep in ("whole", "nd16", "nd32"):
        d, b = cf["D"][prep], cf["B"][prep]["non-cancer vs cancer"]
        item(f"ORCHID, non-cancer against cancer, {prep}: trained where class and camera coincide, tested on the 1280 camera / trained and tested on the 1280 camera",
             f"{ci(d['noncancer_vs_cancer'], d['ci'])} / {ci(b['trained_on_1280_only'], b['ci_trained_on_1280_only'])}", f"confirm.json: D.{prep}, B.{prep}")
    for src in ("400x", "100x"):
        r = cf["C"]["nd32"][src]
        item(f"Rahman {src} to ORCHID at the finer scale (nuclei at 32 px): 1280 camera / all cameras", f"{ci(r['rahman_to_orchid_1280'], r['ci_1280'])} / {r['rahman_to_orchid_all']:.3f}", f"confirm.json: C.nd32.{src}")
    item("Shift of a Rahman-trained score between two ORCHID cameras within the normal class, in standard deviations: whole / nuclei at 16 px / at 32 px",
         " / ".join(f"{cf['E'][k]['shift_by_class']['normal']:+.2f}" for k in ("whole", "nd16", "nd32")), "confirm.json: E")
    for k, r in sb["sinai_confirmation"]["normal and benign lesions against OSCC"]["extra_not_in_the_plan"].items():
        if isinstance(r, dict) and "auroc_against_cancer" in r:
            item(f"SinaiU-OMP (added after the run), {k}: AUROC against OSCC; share called cancer; pictures", f"{ci(*r['auroc_against_cancer'])}; {r['share_called_cancer']}; {r['pictures']}",
                 f"scoreboard.json: sinai_confirmation.normal and benign lesions against OSCC.extra_not_in_the_plan.{k}")
    un = load("unfamiliar_sinai.json")
    item("Distance from the teachers' tiles as a flag, SinaiU-OMP: AUROC of each kind against the OSCC pictures", json.dumps(un["auroc_of_novelty_kind_against_oscc"]), "unfamiliar_sinai.json")
    cc = load("collection_counts.json")
    for block in ("teaching_and_held_out_in_turn", "kept_aside"):
        for k, r in cc[block].items():
            extra = f"; {r['strata']} hospitals or cameras" if "strata" in r else ""
            item(f"{k}: not cancer / cancer; patients, cases or slides resampled (not cancer / cancer); tiles per picture, median [range]",
                 f"{r['not_cancer']} / {r['cancer']}; {r['units_resampled']} ({r['units_not_cancer']} / {r['units_cancer']}); {r['tiles_per_picture_median']} {r['tiles_per_picture_range']}{extra}", f"collection_counts.json: {block}.{k}")
    ry2 = load("rahman_yardstick.json")
    item("Rahman: mean similarity of pictures with neighbouring numbers / of any two, 100x; 400x",
         f"{ry2['100x']['similarity_by_distance_in_numbering']['1']:.3f} / {ry2['100x']['similarity_by_distance_in_numbering']['any']:.3f}; {ry2['400x']['similarity_by_distance_in_numbering']['1']:.3f} / {ry2['400x']['similarity_by_distance_in_numbering']['any']:.3f}",
         "rahman_yardstick.json: similarity_by_distance_in_numbering")

    def tool_run(f) -> None:
        r = load(f.name)
        tag = f.stem.replace("new_lab_check_evaluate_", "")
        item(f"{tag}: pictures not cancer / cancer; handed over as non-cancer", f"{r['not_cancer']} / {r['cancer']}; {r['handed_over_as_non_cancer']} {json.dumps(r.get('handed_over_by_kind', {}))}", f"{f.name}")
        for m in ("combination", "frozen", "version2"):
            item(f"{tag}, {m}: AUROC on the pictures not handed over (all pictures); sensitivity / specificity at the tool's threshold",
                 f"{ci(r[m]['auroc'], r[m]['ci'])} ({r[m]['auroc_all_pictures']:.3f}); {r[m]['sensitivity']:.2f} / {r[m]['specificity']:.2f}", f"{f.name}: {m}")
        if "share_flagged_by_kind" in r["version2"]:
            item(f"{tag}, version2: share flagged by kind", json.dumps(r["version2"]["share_flagged_by_kind"]), f"{f.name}: version2.share_flagged_by_kind")

    first = ["sinai_normal_and_oscc_ten_normal_scales_as_stored", "sinai_whole_ten_normal_scales_as_stored", "sinai_whole_ten_of_all_non_cancer_scales_as_stored"]
    files = {f.stem.replace("new_lab_check_evaluate_", ""): f for f in EV.glob("new_lab_check_evaluate_*.json")}
    section("The one-command tool run from original pictures (SinaiU-OMP), scales as stored")
    for tag in first:
        if tag in files:
            tool_run(files[tag])

    section("Encoders and scales (nine sets held out in turn, second draw)")
    va = load("variants_draw2.json")
    for variant in ("uni 0.40", "uni both", "uni+phikon 0.40", "uni+phikon both", "phikon both"):
        vals = [r[variant][1] for r in va.values() if variant in r]
        item(f"Mean over {len(vals)} sets after self-teaching: {variant}", f"{np.mean(vals):.3f}", f"variants_draw2.json: *.{variant}[1]")
    d = {k: r["uni+phikon both"][1] - r["uni 0.40"][1] for k, r in va.items()}
    item("Two encoders and two scales minus one of each, per set: lowest / highest", f"{min(d.values()):+.3f} ({min(d, key=d.get)}) / {max(d.values()):+.3f} ({max(d, key=d.get)})", "variants_draw2.json (computed)")

    section("The pooled model given the same self-teaching step")
    for key, label in (("mean_as_it_is", "as they are"), ("mean_cancer_a_tenth", "cancer a tenth")):
        for m in ("one pooled model, then frozen self-teaching", "one pooled model, then anchored self-teaching"):
            if m in ab[key]:
                item(f"Mean over the collections, {label}: {m}", f"{ab[key][m]:.3f}", f"ablation.json: {key}.{m}")
    if "one pooled model, then anchored self-teaching" in ab["mean_as_it_is"]:
        d = {n: r["version 2"] - r["one pooled model, then anchored self-teaching"] for n, r in ab["as_it_is"].items()}
        item("Version 2 minus the pooled model with the anchored step, per collection: lowest / highest", f"{min(d.values()):+.3f} ({min(d, key=d.get)}) / {max(d.values()):+.3f} ({max(d, key=d.get)})", "ablation.json: as_it_is (computed)")

    section("The one-command tool run from original pictures, later runs")
    later = ["sinai_normal_and_oscc_ten_normal_scale_read_by_the_tool", "sinai_whole_ten_normal_scale_read_by_the_tool"]
    for tag in later:
        if tag in files:
            tool_run(files[tag])

    section("With UNI alone (Phikon-v2's own training set includes TCGA and CPTAC slides)")
    r = c["UNI, 0.40 and 0.57"]
    item("CPTAC, UNI at both scales, no Phikon-v2: the method", ci(r["adapted"]["auroc"], r["adapted"]["ci"]), "scoreboard.json: cptac_confirmation.UNI, 0.40 and 0.57.adapted")
    item("TCGA held out, UNI at both scales, no Phikon-v2: the method", f"{va['tcga']['uni both'][1]:.3f}", "variants_draw2.json: tcga.uni both[1]")
    item("TCGA held out, Phikon-v2 alone at both scales: the method", f"{va['tcga']['phikon both'][1]:.3f}", "variants_draw2.json: tcga.phikon both[1]")

    section("What a positive call means: predictive values at stated prevalences (computed from the sensitivity and specificity above)")
    points = [("CPTAC, normal against tumour slides", c[PRIMARY]["sensitivity_specificity_ten_slides"]),
              ("Alexandria 100x, normal against OSCC", sb["alexandria_confirmation"]["100x, normal against OSCC (nothing of it seen before)"][PRIMARY]["sensitivity_specificity_ten_pictures"]),
              ("SinaiU-OMP, normal against OSCC", sb["sinai_confirmation"]["normal against OSCC"][PRIMARY]["sensitivity_specificity_ten_pictures"]),
              ("Gdańsk, non-tumour slides against carcinoma", next(v for k, v in g["non-tumour tissue against squamous cell carcinoma"][PRIMARY].items() if k.startswith("sensitivity_specificity"))),
              ("SinaiU-OMP, normal and benign lesions against OSCC", sb["sinai_confirmation"]["normal and benign lesions against OSCC"][PRIMARY]["sensitivity_specificity_ten_pictures"])]
    for name, (se, sp) in points:
        cells = []
        for prev in (0.05, 0.10, 0.30):
            ppv = se * prev / (se * prev + (1 - sp) * (1 - prev))
            npv = sp * (1 - prev) / (sp * (1 - prev) + (1 - se) * prev)
            cells.append(f"at {prev:.0%}: PPV {ppv:.2f}, NPV {npv:.3f}")
        item(f"{name} (sensitivity {se:.3f}, specificity {sp:.3f})", "; ".join(cells), "scoreboard.json (computed: PPV = se*p / (se*p + (1-sp)(1-p)); NPV = sp(1-p) / (sp(1-p) + (1-se)p))")

    section("A baseline with no training, and the resolution-estimation tool")
    zs = load("zero_shot_plip.json")
    vals = [v["short"]["auroc"] for k, v in zs.items() if "dysplasia" not in k] + [v["sentences"]["auroc"] for k, v in zs.items() if "dysplasia" not in k]
    item("Zero-shot vision-language model (PLIP), five test sets, two prompt styles: lowest / highest AUROC", f"{min(vals):.3f} / {max(vals):.3f}", "zero_shot_plip.json")
    for k, v in zs.items():
        item(f"Zero-shot PLIP, {k}: short prompts / sentence prompts", f"{v['short']['auroc']:.3f} / {v['sentences']['auroc']:.3f}", f"zero_shot_plip.json: {k}")
    st = load("scale_tool_check.json")
    for k, v in st["Rahman + TCGA"].items():
        if isinstance(v, dict) and "true" in v:
            item(f"Resolution tool, Multi-OSCC ratio {k}: true / read; sections within 10% / within 25%", f"{v['true']:.2f} / {v['read']:.2f}; {v['within_10']:.0%} / {v['within_25']:.0%}", f"scale_tool_check.json: Rahman + TCGA.{k}")
    for k, v in st["TCGA only"].items():
        if isinstance(v, float):
            item(f"Resolution tool with no tile of that dataset in its bank, {k}: read (um per pixel)", f"{v:.3f}", f"scale_tool_check.json: TCGA only.{k}")
    h = st["tcga_hospitals_held_out"]
    item("Resolution tool, TCGA tiles of hospitals held out of the bank: typical error factor; single tiles within 25%", f"{h['typical_error_factor']:.2f}; {h['within_25']:.0%}", "scale_tool_check.json: tcga_hospitals_held_out")

    section("The one-command tool: further runs")
    further = ["tcga_slide_files_ten_normal_16_tiles"]               # a fixed list: sections added below keep their item numbers
    for tag in further:
        if tag in files:
            tool_run(files[tag])

    section("Numerical precision (the pooled classifier fitted on the same tiles as 32-bit and as 64-bit numbers)")
    pc = load("precision_check.json")
    views = sum(len(v) for k, v in pc.items() if k != "summary")
    item(f"Rank correlation of the two sets of picture scores, lowest of {views} views in {len(pc) - 1} collections", f"{pc['summary']['lowest_rank_correlation']:.4f}", "precision_check.json: summary.lowest_rank_correlation")
    item("Change of AUROC in one view: mean / largest", f"{pc['summary']['mean_change_of_auroc_in_a_view']:.4f} / {pc['summary']['largest_change_of_auroc_in_a_view']:.4f}", "precision_check.json: summary")

    section("Age and sex where a collection publishes them, and the frozen method within each group (added 21 December, descriptive)")
    sg = load("subgroups.json")
    for key, title in (("tcga", "TCGA"), ("cptac", "CPTAC"), ("gumed, non-tumour against carcinoma", "Gdańsk, non-tumour against carcinoma")):
        for side in ("cancer", "not_cancer"):
            w = sg[key]["who"][side]
            item(f"{title}, {side.replace('_', ' ')} pictures: patients or cases; age median (range); female / male / not stated",
                 f"{w['patients_or_cases']}; {w['age_median']:.0f} ({w['age_range'][0]}-{w['age_range'][1]}); {w['female']} / {w['male']} / {w['sex_missing']}", f"subgroups.json: {key}.who.{side}")
        for method in [m for m in ("frozen method", "frozen method, by case") if m in sg[key]]:
            for grp, r in sg[key][method].items():
                value = "too few" if r["auroc"] is None else ci(r["auroc"], r["ci"])
                item(f"{title}, {method}, {grp}: AUROC; patients or cases not cancer / cancer", f"{value}; {r['patients_or_cases'][0]} / {r['patients_or_cases'][1]}", f"subgroups.json: {key}.{method}.{grp}")

    for key, title in (("tcga", "TCGA"), ("cptac", "CPTAC")):
        for site, r in sg[key]["frozen method, by site"].items():
            if site != "other":
                value = "too few" if r["auroc"] is None else ci(r["auroc"], r["ci"])
                item(f"{title}, frozen method, patients with a tumour of the {site}: AUROC; patients not cancer / cancer", f"{value}; {r['patients_or_cases'][0]} / {r['patients_or_cases'][1]}",
                     f"subgroups.json: {key}.frozen method, by site.{site}")

    section("Published label-free adaptation methods on the same pools and pictures as the ablation (added 21 December)")
    if (EV / "uda_baselines.json").exists():
        ub = load("uda_baselines.json")
        same = all(abs(ub[b][n]["pooled model"] - ab[b][n]["one pooled model, pooled standardisation"]) < 1e-9 for b in ("as_it_is", "cancer_a_tenth") for n in ub[b])
        item(f"The pooled-model row equals the ablation's in every collection ({len(ub['as_it_is'])} as they are, {len(ub['cancer_a_tenth'])} with cancer a tenth): same pools, same known pictures",
             "yes" if same else "NO", "uda_baselines.json against ablation.json: pooled model")
        ours = (("combination", "the combination"), ("frozen method", "the frozen method"), ("version 2", "version 2"))
        for block, mean_key, label in (("as_it_is", "mean_as_it_is", "as they are"), ("cancer_a_tenth", "mean_cancer_a_tenth", "cancer a tenth")):
            names = list(ub[block])
            for m in ub[mean_key]:
                vals = [ub[block][n][m] for n in names]
                low = min(names, key=lambda n: ub[block][n][m])
                above = sum(ub[block][n][m] > ub[block][n]["pooled model"] for n in names)
                item(f"{m}, {label}: mean over {len(names)} collections; lowest collection; collections above the pooled model",
                     f"{np.mean(vals):.3f}; {ub[block][low][m]:.3f} ({low}); {'-' if m == 'pooled model' else above}", f"uda_baselines.json: {block}.*.{m} (mean computed)")
            published = [m for m in ub[mean_key] if m != "pooled model"]
            mean_of = lambda m: float(np.mean([ub[block][n][m] for n in names]))
            best = max(published, key=mean_of)
            item(f"Highest mean among the published methods, {label}", f"{best}: {mean_of(best):.3f}", f"uda_baselines.json: {block} (means computed)")
            for key, name in ours:
                d = [ab[block][n][key] - ub[block][n][best] for n in names]
                item(f"{name} minus that method, {label}: mean; lowest / highest by collection; collections in which {name} is higher",
                     f"{np.mean(d):+.3f}; {min(d):+.3f} / {max(d):+.3f}; {sum(x > 0 for x in d)} of {len(d)}", f"ablation.json: {block}.{key}; uda_baselines.json: {block}.{best}")
            for m in published:
                d = [ub[block][n][m] - ub[block][n]["pooled model"] for n in names]
                item(f"{m} minus the pooled model, {label}: lowest / highest by collection", f"{min(d):+.3f} ({names[int(np.argmin(d))]}) / {max(d):+.3f} ({names[int(np.argmax(d))]})", f"uda_baselines.json: {block}")

    section("Whole slides: how many tiles and how they are summed up (development on the Gdańsk slides, 21 December)")
    ts, tm = load("tiles_study.json"), load("tiles_more.json")
    item("Slides in the study; with 64 tiles; pairs compared; pairs that meet the rule's two conditions", f"{ts['slides']}; {ts['tiles_per_slide']['with_64']}; {len(ts['pairs'])}; {sum(ts['qualifies'].values())}", "tiles_study.json")
    item("Pair chosen by the rule", ts["chosen_by_the_rule"], "tiles_study.json: chosen_by_the_rule")
    frozen_pair = "16 tiles | top 30%"
    item("Mean over the three questions of the combination by slide: frozen pair / chosen pair", f"{ts['mean_by_slide_combination'][frozen_pair]:.3f} / {ts['mean_by_slide_combination'][ts['chosen_by_the_rule']]:.3f}", "tiles_study.json: mean_by_slide_combination")
    for q in ts["pairs"][frozen_pair]:
        a, b = ts["pairs"][frozen_pair][q], ts["pairs"][ts["chosen_by_the_rule"]][q]
        item(f"{q}, combination by slide (by case): frozen pair to chosen pair", f"{a['combination']['by_slide']:.3f} ({a['combination']['by_case']:.3f}) to {b['combination']['by_slide']:.3f} ({b['combination']['by_case']:.3f})", f"tiles_study.json: pairs.*.{q}.combination")
        item(f"{q}, after the frozen self-teaching step, by slide (by case): frozen pair to chosen pair", f"{a['frozen self-teaching']['by_slide']:.3f} ({a['frozen self-teaching']['by_case']:.3f}) to {b['frozen self-teaching']['by_slide']:.3f} ({b['frozen self-teaching']['by_case']:.3f})",
             f"tiles_study.json: pairs.*.{q}.frozen self-teaching")
    iv = lambda v: f"{v[0]:.3f} [{v[1]:.3f}-{v[2]:.3f}]"
    dv = lambda v: f"{v[0]:+.3f} [{v[1]:+.3f} to {v[2]:+.3f}]"
    for q, pairs in tm["gumed"].items():
        for pair, r in pairs.items():
            for m in ("combination", "frozen self-teaching", "version 2", "trained inside"):
                extra = "" if m == "trained inside" else f"; minus trained inside by slide {dv(r[m]['minus_trained_inside_by_slide'])}, by case {dv(r[m]['minus_trained_inside_by_case'])}"
                item(f"{q}, {pair}, {m} (twenty drawings of ten known slides): by slide; by case; sensitivity / specificity{'' if m == 'trained inside' else '; differences from trained inside'}",
                     f"{iv(r[m]['by_slide'])}; {iv(r[m]['by_case'])}; {r[m]['sensitivity_specificity_ten_slides'][0]:.2f} / {r[m]['sensitivity_specificity_ten_slides'][1]:.2f}{extra}", f"tiles_more.json: gumed.{q}.{pair}.{m}")
    for pair, r in tm["tcga_slide_files"].items():
        item(f"TCGA frozen-section slide files ({r['slides'][0]} normal, {r['slides'][1]} tumour; teachers without TCGA), {pair}: combination / frozen self-teaching / version 2, by slide; on all slides: combination / frozen self-teaching",
             f"{r['combination']['by_slide']:.3f} / {r['frozen self-teaching']['by_slide']:.3f} / {r['version 2']['by_slide']:.3f}; {r['on_all_slides_by_slide']['combination']:.3f} / {r['on_all_slides_by_slide']['frozen self-teaching']:.3f}",
             f"tiles_more.json: tcga_slide_files.{pair}")

    section("Published adaptation methods: one row added after the comparison was read (SHOT with its paper's lower learning rate)")
    if (EV / "uda_baselines_extra.json").exists():
        ue = load("uda_baselines_extra.json")
        m = "SHOT, learning rate 0.001"
        for block, mean_key, label in (("as_it_is", "mean_as_it_is", "as they are"), ("cancer_a_tenth", "mean_cancer_a_tenth", "cancer a tenth")):
            names = list(ue[block])
            low = min(names, key=lambda n: ue[block][n][m])
            above = sum(ue[block][n][m] > ue[block][n]["pooled model"] for n in names)
            same = all(abs(ue[block][n]["pooled model"] - ub[block][n]["pooled model"]) < 1e-9 for n in names)
            item(f"{m}, {label}: mean over {len(names)} collections; lowest collection; collections above the pooled model; same pools as the first run",
                 f"{np.mean([ue[block][n][m] for n in names]):.3f}; {ue[block][low][m]:.3f} ({low}); {above}; {'yes' if same else 'NO'}", f"uda_baselines_extra.json: {block}.*.{m} (mean computed)")

    section("Whole slides when cancer is rare: the Gdańsk slides with carcinoma thinned to a tenth (development, 21 December)")
    tr = load("tiles_rare.json")
    for q, r in tr.items():
        if not isinstance(r, dict):
            continue
        for pair in ("16 tiles, top 30%", "64 tiles, highest tile"):
            item(f"{q}, carcinoma a tenth ({r['pools_not_cancer_cancer'][0][0]} / {r['pools_not_cancer_cancer'][0][1]} slides a pool), {pair}: combination / frozen self-teaching / version 2, by slide; version 2 sensitivity / specificity",
                 " / ".join(f"{r[pair][m]['by_slide']:.3f}" for m in ("combination", "frozen self-teaching", "version 2")) + f"; {r[pair]['version 2']['sensitivity_specificity_ten_slides'][0]:.2f} / {r[pair]['version 2']['sensitivity_specificity_ten_slides'][1]:.2f}",
                 f"tiles_rare.json: {q}.{pair}")

    section("T3A with its filter chosen the way its paper chooses it: on labelled data that is not the new lab's (computed from uda_baselines.json)")
    lab_of = {"rahman100": "rahman", "rahman400": "rahman", "orchid": "orchid", "orchid_osmf": "orchid", "tcga": "tcga", "ndbfine": "ndb", "ndbcoarse": "ndb", "alexandria400": "alexandria", "ocdc": "ocdc",
              "cptac": "cptac", "alexandria 100x": "alexandria", "alexandria 400x": "alexandria", "sinai, normal against OSCC": "sinai", "gumed, non-tumour against carcinoma": "gumed"}
    filters = ["T3A, M = 20", "T3A, M = 100", "T3A, no filter"]
    settings = list(ub["as_it_is"])
    pick = {t: max(filters, key=lambda m: np.mean([ub["as_it_is"][x][m] for x in settings if lab_of[x] != lab_of[t]])) for t in settings}
    item(f"For each of the {len(settings)} settings, the filter with the highest mean AUROC over the settings of the other labs (as they are): settings for which it is 'no filter'",
         f"{sum(v == 'T3A, no filter' for v in pick.values())} of {len(settings)}", "uda_baselines.json: as_it_is (computed)")
    item("T3A with the filter so chosen: mean as they are; mean with cancer a tenth (the filter chosen as above, the lab's share of cancer being unknown to it)",
         f"{np.mean([ub['as_it_is'][t][pick[t]] for t in settings]):.3f}; {np.mean([ub['cancer_a_tenth'][t][pick[t]] for t in ub['cancer_a_tenth']]):.3f}", "uda_baselines.json (computed)")
    d = [ab["cancer_a_tenth"][t]["version 2"] - ub["cancer_a_tenth"][t][pick[t]] for t in ub["cancer_a_tenth"]]
    item("Version 2 minus T3A with the filter so chosen, cancer a tenth: mean; lowest / highest by collection; collections in which version 2 is higher",
         f"{np.mean(d):+.3f}; {min(d):+.3f} / {max(d):+.3f}; {sum(x > 0 for x in d)} of {len(d)}", "ablation.json: cancer_a_tenth.version 2; uda_baselines.json (computed)")

    section("The one-command tool: runs added later")
    for tag in sorted(files):
        if tag not in first and tag not in later and tag not in further:
            tool_run(files[tag])

    out = REPO / "docs" / "portability" / "PAPER_NUMBERS.md"
    head = ("# Numbers quoted in the manuscript\n\nGenerated by `tools/portability/paper_numbers.py` from the files in `docs/portability/evidence/`; nothing here is typed by hand. "
            "AUROC with 95% intervals in square brackets (patients or cases resampled). The manuscript cites these items as N1, N2 and so on.\n")
    out.write_text(head + "\n".join(rows) + "\n")
    print(f"{count['n']} items written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
