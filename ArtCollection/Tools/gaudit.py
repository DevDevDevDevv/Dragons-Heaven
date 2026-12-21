"""gaudit.py "<short> [step] [lod] [names]" (needs Blender for its BVH): does any hydraulic cylinder run through another part
of the machine in any clip? For every cylinder and every step-th frame, points along its axis are measured against the
surfaces of every other rigid part; a surface nearer than the barrel's (or rod's) radius cuts into it."""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np
import rigkit as rk
from mathutils.bvhtree import BVHTree
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
short = a[0]
step = int(a[1]) if len(a) > 1 else 3
lod = a[2] if len(a) > 2 else 'LOD1'
only = a[3].split(',') if len(a) > 3 and a[3] != 'all' else None
pics = int(a[4]) if len(a) > 4 else 0           # picture the worst N cuts, two views each
R = importlib.import_module(short + '_rig')
CL = importlib.import_module(short + '_clips')
CM = importlib.import_module(short + '_common')
t0 = time.time()
m = importlib.import_module(short + '_model').make(lod)
G = {}
for o, g, b in m.parts:
    if isinstance(b, str) and g.nv:
        V, F = G.setdefault(b, ([], []))
        k = sum(len(v) for v in V)
        V.append(g.pos())
        F.extend([[i + k for i in f] for f in g.F])
TREE, BS, CLD = {}, {}, {}
for b, (V, F) in G.items():
    P = np.concatenate(V)
    CLD[b] = P
    TREE[b] = BVHTree.FromPolygons([tuple(p) for p in P], F)
    BS[b] = (P.mean(0), float(np.linalg.norm(P - P.mean(0), axis=1).max()))
print('AUDIT setup', round(time.time() - t0, 1), 's', len(TREE), 'parts', flush=True)


def barrel_end(q):
    L, r = float(np.linalg.norm(q['b'] - q['a'])), q['r']
    k0, k1 = q['stroke']
    a0 = r * .95 * .75
    lo = a0 + r * .30 + (1 - k0) * L
    need = lo + (k1 - 1) * L + r * .75
    top = k0 * L - r * .85 * 1.15 - r * .25
    return min(max(L * q.get('barrel', .56), need), top)


worst = {}
for cn, fn in CL.CLIPS.items():
    c = fn()
    p = R.finish(c, rk.cloud_cache(short)[0])
    fr = np.arange(0, c.n + 1, step)
    for nm, q in CM.CYL.items():
        if only and nm not in only:
            continue
        Ra, ta = p.D[q['pa']]; Rb, tb = p.D[q['pb']]
        A = np.einsum('nij,j->ni', Ra[fr], q['a']) + ta[fr]
        B = np.einsum('nij,j->ni', Rb[fr], q['b']) + tb[fr]
        r = q['r']
        b1 = barrel_end(q)
        for bone, tree in TREE.items():
            if bone in (f'hyd_{nm}_a', f'hyd_{nm}_b') or bone not in p.D:
                continue
            Rw, tw = p.D[bone]
            c0, r0 = BS[bone]
            for i, f in enumerate(fr):
                d = B[i] - A[i]
                L = float(np.linalg.norm(d)); u = d / L
                cw = Rw[f] @ c0 + tw[f]
                s = min(max(float((cw - A[i]) @ u), 0), L)
                if np.linalg.norm(cw - A[i] - u * s) > r0 + r * 1.3:
                    continue
                ss = np.arange(r * 2.4, L - r * 2.4, r * .7)
                # the eyes at both ends count too, against every part but the one that carries them
                ss = np.concatenate([[0.] if bone != q['pa'] else [], ss, [L] if bone != q['pb'] else []])
                X = (A[i] + np.outer(ss, u) - tw[f]) @ Rw[f]             # into the part's rest space
                for s_, x in zip(ss, X):
                    rad = r * 1.15 if s_ in (0., L) else r * 1.0 if s_ < b1 else r * .52
                    hit = tree.find_nearest(Vector(x), rad)
                    if hit[0] is not None:
                        pen = rad - hit[3]
                        if pen > .015:
                            key = (nm, bone)
                            if key not in worst or pen > worst[key][0]:
                                worst[key] = (pen, cn, int(f), 'eye' if s_ in (0., L) else 'barrel' if s_ < b1 else 'rod', s_ / L, A[i] + u * s_, u, tuple(hit[0]))
print(f'AUDIT {short} {lod}: cylinders against every other part, every {step}th frame of {len(CL.CLIPS)} clips, {round(time.time() - t0, 1)} s')
if not worst:
    print('   nothing cuts into a cylinder')
order = sorted(worst.items(), key=lambda t: -t[1][0])
for (nm, bone), (pen, cn, f, part, s, X_, u_, at) in order:
    print(f'   {nm:8s} {part:6s} cut by {bone:14s} {pen * 100:5.1f} cm deep at {s:.2f} of its length, worst in {cn} f{f}; the part is touched at rest point ({at[0]:.2f}, {at[1]:.2f}, {at[2]:.2f})')

if pics and order:
    import bpy, math, mkblend as mb
    mb.reset()
    ob = R.SKEL.armature(short)
    mb.build(m, pack_uv=False, armature=ob)
    mb.workbench()
    bpy.context.scene.render.fps = 30
    rows, last = [], None
    for k, ((nm, bone), (pen, cn, f, part, s, X_, u_)) in enumerate(order[:pics]):
        if cn != last:
            c = CL.CLIPS[cn]()
            p = R.finish(c, rk.cloud_cache(short)[0])
            rk.use(ob, rk.game_keys(ob, R.SKEL, p))
            last = cn
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        v1 = np.cross(u_, (0, 0, 1.)); v1 /= np.linalg.norm(v1)
        v2 = np.cross(u_, v1)
        if v2[2] < 0:
            v2 = -v2
        views = []
        for d in (v1, -v1, v2 * .8 + v1 * .6):
            d = d / np.linalg.norm(d)
            views.append((math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.asin(d[2]))))
        tmp = os.path.join(W, f'audit_{short}_tmp.png')
        mb.sheet(tmp, views, size=(520, 520), target=tuple(X_), scale=2.6, cols=3)
        rows.append(mb.read_img(tmp))
        print(f'   picture row {k % 6 + 1} of sheet {k // 6 + 1}: {nm} {part} cut by {bone} in {cn} f{f}')
        if len(rows) == 6 or k == min(pics, len(order)) - 1:
            mb.write_img(os.path.join(W, f'audit_{short}_{k // 6 + 1}.png'), np.concatenate(rows[::-1], 0))
            rows = []
