# One-off: how often would the pass rule (profile beats all 3 simple rivals, 95% bootstrap interval above 0) fire?
import numpy as np
r=np.random.default_rng(0)
def trial(n,gap,sims=400,B=1000,k=6,tsd=.3):
    allw=one=0
    for _ in range(sims):
        base=r.normal(0,.35,n)                       # how easy the title is
        def sys(mu):
            m=mu+base+r.normal(0,tsd,n)              # method x title variation
            x=m[:,None]+r.normal(0,.7,(n,k))         # single picks
            return np.clip(np.round(x),0,2).mean(1)
        p=sys(.7+gap); idx=r.integers(0,n,(B,n)); w=[]
        for _ in range(3):
            d=p-sys(.7); w.append(np.percentile(d[idx].mean(1),2.5)>0)
        allw+=all(w); one+=w[0]
    return allw/sims,one/sims
for n in (10,15,20,25,35,48):
    print(n,'titles', {g:tuple(round(v,3) for v in trial(n,g)) for g in (0,.2,.3,.4,.5)})
