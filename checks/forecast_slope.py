import sys,numpy as np
from mot import data,human
from mot.human import *
d=data.load(); g=d.games; day=d.tday[g.t]; cut=data.day(2023,7); base=day<cut
def slope(p,k,n):
    p=np.clip(p,1e-9,1-1e-9); x=np.log(p/(1-p)); b=.5
    for _ in range(40):
        q=1/(1+np.exp(-b*x)); b+=((k-n*q)*x).sum()/(n*q*(1-q)*x*x).sum()
    return b
rng=np.random.default_rng(5)
recent=base&(day>=data.day(2022,7))
hs=(rng.random(len(d.sets.p))<.10)[g.set]&recent
ht=(rng.random(len(d.tday))<.10)[g.t]&recent
fut=(day>=cut)&(day<data.day(2023,10))
for name,test,train in (('random sets',hs,base&~hs),('random tournaments',ht,base&~ht),('next three months',fut,base)):
    cnt=np.bincount(g.p[train],minlength=d.nplayers)+np.bincount(g.q[train],minlength=d.nplayers)
    for fn,f in (('H1',human.H1),('H3',human.H3)):
        h=Human(d,train,f,None).fit(np.random.default_rng(1))
        r=h.predict(test,cut,np.random.default_rng(2)); a=np.minimum(cnt[r.p],cnt[r.q])
        # score by whether the pair had met before in training
        key=lambda p,q:np.minimum(p,q)*d.nplayers+np.maximum(p,q)
        met=np.isin(key(r.p,r.q),key(g.p[train],g.q[train]))
        out=[]
        for m in (a>=100,(a>=100)&met,(a>=100)&~met,(a>=100)&~d.tonline[r.t]): out.append(f'{slope(r.prob[m],r.k[m],r.n[m]):.3f} (n={int(r.n[m].sum())})')
        print(f'{name:20s} {fn} all {out[0]} | met before {out[1]} | never met {out[2]} | offline {out[3]}',flush=True)
