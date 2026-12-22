import pickle,json,numpy as np
R=pickle.load(open('/home/user/an/base.pkl','rb')); r=R['T sinai normal and benign lesions against OSCC']; z,kd,ids=r['full'],r['kind'],r['id']; rec={x['name']:x for x in json.load(open('/home/user/work/oral/portability/out/store_sinai_dense/index.json'))}
pool=np.flatnonzero(kd=='normal'); rng=np.random.default_rng(0); c=np.zeros(len(z)); n=np.zeros(len(z))
for _ in range(1000):
    a=rng.choice(pool,10,replace=False); t=z[a].mean()+1.2816*z[a].std(ddof=1); m=np.ones(len(z),bool); m[a]=False; c+=m&(z>t); n+=m
out=[]
for k in('normal','oral squamous cell carcinoma','ameloblastoma (plexiform)','pleomorphic adenoma','odontogenic keratocyst'):
    i=np.flatnonzero(kd==k); i=i[np.argsort(z[i],kind='stable')]; out.append((k,'median',i[(len(i)-1)//2]))
    if 'carcinoma' in k: low=('oral squamous cell carcinoma','lowest',i[0])
out.append(low); url={f"{x['folder']}/{x['name']}":x for x in json.load(open('/home/user/work/oral/portability/lists/mendeley_y9cjhmf8rz_files.json'))}
o=[dict(cls=k,rule=w,name=str(ids[i]),percentile=round(100*float((z<z[i]).mean()+.5*(z==z[i]).mean())),called=round(float(c[i]/n[i]),3),um=rec[ids[i]]['um'],size=[rec[ids[i]]['width'],rec[ids[i]]['height']],url=url[str(ids[i])]['url'],sha256=url[str(ids[i])]['sha256'],bytes=url[str(ids[i])]['size']) for k,w,i in out]
json.dump(o,open('/home/user/an2/f1.json','w'),indent=1)
for x in o: print({k:v for k,v in x.items() if k not in('sha256',)})
