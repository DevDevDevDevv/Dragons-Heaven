import sys, os
W=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,W)
import bpy, numpy as np
import mkblend as mb, tk_rig, tk_pose as tp
from tk_model import make
from mkanim import Clip
T=[('rest',{}),('lean20',dict(Lf_pitch=-20,Rf_pitch=-20,pz=-.2)),('back20',dict(Lf_pitch=20,Rf_pitch=20,pz=-.1)),('roll30',dict(Lf_hl=30,Rf_hl=30,pz=-.15,py=-.35)),('crouch',dict(pz=-1.2,py=.1,ppitch=10,w_pitch=8,n_pitch=-8,Lf_hl=12,Rf_hl=12)),('elbow',dict(La_el=75,Ra_el=75))]
mb.reset(); m=make('LOD0'); ob=tk_rig.make_armature(); mb.build(m,pack_uv=False,armature=ob)
c=Clip('v',len(T)-1)
for k in {k for _,d in T for k in d}: c[k]=[d.get(k,0) for _,d in T]
tp.use(ob,tp.keys(ob,tp.Pose(c)))
mb.workbench()
for f,(n,_) in enumerate(T):
    bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
    if n!='elbow':
        mb.sheet(os.path.join(W,f'leg_{f}.png'),views=[(-38,8),(90,4),(150,14)],size=(440,470),target=(0,-.1,1.7),scale=5.2,cols=3)
    else:
        mb.sheet(os.path.join(W,f'leg_{f}.png'),views=[(-38,8),(90,4),(40,10)],size=(440,470),target=(1.4,-.3,5.6),scale=6.0,cols=3)
