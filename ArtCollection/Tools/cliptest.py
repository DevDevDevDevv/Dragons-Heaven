import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy
from tk_model import make
import mkclip
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, 'rigtest.blend'))
ob = bpy.data.objects['Tollkeeper_rig']
m = make('LOD1')
G = mkclip.Groups(m)
N = ['rest', 'arms forward', 'arms open', 'elbows', 'crouch', 'deep', 'gun', 'recoil', 'stride', 'step up', 'twist', 'bend']
mkclip.report(G, ob, range(len(N)), N, top=16)
