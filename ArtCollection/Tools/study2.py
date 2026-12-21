"""ankle clearance: where the upper greave cuts the bell, by direction, over lean / roll / yaw"""
import sys, os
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
for nm,up,be,t in (('L',L.UPPER_L,L.BELL_L,.085),('R',L.UPPER_R,L.BELL_R,.075)):
    A,FA_,uv=grid(up,.0,1.,40,120,-t)
    A2,_,_=grid(up,.0,1.,40,120,0)
    B,F,uvb=grid(be,0,1,40,120,.012)
    T=BVHTree.FromPolygons(B.tolist(),F)
    for th,ro,ya in ((0,0,0),(5,0,0),(10,0,0),(15,0,0),(20,0,0),(25,0,0),(30,0,0),(35,0,0),(-10,0,0),(-20,0,0),(0,8,0),(0,-8,0),(0,0,12),(0,0,-12)):
        Rm=np.asarray(rx(th))@np.asarray(ry(ro))@np.asarray(rz(ya))
        out=[]
        for Z_ in (A,A2):
            Q=(Z_-ANK)@Rm.T+ANK
            ov=BVHTree.FromPolygons(Q.tolist(),FA_).overlap(T)
            vs=sorted({round(float(uv[i][1]),2) for i,j in ov}); us=[uv[i][0] for i,j in ov]; ub=[uvb[j][0] for i,j in ov]
            # group v into ranges
            rg=[]
            for v in vs:
                if rg and v-rg[-1][1]<.03: rg[-1][1]=v
                else: rg.append([v,v])
            out.append((len(ov),[tuple(r) for r in rg],(round(float(min(us)),2),round(float(max(us)),2)) if us else '',(round(float(min(ub)),2),round(float(max(ub)),2)) if ub else ''))
        print('  ',nm,(th,ro,ya),'inner skin',out[0],'| outer skin',out[1])
