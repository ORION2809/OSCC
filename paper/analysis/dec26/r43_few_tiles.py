import sys,os,pickle,zlib; sys.path.insert(0,'/home/user/an'); import stubs; os.environ["ORALPATH_WORK"]="/home/user/work/oral"; sys.path.insert(0,'/home/user/repo/tools/portability')
import numpy as np, warnings; warnings.filterwarnings('ignore')
import second_test as Q, portable as P
from sklearn.metrics import roc_auc_score as auc
r=P.ranks; name=sys.argv[1]
top=lambda z: np.sort(z)[-max(1,int(np.ceil(0.3*len(z)))):].mean()
for n in (2,4,8,16): Q.TOP[n]=top
if name=='cobra':
    import cobra_features as C
    st={e:C.load_cobra(e,tiles=16) for e in('uni','phikon')}; meta=st['uni'][0]; idx=[i for i,m in enumerate(meta) if m['group'] in('carcinoma','benign')]
    y=np.array([meta[i]['group']=='carcinoma' for i in idx]); kind=np.array([str(meta[i]['diagnosis']) for i in idx]); fam=np.array([str(meta[i].get('family')) for i in idx]); g=np.array([str(meta[i]['patient']) for i in idx]); T=('sinai','gumed'); ids=[meta[i]['id'] for i in idx]
else:
    from gumed_features import load_gumed
    st={e:load_gumed(e,tiles=16) for e in('uni','phikon')}; meta=st['uni'][0]; idx=[i for i,m in enumerate(meta) if m['cls'] in('scc','benign_tumour')]
    y=np.array([meta[i]['cls']=='scc' for i in idx]); kind=np.array([str(meta[i]['diagnosis']) for i in idx]); fam=kind; g=np.array([str(meta[i]['case']) for i in idx]); T=('sinai',); ids=[str(meta[i]['id']) for i in idx]
views={}
for n in (2,4,8,16):
    vs=[]
    for e,s in Q.KEYS:
        b=[st[e][1][s][i][:16] for i in idx]
        vs.append({"bags":[x[np.random.default_rng(zlib.crc32(f'{q}|{s}'.encode())).permutation(len(x))[:n]] for x,q in zip(b,ids)]})
    views[n]=vs
m=Q.margins(views,T); out={}
for n in views:
    s=np.stack([r(c) for c in m[f'experts {n}'].T],1); mean=lambda a:r(np.mean([r(c) for c in a.T],0))
    e=r(s@P.agreement_weights(s)); j=r((mean(m[f'judge own {n}'])+mean(m[f'judge pool {n}']))/2); mi=r(np.minimum(e,j)); out[n]=(e,j,mi)
    for q,b in {'all':~y, **({'adnexal':(fam=='adnexal')} if name=='cobra' else {})}.items():
        w=y|b; print(name,n,q,int(y.sum()),int((b&~y).sum()),[round(auc(y[w],v[w]),3) for v in(e,j,mi)],flush=True)
pickle.dump((y,kind,fam,g,out),open(f'few_{name}.pkl','wb'))
