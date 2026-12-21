"""gclips.py "<short> <names,comma|all> [pictures 0/1] [columns] [lod]" : solve, check and picture a machine's clips.
With pictures 0 it needs no Blender: run it with any Python that has numpy."""
import sys, os, time, importlib, glob
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np
import rigkit as rk
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
if len(a) == 1:
    a = a[0].split()
OPT = dict(x.split('=', 1) for x in a if '=' in x)          # frames=27,30 views=90:0,150:10 target=1.4,-.2,1.8 scale=4.5 size=600x600 out=name
a = [x for x in a if '=' not in x]
short = a[0]
R = importlib.import_module(short + '_rig')
CL = importlib.import_module(short + '_clips')
CM = importlib.import_module(short + '_common')
names = list(CL.CLIPS) if len(a) < 2 or a[1] == 'all' else a[1].split(',')
pics = int(a[2]) if len(a) > 2 else 1
cols = int(a[3]) if len(a) > 3 else 6
lod = a[4] if len(a) > 4 else 'LOD2'
t = time.time()


clouds, m = rk.cloud_cache(short, lod)
if pics:
    import bpy, mkblend as mb
    mb.reset()
    if m is None:
        m = importlib.import_module(short + '_model').make(lod)
    ob = R.SKEL.armature(short)
    mb.build(m, pack_uv=False, armature=ob)
    mb.workbench()
    floor = rk.grid_floor()
    if 'show' in OPT or 'hide' in OPT:                      # show=Thigh_L,Shin_L  or  hide=Tasset,GunArm  (object name prefixes)
        sh_, hd_ = OPT.get('show', '').split(','), OPT.get('hide', '').split(',')
        for o in bpy.data.objects:
            if o.type == 'MESH' and o is not floor:
                o.hide_render = ('show' in OPT and not any(o.name.startswith(x) for x in sh_ if x)) or ('hide' in OPT and any(o.name.startswith(x) for x in hd_ if x))
print('setup', round(time.time() - t, 1), flush=True)
ALL = {}
for k in names:
    t = time.time()
    c = CL.CLIPS[k]()
    p = R.finish(c, clouds)
    msg = []
    for S, r in p.reach.items():
        if r.max() > .9985:
            msg.append(f'reach {S} {r.max():.3f} at f{int(r.argmax())}')
    z, who = rk.lowest(p, clouds)
    if z.min() < -.03 - getattr(CL, 'DIG', {}).get(c.name, 0.):
        msg.append(f'under ground {z.min():.2f} at f{int(z.argmin())} ({who[int(z.argmin())]})')
    if z.max() > .05 and not c.meta.get('air'):
        msg.append(f'off the ground {z.max():.2f} at f{int(z.argmax())}')
    # supports that are down must not slide
    tr = np.stack([0 * c.f, -c.meta.get('speed', 0.) * c.f / c.fps, 0 * c.f], 1)
    for S, (bone, P, ch) in R.CONTACT.items():
        down = (c[ch + '_z'] + c['root_z'] < 1e-4) & (R.planted(c, S) > .999)
        Q = rk.put(p.D[bone], P) + tr
        d = np.linalg.norm(np.diff(Q, axis=0), axis=1) * (down[1:] & down[:-1])
        if d.max() > .004:
            msg.append(f'slide {S} {d.max() * 1000:.0f} mm/frame at f{int(d.argmax())}')
        zz = Q[:, 2][down]
        if len(zz) and np.abs(zz).max() > .02:
            msg.append(f'contact {S} z {zz.min():.2f}..{zz.max():.2f}')
    for nm, (lo, hi) in rk.strokes(R.SKEL, p).items():
        ALL[nm] = (min(lo, ALL.get(nm, (9, 0))[0]), max(hi, ALL.get(nm, (9, 0))[1]))
        a_, b_ = CM.CYL[nm]['stroke']
        if lo < a_ - .003 or hi > b_ + .003:
            msg.append(f'stroke {nm} {lo:.3f}-{hi:.3f}')
    print(f'CLIP {c.name} {c.n}f' + (' loop' if c.loop else '') + ': ' + ('; '.join(msg) if msg else 'ok'), flush=True)
    if pics:
        act = rk.game_keys(ob, R.SKEL, p)
        rk.use(ob, act)
        fr = np.linspace(0, c.n, cols + (1 if c.loop else 0))[:cols].round().astype(int)
        if 'frames' in c.meta or c.name in getattr(CL, 'FRAMES', {}):
            fr = np.array(c.meta.get('frames', getattr(CL, 'FRAMES', {}).get(c.name)))
        V = c.meta.get('views', CM.CLIPVIEW['views'])
        if 'frames' in OPT:
            fr = np.array([int(x) for x in OPT['frames'].split(',')])
        if 'views' in OPT:
            V = [tuple(float(y) for y in x.split(':')) for x in OPT['views'].split(',')]
        fo = None
        if c.meta.get('follow', False):
            fo = lambda f: np.array([c['root_x'][int(f)], c['root_y'][int(f)], 0])
        sz = tuple(int(x) for x in OPT['size'].split('x')) if 'size' in OPT else c.meta.get('size', CM.CLIPVIEW['size'])
        tg = tuple(float(x) for x in OPT['target'].split(',')) if 'target' in OPT else c.meta.get('target', CM.CLIPVIEW['target'])
        sc_ = float(OPT['scale']) if 'scale' in OPT else c.meta.get('scale', CM.CLIPVIEW['scale'])
        rk.strip(os.path.join(W, (OPT.get('out') or f'clip_{short}_{k}') + '.png'), c, fr, V, size=sz, target=tg, scale=sc_, floor=floor, follow=fo)
        print('   frames', list(fr), 'time', round(time.time() - t, 1), flush=True)
print('STROKES measured over these clips:')
for nm in sorted(ALL):
    lo, hi = ALL[nm]
    a_, b_ = CM.CYL[nm]['stroke']
    print(f'   {nm:9s} {lo:.3f} - {hi:.3f}   table {a_} - {b_}' + ('   <-- outside' if lo < a_ - .003 or hi > b_ + .003 else ''))
