from scipy.stats import rankdata
def auc(y,z):
    r=rankdata(z); p=y==1; n1=p.sum(); n0=len(y)-n1
    return (r[p].sum()-n1*(n1+1)/2)/(n1*n0)
