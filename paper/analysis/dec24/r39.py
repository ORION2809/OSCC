import r38; from r38 import *
def ens_anch(D,co,t,i,known,mode,arm):
    g=D['g'][i]; x=own(D['x'+t],i); e=ens(D['E'+t][i]); f=(lambda v:r(v)) if mode=='rank' else z_
    def w_step(cur,ps):
        n=int((ps==1).sum()); 
        if n<3: return None
        w=.5*n/(n+25.); return w*f(A.crossfit(x,ps,g,cur))+(1-w)*f(cur)
    cur=f(e) if mode=='rank' else z_(r(e))
    for _ in range(2):
        ps=A.anchored_sure(cur,known); ps[known]=0; c=w_step(cur,ps)
        if c is None: break
        cur=c
    if arm=='T': return cur
    a,m=r(cur),judge(D,co,t,i); st,sm=A.anchored_sure(a,known),A.anchored_sure(m,known); ps=np.full(len(a),-1); ps[(st==0)|(sm==0)]=0; ps[(st==1)&(sm==1)]=1; ps[(st==0)&(sm==1)]=-1; ps[known]=0
    cur=r(np.minimum(a,m))
    for k in range(2):
        c=w_step(cur,ps)
        if c is None: break
        cur=c
        if k==0: ps=A.anchored_sure(cur,known); ps[known]=0
    return cur
def one(q):
    n,co,t,v,arm,share,seed=q; D=R[n]; i=np.arange(len(D['y'])); G0=groups(n); rng=np.random.default_rng(seed)
    if share: neg=np.flatnonzero(~G0['scc']); k=max(3,round(share*len(neg)/(1-share))); i=np.sort(np.r_[neg,rng.choice(np.flatnonzero(G0['scc']),k,replace=False)])
    G={k:m[i] for k,m in G0.items()}; a=rng.choice(np.flatnonzero(G['nn']),10,replace=False); s=ens_anch(D,co,t,i,a,VAR[v],arm); m=np.ones(len(i),bool); m[a]=False
    ref=s[a].mean()+1.2816*s[a].std(ddof=1); c=mixpoint(s,.5); th={'ref':ref,'half':ref if ref>=c or not np.isfinite(c) else (ref+c)/2}
    o=[np.nan if not G[k].any() else auc(np.r_[np.ones(G['scc'].sum()),np.zeros((G[k]&m).sum())],np.r_[s[G['scc']],s[G[k]&m]]) for k in('benign','nn')]
    for h in th.values(): o+=[(s[w&m]>h).mean() if (w&m).any() else np.nan for w in(G['scc'],G['benign'],G['nn'])]
    return q,o
if __name__=='__main__':
    for n in R:
        for t in('16','64'):
            if 'x'+t in R[n]: R[n]['x'+t]=[x.astype(float) for x in R[n]['x'+t]]
    T={'gumed':'64','sinai':'16','cobra':'64','tissuenet':'64','cptac':'16'}; J=[(n,SETS[n],T[n],v,'J',sh,sd) for n in SETS for v in VAR for sh in((0,.05,.10) if n in('gumed','cobra','cptac') else (0,)) for sd in range(40)]
    with mp.get_context('fork').Pool(4) as p: res=p.map(one,J,chunksize=4)
    pickle.dump(res,open('/home/user/an2/r39.pkl','wb')); import collections; Z=collections.defaultdict(list)
    for q,o in res: Z[(q[0],q[5],q[3])].append(o)
    print('columns: AUC benign, AUC nn | ref: sens benign nn | half: sens benign nn; then sd')
    for k,v in Z.items(): print(k,(100*np.nanmean(v,0)).round(1),(100*np.nanstd(v,0)).round(0)[2:])
