"""runclips.py "<names,comma> <pictures 0/1> [frames]" : build, finish, check and picture clips"""
import sys, os, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, tk_rig, tk_pose as tp, tk_anim as ta, tk_yield as ty
import tk_clips
from tk_model import make
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
names = list(tk_clips.CLIPS) if not a or a[0] == 'all' else a[0].split(',')
pics = int(a[1]) if len(a) > 1 else 1
cols = int(a[2]) if len(a) > 2 else 8
t = time.time()
Y = ty.Yield('LOD1')
mb.reset()
if pics:
    m = make('LOD1')
    ob = tk_rig.make_armature()
    mb.build(m, pack_uv=False, armature=ob)
    mb.workbench()
    floor = ta.grid_floor()
print('setup', round(time.time() - t, 1))
for k in names:
    t = time.time()
    c = tk_clips.CLIPS[k]()
    p = ta.finish(c, Y)
    ta.verify(c, p, Y)
    for q in 'LR':
        L_ = c.meta.get(f'need_sk{q}')
        if L_ and max(L_) > 9:
            print(f'   hip shell {q} need', L_)
    if pics:
        tp.use(ob, tp.keys(ob, p))
        fr = np.linspace(0, c.n, cols + (1 if c.loop else 0))[:cols].round().astype(int)
        if 'frames' in c.meta:
            fr = np.array(c.meta['frames'])
        V = c.meta.get('views', [(-40, 10), (90, 3)])
        fo = None
        if c.meta.get('follow', False):
            fo = lambda f: np.array([c['root_x'][int(f)], c['root_y'][int(f)], 0])
        ta.strip(os.path.join(W, f'clip_{k}.png'), c, fr, V, size=c.meta.get('size', (235, 290)), target=c.meta.get('target', (0, -.2, 4.9)), scale=c.meta.get('scale', 11.6), floor=floor, follow=fo)
    print('   time', round(time.time() - t, 1))
