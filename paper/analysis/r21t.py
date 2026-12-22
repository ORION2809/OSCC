"""R21 for TissueNet test B: the twenty drawings of confirm_tissuenet.py repeated exactly, with what the anchored step did in each."""
import sys,os,json; sys.path.insert(0,'/home/user/an'); sys.path.insert(0,'/home/user/an2'); os.chdir('/home/user/an')
import stubs; os.environ["ORALPATH_WORK"]="/home/user/work/oral"; sys.path.insert(0,'/home/user/repo/tools/portability')
import numpy as np, warnings; warnings.filterwarnings('ignore')
import confirm_tissuenet as C; from confirm_tissuenet import *
import tissuenet_features
L.LAB["kept_aside"]="tissuenet"; views=L.align([L.load_collections(e,2,s) for e,s in KEYS])
st=[C.collection(e,s,T.PAIRS[NEW][0],False) for e,s in KEYS]; out={}
for name,share in(('test A pool, own share',None),('test B, a tenth invasive',SHARE)):
    y_all,cls=st[0]['y'],st[0]['cls']; keep=np.isin(cls,('benign','invasive')); rng=np.random.default_rng(1); neg,pos=np.flatnonzero(keep&(y_all==0)),np.flatnonzero(keep&(y_all==1)); want=len(pos) if share is None else int(round(share/(1-share)*len(neg))); rows=[]
    for _ in range(DRAWINGS):
        pool=np.sort(np.concatenate([neg,rng.choice(pos,size=want,replace=False)])); m=np.zeros(len(y_all),bool); m[pool]=True; y=y_all[pool]
        known=rng.choice(np.flatnonzero((y==0)&(cls[pool]=='benign')),size=10,replace=False); rest=np.setdiff1d(np.arange(len(pool)),known); t=[B.pick(q,m) for q in st]; ens=T.combination(views,t,C.summary(NEW)); n={}
        z=A.safe_adapt(B.own_features(t),ens,t[0]['group'],known,soft=25.0,notes=n); rows.append((n['surely_cancer'],n.get('weight',[]),round(roc_auc_score(y[rest],z[rest]),4),round(roc_auc_score(y[rest],ens[rest]),4)))
    out[name]={'runs without self-training':sum(not r[1] for r in rows),'runs':len(rows),'mean anchored':float(np.mean([r[2] for r in rows])),'mean combination':float(np.mean([r[3] for r in rows])),'rows':rows}; print(name,{k:v for k,v in out[name].items() if k!='rows'},[r[0] for r in rows],[r[1] for r in rows],flush=True)
json.dump(out,open('/home/user/an2/r21t.json','w'),indent=1)
