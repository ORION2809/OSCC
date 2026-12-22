"""R24, second part: CATCH on one scanner. Scores by the unchanged code of confirm_catch.py on all slides; only the evaluation is restricted."""
import sys,os,json; sys.path.insert(0,'/home/user/an'); os.environ["ORALPATH_WORK"]="/home/user/work/oral"; import stubs; sys.path.insert(0,'/home/user/repo/tools/portability')
import numpy as np, warnings; warnings.filterwarnings('ignore')
import confirm_catch as C; from confirm_catch import *
kinds=('trichoblastoma',) if sys.argv[1]=='t' else ('trichoblastoma','histiocytoma')
L.LAB["kept_aside"]="catch"; views=L.align([L.load_collections(e,2,s) for e,s in KEYS]); benign={n:[B.LOADERS[n](e,s) for e,s in KEYS] for n in('sinai','gumed')}
t=[C.collection(e,s,16,False) for e,s in KEYS]; keep=np.isin(t[0]['cls'],kinds+('scc',)); t=[B.pick(q,keep) for q in t]; y,g,cls,ids=t[0]['y'],t[0]['group'],t[0]['cls'],t[0]['id']
fr=B.run_aware(views,t,[{}]*len(KEYS),'frozen'); base=P.ranks(fr['_scores']); m=B.second_judge_v2(views,benign,t); fix=P.ranks(B.two_judges(t,base,m))
mpp={r['id']:r['mpp'] for r in json.load(open('/home/user/repo/features/portability/out/store_catch/index.json'))}; one=np.array([round(mpp[i],3)==0.253 for i in ids])
def ev(k,n=1000):
    code=np.unique(g[k],return_inverse=True)[1]; rng=np.random.default_rng(0); o=[]; yy,a,b=y[k],base[k],fix[k]
    for _ in range(n):
        w=np.bincount(rng.integers(0,code.max()+1,code.max()+1),minlength=code.max()+1)[code]; q=np.repeat(yy,w)
        if len(set(q))==2: o.append((roc_auc_score(q,np.repeat(a,w)),roc_auc_score(q,np.repeat(b,w))))
    o=np.array(o); f=lambda v:[round(float(x),4) for x in np.percentile(v,[2.5,97.5])]; A_,B_=roc_auc_score(yy,a),roc_auc_score(yy,b)
    return {'slides':[int((yy==0).sum()),int(yy.sum())],'method':[round(A_,4)]+f(o[:,0]),'benign-aware':[round(B_,4)]+f(o[:,1]),'difference':[round(B_-A_,4)]+f(o[:,1]-o[:,0])}
out={'all slides':ev(np.ones(len(y),bool)),'one scanner':ev(one)}
for c in kinds: out['one scanner, '+c]=ev(one&((y==1)|(cls==c)))
json.dump({'result':out,'scores':[{'id':i,'cls':c,'one_scanner':bool(o),'method':float(a),'fix':float(b)} for i,c,o,a,b in zip(ids,cls,one,base,fix)]},open(f'/home/user/an2/r24b_{sys.argv[1]}.json','w'),indent=1); print(json.dumps(out))
