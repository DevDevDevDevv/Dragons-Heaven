import sys, os, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tk_common import *
import tk_lower as L
from mkanim import rx, ry, rz
from mathutils.bvhtree import BVHTree
ANK=J['ank']
def grid(s,u0,u1,nu=14,nv=72,h=0.):
    u=np.linspace(u0,u1,nu); v=np.linspace(0,1,nv)
    U,V=np.meshgrid(u,v,indexing='ij')
    P=s.P(U,V)+s.N(U,V)*h
    F=[(i*nv+j,i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j) for i in range(nu-1) for j in range(nv-1)]
    return P.reshape(-1,3),F,[(u[i],v[j]) for i in range(nu-1) for j in range(nv-1)]
def test(up,be,t,tag):
    A,FA_,uv=grid(up,.0,1.,36,110,-t-.018)
    B,F,uvb=grid(be,0,1,36,110,.012)
    T=BVHTree.FromPolygons(B.tolist(),F)
    r=[]
    for th,ro,ya in ((0,0,0),(10,0,0),(15,0,0),(20,0,0),(25,0,0),(30,0,0),(-10,0,0),(-20,0,0),(0,8,0),(0,-8,0),(0,0,12),(0,0,-12),(15,5,8),(15,-5,-8)):
        Rm=np.asarray(rx(th))@np.asarray(ry(ro))@np.asarray(rz(ya))
        Q=(A-ANK)@Rm.T+ANK
        ov=BVHTree.FromPolygons(Q.tolist(),FA_).overlap(T)
        vs=sorted({round(float(uv[i][1]),2) for i,j in ov})
        r.append(f'{th},{ro},{ya}:{len(ov)}' + (f'({vs[0]}-{vs[-1]})' if vs else ''))
    print('  ',tag,' '.join(r))
def flare(b,amt,u0):
    def h(u,v):
        k=np.clip((u-u0)/(1-u0),0,1); return amt*k*k*(3-2*k)
    return Offset(b,h)
def bell(G,rim,hem,v0,v1,gap,w):
    def h(u,v):
        k=np.clip(u/w,0,1); return -gap*(1-k*k*(3-2*k))
    return Offset(Sub(G,(rim,hem),(v0,v1)),h)
HEM=[.965,.990,.965,.790,.965,.990,.965]
GR=Loft([(1.26,-.30,2.36),(1.31,-.17,1.88),(1.35,-.02,1.50),(1.39,.05,1.22),(1.43,.10,.84),(1.46,.11,.52)],[(.42,.40,.48,.47),(.53,.49,.58,.57),(.65,.57,.71,.66),(.80,.70,.86,.78),(1.0,.84,1.06,.94),(1.16,.94,1.18,1.06)],[2.4,2.4,2.3,2.2,2.15,2.1],y=(0,1,0),phase=.25)
for dz in (-.03,0,.04):
  for am,gap,w in ((.10,.18,.95),(.12,.20,.95),(.15,.20,1.)):
    up=flare(Sub(GR,(0,[.615+dz,.605+dz,.585+dz,.565+dz,.585+dz,.605+dz,.615+dz]),([.155,.145],[.845,.855])),am,.66)
    be=bell(GR,[.55+dz,.54+dz,.52+dz,.50+dz,.52+dz,.54+dz,.55+dz],[.965,.990,.965,.800,.965,.990,.965],[.130,.105,.075],[.870,.895,.925],gap,w)
    test(up,be,.055,f'R dz{dz} flare{am} gap{gap} w{w}')
for am,gap,w in ((.09,.18,.95),(.10,.18,.95)):
    up=flare(Sub(L.GL,(0,[.565,.55,.525,.505,.525,.55,.565]),([.150,.142],[.850,.858])),am,.60)
    be=bell(L.GL,[.50,.48,.455,.435,.455,.48,.50],HEM,[.135,.105,.075],[.865,.895,.925],gap,w)
    test(up,be,.065,f'L flare{am} gap{gap} w{w}')
