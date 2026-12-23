"""Writes section S2.36 (R25 to R29) from the result files and puts it before S3. Run after supp_catch.py."""
import json,re
from pathlib import Path
H=Path(__file__).resolve().parent; J=lambda n:json.load(open(H/f'results/{n}.json')); a,b,e,s,t=J('r25a')['R25'],J('r25b'),J('r28'),J('r29'),J('r29b')
f=lambda x:f'{x:.3f}'.replace('-','−'); pc=lambda x:f'{100*x+1e-9:.0f}'; w=[]; W=w.append
SI=[('carcinoma','Carcinoma (sensitivity)'),('normal','Normal tissue'),('ameloblastoma (plexiform)','Ameloblastoma'),('pleomorphic adenoma','Pleomorphic adenoma'),('odontogenic keratocyst','Odontogenic keratocyst')]
GD=[('carcinoma','Carcinoma (sensitivity)'),('inflamed tonsil or throat','Inflamed tonsil or pharynx'),('cyst','Cyst'),('other non-tumour lesion','Other non-neoplastic lesion'),('benign jaw tumour','Benign odontogenic or jaw tumor'),('benign salivary tumour','Benign salivary gland tumor'),('papilloma','Papilloma'),('other benign tumour','Other benign tumor')]
M=[('full','Label-free method'),('ens','Ensemble'),('pooled','Pooled classifier'),('pooled_st','Pooled, self-training'),('indomain','In-domain model'),('ten labels','Ten labeled images')]
W('''## S2.36 False alarms of other classifiers, of image size, and further checks after a second reading (analyses A25 to A29, A33)

Planned in the repository on December 23, 2026, after a critical reading of the rewritten manuscript and before any of these figures was computed. All are post hoc.

**Is it this method, or any transferred classifier? (A25)** The threshold was set as in the main text by ten normal (SinaiU-OMP) or non-neoplastic (Gdańsk) reference images. "Pooled": one classifier trained on all source datasets together. "In-domain": scores of images left out in cross-validation, benign lesions among the training negatives. "Ten labeled images": five carcinomas and five images drawn from all non-malignant ones, 40 draws; the cases used for training or reference were not scored.

**Table S50. Share called carcinoma: mean [5th to 95th percentile over draws], in percent.**

| Diagnosis | '''+' | '.join(n for _,n in M)+''' |
|---|'''+'---|'*len(M))
for k,L,D in(('T sinai',SI,'SinaiU-OMP'),('T gumed',GD,'Gdańsk')):
    for q,n in L: W(f'| {D}: {n} | '+' | '.join('{} [{}–{}]'.format(*map(pc,a[f'{k}, {m}'][q][:3])) for m,_ in M)+' |')
    W(f'| {D}: AUROC, all non-malignant | '+' | '.join(f(a[f'{k}, {m}']['AUROC'] if m!='ten labels' else a[f'{k}, {m}']['AUROC'][0]) for m,_ in M)+' |')
r=b['R26']; z=r['shares by size']; g=lambda q:'{}% [{}–{}] of {}'.format(*map(pc,z[q][:3]),z[q][3])
W(f'''
Every classifier that was carried over called many benign jaw and salivary tumors carcinoma. Odontogenic keratocysts were called by the ensembles and not by the pooled classifiers, at the price of a lower sensitivity. Models taught with local benign lesions called few of them. With only ten labels they did so at a sensitivity of {pc(a['T sinai, ten labels']['carcinoma'][0])}% and {pc(a['T gumed, ten labels']['carcinoma'][0])}%, so ten labels do not settle the matter.

**Does image size explain the false alarms? (A26)** In SinaiU-OMP image size alone separates benign from normal images with an AUROC of {f(r['size alone, benign against normal'])}, because 118 of 124 benign images but only six of 71 normal ones measure 2048×1536 pixels. Within that size the label-free method called {g('ameloblastoma (plexiform) | 2048x1536')} ameloblastomas, {g('pleomorphic adenoma | 2048x1536')} pleomorphic adenomas, {g('odontogenic keratocyst | 2048x1536')} keratocysts and {g('normal | 2048x1536')} normal images carcinoma (means over draws). In the other sizes the share of normal images was {g('normal | other size')}. The size of the image therefore does not account for the false alarms. Stain, which also differs between the classes (S2.28), remains possible, and six normal images are few.

**Intervals that include the cases (A27).** The ranges in Table S43 show only what the choice of reference images does. Here the cases of each diagnosis were resampled as well (2,000 times).

**Table S51. Share called carcinoma by the label-free method: mean [95% interval], in percent.**

| Diagnosis | Images / cases | Ten normal or non-neoplastic references | Ten references from all non-malignant images |
|---|---|---|---|''')
for k,L,D in(('T sinai',SI,'SinaiU-OMP'),('T gumed',GD,'Gdańsk')):
    for q,n in L:
        v=b['R27'][k][q]; W(f"| {D}: {n} | {v['images']} / {v['cases']} | "+' | '.join('{} [{}–{}]'.format(*map(pc,v[c])) for c in('normal or non-neoplastic','all non-malignant'))+' |')
W('''
SinaiU-OMP does not name patients, so each image counts as a case there.

![](figures/fig_benign.png)

**Figure S3.** Gdańsk catalog, by type of non-malignant slide, each against the 151 carcinoma slides: AUROC of the pre-specified method and of the method with the benign-aware auxiliary classifier (recipe fixed beforehand, tested once; S1.6). Moved from the main text. Both were run on all slides together, so values differ slightly from those of the separate questions.

**Estimators against the full method (A28).** Section S2.17 holds the statistics against the AUROC of the ensemble before self-training, as in the original analysis. Here they are held against the AUROC of the full method.

**Table S52. Rank correlation with the AUROC of the full method [interval from resampled laboratories].**

| Statistic | Own prevalence (17 settings) | Carcinoma at 10% (14 settings) |
|---|---|---|''')
for q in e['auroc_full']:
    v=e['auroc_full'][q]; u=e['10%']['auroc_full'].get(q); h=lambda v:'{:.2f} [{:.2f} to {:.2f}]'.format(v['rho'],*v['ci']).replace('-','−'); W(f"| {q[0].upper()+q[1:]} | {h(v)} | {h(u) if u else 'not computed'} |".replace('SUMMA AUROC','AUROC from the covariance of ranks').replace('ATC','Average thresholded confidence'))
o=b['R29 own']; iv=lambda v:f'{f(v[0])} [{f(v[1])} to {f(v[2])}; {v[3]} of 5]'
P,PS='one pooled model, pooled standardisation','one pooled model, then frozen self-teaching'
W(f'''
None met the criterion of S2.7. At 10% prevalence self-training itself lowers the AUROC, and no statistic flagged this: the full method fell to {f(e['full 10%']['gumed, non-tumour against carcinoma'])} on Gdańsk's non-neoplastic slides in the sample drawn here.

**The five pre-specified settings with SinaiU-OMP as first tested (A29).** In the comparison of methods (S2.30) SinaiU-OMP entered with resolution estimated per image, which was done after its test. Table S53 repeats the comparison on the pre-specified tests with the version that was tested first; the main text quotes these figures and not the pre-specified columns of Table S42.

**Table S53. Mean AUROC over the five settings, and mean difference [interval from resampled laboratories; settings in which it is positive].**

| | Own prevalence | Carcinoma at 10% |
|---|---|---|''')
for x,y,n in(('pooled',P,'Pooled classifier'),('pooled_st',PS,'Pooled classifier with self-training'),('avg','plain average','Unweighted average'),('ens','combination','Ensemble'),('full','frozen method','Full method')): W(f"| {n} | {f(o['means'][x])} | {f(t['means'][y])} |")
for x,y,n in(('ens - pooled',f'combination - {P}','Ensemble − pooled'),('full - pooled',f'frozen method - {P}','Full method − pooled'),('full - pooled_st',f'frozen method - {PS}','Full method − pooled with self-training'),('full - ens','frozen method - combination','Full method − ensemble'),('ens - avg','combination - plain average','Weighted − unweighted')): W(f'| {n} | {iv(o[x])} | {iv(t[y])} |')
W(f'''
Thinned to 10% carcinoma, SinaiU-OMP as first tested fell from {f(s['own']['frozen method'])} to {f(s['tenth']['frozen method'])} with self-training; the ensemble stayed at {f(s['tenth']['combination'])}.
''')
v=J('r33'); g=lambda k,c:'{}% of {}'.format(pc(v[k][c][1]),v[k][c][0])
W(f'''**Images read at the wrong resolution (A33).** Prompted by Figure 3, panel F, in which the nuclei are too small for the resolution assumed. In the test SinaiU-OMP had one resolution per image size ({v['panels'][5]['used']} µm per pixel for this image); the estimate made later image by image is {v['panels'][5]['image by image']}. Of the 96 carcinomas, {v['carcinoma']['coarser by more than 1.5'][0]} had a later estimate more than 1.5 times coarser. They were called carcinoma in {pc(v['carcinoma']['coarser by more than 1.5'][1])}%, against {g('carcinoma','within 1.5')} for which the two estimates agreed within a factor of 1.5 (the remaining {v['carcinoma']['finer'][0]} were finer), and the coarser the later estimate, the lower the score (rank correlation {f(v['carcinoma']['rank correlation of ratio and score'])[:-1]}). This agrees with the higher AUROC against normal tissue once resolution was estimated per image (0.989 instead of 0.971). It does not account for the false alarms: where the estimates agreed, {g('pleomorphic adenoma','within 1.5')} pleomorphic adenomas and {g('odontogenic keratocyst','within 1.5')} keratocysts were called carcinoma. For ameloblastoma nothing can be said, because the estimates agreed for only {v['ameloblastoma (plexiform)']['within 1.5'][0]} of 22 images; {g('ameloblastoma (plexiform)','coarser by more than 1.5')} with a coarser later estimate were called. The image-by-image estimate can itself be wrong: for the normal image of Figure 3 it is 3.9 times finer.
''')
q=H.parent/'source'/'SUPPLEMENT_ADDITIONS.md'; S=q.read_text(); S=re.sub(r'## S2\.36 .*?(?=## S3\. )','',S,flags=re.S)
def rep(x,y):
    global S
    if y in S: return
    assert S.count(x)==1,(S.count(x),x[:60]); S=S.replace(x,y)
rep('(sections S2.14 to S2.35, and a new S3)','(sections S2.14 to S2.36, and a new S3)')
rep('| Gdańsk, benign tumors | 0.148 / 0.213 | no | no | no | no |','| Gdańsk, benign tumors | 0.148 / 0.213 | no | no | no | no |\n| Gdańsk, all non-malignant | 0.133 / 0.183 | no | no | no | no |')
rep('read from Table 3 of the main text','read from Table 2 of the main text'); rep('(extends Table 2; from','(from')
rep('No verdict changes.\n','No verdict changes.\n')
S=S.replace('## S3. ','\n'.join(w)+'\n## S3. ',1); q.write_text(S); print('\n'.join(w))
