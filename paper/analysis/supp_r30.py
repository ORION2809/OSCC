"""Writes section S2.37 (R30, R31) from the result files and puts it before S3. Run after supp_r25.py."""
import json,re
from pathlib import Path
H=Path(__file__).resolve().parent; J=lambda n:json.load(open(H/f'results/{n}.json')); G,S,N=J('r30_gumed'),J('r30_sinai'),J('r31')
f=lambda x:f'{x:.3f}'.replace('-','−'); pc=lambda x:f'{100*x+1e-9:.0f}'.replace('-','−'); w=[]; W=w.append
ro=lambda x:int(round(100*x)); d=lambda v:'{} [{} to {}]'.format(*[str(ro(x)).replace('-','−') for x in v])
SI=[('carcinoma','Carcinoma (sensitivity)'),('normal','Normal tissue'),('benign, all','All benign lesions'),('ameloblastoma (plexiform)','Ameloblastoma'),('pleomorphic adenoma','Pleomorphic adenoma'),('odontogenic keratocyst','Odontogenic keratocyst')]
GD=[('carcinoma','Carcinoma (sensitivity)'),('normal or non-neoplastic','Non-neoplastic tissue'),('benign, all','All benign tumors'),('benign jaw tumour','Benign odontogenic or jaw tumor'),('benign salivary tumour','Benign salivary gland tumor'),('papilloma','Papilloma'),('other benign tumour','Other benign tumor')]
W('''## S2.37 The two repairs for benign tumors together, and case numbers for a confirmation (analyses A30, A31)

Planned in the repository on December 23, 2026, before any of these figures was computed. The two changes that had raised the AUROC on benign tumors, the revised benign-aware classifier (S1.6) and 64 tiles with their maximum, had been tested only one at a time and mostly by AUROC. Both datasets had been used to develop them, so **these are development results**. For each test dataset the classifier was taught on the benign lesions of the other one.

A: label-free method of the main text. B: A with the benign-aware classifier. C: 64 tiles and their maximum, then self-training. D: C with the benign-aware classifier, itself reading 64 tiles and their maximum. Photomicrographs hold too few tiles for C and D, so the combination under test was D in Gdańsk and B in SinaiU-OMP. Threshold: ten normal or non-neoplastic reference images, 1,000 draws. In-domain model on the same tiles. Column A was computed anew with other draws; it differs from Tables S43 and S50 by up to two points.

**Table S54. Share called carcinoma: mean [5th to 95th percentile over draws], in percent; last column: difference from A in percentage points [95% interval, cases and reference images resampled].**

| Diagnosis | A | B | C | D | In-domain | Combination minus A |
|---|---|---|---|---|---|---|''')
c=lambda o,q,k:'{} [{}–{}]'.format(*map(pc,o['shares'][q][k])) if q in o['shares'] else '–'
for o,L,D,best,ref in((S,SI,'SinaiU-OMP','B','ref16'),(G,GD,'Gdańsk','D','ref64')):
    for k,n in L: W(f"| {D}: {n} | "+' | '.join(c(o,q,k) for q in 'ABCD')+f" | {c(o,ref,k)} | {d(o['minus A'][best][k])} |")
    for k,n in(('against benign','benign against carcinoma'),('against non-neoplastic','normal or non-neoplastic against carcinoma')): W(f'| {D}: AUROC, {n} | '+' | '.join(f(o['auroc'][q][k]) if q in o['auroc'] else '–' for q in 'ABCD')+f" | {f(o['auroc'][ref][k])} | {f(o['auroc'][best][k]-o['auroc']['A'][k])} |")
g,s=G['shares'],S['shares']; h=lambda o,q,k:pc(o['at 90% sensitivity'][q][k]); an=lambda o,q,k:pc(o['anchored'][q+' anchored'][k][0]); tl=lambda o,q,k:pc(o['with ten labels'][q][k][0])
W(f'''
The plan called the combination a repair only if, in both datasets, the share of benign tumors called carcinoma fell with an interval excluding zero, sensitivity fell by no more than 5 points and the share of normal or non-neoplastic images called rose by no more than 5 points. All three held. Limits remain. Ameloblastomas in SinaiU-OMP were called as often as before ({pc(s['A']['ameloblastoma (plexiform)'][0])}% and {pc(s['B']['ameloblastoma (plexiform)'][0])}%). In Gdańsk sensitivity fell by {100*(g['A']['carcinoma'][0]-g['D']['carcinoma'][0]):.1f} points, close to the limit, and the interval allows a fall of {abs(ro(G['minus A']['D']['carcinoma'][1]))}. The fall is not stable: when the code of the next test was rehearsed on eight ninths of the same slides, sensitivity fell from 73% to 63%. And the classifier takes back some of what more tiles gain on non-neoplastic tissue in Gdańsk, where the AUROC was {f(G['auroc']['C']['against non-neoplastic'])} without it (C) and {f(G['auroc']['D']['against non-neoplastic'])} with it (D).

The gain is more than a shift of the threshold. At the threshold that calls 90% of carcinomas, which needs labels, the share of benign tumors called fell from {h(G,'A','benign, all')}% to {h(G,'D','benign, all')}% in Gdańsk and from {h(S,'A','benign, all')}% to {h(S,'B','benign, all')}% in SinaiU-OMP. Anchored on the ten reference images, the combination called {an(G,'D','benign, all')}% of benign tumors in Gdańsk at a sensitivity of {an(G,'D','carcinoma')}% (without the classifier {an(G,'C','benign, all')}% at {an(G,'C','carcinoma')}%), and {an(S,'B','benign, all')}% in SinaiU-OMP at {an(S,'B','carcinoma')}%. Averaged with a model trained on ten labeled images, it called {tl(G,'D','benign, all')}% at a sensitivity of {tl(G,'D','carcinoma')}% in Gdańsk and {tl(S,'B','benign, all')}% at {tl(S,'B','carcinoma')}% in SinaiU-OMP.

**Case numbers for a confirmation (A31).** Table S55 gives the cases of one benign diagnosis needed to show a lower share of false alarms after the repair, one slide a case, at the rates of discordant calls found in Table S54 (exact McNemar test, two-sided 5%).

**Table S55. Cases needed of each benign diagnosis.**

| Diagnosis, rates from | Called only before | Called only after | Cases for power 0.8 / 0.9 |
|---|---|---|---|''')
nm={'gumed: benign jaw tumour':'Benign jaw tumor, Gdańsk','gumed: benign salivary tumour':'Benign salivary gland tumor, Gdańsk','sinai: ameloblastoma (plexiform)':'Ameloblastoma, SinaiU-OMP','sinai: odontogenic keratocyst':'Odontogenic keratocyst, SinaiU-OMP','sinai: pleomorphic adenoma':'Pleomorphic adenoma, SinaiU-OMP'}
for k,v in N['paired fall'].items():
    x=v['cases for power 0.8, 0.9']; W(f"| {nm[k]} | {pc(v['only before the repair'])}% | {pc(v['only after'])}% | "+('more than 600' if x[0] is None else f'{x[0]} / {x[1]}')+' |')
b,se=N['benign share'],N['sensitivity']
W(f'''
A paired fall needs few cases. A useful rate needs more: to show that fewer than 20% of a benign diagnosis are called carcinoma takes {b['true 5%, shown to be below 20%'][0]} cases if the true share is 5% and {b['true 8%, shown to be below 20%'][0]} if it is 8% (exact 95% interval, power 0.8). For sensitivity, {se['true 80%, shown to be above 60%'][0]} carcinomas suffice to show more than 60% if the true value is 80%, and {se['true 90%, shown to be above 80%'][0]} to show more than 80% if it is 90%. A sound confirmation would therefore take, from one department and one scanner, about 50 to 75 cases each of ameloblastoma, pleomorphic adenoma and odontogenic keratocyst, at least 50 and better 110 squamous cell carcinomas of the mouth, and 60 non-neoplastic cases, ten of them as references. Such a set was not openly available.
''')
P=H.parent/'source/SUPPLEMENT_ADDITIONS.md'; t=P.read_text(); t=t.replace('(sections S2.14 to S2.36, and a new S3)','(sections S2.14 to S2.38, and a new S3)').replace('(sections S2.14 to S2.37, and a new S3)','(sections S2.14 to S2.38, and a new S3)'); t=re.sub(r'## S2\.37 .*?(?=## S3\. )','',t,flags=re.S); assert '## S3. ' in t
P.write_text(t.replace('## S3. ','\n'.join(w)+'\n## S3. ',1)); print('\n'.join(w)[:9000])
