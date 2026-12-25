# Synthetic data only. One country subsidises gas power; compare the true price effect with a neighbour comparison.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import grid2 as g
def nb(z): return sorted({b if a==z else a for a,b in g.L if z in (a,b)})
def job(a):
    w,z,s=a; p0=g.run(168,"coord",seed=s,wire=w)["price"].mean(1); p1=g.run(168,"coord",seed=s,wire=w,z=z)["price"].mean(1)
    d=p1-p0; n=nb(z); o=[i for i in range(g.N) if i!=z]
    return w,z,s,d[z],d[n].mean(),d[o].mean()
if __name__=="__main__":
    jobs=[(w,z,s) for w in (.1,.5,1,2,4) for z in (1,4,8) for s in (1,2,3,4)]
    with ProcessPoolExecutor(5) as ex: R=np.array(list(ex.map(job,jobs)))
    print("wire  true  neighbours  all_others  est_vs_neighbours  est_vs_all   (EUR/MWh, means over 3 countries x 4 weeks)")
    for w in (.1,.5,1,2,4):
        r=R[R[:,0]==w]; t,n,o=r[:,3].mean(),r[:,4].mean(),r[:,5].mean(); print(w,round(t,2),round(n,2),round(o,2),round(t-n,2),round(t-o,2),"| share found vs neighbours",round((t-n)/t,2))
    r=R[R[:,0]==1]; print("wire 1, by country:",[(int(z),round(r[r[:,1]==z,3].mean(),1),round(r[r[:,1]==z,4].mean(),1)) for z in (1,4,8)])
