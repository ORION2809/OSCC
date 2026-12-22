# R5 label budget
import base as Z,sys,json,numpy as np,multiprocessing as mp,time,pickle
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
B,L,P=Z.B,Z.L,Z.P
sets=Z.allsets(); base=pickle.load(open('base.pkl','rb')); NS=[10,20,40,80,160]
def one(name):
    vs,ts=sets[name]; y=ts[0]['y'].copy(); g=ts[0]['group'].copy(); full=base[name]['full']; ens=base[name]['ens']
    if name in('rahman100','rahman400'): g=Z.numbering_blocks(ts[0]['id'],y)
    use=np.arange(len(y))
    if name.startswith('orchid'): use=np.flatnonzero(ts[0]['stratum']=='1280')
    Y,G=y[use],g[use]; nf=min(5,len(np.unique(G[Y==0])),len(np.unique(G[Y==1]))); rng=np.random.default_rng(0)
    X=[[ (b) for b in (t['bags'][i] for i in use)] for t in ts]
    folds=list(StratifiedGroupKFold(nf,shuffle=True,random_state=0).split(Y,Y,G)); acc={n:[] for n in NS}; fus={n:[] for n in NS}; m=[];e=[]
    for tr,te in folds:
        if len(np.unique(Y[te]))<2: continue
        m.append(roc_auc_score(Y[te],full[use][te])); e.append(roc_auc_score(Y[te],ens[use][te]))
        reps=10 if len(folds)>=4 else 20
        for n in NS:
            h=n//2; p1,p0=tr[Y[tr]==1],tr[Y[tr]==0]
            if len(p1)<h or len(p0)<h: continue
            for _ in range(reps):
                s=np.concatenate([rng.choice(p1,h,replace=False),rng.choice(p0,h,replace=False)]); z=0
                for v in range(4):
                    x=np.concatenate([X[v][i] for i in s]); mu,sd=x.mean(0),x.std(0)+1e-6
                    mod=L.fit_select([(X[v][i]-mu)/sd for i in s],Y[s],np.full(n,1/h))
                    z=z+P.ranks(L.score_bags(mod,[(X[v][i]-mu)/sd for i in te],'top'))
                acc[n].append((len(m)-1,roc_auc_score(Y[te],z))); fus[n].append((len(m)-1,roc_auc_score(Y[te],P.ranks(z)+P.ranks(ens[use][te]))))
    o={'method':float(np.mean(m)),'ensemble':float(np.mean(e)),'folds':len(m),'by_n':{n:[float(np.mean([a for _,a in v])),float(np.quantile([a for _,a in v],.05)),float(np.quantile([a for _,a in v],.95)),len(v)] for n,v in acc.items() if v and len({f for f,_ in v})==len(m)}}
    o['fused']={n:float(np.mean([a for _,a in v])) for n,v in fus.items() if v and len({f for f,_ in v})==len(m)}; print(name,round(o['method'],3),round(o['ensemble'],3),{n:round(v,3) for n,v in o['fused'].items()},{n:round(v[0],3) for n,v in o['by_n'].items()},flush=True); return name,o
if __name__=='__main__':
    t0=time.time()
    with mp.get_context('fork').Pool(4) as p: r=dict(p.imap_unordered(one,sorted(sets,key=lambda k:-len(sets[k][1][0]['y'])),chunksize=1))
    json.dump(r,open('r11full.json','w'),indent=1); print('done',time.time()-t0)
