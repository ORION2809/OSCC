"""Read-outs of R30. python r30_read.py gumed|sinai -> r30_<set>.json"""
import sys,os,pickle,json; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an')
import numpy as np, warnings, multiprocessing as mp; warnings.filterwarnings('ignore')
import base as Z; from sklearn.metrics import roc_auc_score as auc; import adapt2 as A
P,L,B=Z.P,Z.L,Z.B; T=sys.argv[1]; D=pickle.load(open(f'/home/user/an2/r30_{T}.pkl','rb')); S,y,g,kind=D['S'],D['y'],D['g'].astype(str),D['kind']; f=lambda x:round(float(x),4)
name={'gumed':'T gumed all','sinai':'T sinai normal and benign lesions against OSCC'}[T]
NN={'gumed':['inflamed tonsil or throat','cyst','other non-tumour lesion'],'sinai':['normal']}[T]
kd=np.where(y==1,'carcinoma',kind); nn=np.isin(kd,NN); ben=(y==0)&~nn; pool=np.flatnonzero(nn)
G={'carcinoma':y==1,'benign, all':ben,'normal or non-neoplastic':nn,**{k:kd==k for k in np.unique(kd) if k!='carcinoma'}}
if T=='gumed': G['benign jaw or salivary tumour']=np.isin(kd,['benign jaw tumour','benign salivary tumour'])
arms=['A','B','C','D'] if T=='gumed' else ['A','B']; full=arms+['ens']+(['ens64','ref64'] if T=='gumed' else [])+['ref16']
S['ref16']=np.where(np.isnan(S['ref16']),np.nanmin(S['ref16']),S['ref16'])
out={'n':{k:[int(m.sum()),len(set(g[m]))] for k,m in G.items()}}
thr=lambda z,a:z[a].mean()+1.2816*z[a].std(ddof=1)
# shares over 1,000 draws of the references
rng=np.random.default_rng(0); acc={a:{k:[] for k in G} for a in full}
for _ in range(1000):
    a=rng.choice(pool,10,replace=False); m=np.ones(len(y),bool); m[a]=False
    for q in full:
        c=S[q]>thr(S[q],a)
        for k,w in G.items(): acc[q][k].append(c[w&m].mean())
out['shares']={q:{k:[f(np.mean(v)),f(np.percentile(v,5)),f(np.percentile(v,95))] for k,v in x.items()} for q,x in acc.items()}
# AUROC by question, shares at 90% sensitivity
out['auroc']={q:{'against non-neoplastic':f(auc(y[nn|(y==1)],S[q][nn|(y==1)])),'against benign':f(auc(y[ben|(y==1)],S[q][ben|(y==1)])),'against all':f(auc(y,S[q]))} for q in full}
out['at 90% sensitivity']={q:{k:f((S[q][w]>=np.quantile(S[q][y==1],.10)).mean()) for k,w in G.items()} for q in full}
# paired differences from A, cases and references resampled
rng=np.random.default_rng(0); by={c:np.flatnonzero(g==c) for c in np.unique(g)}; cs=np.array(list(by)); bs={q:{k:[] for k in G} for q in arms}
for _ in range(2000):
    a=rng.choice(pool,10,replace=False); s=np.concatenate([by[c] for c in rng.choice(cs,len(cs))]); s=s[~np.isin(s,a)]
    for q in arms:
        c=S[q]>thr(S[q],a)
        for k,w in G.items(): i=s[w[s]]; bs[q][k].append(c[i].mean() if len(i) else np.nan)
iv=lambda v:[f(np.nanmean(v)),*[f(x) for x in np.nanpercentile(v,[2.5,97.5])]]
out['boot']={q:{k:iv(v) for k,v in x.items()} for q,x in bs.items()}; out['minus A']={q:{k:iv(np.array(v)-np.array(bs['A'][k])) for k,v in x.items()} for q,x in bs.items() if q!='A'}
if T=='gumed': out['D minus C']={k:iv(np.array(bs['D'][k])-np.array(bs['C'][k])) for k in G}; out['D minus B']={k:iv(np.array(bs['D'][k])-np.array(bs['B'][k])) for k in G}
# anchored on the ten references
rng=np.random.default_rng(1); pairs=[('A',D['own16'],S['ens'],S['judge16'],'B')]+([('C',D['own64'],S['ens64'],S['judge64'],'D')] if T=='gumed' else []); an={}
for _ in range(40):
    a=rng.choice(pool,10,replace=False); m=np.ones(len(y),bool); m[a]=False
    for q,own,ens,j,q2 in pairs:
        t=A.safe_adapt(own,ens,g,a,soft=25.0); u=A.judges_adapt(own,t,j,g,a)
        for n,z in((q,P.ranks(t)),(q2,P.ranks(u))):
            c=z>thr(z,a); x=an.setdefault(n+' anchored',{})
            for k,w in G.items(): x.setdefault(k,[]).append(c[w&m].mean())
            x.setdefault('AUROC against benign',[]).append(auc(y[m&(ben|(y==1))],z[m&(ben|(y==1))])); x.setdefault('AUROC against non-neoplastic',[]).append(auc(y[m&(nn|(y==1))],z[m&(nn|(y==1))]))
summ=lambda x:{k:[f(np.nanmean(v)),f(np.nanpercentile(v,5)),f(np.nanpercentile(v,95))] for k,v in x.items()}
out['anchored']={n:summ(x) for n,x in an.items()}
print(json.dumps({k:out[k] for k in out if k!='boot'},indent=None)[:6000],flush=True); json.dump(out,open(f'/home/user/an2/r30_{T}.json','w'),indent=1)
# ten labels, averaged by rank
ts=Z.allsets()[name][1]
def lab(d):
    rng=np.random.default_rng(1000+d); p,n=np.flatnonzero(y==1),np.flatnonzero(y==0); s=np.r_[rng.choice(p,5,replace=False),rng.choice(n,5,replace=False)]; z=0
    for t in ts:
        x=np.concatenate([t['bags'][i] for i in s]); mu,sd=x.mean(0),x.std(0)+1e-6; m=L.fit_select([(t['bags'][i]-mu)/sd for i in s],y[s],np.full(10,.2)); z=z+P.ranks(L.score_bags(m,[(b-mu)/sd for b in t['bags']],'top'))
    ok=~np.isin(g,g[s]); po=np.flatnonzero(nn&ok); r={}
    for q in ['labels alone']+arms+['ens']+(['ens64'] if T=='gumed' else []):
        v=P.ranks(z) if q=='labels alone' else P.ranks(P.ranks(z)+S[q]); o={k:[] for k in G}
        for _ in range(25):
            a=rng.choice(po,10,replace=False); m=ok.copy(); m[a]=False; c=v>thr(v,a)
            for k,w in G.items(): o[k].append(c[w&m].mean() if (w&m).any() else np.nan)
        r[q]={k:float(np.nanmean(x)) for k,x in o.items()}; r[q]['AUROC against benign']=auc(y[ok&(ben|(y==1))],v[ok&(ben|(y==1))]); r[q]['AUROC against non-neoplastic']=auc(y[ok&(nn|(y==1))],v[ok&(nn|(y==1))])
    return r
with mp.get_context('fork').Pool(2) as p: rs=p.map(lab,range(40))
out['with ten labels']={q:summ({k:[r[q][k] for r in rs] for k in rs[0][q]}) for q in rs[0]}
json.dump(out,open(f'/home/user/an2/r30_{T}.json','w'),indent=1); print('all done')
