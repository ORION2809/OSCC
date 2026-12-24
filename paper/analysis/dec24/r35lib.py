import sys,os,pickle; sys.path.insert(0,'/home/user/an'); 
import stubs; os.environ["ORALPATH_WORK"]="/home/user/work/oral"; sys.path.insert(0,'/home/user/repo/tools/portability')
import numpy as np, warnings; warnings.filterwarnings('ignore')
import portable as P, benign_aware as B, adapt2 as A
from sklearn.mixture import GaussianMixture
from sklearn.metrics import roc_auc_score as auc
R=pickle.load(open('/home/user/an2/r35.pkl','rb')); r=P.ranks; UV=B.UNI_VIEWS
def own(X,i):   # per view standardised, side by side, as own_features + own_matrix
    X=np.concatenate([x[i] for x in X],1).astype(float); X=(X-X.mean(0))/(X.std(0)+1e-6); w,u=np.linalg.eigh(X@X.T); k=w>1e-8*w.max(); return u[:,k]*np.sqrt(w[k])  # same inner products, so the same ridge logistic fits
def ens(E): S=np.stack([r(e) for e in E.T],1); return S@P.agreement_weights(S)
def selftrain(x,g,cur,first=None,rounds=2):
    raw=None
    for k in range(rounds):
        ps=first if (k==0 and first is not None) else P.sure_ones(cur)
        raw=B.crossfit(x,ps,g,cur); cur=.5*r(raw)+.5*r(cur)
    return r(cur),raw
def judge(D,co,tag,i,kind='v2'):
    o=r(np.mean([r(D[('own',n,v,tag)][i]) for n in co for v in UV],0)); p=r(np.mean([r(D[('pool',tuple(co),v,tag)][i]) for v in UV],0))
    return {'v2':r((o+p)/2),'own':o,'pool':p}[kind]
def arms(name,co,i=None,tag=None,jk='v2'):
    D=R[name]; i=np.arange(len(D['y'])) if i is None else i; g=D['g'][i]; out={}
    for t in (['16','64'] if tag is None else [tag]):
        if 'E'+t not in D: continue
        x=own(D['x'+t],i); e=ens(D['E'+t][i]); a,ra=selftrain(x,g,e if t=='16' else r(e)); e=r(e); m=judge(D,co,t,i,jk); f=r(np.minimum(a,m)); b,rb=selftrain(x,g,f,B.judges_pseudo(a,m))
        n1,n2=('A','B') if t=='16' else ('C','D'); out[n1]=(a,ra); out[n2]=(b,rb); out['judge'+t]=(m,m); out['ens'+t]=(e,e)
    return out
def mixpoint(s,conf):
    gm=GaussianMixture(2,random_state=0).fit(s.reshape(-1,1)); hi=int(np.argmax(gm.means_.ravel())); p=gm.predict_proba(s.reshape(-1,1))[:,hi]; c=np.sort(s[(p>=conf)&(s>gm.means_.ravel()[1-hi])]); return c[0]-1e-9 if len(c) else np.inf
def rules(s,raw):
    """threshold functions of the reference indices"""
    m5,m9,w5,w9=mixpoint(s,.5),mixpoint(s,.9),mixpoint(raw,.5),mixpoint(raw,.9); T={}
    ks=(1.2816,1.6449,2.,2.5); ref=lambda z,a,k:z[a].mean()+k*z[a].std(ddof=1)
    for k in ks: T[f'rank k{k:.2f}']=(s,lambda a,k=k:ref(s,a,k)); T[f'raw k{k:.2f}']=(raw,lambda a,k=k:ref(raw,a,k))
    T['rank max of ten']=(s,lambda a:s[a].max()); T['raw max of ten']=(raw,lambda a:raw[a].max())
    for n,z,t in(('rank mix.5',s,m5),('rank mix.9',s,m9),('raw mix.5',raw,w5),('raw mix.9',raw,w9)): T[n+' | ref1.28']=(z,lambda a,z=z,t=t:max(t,ref(z,a,1.2816)))
    return T
def groups(name):
    D=R[name]; y,c,k=D['y'],D['cls'],D['kind']
    if name=='gumed': nn=np.asarray(c)=='non_tumour'; b=np.asarray(c)=='benign_tumour'
    elif name=='sinai': nn=np.asarray(k)=='normal'; b=(y==0)&~nn
    elif name=='cobra': nn=np.asarray(c)=='non-neoplastic'; b=np.asarray(c)=='benign'
    elif name=='tissuenet': nn=np.asarray(c)=='benign'; b=np.zeros(len(y),bool)
    else: nn=y==0; b=np.zeros(len(y),bool)
    return {'scc':y==1,'benign':b,'nn':nn}
def shares(s,thr,G,refs):
    n=len(s); o={k:[] for k in G}
    for a in refs:
        c=s>thr(a); m=np.ones(n,bool); m[a]=False
        for k,w in G.items(): o[k].append(c[w&m].mean() if (w&m).any() else np.nan)
    return {k:float(np.mean(v)) for k,v in o.items()},{k:float(np.std(v)) for k,v in o.items()}
