"""rom.py <img 0/1> [set] : poses the rig one joint at a time, measures clipping against the rest contacts and cylinder strokes"""
import sys, os, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, bpy
from mechkit import *
import mechkit, mkblend as mb, mkclip
from tk_model import make
import tk_rig, tk_pose as tp
from mkanim import Clip
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
img = int(a[0]) if a else 0
which = a[1] if len(a) > 1 else 'all'
SETS = {
 'leg': [('rest', {})] + [(f'knee {k}', dict(pz=-z, py=.0)) for k, z in (('a', .4), ('b', .8), ('c', 1.2), ('d', 1.5))]
        + [(f'lean {d}', dict(Lf_pitch=-d, Rf_pitch=-d, Lf_z=.0, Rf_z=.0, pz=-.2)) for d in (-20, -10, 10, 20, 30)]
        + [(f'roll {d}', dict(Lf_hl=d, Rf_hl=d, pz=-.15, py=-.35)) for d in (10, 20, 30, 40)]
        + [('stride', dict(Lf_y=-1.1, Rf_y=1.1, Rf_hl=28, pz=-.28, pyaw=-7, w_yaw=12)), ('lift', dict(Lf_y=-.5, Lf_z=.9, Lf_pitch=10, Lf_tc=20, px=-.4, pz=-.1))],
 'arm': [('rest', {})] + [(f'el {e}', dict(La_el=e, Ra_el=e)) for e in (-15, 20, 40, 60, 75)] + [(f'sw {e}', dict(La_sw=e, Ra_sw=e)) for e in (-30, 20, 40, 60, 80)]
        + [(f'ab {e}', dict(La_ab=e, Ra_ab=e)) for e in (10, 20, 30, 45)] + [('tw+', dict(La_tw=60, Ra_tw=60)), ('tw-', dict(La_tw=-60, Ra_tw=-60)), ('wr+', dict(La_wr=40, Ra_wr=40)), ('wr-', dict(La_wr=-40, Ra_wr=-40))],
 'top': [('rest', {})] + [(f'w_pitch {e}', dict(w_pitch=e)) for e in (-12, 10, 20, 30)] + [(f'w_yaw {e}', dict(w_yaw=e)) for e in (-25, 25)] + [(f'w_roll {e}', dict(w_roll=e)) for e in (-10, 10)]
        + [(f'n_yaw {e}', dict(n_yaw=e)) for e in (-40, -25, 25, 40)] + [(f'n_pitch {e}', dict(n_pitch=e)) for e in (-25, -15, 15, 30)] + [(f'h_pitch {e}', dict(h_pitch=e)) for e in (-20, 20)]
        + [(f'h_yaw {e}', dict(h_yaw=e)) for e in (-25, 25)] + [('gun 50', dict(gun=50)), ('gun 97', dict(gun=97.4)), ('gun 97 rec', dict(gun=97.4, recoil=.55)), ('gun 110', dict(gun=110)), ('grip .5', dict(La_gr=.5, Ra_gr=.5)), ('grip 1', dict(La_gr=1, Ra_gr=1))],
}
mb.reset()
m = make('LOD1')
ob = tk_rig.make_armature()
objs = mb.build(m, pack_uv=False, armature=ob)
G = mkclip.Groups(m)
cy = tk_rig.cylinders()
own = {frozenset((q['barrel'], q['rod'])) for q in cy.values()}
sc = bpy.context.scene
T = sum((v for k, v in SETS.items() if which in ('all', k)), [])
c = Clip('rom', len(T) - 1)
for k in {k for _, d in T for k in d}:
    c[k] = [d.get(k, 0) for _, d in T]
act = tp.keys(ob, tp.Pose(c))
L0 = {k: float(np.linalg.norm(q['b'] - q['a'])) for k, q in cy.items()}
G.base = None
mkclip.report(G, ob, [], None)
tp.use(ob, act)
for f, (n, _) in enumerate(T):
    sc.frame_set(f)
    H, lo, _t = G.hits(ob)
    L = sorted(((v - G.base.get(k, 0), k) for k, v in H.items() if frozenset(k) not in own and v - G.base.get(k, 0) >= 3), reverse=True)
    pb = ob.pose.bones
    st = {k: round((pb[q['barrel']].head - pb[q['rod']].head).length / L0[k], 2) for k, q in cy.items()}
    print(f'[{n}] ' + ', '.join(f'{mkclip.short(a)}x{mkclip.short(b)}:{d}' for d, (a, b) in L[:12]) + '  | ' + ' '.join(f'{k}{v}' for k, v in st.items() if abs(v - 1) > .07 and not k.endswith('R')))
if img:
    mb.workbench()
    for f in range(len(T)):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        mb.sheet(os.path.join(W, f'rom_{f:02d}.png'), views=[(-35, 8), (90, 4)], size=(400, 440), target=(0, -.3, 5.2), scale=12.0, cols=2)
