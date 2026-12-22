"""R24: what scan resolution and scanned size alone reveal in CATCH and TissueNet."""
import json,collections,numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier as RF
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import roc_auc_score as auc
H=Path(__file__).resolve().parent; O=H.parents[1]/'features/portability/out'; out={}
def cv(X,y,g,rep=3):
    if len(np.unique(X,axis=0))==1: return .5
    a=[]
    for s in range(rep):
        z=np.zeros(len(y))
        for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=s).split(X,y,g): z[te]=RF(300,min_samples_leaf=3,class_weight='balanced',random_state=s,n_jobs=4).fit(X[tr],y[tr]).predict_proba(X[te])[:,1]
        a.append(auc(y,z))
    return round(float(np.mean(a)),3)
c=json.load(open(O/'store_catch/index.json')); t=json.load(open(O/'store_tissuenet/index.json')); print(t[0])
for name,rec,neg,pos,gk in(('CATCH, trichoblastoma against carcinoma',c,('trichoblastoma',),None,'patient'),('CATCH, both benign tumors against carcinoma',c,('trichoblastoma','histiocytoma'),None,'patient'),('TissueNet, benign against invasive',t,('benign',),'invasive','id')):
    pos=pos or next(k for k in set(r['cls'] for r in rec) if k not in('trichoblastoma','histiocytoma')); r=[x for x in rec if x['cls'] in neg+(pos,)]; y=np.array([x['cls']==pos for x in r]).astype(int); g=np.array([x[gk] for x in r]); f=lambda *n:np.array([[float(x.get(a) or 0) for a in n] for x in r])
    out[name]={'n':[int((y==0).sum()),int(y.sum())],'scan resolution alone':cv(f('mpp'),y,g),'resolution, width, height':cv(f('mpp','width','height'),y,g),'resolutions':{k:dict(collections.Counter(round(x['mpp'],3) for x in r if x['cls']==k)) for k in neg+(pos,)}}; print(name,out[name])
json.dump(out,open(H/'results/r24.json','w'),indent=1)
