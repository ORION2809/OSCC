from r35lib import *; import json,itertools,multiprocessing as mp
z_=lambda v:(v-v.mean())/(v.std()+1e-9)
def step(x,g,ps,prev,mode):
    raw=B.crossfit(x,ps,g,prev); return .5*(r(raw) if mode=='rank' else z_(raw))+.5*(r(prev) if mode=='rank' else z_(prev))
def run(x,g,start,first,mode,bag,seed=0):
    def once(sub):
        ps=np.array(first) if first is not None else P.sure_ones(start)
        if sub is not None: ps=np.where(sub,ps,-1)
        c=step(x,g,ps,start,mode); ps2=P.sure_ones(c)
        if sub is not None: ps2=np.where(sub,ps2,-1)
        return step(x,g,ps2,c,mode)
    if not bag: return once(None)
    rng=np.random.default_rng(seed); u=np.unique(g); acc=0
    for _ in range(bag):
        keep=np.isin(g,rng.choice(u,int(.8*len(u)),replace=False)); acc=acc+z_(once(keep))
    return acc/bag
def score(D,co,t,i,mode,bag,arm):
    g=D['g'][i]; x=own(D['x'+t],i); e=ens(D['E'+t][i]); 
    a=run(x,g,e if (t=='16' or mode!='rank') else r(e),None,mode,bag)
    if arm=='T': return a
    m=judge(D,co,t,i); ar=r(a)
    f=r(np.minimum(ar,m)); 
    if arm=='min': return f
    return run(x,g,f,B.judges_pseudo(ar,m),mode,bag)
VAR={'s0':('rank',0),'s1':('raw',0),'s2':('rank',25),'s1+s2':('raw',25)}
SETS={'gumed':('sinai',),'sinai':('gumed',),'cobra':('sinai','gumed'),'tissuenet':('sinai','gumed'),'cptac':('sinai','gumed')}
def job(q):
    n,co,t,v,arm=q; D=R[n]; i=np.arange(len(D['y'])); mode,bag=VAR[v]; s=score(D,co,t,i,mode,bag,arm); G=groups(n); nn=np.flatnonzero(G['nn']); rng=np.random.default_rng(0); refs=[rng.choice(nn,10,replace=False) for _ in range(300)]
    if arm=='min' : pass
    ref=lambda a:s[a].mean()+1.2816*s[a].std(ddof=1); o={}
    for th,c in(('ref',-np.inf),('mix.5',mixpoint(s,.5)),('mix.9',mixpoint(s,.9))): m,sd=shares(s,lambda a:max(c,ref(a)),G,refs); o[th]=(m,sd)
    au={k:float(auc(np.r_[np.ones(G['scc'].sum()),np.zeros(G[k].sum())],np.r_[s[G['scc']],s[G[k]]])) for k in('benign','nn') if G[k].any()}
    return q,au,o,s
if __name__=='__main__':
    for n in R:
        for t in('16','64'):
            if 'x'+t in R[n]: R[n]['x'+t]=[x.astype(float) for x in R[n]['x'+t]]
    J=[]
    for n,co in SETS.items():
        for t in('16','64'):
            if 'E'+t not in R[n]: continue
            for v in VAR:
                J.append((n,co,t,v,'T')); J.append((n,co,t,v,'J'))
                if n in('gumed','sinai'): J.append((n,co+('cobra',),t,v,'J')) if n=='sinai' else J.append((n,('sinai','cobra'),t,v,'J'))
            J.append((n,co,t,'s0','min'))
    J=[(n,tuple(k for k in('sinai','gumed','cobra') if k in co),t,v,a) for n,co,t,v,a in J]
    res=[]
    with mp.get_context('fork').Pool(4) as p:
        for w in p.imap(job,J): res.append(w); print(len(res),len(J),w[0],flush=True)
    pickle.dump(res,open('/home/user/an2/r37.pkl','wb'))
    for q,au,o,s in res:
        n,co,t,v,arm=q; f=lambda m,sd:f"{100*m['scc']:3.0f}/{100*m['benign']:3.0f}/{100*m['nn']:3.0f} (sd {100*sd['scc']:2.0f},{100*sd['benign']:2.0f})"
        print(f"{n:9s} {t} {arm:3s} {v:5s} {'+'.join(c[0] for c in co) if arm!='T' else '':5s} AUC b {au.get('benign',float('nan')):.3f} n {au['nn']:.3f} | "+" | ".join(th+' '+f(*o[th]) for th in o))
