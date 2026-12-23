"""What the COBRA tables alone reveal (no image): random forest on width, height, file size and file size per area, five-fold, one slide a patient."""
import json,numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold,cross_val_predict
from sklearn.metrics import roc_auc_score as auc
R=Path(__file__).resolve().parents[2]; d=json.load(open(R/'features/portability/lists/cobra_slides.json'))
X=np.array([[r['width'],r['height'],r['mb'],r['mb']/(r['width']*r['height']/1e6)] for r in d]); g=np.array([r['group'] for r in d]); fam=np.array([r['family'] for r in d]); pk=np.array([r['package'] for r in d])
Q={'benign tumors against carcinoma':(g=='benign',g=='carcinoma'),'adnexal tumors against carcinoma':(fam=='adnexal',g=='carcinoma'),'epidermal tumors against carcinoma':(fam=='epidermal',g=='carcinoma'),'adnexal tumors of the same package against carcinoma':((fam=='adnexal')&(pk=='ood'),g=='carcinoma'),
 'non-neoplastic against carcinoma':(g=='non-neoplastic',g=='carcinoma'),'control: basal cell carcinoma, package bcc against package ood':((g=='bcc control')&(pk=='bcc'),(g=='bcc control')&(pk=='ood'))}
o={}
for q,(n,p) in Q.items():
    i=np.r_[np.flatnonzero(n),np.flatnonzero(p)]; y=np.r_[np.zeros(n.sum()),np.ones(p.sum())]; z=np.zeros(len(i))
    for s in range(10): z+=cross_val_predict(RandomForestClassifier(300,min_samples_leaf=5,class_weight='balanced',random_state=s,n_jobs=4),X[i],y,cv=StratifiedKFold(5,shuffle=True,random_state=s),method='predict_proba')[:,1]
    rng=np.random.default_rng(0); b=[]
    for _ in range(1000):
        k=rng.integers(0,len(i),len(i)); b.append(auc(y[k],z[k]) if 0<y[k].sum()<len(k) else np.nan)
    o[q]=[int(n.sum()),int(p.sum()),round(auc(y,z),3),*[round(float(v),3) for v in np.nanpercentile(b,[2.5,97.5])]]
json.dump(o,open(R/'paper/analysis/results/cobra_audit.json','w'),indent=1); print(json.dumps(o,indent=0))
