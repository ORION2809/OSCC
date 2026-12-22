# R6 label-free estimators, R7 adaptation applied to the ensemble; also stores expert logits
import base as Z, pickle,sys,json,numpy as np,multiprocessing as mp,time
from scipy.special import expit,logit
from scipy.stats import rankdata
B,L,P=Z.B,Z.L,Z.P
import importlib.util
src=open('/home/claude/orion2809/oscc/tools/portability/uda_baselines.py').read()
ns={}; 
a=src.index('def top('); b=src.index('def last_round('); exec('import numpy as np\n'+src[a:b],ns)
a=src.index('def entropy2('); b=src.index('def tent('); exec('import numpy as np\n'+src[a:b],ns)
t3a,top=ns['t3a'],ns['top']
from prevalence import draw
from sklearn.metrics import roc_auc_score
sets=Z.allsets()
def teach(vs): return [(v,k,x) for v,c in enumerate(vs) for k,x in c.items() if k not in L.TEST_ONLY]
def one(name):
    vs,ts=sets[name]; y=ts[0]['y']; g=ts[0]['group']; T=teach(vs); names=[f'{k}#{v}' for v,k,_ in T]
    M=[(v,B.expert(v,k,{k:x},'frozen')) for v,k,x in T]
    def scores(tt,modes):
        out={m:[] for m in modes}
        ownst=[(np.concatenate(t['bags']).mean(0),np.concatenate(t['bags']).std(0)+1e-6) for t in tt]
        for v,(mod,(m,s)) in M:
            t=tt[v]; std=[(b-m)/s for b in t['bags']]
            for q in modes:
                if q=='raw': out[q].append(L.score_bags(mod,std,'top'))
                elif q=='ttn': out[q].append(L.score_bags(mod,[(b-ownst[v][0])/ownst[v][1] for b in t['bags']],'top'))
                else: out[q].append(top(t3a(mod,std,{'t3a20':20,'t3a100':100,'t3anone':None}[q]),std))
        return {q:np.stack(z,1) for q,z in out.items()}
    modes=['raw','ttn','t3a20','t3a100','t3anone']
    def combos(S):
        o={}
        for q,z in S.items():
            R=np.stack([P.ranks(c) for c in z.T],1); o[q+'|spec']=R@P.agreement_weights(R); o[q+'|avg']=R.mean(1)
        return o
    S=scores(ts,modes); C=combos(S); res={'names':names,'raw':S['raw'],'y':y,'g':g}
    rng=np.random.default_rng(1); neg=np.flatnonzero(y==0); acc={k:[] for k in C}
    for _ in range(5):
        kn=rng.choice(neg,10,replace=False); rest=np.setdiff1d(np.arange(len(y)),kn)
        for k,z in C.items(): acc[k].append(roc_auc_score(y[rest],z[rest]))
    res['own']={k:float(np.mean(v)) for k,v in acc.items()}
    acc={k:[] for k in C}
    for _ in range(5):
        idx=draw(ts[0],.10,rng)
        if idx is None: break
        kp=np.zeros(len(y),bool);kp[idx]=True; tt=[B.pick(t,kp) for t in ts]; C2=combos(scores(tt,modes)); yy=tt[0]['y']; ng=np.flatnonzero(yy==0)
        for _ in range(2):
            kn=rng.choice(ng,10,replace=False); rest=np.setdiff1d(np.arange(len(yy)),kn)
            for k,z in C2.items(): acc[k].append(roc_auc_score(yy[rest],z[rest]))
    if acc['raw|spec']: res['tenth']={k:float(np.mean(v)) for k,v in acc.items()}
    print(name,{k:round(v,3) for k,v in res['own'].items()},{k:round(v,3) for k,v in res.get('tenth',{}).items()},flush=True)
    return name,res
if __name__=='__main__':
    t0=time.time()
    # fit the experts once, before forking
    for v,k,x in teach(sets['cptac'][0]): B.expert(v,k,{k:x},'frozen')
    print('fitted',time.time()-t0,flush=True)
    with mp.get_context('fork').Pool(4) as p: r=dict(p.imap_unordered(one,sorted(sets,key=lambda k:-len(sets[k][1][0]['y']))))
    pickle.dump(r,open('r67.pkl','wb')); print('done',time.time()-t0)
