import r39; from r39 import *
from sklearn.linear_model import LogisticRegression as LR; from sklearn.model_selection import GroupKFold
def cf(x,ps,g,prev,kb,third):
    new=np.zeros(len(prev))
    for tr,te in GroupKFold(5).split(x,ps,g):
        k=tr[ps[tr]>=0]; p=ps[k]; w=np.where(p==1,.5/max((p==1).sum(),1),.5/max((p==0).sum(),1)); b=kb[k]
        if third and b.any(): neg=(p==0); w[neg&b]=.5/3/b.sum(); w[neg&~b]=.5*2/3/(neg&~b).sum()
        if len(np.unique(p))<2: new[te]=prev[te]; continue
        new[te]=LR(C=.01,max_iter=2000).fit(x[k],p,sample_weight=w*len(k)).decision_function(x[te])
    return new
def scoreb(D,co,t,i,known,kb,third):
    g=D['g'][i]; x=own(D['x'+t],i); cur=z_(r(ens(D['E'+t][i]))); nb=np.zeros(len(i),bool)
    def st(cur,ps,b):
        n=int((ps==1).sum())
        if n<3: return None
        w=.5*n/(n+25.); return w*z_(cf(x,ps,g,cur,b,third))+(1-w)*z_(cur)
    for _ in range(2):
        ps=A.anchored_sure(cur,known); ps[known]=0; ps[kb]=np.where(ps[kb]==1,-1,ps[kb]); c=st(cur,ps,nb)
        if c is None: break
        cur=c
    a,m=r(cur),judge(D,co,t,i); s1,s2=A.anchored_sure(a,known),A.anchored_sure(m,known); ps=np.full(len(a),-1); ps[(s1==0)|(s2==0)]=0; ps[(s1==1)&(s2==1)]=1; ps[(s1==0)&(s2==1)]=-1; ps[known]=0; ps[kb]=0
    cur=r(np.minimum(a,m))
    for k in range(2):
        c=st(cur,ps,kb)
        if c is None: break
        cur=c
        if k==0: ps=A.anchored_sure(cur,known); ps[known]=0; ps[kb]=0
    return cur
def job(q):
    n,t,b,third,seed=q; D=R[n]; g=D['g']; G=groups(n); rng=np.random.default_rng(seed); a=rng.choice(np.flatnonzero(G['nn']),10,replace=False); i=np.arange(len(g)); kb=np.zeros(len(g),bool)
    if b:
        for c in rng.permutation(np.unique(g[G['benign']])):
            if kb.sum()>=b: break
            j=np.flatnonzero((g==c)&G['benign']); kb[j[:1]]=True   # one image a case
    s=scoreb(D,SETS[n],t,i,a,kb,third); ref=s[a].mean()+1.2816*s[a].std(ddof=1); c=mixpoint(s,.5); h=ref if ref>=c or not np.isfinite(c) else (ref+c)/2; h2=max(h,s[kb].mean()+1.2816*s[kb].std(ddof=1)) if b else h
    m=~np.isin(g,g[kb]); m[a]=False; kd=np.asarray(D['kind']).astype(str); W={'scc':G['scc'],'benign':G['benign'],'nn':G['nn'],'amel/jaw/epid':np.char.startswith(kd,'amelob')|(kd=='benign jaw tumour')|((D['family']=='epidermal') if n=='cobra' else False)}
    return q,[auc(np.r_[np.ones((G['scc']&m).sum()),np.zeros((G['benign']&m).sum())],np.r_[s[G['scc']&m],s[G['benign']&m]])]+[(s[w&m]>u).mean() for u in(h,h2) for w in W.values()]
if __name__=='__main__':
    for n in R:
        for t in('16','64'):
            if 'x'+t in R[n]: R[n]['x'+t]=[x.astype(float) for x in R[n]['x'+t]]
    J=[(n,t,b,th,k) for n,t in(('gumed','64'),('sinai','16'),('cobra','64')) for b in(0,5,10,20) for th in((0,) if b==0 else (0,1)) for k in range(40)]
    with mp.get_context('fork').Pool(4) as p: res=p.map(job,J,chunksize=4)
    import collections; Z=collections.defaultdict(list)
    for q,o in res: Z[q[:4]].append(o)
    print('AUC benign | halfway: sens benign nn (ameloblastoma, jaw or epidermal) | with benign floor: same')
    for k,v in Z.items(): print(k,(100*np.nanmean(v,0)).round(1),(100*np.nanstd(v,0)).round(0)[1:4])
