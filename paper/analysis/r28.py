"""R28 of PLAN_22DEC.md: statistics and estimators against the AUROC of the full method."""
import sys,os,json; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an'); import numpy as np, warnings; warnings.filterwarnings('ignore')
import base as Z; src=open('r6r10.py').read().split("if __name__=='__main__':")[0]; exec(src)
full=lambda S,i:Z.P.adapt([x[None,:] for x in b[S]['own'][i]],b[S]['ens'][i],b[S]['g'][i])
S7={'T gumed benign':(.397,.469,3.51),'T gumed all':(.364,.424,2.85),'rahman400':(.583,.612,3.56),'gumed, non-tumour against carcinoma':(.370,.431,2.81),'T sinai normal and benign lesions against OSCC':(.382,.423,2.63),'orchid':(.402,.442,2.68),'rahman100':(.554,.580,3.08),'orchid_osmf':(.438,.482,2.83),'ndbcoarse':(.596,.645,4.08),'ocdc':(.544,.574,3.63),'ndbfine':(.738,.751,5.16),'sinai, normal against OSCC':(.416,.468,3.10),'alexandria 100x':(.572,.617,3.47),'tcga':(.377,.416,2.66),'cptac':(.580,.611,3.82),'alexandria 400x':(.738,.749,6.26),'alexandria400':(.400,.427,5.47)}
D={}
for S in SETS:
    e,o,p=measures(S); e.update(dict(zip(('mean pairwise correlation','leading component','mixture separation'),S7[S]))); o['auroc_full']=float(auc(b[S]['y'],b[S]['full'])); D[S]=(e,o,p)
res={t:table(D,'own',t) for t in('auroc_ens','auroc_full')}; res['full']={S:round(D[S][1]['auroc_full'],3) for S in D}
D10={}
for S in SETS:
    i=draw(r[S]['y'],r[S]['g'],.10)
    if i is None: continue
    e,o,p=measures(S,i); o['auroc_full']=float(auc(b[S]['y'][i],full(S,i))); D10[S]=(e,o,p)
res['10%']={t:table(D10,'10%',t) for t in('auroc_ens','auroc_full')}; res['full 10%']={S:round(D10[S][1]['auroc_full'],3) for S in D10}; res['ens 10%']={S:round(D10[S][1]['auroc_ens'],3) for S in D10}; print(res['full'],res['full 10%'])
json.dump(res,open('/home/user/an2/r28.json','w'),indent=1)
