"""The whole result in one table, generated from the feature stores: docs/portability/SCOREBOARD.md.

  python tools/portability/scoreboard.py

For every collection held out completely (cancer against non-cancer, no label of it used):
  - the method (portable.py) with experts at two scales (about 0.40 and 0.57 um per pixel): UNI on the first
    draw of ORCHID pictures and TCGA slides, UNI on the second, separate draw, and UNI with Phikon-v2 on the
    second draw (the frozen setting, docs/portability/CONFIRMATION.md)
  - the setting used until 18 December: UNI at 0.40 alone
  - the yardstick: the same recipe trained inside that collection, whole patients held out (Rahman: a fifth of
    its numbering at a time; ORCHID: its clean camera), at each scale; the higher of the two is shown
  - the decision: sensitivity and specificity when ten of the new lab's known non-cancer pictures set the threshold
Results of other scripts are added when their files exist (work folder, else the repo's evidence copies):
  - confirm_cptac.py     the frozen setting on a collection kept aside
  - rahman_yardstick.py  why Rahman's yardstick holds out runs of consecutive pictures
  - patient_level.py     ORCHID scored by patient, the way its labels are defined
  - grading.py           tumour grade between labs (the next problem, not solved)
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leave_one_out as L  # noqa: E402
import portable as P  # noqa: E402
from paths import OUT, REPO  # noqa: E402

warnings.filterwarnings("ignore")
NAMES = {"tcga": ("TCGA frozen slides, 27 hospitals", "Mostly USA; also Canada, Poland, Brazil"), "ocdc": ("OCDC, tumour and tumour-free patches of the same slides", "Brazil (Uberlandia)"),
         "ndbfine": ("NDB-UFES, fine pictures", "Brazil (Vitoria)"), "ndbcoarse": ("NDB-UFES, coarse pictures", "Brazil (Vitoria)"),
         "alexandria400": ("Alexandria 400x (a quarter of it)", "Egypt"), "orchid_osmf": ("ORCHID, OSMF against cancer", "India"),
         "orchid": ("ORCHID, normal against cancer", "India"), "rahman100": ("Rahman 100x", "India (Assam)"), "rahman400": ("Rahman 400x", "India (Assam)")}


UNI2, BOTH2 = [("uni", "nd16"), ("uni", "nd11")], [("uni", "nd16"), ("uni", "nd11"), ("phikon", "nd16"), ("phikon", "nd11")]


def all_runs(keys: list[tuple[str, str]], draw: int, keep_scores: bool = False) -> tuple[dict, dict]:
    """The method on every held-out set, with experts from each (encoder, scale) of `keys` side by side.
    Returns the results and the test sets as the first of `keys` sees them."""
    L.LAB["orchid_osmf"] = "orchid"
    views = L.align([L.load_collections(e, draw, s) for e, s in keys])
    osmf = L.align([{"orchid_osmf": P.orchid_osmf(e, draw, s)} for e, s in keys])
    tests = [{**{t: v[t] for t in v if t not in L.TRAIN_ONLY}, "orchid_osmf": o["orchid_osmf"]} for v, o in zip(views, osmf)]
    out = {t: P.run(views[0], t, verbose=False, test=tests[0][t], more=views[1:], more_tests=[x[t] for x in tests[1:]], keep_scores=keep_scores) for t in tests[0]}
    return out, tests[0]


def yardstick(t: str, c: dict) -> tuple[float, list[float]]:
    """The same recipe trained inside the collection: Rahman with a fifth of its numbering held out at a time
    (it has no patient numbers and its pictures are numbered in the order taken), ORCHID on its clean camera."""
    from rahman_yardstick import numbering_blocks
    if t.startswith("rahman"):
        c = dict(c, group=numbering_blocks(c["id"], c["y"]))
    elif t.startswith("orchid"):
        c = L.subset(c, list(np.flatnonzero(c["stratum"] == "1280")))
    return inside(c)


def inside_scores(c: dict) -> np.ndarray:
    """Score of every picture from a model trained on other patients of the same collection (nan where no fold could be trained)."""
    y, g, bags = c["y"], c["group"], c["bags"]
    x = np.concatenate(bags)
    m, s = x.mean(0), x.std(0) + 1e-6
    bags = [(b - m) / s for b in bags]
    z = np.full(len(y), np.nan)
    n = min(5, len(np.unique(g[y == 0])), len(np.unique(g[y == 1])))
    for tr, te in StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=0).split(np.zeros(len(y)), y, g):
        if len(np.unique(y[tr])) < 2:
            continue
        w = np.zeros(len(tr))
        for cls in (0, 1):
            w[y[tr] == cls] = 1.0 / (y[tr] == cls).sum()
        z[te] = L.score_bags(L.fit_select([bags[i] for i in tr], y[tr], w), [bags[i] for i in te], "top")
    return z


def inside(c: dict) -> tuple[float, list[float]]:
    y, g = c["y"], c["group"]
    z = inside_scores(c)
    k = ~np.isnan(z)
    return L.auc_ci(y[k], z[k], g[k], n=300)


def decision(z: np.ndarray, y: np.ndarray, k: int = 10, repeats: int = 200, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    neg = np.flatnonzero(y == 0)
    res = []
    for _ in range(repeats):
        a = rng.choice(neg, size=min(k, len(neg) // 2), replace=False)
        thr = z[a].mean() + 1.2816 * z[a].std(ddof=1)             # about nine in ten such pictures fall below it
        rest = np.setdiff1d(np.arange(len(y)), a)
        pred = z[rest] > thr
        res.append((pred[y[rest] == 1].mean(), 1 - pred[y[rest] == 0].mean()))
    return tuple(float(v) for v in np.mean(res, axis=0))


LATER = "## Since the scoreboard: what each part is worth, and rare cancer (development, 21 December)"


def later_sections() -> list[str]:
    """Blocks written from saved result files alone (ablation.py, prevalence_dev.py, self_check.py, uda_baselines.py, tiles_study.py, tiles_more.py). `python scoreboard.py later`
    rewrites only these blocks at the end of SCOREBOARD.md and leaves every earlier line as it is."""
    ab, pv, sc = saved("ablation.json"), saved("prevalence_dev.json"), saved("self_check.json")
    if not (ab and pv):
        return []
    rows = [("One classifier on all teaching collections pooled", "one pooled model, pooled standardisation"), ("The pooled classifier, then the frozen self-teaching", "one pooled model, then frozen self-teaching"),
            ("One expert alone (mean over the experts)", "single experts, mean"), ("All experts, plain average", "plain average"), ("All experts, weighted by agreement (the combination)", "combination"),
            ("The combination, then the frozen self-teaching (the frozen method)", "frozen method"), ("The combination, then the anchored self-teaching (version 2)", "version 2")]
    text = ["", LATER, "",
            "Nothing in this block is a confirmation: every collection in it had been scored before. Ten non-cancer pictures are drawn as the lab's known",
            "non-cancer pictures and every figure is read on the other pictures.", "",
            f"Mean AUROC over the {len(ab['as_it_is'])} scored settings (`ablation.py`):", "",
            f"| | The collections as they are | Cancer thinned to a tenth ({len(ab['cancer_a_tenth'])} settings) |", "|---|---|---|"]
    for label, key in rows:
        if key in ab["mean_as_it_is"]:
            text.append(f"| {label} | {ab['mean_as_it_is'][key]:.3f} | {ab['mean_cancer_a_tenth'][key]:.3f} |")
    m = pv["summary"]["mean_by_share"]
    names = {"own": "as it is", "0.50": "a half", "0.25": "a quarter", "0.10": "a tenth", "0.05": "a twentieth", "0.02": "a fiftieth"}
    text += ["", "Cancer made rarer among a collection's pictures, every non-cancer picture kept (`prevalence_dev.py`; means over the collections that have enough cancer pictures for the share):", "",
             "| Share of cancer | " + " | ".join(names[k] for k in m) + " |", "|---|" + "---|" * len(m)]
    for label, key in (("The combination, no self-teaching", "agreement"), ("The frozen self-teaching step", "frozen adaptation"), ("The anchored step (version 2)", "anchored, soft")):
        text.append(f"| {label} | " + " | ".join(f"{m[k][key]:.3f}" for k in m) + " |")
    w = pv["summary"]["largest_loss_against_agreement_in_one_cell"]
    text += ["", f"Largest loss against the combination in any one collection and share: frozen step {w['frozen adaptation']:+.3f}, anchored step {w['anchored, soft']:+.3f}. "
             "The anchored step was chosen by a rule written before the comparison; it is to be tested once on a collection that had no part in it (`CONFIRMATION.md` 16)."]
    if sc:
        r = sc["summary"]
        text += ["", f"Can the method tell, without labels, how well it does on a lab (`self_check.py`, {len(sc['collections'])} scored settings, rule fixed first)? Rank correlation with the AUROC actually reached: "
                 + "; ".join(f"{k} {v['spearman_with_auroc']:+.2f}" for k, v in r.items()) + ". None is useful: the method gives no warning where it fails."]
    ub, ue = saved("uda_baselines.json"), saved("uda_baselines_extra.json")
    if ub:
        mean = lambda src, block, key: sum(src[block][n][key] for n in ub[block]) / len(ub[block])
        text += ["", "Published ways of adapting a model to a new lab without labels, each applied to the one pooled classifier with its published settings, on the same pictures as the table above "
                 "(`uda_baselines.py`; the settings were pushed before the run):", "", f"| | The collections as they are | Cancer thinned to a tenth ({len(ub['cancer_a_tenth'])} settings) |", "|---|---|---|"]
        labels = {"pooled model": "The pooled classifier, nothing adapted", "test-time normalisation": "Test-time normalisation (AdaBN)", "T3A, M = 20": "T3A, twenty supports a class",
                  "T3A, M = 100": "T3A, a hundred supports a class", "T3A, no filter": "T3A, no filter", "Tent, online": "Tent, online", "Tent, offline": "Tent, offline"}
        for key in next(iter(ub["as_it_is"].values())):
            text.append(f"| {labels.get(key, key)} | {mean(ub, 'as_it_is', key):.3f} | {mean(ub, 'cancer_a_tenth', key):.3f} |")
            if key == "SHOT" and ue:
                k2 = "SHOT, learning rate 0.001"
                text.append(f"| SHOT with its paper's lower learning rate (added after the run was read) | {mean(ue, 'as_it_is', k2):.3f} | {mean(ue, 'cancer_a_tenth', k2):.3f} |")
        text.append(f"| *For comparison, version 2 (from the table above)* | {ab['mean_as_it_is']['version 2']:.3f} | {ab['mean_cancer_a_tenth']['version 2']:.3f} |")
        text += ["", "None of them is ahead of version 2 in either column. T3A is level with it in each, with a different setting each time; chosen the way its paper chooses it "
                 "(on labelled collections other than the new lab), its setting would be \"no filter\" for every collection: the row that is 0.937 and 0.891."]
    ts, tm = saved("tiles_study.json"), saved("tiles_more.json")
    if ts and tm:
        chosen = ts["chosen_by_the_rule"]
        text += ["", f"Whole slides (the Gdańsk slides, {ts['slides']} of them, 64 tiles each; `tiles_study.py`, `tiles_more.py`). A rule written beforehand compared twelve ways of reading a slide and chose "
                 f"**{chosen.replace(' | ', ', the ')}**. AUROC by slide, means over twenty drawings of ten known non-cancer slides; chosen on these same slides, so development:", "",
                 "| | Combination | Version 2 | Trained inside, same tiles | Version 2 at the ten-slide threshold: sensitivity / specificity |", "|---|---|---|---|---|"]
        for q, pairs in tm["gumed"].items():
            for pair, r in pairs.items():
                text.append(f"| {q[0].upper() + q[1:]}, {pair} | {r['combination']['by_slide'][0]:.3f} | {r['version 2']['by_slide'][0]:.3f} | {r['trained inside']['by_slide'][0]:.3f} | "
                            f"{r['version 2']['sensitivity_specificity_ten_slides'][0]:.2f} / {r['version 2']['sensitivity_specificity_ten_slides'][1]:.2f} |")
        t = tm.get("tcga_slide_files")
        if t:
            a, b = t["16 tiles, top 30%"], t["64 tiles, highest tile"]
            text += ["", f"On {sum(a['slides'])} TCGA frozen-section slide files, where sixteen tiles already worked, the chosen setting changes little: combination {a['combination']['by_slide']:.3f} to "
                     f"{b['combination']['by_slide']:.3f}, version 2 {a['version 2']['by_slide']:.3f} to {b['version 2']['by_slide']:.3f}. The same setting is applied once to HISTAI (`CONFIRMATION.md` 16)."]
    return text


def saved(name: str) -> dict | None:
    for f in (OUT / name, REPO / "docs" / "portability" / "evidence" / name):
        if f.exists():
            return json.loads(f.read_text())
    return None


def span(v: list) -> str:
    return f"{v[0]:.2f} [{v[1][0]:.2f}-{v[1][1]:.2f}]"


def cell(r: dict, key: str = "adapted") -> str:
    a = r[key]
    s = f"{a['auroc']:.2f} [{a['ci'][0]:.2f}-{a['ci'][1]:.2f}]"
    return s + (f"; one camera {a['same_camera']:.2f}" if "same_camera" in a and "orchid" in r.get("_name", "") else "")


def main() -> int:
    d1, _ = all_runs(UNI2, 1)
    d2, _ = all_runs(UNI2, 2)
    d2b, _ = all_runs(BOTH2, 2, keep_scores=True)
    old, _ = all_runs(UNI2[:1], 2)
    scales = [all_runs([k], 2)[1] for k in UNI2]                  # the test sets at each scale, for the yardstick
    rows, record = [], {}
    yard, patients, grades, cptac = saved("rahman_yardstick.json"), saved("patient_level.json"), saved("grading.json"), saved("confirm_cptac.json")
    for t in ("tcga", "ocdc", "ndbfine", "ndbcoarse", "alexandria400", "orchid_osmf", "orchid", "rahman100", "rahman400"):
        if t not in d2b:
            continue
        for d in (d1, d2, d2b, old):
            if t in d:
                d[t]["_name"] = t
        a_in, ci_in = max((yardstick(t, sc[t]) for sc in scales if t in sc), key=lambda v: v[0])
        sens, spec = decision(d2b[t]["_scores"], d2b[t]["_y"])
        note = " (one camera)" if t.startswith("orchid") else " (runs of consecutive pictures held out)" if t.startswith("rahman") else " (no patient numbers)" if t.startswith("ndb") else ""
        rows.append(f"| {NAMES[t][0]} | {NAMES[t][1]} | {d2b[t]['n'][0]} / {d2b[t]['n'][1]} | {cell(d1[t]) if t in d1 else 'n/a'} | {cell(d2[t])} | **{cell(d2b[t])}** | {cell(old[t])} | "
                    f"{a_in:.2f} [{ci_in[0]:.2f}-{ci_in[1]:.2f}]{note} | {sens:.2f} / {spec:.2f} |")
        record[t] = {"draw1_uni_two_scales": d1.get(t, {}).get("adapted"), "draw2_uni_two_scales": d2[t]["adapted"], "draw2_both_encoders_two_scales": d2b[t]["adapted"],
                     "draw2_uni_040_only": old[t]["adapted"], "combined_only_draw2_frozen": d2b[t]["agreement"], "experts_alone_draw2_frozen": d2b[t]["single"],
                     "weights_draw2_frozen": d2b[t]["weights"], "inside": [round(a_in, 3), [round(v, 3) for v in ci_in]],
                     "sensitivity_specificity_ten_pictures": [round(sens, 3), round(spec, 3)], "n": d2b[t]["n"]}
    text = ["# Scoreboard", "",
            "Generated by `tools/portability/scoreboard.py` from the feature stores. Every row is a collection held out",
            "completely: no label of it is used. Cancer against non-cancer, AUROC with 95% intervals (patients resampled).",
            "Experts work at two scales side by side, about 0.40 and 0.57 um per pixel. The column in bold is the frozen",
            "setting (`CONFIRMATION.md`); the column after it is the setting used until 18 December.", "",
            "| Held out | Where | Not cancer / cancer | Draw 1, UNI | Draw 2, UNI | Draw 2, UNI + Phikon-v2 | Draw 2, UNI at 0.40 only | Trained inside that collection | Sensitivity / specificity, threshold from ten of its non-cancer pictures |",
            "|---|---|---|---|---|---|---|---|---|"] + rows + ["",
            "Draw 1 and draw 2 are separate samples of ORCHID pictures (20 per patient each) and of TCGA tumour slides; the other",
            "collections are used whole. \"Trained inside\" is the same recipe with whole patients held out, at the better of the",
            "two scales; it is the level a lab could reach with its own labelled data. Sensitivity and specificity are for the",
            "frozen setting."]
    if yard:
        text += ["", "Rahman has no patient numbers. Its pictures are numbered in the order they were taken: two pictures with neighbouring",
                 f"numbers are far more alike than two taken apart (similarity {yard['100x']['similarity_by_distance_in_numbering']['1']:.2f} against {yard['100x']['similarity_by_distance_in_numbering']['any']:.2f} at 100x, "
                 f"{yard['400x']['similarity_by_distance_in_numbering']['1']:.2f} against {yard['400x']['similarity_by_distance_in_numbering']['any']:.2f} at 400x), so they are fields of the same slides.",
                 "Its yardstick therefore holds out a fifth of the numbering at a time, the closest thing to holding out patients. Holding",
                 f"out single pictures instead lets a model meet the test slide in training and gives {span(yard['100x']['inside']['single pictures held out'])} at 100x "
                 f"and {span(yard['400x']['inside']['single pictures held out'])} at 400x."]
    if cptac:
        name = next(k for k in cptac if k.startswith("primary"))
        bar = max(cptac["inside"].values(), key=lambda v: v[0])
        text += ["", "## Confirmation on collections kept aside", "",
                 "The settings and the pass mark were committed before any of these collections was scored, and each was run once (`CONFIRMATION.md`).", "",
                 f"CPTAC-HNSCC: {cptac['slides'][0]} normal and {cptac['slides'][1]} tumour slides of {cptac['patients']} patients, another consortium than TCGA; nearly all of its patients were born in Poland, Ukraine, Bulgaria, China or Russia.", "",
                 "| Setting | Before adaptation | After adaptation | Sensitivity / specificity, ten normal slides |", "|---|---|---|---|"]
        for k, r in cptac.items():
            if isinstance(r, dict) and "adapted" in r:
                text.append(f"| {k[0].upper() + k[1:]} | {r['combined']['auroc']:.3f} [{r['combined']['ci'][0]:.2f}-{r['combined']['ci'][1]:.2f}] | {r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}] | "
                            f"{r['sensitivity_specificity_ten_slides'][0]:.2f} / {r['sensitivity_specificity_ten_slides'][1]:.2f} |")
        text += ["", f"Trained inside CPTAC, patients held out: {span(bar)}. Pass mark: within {cptac['margin']} of that. "
                 f"Result: {cptac[name]['adapted']['auroc']:.3f}, {'passed' if cptac['passed'] else 'not passed'}."]
        extra = cptac.get("extra_not_in_the_plan") or {}
        fmt = lambda r: f"{r['adapted']['auroc']:.3f} [{r['adapted']['ci'][0]:.2f}-{r['adapted']['ci'][1]:.2f}]"  # noqa: E731
        teachers = {k: r for k, r in extra.items() if not k.startswith("patients")}
        sites = {k: r for k, r in extra.items() if k.startswith("patients")}
        if teachers:
            text += ["", "Added after the run, not part of the plan. The frozen setting " + "; ".join(f"{k} {fmt(r)}" for k, r in teachers.items()) + "."]
        if sites:
            text += ["About half of CPTAC's patients have a tumour of the larynx. The planned scores read by site: " +
                     "; ".join(f"{k} {fmt(r)} ({r['slides'][0]} normal and {r['slides'][1]} tumour slides)" for k, r in sites.items()) + "."]
        record["cptac_confirmation"] = cptac
    kept = {"sinai": "SinaiU-OMP (Sinai University, Egypt): pictures through a microscope from a lab never seen. Its normal class is normal tissue of many kinds, and it holds three benign lesions that no teacher has seen.",
            "alexandria": "The rest of Alexandria (Egypt): pictures through a microscope. A quarter of this lab's pictures had been seen; its teacher is left out here, as for any held-out lab."}
    for name, about in kept.items():
        k = saved(f"confirm_{name}.json")
        if not k:
            continue
        if not cptac:
            text += ["", "## Confirmation on collections kept aside"]
        text += ["", about, "",
                 "| Question | Not cancer / cancer | Before adaptation | After adaptation | Trained inside it | Sensitivity / specificity, ten of its non-cancer pictures | Within 0.03 of inside |", "|---|---|---|---|---|---|---|"]
        notes = []
        for q, r in k.items():
            if isinstance(r, dict) and "pictures" in r:
                prim = r[next(x for x in r if x.startswith("primary"))]
                bar = max(r["inside"].values(), key=lambda v: v[0])
                ss = prim["sensitivity_specificity_ten_pictures"]
                text.append(f"| {q[0].upper() + q[1:]} | {r['pictures'][0]} / {r['pictures'][1]} | {prim['combined']['auroc']:.3f} [{prim['combined']['ci'][0]:.2f}-{prim['combined']['ci'][1]:.2f}] | "
                            f"**{prim['adapted']['auroc']:.3f} [{prim['adapted']['ci'][0]:.2f}-{prim['adapted']['ci'][1]:.2f}]** | {bar[0]:.3f} | {ss[0]:.2f} / {ss[1]:.2f} | {'yes' if r['passed'] else 'no'} |")
                by_kind = r.get("extra_not_in_the_plan")
                if by_kind:
                    notes += ["", "Added after the run, not part of the plan. The same scores by kind of non-cancer picture (AUROC against the cancer pictures; share called cancer): "
                              + "; ".join(f"{kind} {v['auroc_against_cancer'][0]:.2f}, {v['share_called_cancer']:.2f}" for kind, v in by_kind.items()) + "."]
        text += notes
        each = saved(f"confirm_{name}_each.json")                 # the extra with a scale read for every picture
        if each:
            got = [f"{q} {r[next(x for x in r if x.startswith('primary'))]['adapted']['auroc']:.3f}" for q, r in each.items() if isinstance(r, dict) and "pictures" in r]
            text += ["", "Added after the run, not part of the plan. With a scale read for each picture instead of one per image size: " + "; ".join(got) + "."]
            record[f"{name}_each_extra"] = each
        record[f"{name}_confirmation"] = k
    gumed, aware = saved("confirm_gumed.json"), saved("confirm_gumed_benign_aware.json")
    if gumed:
        n = gumed["slides_by_class"]
        text += ["", f"Gdańsk slides (Medical University of Gdańsk, Poland): scanned slides of mouth, throat, salivary gland, larynx and jaw from an open catalogue, read through its viewer. "
                 f"{n['scc'][0]} slides of squamous cell carcinoma ({n['scc'][1]} cases), {n['benign_tumour'][0]} of benign tumours ({n['benign_tumour'][1]}), {n['non_tumour'][0]} of cysts, "
                 f"inflammation and reactive lesions ({n['non_tumour'][1]}). No slide is labelled normal, and no teacher has seen a benign tumour.", "",
                 "| Question | Not cancer / cancer (slides) | Before adaptation | After adaptation | Trained inside it | Sensitivity / specificity, ten of its non-cancer slides | Within 0.03 of inside |", "|---|---|---|---|---|---|---|"]
        for q, r in gumed.items():
            if isinstance(r, dict) and "inside" in r:
                prim = r[next(x for x in r if x.startswith("primary"))]
                bar = max(r["inside"].values(), key=lambda v: v[0])
                ss = prim["sensitivity_specificity_ten_slides"]
                text.append(f"| {q[0].upper() + q[1:]} | {r['slides'][0]} / {r['slides'][1]} | {prim['combined']['auroc']:.3f} [{prim['combined']['ci'][0]:.2f}-{prim['combined']['ci'][1]:.2f}] | "
                            f"**{prim['adapted']['auroc']:.3f} [{prim['adapted']['ci'][0]:.2f}-{prim['adapted']['ci'][1]:.2f}]** | {bar[0]:.3f} | {ss[0]:.2f} / {ss[1]:.2f} | {'yes' if r['passed'] else 'no'} |")
        last = [r for r in gumed.values() if isinstance(r, dict) and "by_kind_of_non_cancer_slide" in r][-1]
        text += ["", "Planned read-out, all non-cancer slides against the cancer slides, by kind of non-cancer slide (AUROC against the cancer slides; share called cancer): "
                 + "; ".join(f"{k} {v['auroc_against_cancer'][0]:.2f}, {v['share_called_cancer']:.2f}" for k, v in last["by_kind_of_non_cancer_slide"].items()) + ".",
                 "By site of the cancer (AUROC against all non-cancer slides): " + "; ".join(f"{k} {v['auroc_against_non_cancer'][0]:.2f} ({v['slides']} slides)" for k, v in last["by_site_of_the_cancer"].items()) + "."]
        record["gumed_confirmation"] = gumed
    d2, d3, safe, cases = saved("benign_aware_develop2.json"), saved("benign_aware_develop3.json"), saved("benign_aware_safety.json"), saved("gumed_by_case.json")
    if aware and d2 and d3:
        r2 = aware["recipe"]
        qb = next(q for q, r in aware.items() if isinstance(r, dict) and "inside" in r and q.startswith("benign"))
        qp = next(q for q, r in aware.items() if isinstance(r, dict) and "inside" in r and q.startswith("non-tumour"))
        sb, sn = "normal and benign lesions against OSCC", "normal against OSCC"
        j2 = "two judges teach, mixed with min(T, M)"
        ch = d3["chosen_by_the_rule"]
        t3 = d3["questions"]
        ci = lambda v: f"{v['auroc']:.3f} [{v['ci'][0]:.2f}-{v['ci'][1]:.2f}]"  # noqa: E731
        g = aware[qb]["gain_over_frozen"]
        text += ["", "## Carcinoma against benign tumours", "",
                 "Every expert of the frozen method learned cancer against normal tissue, and on both collections that hold benign tumours it falls short (SinaiU-OMP and Gdańsk, above).",
                 "The cure tried: the frozen ensemble stays as it is, and a second judge that has seen benign tumours is set beside it; pictures both judges are sure of teach the new lab's own classifier",
                 "(`benign_aware.py`, `CONFIRMATION.md` sections 8 to 12). A collection is never its own teacher: for SinaiU-OMP the benign teacher is Gdańsk, for Gdańsk it is SinaiU-OMP.", "",
                 "| | SinaiU-OMP, normal and benign lesions against OSCC | SinaiU-OMP, normal against OSCC | Gdańsk, benign tumours against carcinoma | Gdańsk, non-tumour slides against carcinoma | Nine held-out sets above, mean |", "|---|---|---|---|---|---|",
                 f"| Frozen method | {ci(d2[sb]['joins']['frozen ensemble (T)'])} | {ci(d2[sn]['joins']['frozen ensemble (T)'])} | {ci(aware[qb]['frozen']['adapted'])} | {ci(aware[qp]['frozen']['adapted'])} | {d2['guard_mean']['frozen ensemble (T)']:.3f} |",
                 f"| Second judge with one teacher (round 2) | {ci(d2[sb]['joins'][j2])} (development) | {ci(d2[sn]['joins'][j2])} (development) | **{ci(aware[qb][r2]['adapted'])} (run once, recipe fixed beforehand)** | "
                 f"**{ci(aware[qp][r2]['adapted'])} (the same run)** | {d2['guard_mean'][j2]:.3f} |",
                 f"| Second judge = own-teacher and pooled judges averaged (round 3) | {t3['SinaiU-OMP, normal and benign lesions against OSCC'][ch]:.3f} (development) | {t3['SinaiU-OMP, normal against OSCC'][ch]:.3f} (development) | "
                 f"{t3['Gdańsk, benign tumours against carcinoma'][ch]:.3f} (development) | {t3['Gdańsk, non-tumour slides against carcinoma'][ch]:.3f} (development) | {d3['summary'][ch]['nine_sets_mean']:.3f} |",
                 f"| Trained inside that collection | {max(v[0] for v in d2[sb]['inside'].values()):.3f} | {max(v[0] for v in d2[sn]['inside'].values()):.3f} | {max(v[0] for v in aware[qb]['inside'].values()):.3f} | {max(v[0] for v in aware[qp]['inside'].values()):.3f} | |",
                 "", f"The one clean result: on Gdańsk, with a recipe fixed beforehand on SinaiU-OMP, benign tumours against carcinoma gain {g[0]:+.3f} [{g[1]:+.3f} to {g[2]:+.3f}]. In the same run the non-tumour question lost "
                 f"{-aware[qp]['gain_over_frozen'][0]:.3f}, so that recipe was not adopted; round 3 repairs it, and its figures are development figures on both collections.",
                 "By diagnosis on Gdańsk, round 2 (AUROC against the cancer slides, frozen then with the second judge): "
                 + "; ".join(f"{k} ({v['pictures']} slides) {aware[qb]['frozen']['by_diagnosis'][k]['auroc_against_cancer'][0]:.2f} to {v['auroc_against_cancer'][0]:.2f}" for k, v in aware[qb][r2]["by_diagnosis"].items()) + "."]
        if safe:
            rows = [(q, r) for q, r in safe.items() if isinstance(r, dict) and "frozen" in r]
            text += ["", "The round 3 recipe on the two kept-aside collections without benign tumours, which had no part in designing it (run once, mark fixed beforehand: no more than 0.01 below the frozen method): "
                     + "; ".join(f"{q} {r['frozen']['auroc']:.3f} to {r['two judges teach']['auroc']:.3f}" for q, r in rows) + ". Kept on all three."]
        if cases:
            qc = {q[:6]: r for q, r in cases.items()}
            text += ["", "Added after the runs: Gdańsk read by case (the diagnosis belongs to the case; a case's score is the mean of its slides). Non-tumour against carcinoma: frozen "
                     f"{qc['non-tu']['frozen method']['by_case_mean'][0]:.3f}, round 3 {qc['non-tu']['two judges teach, round 3']['by_case_mean'][0]:.3f}, trained inside {qc['non-tu']['trained inside Gdańsk']['by_case_mean'][0]:.3f}. "
                     f"Benign tumours against carcinoma: frozen {qc['benign']['frozen method']['by_case_mean'][0]:.3f}, round 2 {qc['benign']['two judges teach, round 2']['by_case_mean'][0]:.3f}, "
                     f"round 3 {qc['benign']['two judges teach, round 3']['by_case_mean'][0]:.3f}, trained inside {qc['benign']['trained inside Gdańsk']['by_case_mean'][0]:.3f}."]
        record["benign_aware"] = {"confirm_round2_on_gumed": aware, "develop_round2": d2, "develop_round3_summary": {"chosen": ch, "questions": {q: {"frozen": v["frozen"], "chosen": v[ch]} for q, v in t3.items()}},
                                  "safety": safe, "gumed_by_case": cases}
    if patients:
        text += ["", "## ORCHID by patient", "",
                 "ORCHID's label is the patient's diagnosis, whatever the single picture shows. The same scores read by patient",
                 "(mean of the patient's pictures; both draws together, 40 pictures a patient), ORCHID still held out completely:", "",
                 "| Question | Held out, all cameras | Held out, clean camera | Trained inside ORCHID, clean camera | Patients on the clean camera, not cancer / cancer |", "|---|---|---|---|---|"]
        for q, r in patients.items():
            b = r["both_draws"]
            text.append(f"| {q[0].upper() + q[1:]} | {span(b['held_out_all_cameras']['by_patient'])} | {span(b['held_out_clean_camera']['by_patient'])} | "
                        f"{span(b['inside_clean_camera']['by_patient'])} | {b['held_out_clean_camera']['patients'][0]} / {b['held_out_clean_camera']['patients'][1]} |")
        need = patients.get("normal and OSMF against cancer", {}).get("pictures_per_patient")
        if need:
            h, i = need["held_out_clean_camera"], need["inside_clean_camera"]
            text += ["", "Pictures needed per patient (normal and OSMF against cancer, clean camera; held out / trained inside): "
                     + ", ".join(f"{c} picture{'s' if c != '1' else ''} {h[c]:.2f} / {i[c]:.2f}" for c in h) + "."]
        record["orchid_by_patient"] = {q: {**r["both_draws"], "pictures_per_patient": r.get("pictures_per_patient")} for q, r in patients.items()}
    if grades:
        label = {"orchid_clean": "ORCHID, clean camera (India)", "tcga": "TCGA frozen slides (mostly USA)", "multioscc": "Multi-OSCC (China)"}
        text += ["", "## Tumour grade between labs (the next problem, not solved)", "",
                 "Poorly against well differentiated carcinoma, by patient. Same method, each lab held out completely.", "",
                 "| Held out | Patients, well / poor | Other labs only | Trained inside that lab |", "|---|---|---|---|"]
        for t, r in grades.items():
            text.append(f"| {label.get(t, t)} | {r['adapted']['patients'][0]} / {r['adapted']['patients'][1]} | {span(r['adapted']['by_patient'])} | {span(r['inside']['by_patient'])} |")
        record["grading_by_patient"] = {t: {"held_out": r["adapted"]["by_patient"], "inside": r["inside"]["by_patient"]} for t, r in grades.items()}
        by_scale, conf = saved("grading_scales.json"), saved("confirm_grade_cptac.json")
        if by_scale and conf:
            labs = [t for t in label if all(t in by_scale[c] for c in conf["candidates"])]
            text += ["", "The table above is the first pass, at 0.40 um per pixel. The scale was then chosen by a rule fixed beforehand (highest mean over",
                     "the three labs), and the chosen candidate was run once on CPTAC-HNSCC, kept aside (`CONFIRMATION.md`). By patient:", "",
                     "| UNI experts at | " + " | ".join(label[t] for t in labs) + " | Mean | CPTAC-HNSCC, kept aside |", "|---|" + "---|" * (len(labs) + 2)]
            for c, r in conf["candidates"].items():
                name = f"**{c} (chosen)**" if c == conf["choice"]["chosen"] else c
                text.append(f"| {name} | " + " | ".join(f"{by_scale[c][t]['adapted']['by_patient'][0]:.3f}" for t in labs)
                            + f" | {conf['choice']['mean_by_patient_three_labs'][c]:.3f} | {span(r['adapted']['by_patient'])} |")
            chosen = conf["candidates"][conf["choice"]["chosen"]]["adapted"]
            text += ["", f"CPTAC: {chosen['patients'][0]} well and {chosen['patients'][1]} poorly differentiated patients. Mark: {conf['mark']:.2f} or more with an interval that excludes 0.5; "
                     f"{'supported' if conf['supported'] else 'not supported'}. A model trained inside CPTAC, patients held out: "
                     + " and ".join(f"{span(v['by_patient'])} at {k}" for k, v in conf["inside"].items()) + "."]
            x = conf.get("extra_not_in_the_plan")
            if x:
                n = x["patients_by_site_well_poorly"]
                text += ["", f"Added after the run, not part of the plan. Grade and tumour site are tied in CPTAC (well / poorly: mouth {n['mouth'][0]} / {n['mouth'][1]}, larynx {n['larynx'][0]} / {n['larynx'][1]}). "
                         f"Inside one site the chosen candidate gives {span(x['poorly_against_well_inside_mouth'])} (mouth) and {span(x['poorly_against_well_inside_larynx'])} (larynx); "
                         f"at equal grade its score leans towards the larynx ({span(x['larynx_against_mouth_among_well'])} among the well differentiated)."]
            record["grading_confirmation"] = conf
    text += later_sections()
    (REPO / "docs" / "portability" / "SCOREBOARD.md").write_text("\n".join(text) + "\n")
    (OUT / "scoreboard.json").write_text(json.dumps(record, indent=1))
    print("\n".join(text))
    return 0


def later_only() -> int:
    page = REPO / "docs" / "portability" / "SCOREBOARD.md"
    body = page.read_text().split("\n" + LATER)[0].rstrip("\n")
    page.write_text(body + "\n" + "\n".join(later_sections()) + "\n")
    print("\n".join(later_sections()))
    return 0


if __name__ == "__main__":
    raise SystemExit(later_only() if sys.argv[1:] == ["later"] else main())
