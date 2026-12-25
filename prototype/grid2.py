# Prototype market model. Every number in it is invented.
import numpy as np, time, sys
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
rng=np.random.default_rng(1); N=28
size=np.sort(rng.lognormal(2.3,0.8,N))[::-1]                      # mean load, GW
L=sorted({tuple(sorted((i,(i+1)%N))) for i in range(N)}|{tuple(sorted(rng.choice(N,2,replace=False).tolist())) for _ in range(30)})
def series(T):
    h=np.arange(T)%24; load=np.array([s*(1+.15*np.sin((h-9)/24*2*np.pi)+.13*np.exp(-((h-19)/2.)**2)) for s in size])
    solar=np.maximum(0,np.sin((h-6)/12*np.pi))*(np.arange(T)>=0)*rng.uniform(.4,.8,(N,1))
    w=np.zeros((N,T)); c=rng.normal(size=T); x=0
    e=np.zeros(N)
    for t in range(T):
        x=.98*x+.2*c[t]; e=.95*e+.31*rng.normal(size=N); w[:,t]=1/(1+np.exp(-(x+.7*e-.9)))
    return load,solar,w
def run(T,mode,sig=None,seed=1,evshare=.12,z=None,cut=.4,wire=1.0):
    global rng; rng=np.random.default_rng(seed); load,sol,wind=series(T); K=len(L); D=T//24
    names=["wind","solar","nuc","coal","gas","shed","ch","dis","soc","ev"]; n=len(names)*N*T+2*K*T
    ix=lambda k,i:(names.index(k)*N+i)*T+np.arange(T); fx=lambda k,d:len(names)*N*T+(2*k+d)*T+np.arange(T)
    c=np.zeros(n); ub=np.full(n,np.inf); lb=np.zeros(n); R=[];C=[];V=[]; nb=N*T
    for i,s in enumerate(size):
        r=i*T+np.arange(T)
        ub[ix("wind",i)]=.9*s*wind[i]; ub[ix("solar",i)]=1.2*s*sol[i]
        for k,cap,mc in (("nuc",.2,10),("coal",.35,75),("gas",.8,95)):
            ub[ix(k,i)]=cap*s; c[ix(k,i)]=mc*(1+.15*np.sin(i))      # cost differs by country
        c[ix("gas",i)]+=np.linspace(0,1e-3,T); c[ix("shed",i)]=3000; c[ix("ch",i)]=c[ix("dis",i)]=.5
        if i==z: c[ix("gas",i)]*=1-cut
        ub[ix("ch",i)]=ub[ix("dis",i)]=.08*s; ub[ix("soc",i)]=.24*s
        for k,sg in (("wind",1),("solar",1),("nuc",1),("coal",1),("gas",1),("shed",1),("dis",1),("ch",-1),("ev",-1)): R.append(r);C.append(ix(k,i));V.append(np.full(T,float(sg)))
        q=nb+i*T+np.arange(T)
        for col,v in ((ix("soc",i),1.),(np.roll(ix("soc",i),1),-1.),(ix("ch",i),-.95),(ix("dis",i),1/.95)): R.append(q);C.append(col);V.append(np.full(T,v))
    for k,(a,b) in enumerate(L):
        cap=wire*(.12*min(size[a],size[b])+.3)
        for d,(u,v) in enumerate(((a,b),(b,a))):
            ub[fx(k,d)]=cap; c[fx(k,d)]=.1
            for z,sg in ((u,-1.),(v,1.)): R.append(z*T+np.arange(T));C.append(fx(k,d));V.append(np.full(T,sg))
    day=evshare*size*24; h=np.arange(T)%24; m=2*nb; beq=np.concatenate([load.ravel(),np.zeros(nb)])
    evcap=day/6
    if mode=="coord":
        rr=[]
        for i in range(N):
            ub[ix("ev",i)]=evcap[i]
            for d in range(D): R.append(np.full(24,m));C.append(ix("ev",i)[d*24:(d+1)*24]);V.append(np.ones(24)); rr.append(day[i]); m+=1
        beq=np.concatenate([beq,rr])
    else:
        for i in range(N):
            p=np.zeros(T)
            if mode=="evening": p[(h>=17)&(h<23)]=evcap[i]
            if mode=="signal":
                for d in range(D): p[d*24+np.argsort(sig[i,d*24:(d+1)*24],kind="stable")[:6]]=evcap[i]
            lb[ix("ev",i)]=ub[ix("ev",i)]=p
    A=coo_matrix((np.concatenate(V),(np.concatenate(R),np.concatenate(C))),shape=(m,n)).tocsr()
    t=time.time(); r=linprog(c,A_eq=A,b_eq=beq,bounds=np.column_stack([lb,ub]),method="highs-ipm" if T>400 else "highs"); dt=time.time()-t
    if r.status!=0: return dict(status=r.message,sec=dt,n=n)
    x=r.x; ev=np.array([x[ix("ev",i)] for i in range(N)]); price=r.eqlin.marginals[:nb].reshape(N,T); g=lambda k:sum(x[ix(k,i)].sum() for i in range(N))
    assert np.abs(A@x-beq).max()<1e-5
    return dict(n=n,sec=round(dt,1),cost=r.fun/1e3,peak=(load+ev).sum(0).max(),price=price,ev=ev.sum(0),load=load.sum(0),shed=g("shed"),fossil=g("coal")+g("gas"),evtot=ev.sum())
if __name__=="__main__":
    if sys.argv[1]=="scale":
        r=run(int(sys.argv[2]),"coord"); print(sys.argv[2],"hours",r["n"],"variables",r["sec"],"s",r.get("status","optimal"),flush=True)
    else:
        for seed in (1,2,3,4,5):
            a=run(168,"evening",seed=seed); b=run(168,"signal",sig=a["price"],seed=seed); c=run(168,"coord",seed=seed)
            for nm,z in (("evening",a),("same signal",b),("coordinated",c)): print(seed,nm,"peak GW",round(z["peak"]),"cost M",round(z["cost"],1),"fossil",round(z["fossil"]),"shed",round(z["shed"],1),"ev",round(z["evtot"]),z["sec"],"s")
