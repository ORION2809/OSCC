import json,re
A='/home/user/an/'; J=lambda f: json.load(open(A+f)); O=[]
w=O.append; NAME={'rahman100':'Rahman 100×','rahman400':'Rahman 400×','orchid':'ORCHID, normal','orchid_osmf':'ORCHID, OSMF','tcga':'TCGA','ndbfine':'NDB-UFES, fine','ndbcoarse':'NDB-UFES, coarse','alexandria400':'Alexandria 400×, first part','ocdc':'OCDC','cptac':'CPTAC','alexandria 100x':'Alexandria 100×','alexandria 400x':'Alexandria 400×, further carcinomas','sinai, normal against OSCC':'SinaiU-OMP, normal (resolution per image)','gumed, non-tumour against carcinoma':'Gdańsk, non-neoplastic','T sinai normal against OSCC':'SinaiU-OMP, normal (as pre-specified)','T sinai normal and benign lesions against OSCC':'SinaiU-OMP, normal and benign','T gumed benign':'Gdańsk, benign tumours','T gumed all':'Gdańsk, all non-malignant'}
f3=lambda x:f'{x:.3f}'.replace('-','−'); iv=lambda c:f'[{f3(c[0])} to {f3(c[1])}]'
w('''# Additions to the Supplement (sections S2.14 to S2.20)

*To be appended to the existing Supplement (S1 to S4, Tables S1 to S19), which otherwise stands. Every analysis here was run on 22 December 2026 on the stored features of the repository at commit 786540f, after all datasets had been scored; the plan was written before each result was seen and is in `analysis/PLAN_22DEC.md`. All are post hoc and descriptive. The scripts are in `analysis/`. The refitted method reproduced the recorded AUROC of every test set to within 0.002.*

## S2.14 The success criterion with its uncertainty, and a stronger in-domain reference (analyses A2, A8)

Difference: label-free method minus in-domain model; paired bootstrap of cases. The last two columns use an in-domain model with all four combinations of encoder and resolution in place of UNI at the better resolution. For ORCHID both models are evaluated on the 1280×960 images.

**Table S21.**

| Test set | Negative / positive | Difference [95% interval] | Share of resamples within 0.03 | Reference with four views | Difference [95% interval] |
|---|---|---|---|---|---|''')
r=J('r2_r8.json')
for k,v in r.items(): w(f"| {NAME[k]} | {v['n'][0]} / {v['n'][1]} | {f3(v['diff'])} {iv(v['diff_ci'])} | {v['p_within']:.2f} | {f3(v['ref4'])} | {f3(v['diff4'])} {iv(v['diff4_ci'])} |")
q=J('r1r4.json')
w('''
## S2.15 Alexandria without the patients seen in development (analysis A1)

The 542 images used in development came from normal cases 1 to 28 and carcinoma cases 1 to 4. The dataset's own page gives 66 normal cases in all; 28 at 400× and 61 at 100× therefore share at least 23. Case numbers were taken to denote the same patient at both magnifications. The scores are those of the pre-specified test; only the images evaluated differ.

**Table S22. Alexandria 100×.**

| Images evaluated | Negative / positive | Cases, negative / positive | Label-free method [95% interval] | In-domain |
|---|---|---|---|---|''')
for k in ('all','cases not seen in development','cases seen in development'):
    v=q['R1 '+k]; w(f"| {k[0].upper()+k[1:]} | {v['images'][0]} / {v['images'][1]} | {v['cases'][0]} / {v['cases'][1]} | {f3(v['method'][0])} {iv(v['method'][1])} | {f3(v['reference'])} |")
w('''
## S2.16 Differences between methods with laboratories resampled (analyses A3, A7)

Mean difference in AUROC over the test settings; interval from 10,000 resamples of laboratories; P from an exact sign-flip test on laboratory means.

**Table S23. Comparisons of components.**

| Comparison | Own prevalence, 14 settings, 9 laboratories | P | Carcinoma at 10%, 11 settings, 7 laboratories | P |
|---|---|---|---|---|''')
c=J('r3.json'); lab={'ensemble - pooled':'Ensemble − pooled classifier','plain average - pooled':'Unweighted average − pooled classifier','weighted - plain average':'Weighted − unweighted average','full - ensemble':'Full method − ensemble','full - pooled':'Full method − pooled classifier','full - pooled+selftraining':'Full method − pooled classifier with self-training','anchored - ensemble':'Anchored − ensemble','anchored - full':'Anchored − full method','full - T3A no filter':'Full method − T3A, no filter','anchored - T3A no filter':'Anchored − T3A, no filter','anchored - T3A M=20':'Anchored − T3A, M = 20'}
for k,n in lab.items():
    a,b=c['own share: '+k],c['10%: '+k]; w(f"| {n} | {f3(a['mean'])} {iv(a['ci_labs'])} | {a['p_signflip']:.3f} | {f3(b['mean'])} {iv(b['ci_labs'])} | {b['p_signflip']:.3f} |")
w('''
**Table S24. Adaptation methods applied to every source classifier of the ensemble.** Mean AUROC over the settings (lowest setting).

| Method | Own prevalence, unweighted | Own prevalence, weighted | 10%, unweighted | 10%, weighted |
|---|---|---|---|---|''')
z=J('r7.json')
for m,n in (('raw','None (the ensemble)'),('ttn','Test-time normalisation'),('t3a20','T3A, M = 20'),('t3a100','T3A, M = 100'),('t3anone','T3A, no filter')):
    g=lambda t,s:f"{f3(z[t][m+'|'+s]['mean'])} ({z[t][m+'|'+s]['min']:.2f})"; w(f"| {n} | {g('own','avg')} | {g('own','spec')} | {g('tenth','avg')} | {g('tenth','spec')} |")
w(f"| Full method, for comparison | | {f3(z['own']['paper: frozen method']['mean'])} ({z['own']['paper: frozen method']['min']:.2f}) | | {f3(z['tenth']['paper: frozen method']['mean'])} ({z['tenth']['paper: frozen method']['min']:.2f}) |")
w(f"| Anchored self-training, for comparison | | {f3(z['own']['paper: version 2']['mean'])} ({z['own']['paper: version 2']['min']:.2f}) | | {f3(z['tenth']['paper: version 2']['mean'])} ({z['tenth']['paper: version 2']['min']:.2f}) |")
s=J('r6r10.json')
w('''
## S2.17 Published label-free estimators of performance (analysis A6)

Probabilities come from the mean source-classifier score, calibrated by logistic regression on the development datasets of other laboratories, each scored by classifiers of laboratories other than its own. Rank correlation with the AUROC of the ensemble over 17 settings (14 at 10% prevalence), interval from resampled laboratories. The criterion is that of the original analysis (S2.7).

**Table S25.**

| Estimator | Own prevalence: rank correlation [95% interval] | Mean absolute difference from AUROC | Carcinoma at 10%: rank correlation [95% interval] | Criterion met |
|---|---|---|---|---|''')
for k,v in s['summary']['auroc_ens'].items():
    u=s['summary10']['auroc_ens'][k]; d=lambda x:f"{x['rho']:.2f} [{x['ci'][0]:.2f} to {x['ci'][1]:.2f}]".replace('-','−')
    w(f"| {k[0].upper()+k[1:].replace('SUMMA AUROC','')} | {d(v)} | {v['mae']:.3f} | {d(u)} | no |" if k!='SUMMA AUROC' else f"| AUROC from the covariance of ranked predictions | {d(v)} | {v['mae']:.3f} | {d(u)} | no |")
w('''
The first three, agreement and MaNo estimate accuracy, not AUROC; their absolute difference from AUROC is given for completeness only. Against accuracy or balanced accuracy at a probability of 0.5, none met the criterion either (highest rank correlation 0.62).

## S2.18 Selection of anchored self-training, and an independent second version (analysis A9)

The written rule (highest mean AUROC over datasets and prevalences, among candidates that lose no more than 0.005 to self-training at the datasets' own prevalence and no more than 0.01 to the ensemble in any cell) was applied to the stored results of the six candidates with each of the nine laboratories removed in turn, and once with the nine development settings only. It chose the reported variant in all ten cases. The candidates had, however, been designed after the failure at low prevalence had been seen on all datasets.

@@CLOUD@@

## S2.19 Calibration of probabilities carried over from the source datasets (analysis A10)

The calibrated probability of S2.17 adjusted to each test set's prevalence. A slope of 1 and an intercept of 0 indicate good calibration. Net benefit is compared with treating every image as positive.

**Table S26.**

| Test set | Slope | Intercept (slope fixed at 1) | Scaled Brier score | Net benefit at 0.1 / treat all | Net benefit at 0.3 / treat all |
|---|---|---|---|---|---|''')
for k,v in s['calibration'].items(): w(f"| {NAME[k]} | {v['slope']:.2f} | {v['citl']:.2f} | {v['brier_scaled']:.2f} | {v['nb@0.1'][0]:.3f} / {v['nb@0.1'][1]:.3f} | {v['nb@0.3'][0]:.3f} / {v['nb@0.3'][1]:.3f} |".replace('| -','| −').replace('/ -','/ −'))
w('''
Slopes were above 1 almost everywhere and intercepts ranged from −1.6 to 1.8: ranking transferred, probabilities did not. At a threshold of 0.1 the net benefit was no better than treating every image as positive in most sets, because the prevalence in these collections is high.

## S2.20 Spread of the operating point, and number of labelled images (analyses A4, A5, A11)

**Table S27. Sensitivity and specificity at the reference threshold: mean [5th to 95th percentile] over 1,000 draws of the reference images; specificity at 95% sensitivity needs labels and is given for comparison.**

| Test set | Sensitivity, 10 images | Specificity, 10 images | Sensitivity, 50 images | Specificity, 50 images | Specificity at 95% sensitivity |
|---|---|---|---|---|---|''')
for k,v in q.items():
    if not k.startswith('R4'): continue
    n=k[3:]; g=lambda m,x:(f"{v[m][x][0]:.2f} [{v[m][x][1]:.2f}–{v[m][x][2]:.2f}]" if m in v else 'too few images'); w(f"| {NAME[n]} | {g('10','sens')} | {g('10','spec')} | {g('50','sens')} | {g('50','spec')} | {v['spec_at_95_sens']:.2f} |")
b=J('r11full.json'); N=['10','20','40','80','160']
w('''
**Table S28. AUROC of a model trained on labelled images of the target dataset, half of them carcinoma, and of the same model averaged by rank with the label-free ensemble (after the stroke).** Mean over folds and draws; the label-free method is scored on the same folds.

| Test set | Label-free method | '''+' | '.join(n+' images' for n in N)+' |\n|---|---|'+'---|'*5)
for k,n in NAME.items():
    if k in b: w(f"| {n} | {f3(b[k]['method'])} | "+' | '.join(f"{f3(b[k]['by_n'][m][0])} / {f3(b[k]['fused'][m])}" if m in b[k]['by_n'] else '–' for m in N)+' |')
pv=lambda s,p,pr:(s*pr/(s*pr+(1-p)*(1-pr)),p*(1-pr)/(p*(1-pr)+(1-s)*pr))
w('''
**Table S20. Predictive values implied by the pre-specified tests at three assumed prevalences (moved from the main text).** PPV / NPV.

| Test (sensitivity / specificity) | 5% | 10% | 30% |
|---|---|---|---|
| CPTAC, normal (0.98 / 0.86) | 0.27 / 0.999 | 0.44 / 0.998 | 0.75 / 0.991 |
| Alexandria 100×, normal (0.92 / 0.86) | 0.26 / 0.995 | 0.42 / 0.990 | 0.74 / 0.962 |
| SinaiU-OMP, normal (0.92 / 0.85) | 0.25 / 0.995 | 0.41 / 0.989 | 0.73 / 0.959 |
| Gdańsk, non-neoplastic (0.76 / 0.85) | 0.21 / 0.986 | 0.36 / 0.970 | 0.69 / 0.893 |
| SinaiU-OMP, normal and benign (0.62 / 0.86) | 0.19 / 0.978 | 0.33 / 0.954 | 0.66 / 0.842 |''')
w('''
**Table S29. Transfer from Rahman to ORCHID by image scale, with intervals: AUROC on the 1280×960 images [95% interval, patients resampled] / on all images (extends Table 2; from `evidence/scale_effect.txt`).**

| Scale | Source: Rahman 100× | Source: Rahman 400× | Source: both |
|---|---|---|---|
| Whole image, resized | 0.51 [0.42–0.60] / 0.59 | 0.49 [0.37–0.70] / 0.63 | 0.33 [0.16–0.51] / 0.56 |
| Nuclei at 16 pixels, two tiles | 0.87 [0.74–0.95] / 0.85 | 0.68 [0.53–0.83] / 0.65 | 0.78 [0.63–0.91] / 0.77 |
| Nuclei at 16 pixels, dense tiles | 0.85 [0.77–0.91] / 0.81 | 0.48 [0.23–0.72] / 0.53 | 0.67 [0.51–0.82] / 0.60 |
| Nuclei at 11 pixels, against whole images | 0.84 [0.71–0.92] / 0.87 | 0.56 [0.43–0.70] / 0.60 | 0.73 [0.60–0.82] / 0.73 |
| Nuclei at 32 pixels, six tiles | 0.58 [0.46–0.76] / 0.53 | 0.91 [0.86–0.97] / 0.43 | 0.81 [0.59–0.95] / 0.44 |''')
t='\n'.join(O); import sys
cl=open(A+'second_version_text.md').read() if len(sys.argv)>1 else 'PENDING'
open('/mnt/project-files/oscc-paper/source/SUPPLEMENT_ADDITIONS.md','w').write(t.replace('@@CLOUD@@',cl)+'\n')
