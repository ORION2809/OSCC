import json,numpy as np
E='/home/claude/orion2809/oscc/docs/portability/evidence/'
p=json.load(open(E+'prevalence_dev.json')); p.pop('summary')
LAB=lambda k: k.split()[0].rstrip(',').replace('100','').replace('400','').replace('_osmf','').replace('fine','').replace('coarse','')
C=[c for c in next(iter(p.values()))['cells']['own'] if c.startswith('anch') or c.startswith('smooth')]
def rule(keys,verbose=False):
    ok={}
    for c in C:
        cells=[v for k in keys for v in p[k]['cells'].values()]
        own=np.mean([p[k]['cells']['own'][c]-p[k]['cells']['own']['frozen adaptation'] for k in keys])
        w=min(v[c]-v['agreement'] for v in cells)
        if verbose: print('  ',c,round(np.mean([v[c] for v in cells]),4),round(own,4),round(w,4))
        if own>=-.005 and w>=-.01: ok[c]=np.mean([v[c] for v in cells])
    return max(ok,key=ok.get) if ok else None
K=list(p); print('all:',rule(K,True)); out={'all':rule(K)}
for l in sorted({LAB(k) for k in K}): out['without '+l]=rule([k for k in K if LAB(k)!=l]); print(l,out['without '+l])
dev=['rahman100','rahman400','orchid','tcga','ndbfine','ndbcoarse','alexandria400','ocdc','orchid_osmf']
print('development nine only:',rule(dev,True)); out['development nine only']=rule(dev)
c='anchored, soft'
for k in K:
    if k in dev: continue
    out[k]={s:[round(v['agreement'],3),round(v['frozen adaptation'],3),round(v[c],3)] for s,v in p[k]['cells'].items()}; print(k,out[k])
json.dump(out,open('r9.json','w'),indent=1)
