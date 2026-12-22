"""Writes sections S2.27 to S2.33 (analyses R16 to R23) from the result files and puts them before S3."""
import json,re
from pathlib import Path
H=Path(__file__).resolve().parent; J=lambda f:json.load(open(H/'results'/f)); a,c,b,t,q=J('r16.json'),J('r16c.json'),J('r19.json'),J('r21t.json'),J('r18case.json')
f=lambda x,d=3:(f'{x:.{d}f}').replace('-','−'); iv=lambda v:f'{f(v[0])} [{f(v[1])} to {f(v[2])}]'; w=[]; W=w.append
N=[('tcga','TCGA'),('ocdc','OCDC'),('ndbfine','NDB-UFES, fine'),('ndbcoarse','NDB-UFES, coarse'),('alexandria400','Alexandria 400×, first part'),('orchid_osmf','ORCHID, OSMF, all image sizes'),('orchid','ORCHID, normal, all image sizes'),('rahman100','Rahman 100×'),('rahman400','Rahman 400×'),('cptac','CPTAC'),('T sinai normal against OSCC','SinaiU-OMP, normal'),('T sinai normal and benign lesions against OSCC','SinaiU-OMP, normal and benign'),('alexandria 100x','Alexandria 100×'),('alexandria 400x','Alexandria 400×, further carcinomas'),('gumed, non-tumour against carcinoma','Gdańsk, non-neoplastic'),('T gumed benign','Gdańsk, benign tumors'),('T gumed all','Gdańsk, all non-malignant')]
W('''## S2.27 What acquisition data alone reveal in every test set (analysis A16)

The audit applied to ORCHID in the main text was applied to all test sets of this study. A random forest (500 trees, at least three images per leaf) was given only data that describe how an image was acquired and never the tissue, in five-fold cross-validation by case (mean of five repeats). For photomicrographs these were the width and height of the file, then also the estimated resolution and a sharpness measure; for WSIs the scan resolution with the hospital (TCGA), the prefix of the patient number (CPTAC) or the scanner (Gdańsk). Sharpness and mean color also depend on the tissue and its stain, so values above 0.5 for them need not be artifacts. Mean color was added after the first results had been seen. A value near 0.5 means that these data say nothing about the diagnosis.

**Table S38. AUROC for carcinoma from acquisition data alone.**

| Test set | Size, or scan resolution and origin | With resolution and sharpness | Mean color alone | Label-free method |
|---|---|---|---|---|''')
for k,n in N:
    v=a['R16'][k]; first=next(x for x in v if x!='label-free method'); W(f"| {n} | {f(v[first][0],2)} | {f(v['size, scale, sharpness'][0],2) if 'size, scale, sharpness' in v else '–'} | {f(c[k]['mean color'][0],2) if k in c else '–'} | {f(v['label-free method'])} |")
W(f'''
Within ORCHID's one shared image size, resolution and sharpness gave {f(a['R16']['orchid']['within 1280x960: size, scale, sharpness'][0],2)} (normal) and {f(a['R16']['orchid_osmf']['within 1280x960: size, scale, sharpness'][0],2)} (OSMF). In the Gdańsk catalog the name of the organ alone gave {f(a['R16']['gumed, non-tumour against carcinoma']['organ name'][0],2)} for non-neoplastic tissue, {f(a['R16']['T gumed benign']['organ name'][0],2)} for benign tumors and {f(a['R16']['T gumed all']['organ name'][0],2)} for all non-malignant slides (S2.29). In TCGA 30 of the 35 normal slides, but only 25 of the 170 carcinoma slides, come from one hospital. Within that hospital, whose slides were all scanned at one magnification, the label-free method scored 0.957 [0.878 to 1.000] and the in-domain model 0.997.

## S2.28 SinaiU-OMP within one image size (analysis A17)

In SinaiU-OMP, 54 of the 96 carcinoma images measure 1920×1080 pixels and no other image does. The only sizes shared by carcinoma and normal tissue are 2048×1536 (31 carcinoma, 6 normal) and 3136×2352 (4 and 1). Of the 124 benign images 118 measure 2048×1536.

**Table S39. AUROC on the 2048×1536 images alone.** "On these alone": the ensemble and self-training were run on this subset only; the in-domain model was retrained on it.

| Question | Negative / positive | Label-free method, scores as in the paper | Ensemble | Label-free method on these alone | In-domain on these alone |
|---|---|---|---|---|---|''')
for k,n in(('T sinai normal against OSCC','Normal'),('T sinai normal and benign lesions against OSCC','Normal and benign')):
    v=a['R17'][k]; W(f"| {n} | {v['n'][0]} / {v['n'][1]} | {iv(v['paired, scores as in the paper against refitted']['method'])} | {f(v['combination'])} | {f(v['method run on these alone'])} | {f(max(v['in-domain refitted, both scales']))} |")
v=a['R17']['T sinai normal and benign lesions against OSCC']
for k,n in(('against ameloblastoma (plexiform)','Ameloblastoma'),('against pleomorphic adenoma','Pleomorphic adenoma'),('against odontogenic keratocyst','Odontogenic keratocyst')): W(f"| {n} | {v[k][0]} / 31 | {f(v[k][1])} | {f(v[k][2])} | – | – |")
x=c['T sinai normal and benign lesions against OSCC']
W(f'''
The perfect in-domain value is not a sign of a good model. Within this one image size the mean blue value of an image, without any fitting, separates carcinoma from the rest with an AUROC of {f(x['within 2048x1536: mean blue value alone, no fit'])}: the classes differ in stain or illumination. A model trained in SinaiU-OMP can use this and a transferred one cannot be expected to. The dataset therefore gives no reliable estimate of either the accuracy of transfer or its distance from a local model.

## S2.29 The Gdańsk catalog by case and by organ (analysis A18)

The criterion was applied to slides, as written beforehand. The catalog's diagnosis belongs to the case, and a slide of a carcinoma case need not contain tumor. A case's score is the mean over its slides.

**Table S40. AUROC [95% interval] by case.**

| Question | Cases, negative / positive | Label-free method | In-domain | Difference |
|---|---|---|---|---|''')
G=(('gumed, non-tumour against carcinoma','Non-neoplastic'),('T gumed benign','Benign tumors'),('T gumed all','All non-malignant'))
for k,n in G: v=q[k]; W(f"| {n} | {v['cases'][0]} / {v['cases'][1]} | {iv(v['method'])} | {iv(v['in-domain'])} | {iv(v['difference'])} |")
W('''
**Table S41. AUROC by slide within organs that hold both classes.** Organs with at least ten slides of each class are named; the last column of figures counts only pairs of slides from the same organ.

| Question | Tonsil (slides; cases): method / in-domain | Larynx (slides; cases): method / in-domain | Pairs within the same organ: method / in-domain | Share of all pairs |
|---|---|---|---|---|''')
for k,n in G:
    v=a['R18'][k]; o=v['within organ']; g=lambda u:(f"{o[u]['slides'][0]} / {o[u]['slides'][1]}; {o[u]['cases'][0]} / {o[u]['cases'][1]}: {f(o[u]['method'])} / {f(o[u]['in-domain'])}" if u in o and min(o[u]['slides'])>=10 else '–'); p=v['pairs within the same organ']; W(f"| {n} | {g('TONSIL')} | {g('LARYNX')} | {f(p['method'])} / {f(p['in-domain'])} | {100*p['share of all pairs']:.0f}% |")
W('''
Part of the shortfall on non-neoplastic tissue therefore comes from comparing organs with one another. For benign tumors the question can't be settled: they lie mostly in the parotid and the jaws, carcinomas mostly in the larynx and tonsil, and hardly any pair shares an organ. The in-domain reference for them (0.990) may rest in part on the organ.

## S2.30 Comparison of methods, development and pre-specified tests apart (analysis A19)

Table S23 averages nine development settings, with which the method was tuned, and five pre-specified tests.

**Table S42. Mean AUROC, and mean difference [interval from resampled laboratories; settings in which it is positive].**

| | Development, own prevalence | Pre-specified, own prevalence | Development, 10% | Pre-specified, 10% |
|---|---|---|---|---|''')
C=['own share, development','own share, pre-specified tests','a tenth, development','a tenth, pre-specified tests']; m=b['R19']
for k,n in(('one pooled model, pooled standardisation','Pooled classifier'),('one pooled model, then frozen self-teaching','Pooled classifier with self-training'),('plain average','Unweighted average'),('combination','Ensemble'),('frozen method','Full method'),('version 2','Anchored self-training')): W(f"| {n} | "+' | '.join(f(m[x]['means'][k]) for x in C)+' |')
for k,n in(('combination - pooled','Ensemble − pooled'),('full - pooled','Full method − pooled'),('full - pooled with self-training','Full method − pooled with self-training'),('full - combination','Full method − ensemble'),('combination - plain average','Weighted − unweighted')): W(f"| {n} | "+' | '.join(f"{f(m[x][k]['mean'])} [{f(m[x][k]['ci'][0])} to {f(m[x][k]['ci'][1])}; {m[x][k]['positive']} of {m[x][k]['sets']}]" for x in C)+' |')
r=b['R23']; W(f'''
The pre-specified tests come from four laboratories, so their intervals are rough. SinaiU-OMP enters these comparisons with resolution estimated per image, a post hoc version (full method {f(r['frozen method']['SinaiU-OMP itself'][0])}); with the version tested first ({f(r['frozen method']['SinaiU-OMP itself'][1])}) the means over 14 settings change from {f(r['one pooled model, pooled standardisation']['as in the draft'])} to {f(r['one pooled model, pooled standardisation']['SinaiU-OMP as pre-specified'])} (pooled), {f(r['combination']['as in the draft'])} to {f(r['combination']['SinaiU-OMP as pre-specified'])} (ensemble) and {f(r['frozen method']['as in the draft'])} to {f(r['frozen method']['SinaiU-OMP as pre-specified'])} (full method) (analysis A23).

## S2.31 False alarms by diagnosis, for two kinds of reference images (analysis A20)

The threshold is the mean of ten reference images plus 1.2816 standard deviations. With ten images from a normal distribution a new non-malignant image falls below it with a probability of 0.87, not 0.90. Which non-malignant images serve as references decides what the threshold means. Mean share called positive [5th to 95th percentile] over 1,000 draws; label-free method, one run on all images of the dataset.

**Table S43.**

| Dataset | Diagnosis | n | Ten normal or non-neoplastic references | Ten references from all non-malignant images |
|---|---|---|---|---|''')
p=lambda v:f"{100*v[0]:.0f}% [{100*v[1]:.0f}–{100*v[2]:.0f}]"
for D,x,y,L in(('SinaiU-OMP','SinaiU-OMP, full, ten normal','SinaiU-OMP, full, ten of all non-malignant',(('carcinoma','Carcinoma (sensitivity)'),('normal','Normal'),('ameloblastoma (plexiform)','Ameloblastoma'),('pleomorphic adenoma','Pleomorphic adenoma'),('odontogenic keratocyst','Odontogenic keratocyst'))),('Gdańsk','Gdansk, full, ten non-neoplastic','Gdansk, full, ten of all non-malignant',(('carcinoma','Carcinoma (sensitivity)'),('inflamed tonsil or throat','Inflamed tonsil or pharynx'),('cyst','Cyst'),('other non-tumour lesion','Other non-neoplastic lesion'),('benign jaw tumour','Benign odontogenic or jaw tumor'),('benign salivary tumour','Benign salivary gland tumor'),('papilloma','Papilloma'),('other benign tumour','Other benign tumor')))):
    for k,n in L: W(f"| {D} | {n} | {b['R20'][x][k][3]} | {p(b['R20'][x][k])} | {p(b['R20'][y][k])} |")
W('''
## S2.32 What anchored self-training does when carcinoma is rare (analysis A21)

Twenty draws of ten reference images per set. The step does nothing when fewer than three images are confidently positive.

**Table S44. Share of runs in which no self-training took place, and mean gain in AUROC over the ensemble.**

| Test set | Own prevalence | 10% | 5% |
|---|---|---|---|''')
for k,n in N:
    v=b['R21'][k]; g=lambda s:(f"{100*v[s]['no self-training at all']:.0f}%; {f(v[s]['gain over the combination'])}" if isinstance(v.get(s),dict) else '–'); W(f"| {n} | {g('own')} | {g('0.1')} | {g('0.05')} |")
tb,ta=t['test B, a tenth invasive'],t['test A pool, own share']
W(f'''| TissueNet, benign against invasive | {100*ta['runs without self-training']/20:.0f}%; {f(ta['mean anchored']-ta['mean combination'])} | {100*tb['runs without self-training']/20:.0f}%; {f(tb['mean anchored']-tb['mean combination'])} | – |

At 10% the step was withheld in 85% to 100% of runs, and in {tb['runs without self-training']} of the 20 runs of the planned test on TissueNet. Its value there is that it recognizes when not to adapt.

## S2.33 Near-duplicate images (analysis A22)

A search for near-identical images (correlation of thumbnails above 0.95) had found six pairs inside SinaiU-OMP (two of carcinoma, three of normal tissue, one of keratocysts) and four inside Alexandria, all between files with different case numbers (three pairs of cases 19 and 22 at 400×, one of cases 30 and 31 at 100×). None joins two classes or two datasets. Each pair counts as one image here.

**Table S45. AUROC difference from the in-domain model [95% interval].**

| Test set | Images left out | All images | Without near-duplicates |
|---|---|---|---|''')
for k,n in(('T sinai normal against OSCC','SinaiU-OMP, normal'),('T sinai normal and benign lesions against OSCC','SinaiU-OMP, normal and benign'),('alexandria 100x','Alexandria 100×'),('alexandria 400x','Alexandria 400×, further carcinomas')): v=a['R22'][k]; W(f"| {n} | {v['left out']} | {iv(v['all']['difference'])} | {iv(v['without']['difference'])} |")
W('''
No verdict changes.

## S2.34 Development datasets (moved from the main text)

**Table S46. Laboratory left out in turn: AUROC [95% interval] of the label-free method and paired difference from the in-domain model.** The differences for ORCHID are computed on its 1280×960 images, the two AUROC values beside them on all sizes (label-free) and on 1280×960 (in-domain), so these rows do not subtract. OCDC holds seven slides; its intervals are unreliable.

| Test set | Negative / positive | Label-free method | In-domain | Difference [95% interval] |
|---|---|---|---|---|
| TCGA frozen sections | 35 / 170 | 0.977 [0.952–0.994] | 0.998 | −0.021 [−0.042 to −0.005] |
| OCDC | 569 / 314 | 0.972 [0.933–0.992] | 0.986 | −0.015 [−0.042 to 0.008] |
| NDB-UFES, fine | 28 / 46 | 0.959 [0.915–0.990] | 0.958 | 0.001 [−0.027 to 0.025] |
| NDB-UFES, coarse | 29 / 45 | 0.939 [0.891–0.987] | 0.971 | −0.031 [−0.080 to 0.010] |
| Alexandria 400×, first part | 480 / 62 | 1.000 | 1.000 | 0.000 |
| ORCHID, OSMF | 579 / 1,964 | 0.924 [0.892–0.956] | 0.968 | −0.064 [−0.117 to −0.025] |
| ORCHID, normal | 280 / 1,964 | 0.899 [0.858–0.931] | 0.955 | −0.052 [−0.130 to 0.003] |
| Rahman 100× | 85 / 436 | 0.893 [0.863–0.924] | 0.928 | −0.034 [−0.066 to −0.002] |
| Rahman 400× | 190 / 483 | 0.841 [0.810–0.868] | 0.832 | 0.009 [−0.022 to 0.040] |

![](figures/fig_tiles.png)

**Figure S2.** Whole-slide images of the Gdańsk catalog: AUROC of the ensemble by WSI against the number of tiles read per WSI, for three of the four summaries of a source classifier's tile scores that were compared. Gray bars: in-domain reference given the same tiles and summary. The values in the main text are those after anchored self-training. A development analysis on slides that had already been tested.
''')
p=H.parent/'source'/'SUPPLEMENT_ADDITIONS.md'; s=p.read_text(); s=re.sub(r'## S2\.27 .*?(?=## S3\. )','',s,flags=re.S); assert s.count('## S3. ')==1
p.write_text(s.replace('## S3. ','\n'.join(w)+'\n## S3. ',1)); print('\n'.join(w))
