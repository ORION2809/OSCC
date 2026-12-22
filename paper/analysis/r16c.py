"""R16, added after its first results: mean color alone (red, green, blue averaged over the image), photographs and patches; same classifier and folds as R16."""
import re,json
src=open('/home/user/an2/r16.py').read().split('# R16\n')[0].replace("n_jobs=1","n_jobs=4"); exec(src)
out={}
for k,r in R.items():
    s=store(k)
    if s in('tcga2','cptac','gumed') or k=='sinai, normal against OSCC': continue
    y,g=r['y'],r['g'].astype(str)
    if k.startswith('rahman'): g=S.numbering_blocks(r['id'],y).astype(str)
    X=np.array([REC[s][i]['mean_rgb'] for i in r['id']]); o={'mean color':[f(v) for v in cv(X,y,g,2)]}
    if 'sinai' in k:
        m=np.array([(REC[s][i]['width'],REC[s][i]['height'])==(2048,1536) for i in r['id']]); 
        if min((y[m]==0).sum(),y[m].sum())>=10: o['within 2048x1536: mean color']=[f(v) for v in cv(X[m],y[m],g[m],2)]; o['within 2048x1536: mean blue value alone, no fit']=f(auc(y[m],X[m][:,2])); o['within 2048x1536: sharpness alone, no fit']=f(auc(y[m],np.array([REC[s][i]['sharp'] for i in r['id'][m]])))
    out[k]=o; print(k,o,flush=True)
json.dump(out,open('/home/user/an2/r16c.json','w'),indent=1)
