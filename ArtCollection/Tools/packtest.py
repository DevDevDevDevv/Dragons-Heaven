import sys, os, importlib, time, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mechkit import *
import mechkit as mk, mkblend as mb
mb.reset()
MODS=('torso','head','arms','gun','lower')
def make():
    m = Model('Tollkeeper')
    for k in MODS: importlib.import_module('tk_' + k).build(m)
    return m
t=time.time(); m=make(); print('gen', round(time.time()-t,1),'s parts',len(m.parts),'charts',sum(len(g.charts) for _,g,_ in m.parts), 'tris', sum(m.tris().values()))
n0=[len(g.charts) for _,g,_ in m.parts]
for name,kw in (('LOD0',dict(seg=.70,res=1.3,bead=4,small=.055,ribs=False,feats=.07,tol=.0035)),('LOD1',dict(seg=.5,res=2.2,bead=2,small=.15,ribs=False,feats=.30,tol=.012)),('LOD2',dict(seg=.4,res=4,bead=1,small=.36,ribs=False,feats=.55,tol=.036,lo=4))):
    for k,v in kw.items(): setattr(mk.Q,k,v)
    t=time.time(); q=make(); n=[len(g.charts) for _,g,_ in q.parts]
    bad=[(i,a,b,m.parts[i][0]) for i,(a,b) in enumerate(zip(n0,n)) if a!=b]
    print(name, kw, 'tris', sum(q.tris().values()), 'parts',len(n),'chart mismatch', len(bad), bad[:6], round(time.time()-t,1),'s')
    print('    ', dict(sorted(q.tris().items(), key=lambda a:-a[1])[:12]))
for k,v in dict(seg=1.,res=1.,bead=8,small=0.,ribs=True,feats=0.).items(): setattr(mk.Q,k,v)
