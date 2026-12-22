"""R16 to R18 and R22 of PLAN_22DEC.md: what acquisition data alone can tell, SinaiU-OMP within one image size, Gdansk by organ and by case, near-duplicates."""
import sys,os,pickle,json,collections; sys.path.insert(0,'/home/user/an'); os.chdir('/home/user/an')
import base as Z, numpy as np, warnings; warnings.filterwarnings('ignore')
from sklearn.ensemble import RandomForestClassifier as RF
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import roc_auc_score as auc
import scoreboard as S
R=pickle.load(open('base.pkl','rb')); out={}; f=lambda x:round(float(x),3)
O='/home/user/work/oral/portability/'
load=lambda n:json.load(open(O+f'out/store_{n}/index.json'))
REC={}
for n in('rahman_dense','orchid2_std','ndb_dense','alexandria_dense','ocdc_std','sinai_dense','sinai_each_dense'): REC[n]={r['name']:r for r in load(n)}
REC['tcga2']={r['file_id']:r for r in load('tcga2')}; REC['cptac']={r['series']:r for r in load('cptac')}; REC['gumed']={r['id']:r for r in load('gumed')}
def store(k):
    for a,b in(('rahman','rahman_dense'),('orchid','orchid2_std'),('tcga','tcga2'),('ndb','ndb_dense'),('alexandria','alexandria_dense'),('ocdc','ocdc_std'),('cptac','cptac'),('sinai,','sinai_each_dense'),('T sinai','sinai_dense'),('gumed','gumed'),('T gumed','gumed')):
        if k.startswith(a): return b
def onehot(v): u=sorted(set(map(str,v))); return np.array([[float(str(x)==w) for w in u] for x in v])
def meta(k,r):
    rec=[REC[store(k)][i] for i in r['id']]; num=lambda *n:np.array([[float(x.get(a) or 0) for a in n] for x in rec])
    if k=='tcga': return {'scanner scale and hospital':np.hstack([num('mpp','app_mag'),onehot([x['hospital'] for x in rec])])}
    if k=='cptac': return {'scanner scale and tissue bank':np.hstack([num('mpp'),onehot([x['patient'][:3] for x in rec])])}
    if 'gumed' in k: return {'scanner and scale':np.hstack([num('mpp'),onehot([x['scanner'] for x in rec])]),'organ name':onehot([x['organ'] for x in rec])}
    d={'image size':num('width','height')}; d['size, scale, sharpness']=num('width','height','um','sharp') if 'um' in rec[0] else num('width','height','sharp'); return d
def cv(X,y,g,rep=5):
    if len(np.unique(X,axis=0))==1: return .5,.5,.5
    a=[]
    for s in range(rep):
        z=np.full(len(y),np.nan); n=min(5,len(set(g[y==0])),len(set(g[y==1])))
        for tr,te in StratifiedGroupKFold(n,shuffle=True,random_state=s).split(X,y,g): z[te]=RF(500,min_samples_leaf=3,class_weight='balanced',random_state=s,n_jobs=1).fit(X[tr],y[tr]).predict_proba(X[te])[:,1]
        a.append(auc(y,z))
    return np.mean(a),min(a),max(a)
def ref_of(r):
    y=r['y']; return max(r['ref'][:2],key=lambda v:auc(y[~np.isnan(v)],v[~np.isnan(v)]))
def boot(y,g,a,b,n=2000):
    rng=np.random.default_rng(0); u,c=np.unique(g,return_inverse=True); o=[]
    for _ in range(n):
        w=np.bincount(rng.integers(0,len(u),len(u)),minlength=len(u))[c]; yy=np.repeat(y,w)
        if len(np.unique(yy))==2: o.append((auc(yy,np.repeat(a,w)),auc(yy,np.repeat(b,w))))
    o=np.array(o); p=lambda v:[f(x) for x in np.percentile(v,[2.5,97.5])]
    return {'method':[f(auc(y,a))]+p(o[:,0]),'in-domain':[f(auc(y,b))]+p(o[:,1]),'difference':[f(auc(y,a)-auc(y,b))]+p(o[:,0]-o[:,1])}
# R16
out['R16']=json.load(open('/home/user/an2/part1.json')) if os.path.exists('/home/user/an2/part1.json') else {}
for k,r in R.items():
    if k in out['R16']: continue
    y,g=r['y'],r['g'].astype(str)
    if k.startswith('rahman'): g=S.numbering_blocks(r['id'],y).astype(str)
    o={}
    for m,X in meta(k,r).items(): v=cv(X,y,g); o[m]=[f(x) for x in v]
    if k.startswith('orchid'):
        m=r['stratum']=='1280'; X=meta(k,{'id':r['id'][m]})['size, scale, sharpness']; o['within 1280x960: size, scale, sharpness']=[f(x) for x in cv(X,y[m],g[m])]
    o['label-free method']=f(auc(y,r['full'])); out['R16'][k]=o; print(k,o,flush=True)
# R17
out['R17']={}; sets=Z.allsets(); B,L=Z.B,Z.L
for k in('T sinai normal against OSCC','T sinai normal and benign lesions against OSCC'):
    r=R[k]; vs,ts=sets[k]; y=r['y']; rec=REC['sinai_dense']; m=np.array([(rec[i]['width'],rec[i]['height'])==(2048,1536) for i in r['id']]); ix=np.flatnonzero(m)
    sub=[B.pick(t,m) for t in ts]; q=B.run_aware(vs,sub,[{}]*4,'frozen'); g=r['g'][m]; yy=y[m]; ins=[S.inside_scores(t) for t in sub[:2]] if min((yy==0).sum(),yy.sum())>=5 else None
    o={'n':[int((yy==0).sum()),int(yy.sum())],'scores as in the paper: method':f(auc(yy,r['full'][m])),'combination':f(auc(yy,r['ens'][m])),'method run on these alone':f(auc(yy,q['_scores'])),'combination on these alone':f(auc(yy,q['_combined'])),'in-domain, scores as in the paper':f(auc(yy,ref_of(r)[m])),'in-domain refitted, both scales':[f(auc(yy,v)) for v in ins] if ins else None}
    if ins: b=max(ins,key=lambda v:auc(yy,v)); o['paired, scores as in the paper against refitted']=boot(yy,g,r['full'][m],b)
    for kd in sorted(set(r['kind'][m])):
        if kd!='oral squamous cell carcinoma':
            w=(yy==1)|(r['kind'][m]==kd); o['against '+kd]=[int((r['kind'][m]==kd).sum()),f(auc(yy[w],r['full'][m][w])),f(auc(yy[w],r['ens'][m][w])),f(auc(yy[w],ref_of(r)[m][w]))]
    w=(yy==1)|(r['kind'][m]!='normal'); 
    if w.sum()>40 and 'benign' in k: o['all benign, no normal']=dict(zip(('n','method','combination','in-domain'),[[int((yy[w]==0).sum()),int(yy[w].sum())],f(auc(yy[w],r['full'][m][w])),f(auc(yy[w],r['ens'][m][w])),f(auc(yy[w],ref_of(r)[m][w]))]))
    out['R17'][k]=o; print(k,o,flush=True)
# R18
out['R18']={}
for k in('gumed, non-tumour against carcinoma','T gumed benign','T gumed all'):
    r=R[k]; y,g=r['y'],r['g']; a,b=r['full'],ref_of(r); org=np.array([REC['gumed'][i]['organ'] for i in r['id']]); o={'by slide':boot(y,g,a,b)}
    u=np.unique(g); cy=[];ca=[];cb=[];cg=[]
    for x in u:
        for c in(0,1):
            m=(g==x)&(y==c)
            if m.any(): cy.append(c);ca.append(a[m].mean());cb.append(b[m].mean());cg.append(x)
    o['by case']=dict(boot(np.array(cy),np.array(cg),np.array(ca),np.array(cb)),cases=[cy.count(0),cy.count(1)])
    o['within organ']={}; num=[0,0,0]; 
    for q in np.unique(org):
        m=org==q; n0,n1=int((y[m]==0).sum()),int(y[m].sum())
        if n0 and n1:
            A,Bb=auc(y[m],a[m]),auc(y[m],b[m]); num[0]+=A*n0*n1; num[1]+=Bb*n0*n1; num[2]+=n0*n1
            o['within organ'][q]={'slides':[n0,n1],'cases':[len(set(g[m][y[m]==0])),len(set(g[m][y[m]==1]))],'method':f(A),'in-domain':f(Bb)}
    o['pairs within the same organ']={'method':f(num[0]/num[2]),'in-domain':f(num[1]/num[2]),'pairs':num[2],'share of all pairs':f(num[2]/((y==0).sum()*y.sum()))}
    out['R18'][k]=o; print(k,json.dumps(o),flush=True)
# R22
out['R22']={}; E='/home/claude/orion2809/oscc/docs/portability/evidence/'
def drop(pairs): return {b for a,b,_ in pairs}
ds=drop(json.load(open(E+'shared_content_sinai.json'))['against']['sinai itself']['pairs']); da=drop(json.load(open(E+'shared_content_alexandria.json'))['against']['alexandria itself']['pairs'])
for k in('T sinai normal against OSCC','T sinai normal and benign lesions against OSCC','alexandria 100x','alexandria 400x','alexandria400'):
    r=R[k]; m=np.array([i not in ds|da for i in r['id']]); y=r['y']; g=r['g'].astype(object).copy()
    out['R22'][k]={'left out':int((~m).sum()),'all':boot(y,g.astype(str),r['full'],ref_of(r)),'without':boot(y[m],g[m].astype(str),r['full'][m],ref_of(r)[m])}; print(k,out['R22'][k],flush=True)
json.dump(out,open('/home/user/an2/r16.json','w'),indent=1)
