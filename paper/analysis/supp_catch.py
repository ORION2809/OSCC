"""Writes section S2.35 (CATCH, with R24) from the result files and puts it before S3. Run after supp_r16.py."""
import json,re
from pathlib import Path
H=Path(__file__).resolve().parent; c=json.load(open(H.parents[1]/'docs/portability/evidence/confirm_catch.json')); r=json.load(open(H/'results/r24.json')); b=json.load(open(H/'results/r24b_trichoblastoma.json'))['result']; p=json.load(open(H/'results/r24b_both.json'))['result']
f=lambda x:f'{x:.3f}'.replace('-','−'); iv=lambda v:f'{f(v[0])} [{f(v[1])} to {f(v[2])}]'; w=[]; W=w.append; T,Q=c['trichoblastoma against carcinoma'],c['trichoblastoma and histiocytoma against carcinoma']
W('''## S2.35 A planned test on skin tumors of dogs (CATCH), and the acquisition audit of both planned tests (analysis A24)

**Why dogs.** The revised benign-aware classifier (S1.6) was developed on the only two open sources that hold benign oral or jaw tumors beside squamous cell carcinoma. About 45 collections were checked on December 22, 2026; none of human tissue was found that had enough squamous cell carcinomas and benign epithelial tumors from one laboratory without an access request or terms to accept. One had been overlooked, because its public description does not name its benign tumors; it is used in S2.38. CATCH holds 350 slides of seven skin tumors from 282 dogs, from the biopsy archive of one laboratory, under CC BY 4.0. It can show whether classifiers taught on benign human jaw and salivary tumors reduce false alarms on a benign epithelial tumor in a laboratory, organ and species they never saw. It can't confirm anything for human oral slides, and a failure could have come from the species.

**Record.** The plan was written on December 22, 2026, at 22:19 Indian Standard Time and committed with its scripts at 22:33 (`f59d765`) before any image, preview or annotation of the collection was opened; the slide list followed (`4f6b560`), then the features (`b3284cf`) and, after one scoring run on December 23 at about 02:28, the result (`7059c80`). The commits were local and not public at the time. The recorded expectation was that the criterion would not be met.

**Slides.** All 50 slides of squamous cell carcinoma (33 dogs), 50 of trichoblastoma (38) and 50 of histiocytoma (48). None was left out. The first 16 of up to 64 tissue tiles were used with the mean of the top 30%, the setting in which the classifier was developed. Dogs were resampled (1,000).

**Criterion.** For trichoblastoma against carcinoma, a higher AUROC of the revised classifier than of the pre-specified method, with an interval excluding zero; not informative if the pre-specified method reached 0.97 or stayed below 0.60, or if the in-domain model stayed below 0.90.

**Table S48. AUROC [95% interval] against squamous cell carcinoma.** The two anchored versions are means over 20 draws of ten reference slides.

| Method | Trichoblastoma (criterion) | Trichoblastoma and histiocytoma | Histiocytoma alone |
|---|---|---|---|''')
N=(('combination','Ensemble'),('pre-specified method','Pre-specified method'),('second judge alone','Auxiliary classifier alone'),('revised benign-aware classifier','**Revised benign-aware classifier**'),('combination, 64 tiles','Ensemble, 64 tiles and their maximum'),('anchored self-training','Anchored self-training'),('anchored benign-aware classifier','Benign-aware classifier, anchored'),('trained inside','In-domain model'))
for k,n in N: W(f"| {n} | {iv(T['auroc'][k])} | {iv(Q['auroc'][k])} | {f(Q['by_kind']['histiocytoma'][k]) if k in Q['by_kind']['histiocytoma'] else '–'} |")
W('''
**Table S49. Differences [95% interval], and mean sensitivity / specificity at the threshold set by ten slides** (trichoblastomas in both columns).

| | Trichoblastoma | Trichoblastoma and histiocytoma |
|---|---|---|''')
for k,n in(('revised benign-aware classifier minus pre-specified method','Revised classifier − pre-specified method (**criterion**)'),('anchored benign-aware classifier minus anchored self-training','Anchored: with − without the auxiliary classifier'),('pre-specified method minus combination','Self-training − ensemble'),('combination, 64 tiles minus combination','Ensemble, 64 − 16 tiles'),('revised benign-aware classifier minus trained inside','Revised classifier − in-domain')): W(f"| {n} | {iv(T['differences'][k])} | {iv(Q['differences'][k])} |")
for k,n in N[:7]: s=lambda q:'{:.2f} / {:.2f}'.format(*(x+1e-9 for x in q['sensitivity_specificity_ten_slides'][k])); W(f"| {n.replace('**','')}: sensitivity / specificity | {s(T)} | {s(Q)} |")
o=b['one scanner']; h=p['one scanner, histiocytoma']
W(f'''
**Outcome against the plan.** The criterion was met. The plan allows this sentence and no more: the revised classifier also reduced false alarms on a benign epithelial tumor of canine skin. For both benign tumors together it improved on the pre-specified method but stayed far from useful, and histiocytoma, a tumor of round cells unlike anything among its benign teachers, was not separated from carcinoma. The 64-tile rule, scored here without a criterion, gave large gains; as this was not the question asked, it is an observation only.

**Acquisition audit (post hoc).** Two scanners of one maker were used, at 0.2533 and 0.2524 µm per pixel. All but one of the 50 carcinomas, but only {b['one scanner']['slides'][0]} of the trichoblastomas and {h['slides'][0]} of the histiocytomas, came from the first. Scan resolution alone therefore gave an AUROC of {f(r['CATCH, trichoblastoma against carcinoma']['scan resolution alone'])} for trichoblastoma against carcinoma and {f(r['CATCH, both benign tumors against carcinoma']['scan resolution alone'])} for both benign tumors; with the scanned width and height, which also reflect specimen size, {f(r['CATCH, trichoblastoma against carcinoma']['resolution, width, height'])} and {f(r['CATCH, both benign tumors against carcinoma']['resolution, width, height'])}. On the slides of the first scanner alone ({o['slides'][0]} and {o['slides'][1]}) the pre-specified method scored {iv(o['method'])}, the revised classifier {iv(o['benign-aware'])} and the difference was {iv(o['difference'])}. In TissueNet all slides scored had one scan resolution and one nominal size ({f(r['TissueNet, benign against invasive']['resolution, width, height'])}).
''')
q=H.parent/'source'/'SUPPLEMENT_ADDITIONS.md'; s=q.read_text(); s=re.sub(r'## S2\.35 .*?(?=## S3\. )','',s,flags=re.S); assert s.count('## S3. ')==1; q.write_text(s.replace('## S3. ','\n'.join(w)+'\n## S3. ',1)); print('\n'.join(w))
