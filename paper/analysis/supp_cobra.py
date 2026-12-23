"""Writes section S2.38 (A32, the planned test on COBRA) from the result file and puts it before S3. Run after supp_r30.py. python supp_cobra.py [result file]"""
import json,re,sys
from pathlib import Path
H=Path(__file__).resolve().parent; o=json.load(open(sys.argv[1] if len(sys.argv)>1 else H.parents[1]/'docs/portability/evidence/confirm_cobra.json')); au=json.load(open(H/'results/cobra_audit.json'))
f=lambda x:f'{x:.3f}'.replace('-','−'); pc=lambda x:f'{100*x+1e-9:.0f}'.replace('-','−'); w=[]; W=w.append
d=lambda v:'{} [{} to {}]'.format(*[str(int(round(100*x))).replace('-','−') for x in v]); iv=lambda v:f'{f(v[0])} [{f(v[1])}–{f(v[2])}]'
s,n=o['share_called_carcinoma'],o['slides']; ROW=[('carcinoma','Squamous cell carcinoma (sensitivity)'),('non-neoplastic','Non-neoplastic skin'),('benign','All benign epithelial tumors (criterion)'),('benign, adnexal','Benign adnexal tumors'),('benign, adnexal, same package as carcinoma','Those of the same package as the carcinomas'),('benign, epidermal','Benign epidermal tumors')]
ROW+=[(k,k.split(': ')[1].capitalize()) for k in s['A'] if k.startswith('diagnosis: ') and n[k]>=6]
W(f'''## S2.38 A planned test of the two repairs together on human skin (COBRA) (analysis A32)

**Why this collection.** COBRA (Radboud University Medical Center, Nijmegen) holds whole slides of human skin from one laboratory, all scanned on one model of scanner at 0.485 µm per pixel, open without a request under CC BY-NC-SA 4.0. Its public description names basal and squamous cell carcinoma; the benign tumors appear only in its label tables and report conclusions, which is why the search of December 22 missed it. It had no part in the development of any component. It can show whether the repairs, taught on jaw and salivary tumors of two laboratories, lower false alarms on benign epithelial tumors of human tissue in a third. It can't show this for ameloblastoma or pleomorphic adenoma.

**Record.** Plan, slide list, reader, scoring code and criterion were committed on December 23, 2026 at 09:42 Indian Standard Time (`da4144f`), before any image was opened; the commit was not public at the time. One scoring run.

**Slides.** One slide a patient, 281 in all, chosen from the tables and the Dutch report conclusions alone, in the order of a hash of the file name: 80 biopsies of squamous cell carcinoma; 81 benign epithelial tumors, of which 41 adnexal (22 sebaceous adenomas, 8 cylindromas, 6 syringomas, 4 trichilemmomas, 1 trichoepithelioma) and 40 epidermal (28 seborrheic keratoses, 6 inverted follicular keratoses, 6 clear cell acanthomas); 80 biopsies of inflammation, ulcer, scar or eczema whose report excludes malignancy; and 40 basal cell carcinomas as a control. Reports with doubt, a second diagnosis, dysplasia or a nevus were left out. The reports were read by software and not by a pathologist. Not read or with fewer than three tissue tiles: {len(o['slides_not_read'])}.

**Criterion.** Combination (D) against the label-free method (A), as defined in S2.37, both benign teachers used. Met if the share of benign tumors called carcinoma falls with an interval excluding zero, sensitivity falls by no more than 5 points and the share of non-neoplastic slides called rises by no more than 5 points. Not informative if A calls fewer than 15% of the benign tumors, if its AUROC against non-neoplastic skin is below 0.80, or if the in-domain model's AUROC against benign tumors is below 0.90. **Result: {o['mark F']['result']}.**

**Table S56. Share called carcinoma at the threshold set by ten non-neoplastic slides: mean [5th to 95th percentile over 1,000 draws], in percent; last column: D minus A in percentage points [95% interval, patients and reference slides resampled].**

| Slides (number) | A | B | C | D | In-domain | D minus A |
|---|---|---|---|---|---|---|''')
for k,t in ROW: W(f'| {t} ({n[k]}) | '+' | '.join('{} [{}–{}]'.format(*map(pc,s[q][k])) for q in('A','B','C','D','trained inside'))+f" | {d(o['difference_in_share']['D minus A'][k])} |")
W('''
**Table S57. AUROC [95% interval] against squamous cell carcinoma.**

| Method | All benign tumors | Benign adnexal tumors | Non-neoplastic skin |
|---|---|---|---|''')
for q,t in(('combination','Ensemble'),('A','A: label-free method'),('B','B: A with the benign-aware classifier'),('combination, 64 tiles','Ensemble, 64 tiles and maximum'),('C','C: the same, then self-training'),('D','D: C with the benign-aware classifier'),('trained inside','In-domain model')): W(f'| {t} | '+' | '.join(iv(o['auroc'][q][k]) for k in('benign','benign, adnexal','non-neoplastic'))+' |')
a9=o['share_at_90_percent_sensitivity']; an=o['share_called_carcinoma_anchored']; c=o['control']; ca=c['auroc of package ood over package bcc']
W(f'''
At the threshold that calls 90% of the carcinomas the share of benign tumors called was {pc(a9['A']['benign'])}% (A), {pc(a9['C']['benign'])}% (C) and {pc(a9['D']['benign'])}% (D). Anchored on the ten reference slides, D called {pc(an['D anchored']['benign'])}% of the benign tumors at a sensitivity of {pc(an['D anchored']['carcinoma'])}%, C {pc(an['C anchored']['benign'])}% at {pc(an['C anchored']['carcinoma'])}%.

**Do the two packages differ?** The carcinomas come from one package of the collection, the epidermal tumors and the non-neoplastic slides from the other. Basal cell carcinomas of the two packages ({c['slides'][0]} and {c['slides'][1]} slides), scored by the parts that do not adapt to the collection, were compared: an AUROC of 0.5 means no difference, and beyond 0.35 to 0.65 the plan speaks of a package effect. The ensemble gave {f(ca['combination'])} with 16 tiles and {f(ca['combination, 64 tiles'])} with 64, the benign-aware classifier {f(ca['judge'])} and {f(ca['judge, 64 tiles'])}. File data alone (width, height and size of the file, which grow with the amount of tissue on the slide) separated '''+'; '.join(f'{q} with {f(v[2])} [{f(v[3])}–{f(v[4])}]' for q,v in au.items())+'''.
''')
P=H.parent/'source/SUPPLEMENT_ADDITIONS.md'; t=P.read_text(); t=re.sub(r'## S2\.38 .*?(?=## S3\. )','',t,flags=re.S); new='\n'.join(w)
if '--dry' in sys.argv: print(new)
else: P.write_text(t.replace('## S3. ',new+'\n## S3. ',1)); print(new)
