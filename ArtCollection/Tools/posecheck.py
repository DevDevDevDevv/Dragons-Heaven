"""compares the numpy pose solver with Blender's evaluated control rig"""
import sys, os
W=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,W)
import bpy, numpy as np
import mkblend as mb, tk_rig, tk_pose as tp
from mkanim import Clip
T=[{},dict(pz=-.8,py=.2,ppitch=12,pyaw=10,proll=5,px=.2,w_yaw=15,w_pitch=10),dict(Lf_y=-1.1,Rf_y=1.,Rf_hl=28,pz=-.3,pyaw=-8,Lf_yaw=10,Lf_pitch=-8),dict(Lf_y=-.5,Lf_z=.9,Lf_pitch=20,Lf_tc=20,Rf_hl=10,pz=-.2,Lk_out=.5),
   dict(La_sw=50,La_el=40,La_ab=20,La_tw=20,La_wr=10,Ra_sw=-20,Ra_el=30,gun=97.4,recoil=.4,n_yaw=20,h_pitch=10,t1=20,sp=10,t_yaw=20,root_yaw=30,root_y=-2.,pz=-.1,skL=8)]
mb.reset(); ob=tk_rig.make_armature()
c=Clip('v',len(T)-1)
for k in {k for d in T for k in d}: c[k]=[d.get(k,0) for d in T]
p=tp.Pose(c); st=p.rams()
tp.use(ob,tp.keys(ob,p))
for f in range(len(T)):
    bpy.context.scene.frame_set(f)
    L=[]
    for b in ob.pose.bones:
        if not b.bone.use_deform: continue
        M=np.array(b.matrix@b.bone.matrix_local.inverted())
        if b.name not in p.D: L.append((9,b.name)); continue
        R,t=p.D[b.name][0][f],p.D[b.name][1][f]
        h=np.array(b.bone.head_local); q=np.array(b.bone.tail_local)
        e=max(np.linalg.norm(M[:3,:3]@h+M[:3,3]-(R@h+t)),np.linalg.norm(M[:3,:3]@q+M[:3,3]-(R@q+t)),np.abs(M[:3,:3]-R).max())
        L.append((round(float(e),4),b.name))
    L.sort(reverse=True); print('frame',f,'worst',L[:8])
