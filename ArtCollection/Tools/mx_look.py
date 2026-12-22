"""mx_look.py -- <prefix> <workdir> <out.png> <w> <h> <spp> <az,el,tx,ty,tz,scale[;...]> [pose] [bg] : textured studio pictures of a mech in any
pose of its rig, straight from the painted maps (the last picture ends up at the bottom)"""
import sys, os, importlib, pickle, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, tk_look as tl, mechpose as mp, mx_mat as mm
a = sys.argv[sys.argv.index('--') + 1:]
pre, wd, out, w, h, spp, views = a[:7]
pose = a[7] if len(a) > 7 else 'rest'
MD, RG, C = (importlib.import_module(pre + s) for s in ('_model', '_rig', '_common'))
mb.reset()
m = MD.make()
D = pickle.load(open(os.path.join(wd, 'layout.pkl'), 'rb'))
m.chart_k = D['chart_k']
# object-space normals are baked in the boarding pose, so the parts that move between the two poses need them turned back: done per object below
Wm = mp.apply(m, RG.bones(), C.CYL, RG.POSES[pose], getattr(RG, 'IK', ()))
objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'])
td = os.path.join(wd, 'tex')
for k in 'AB':
    for s in ('base', 'orm', 'objn', 'emit'):
        q = os.path.join(td, f'XX_{k}_{s}.png')
        if os.path.exists(q):
            os.remove(q)
        os.link(os.path.join(td, f'{k}_{s}.png'), q)
ms = tl.apply(objs.values(), td, pre='XX')
if pose != 'board':                                             # moved parts: fall back on their own shading normals
    B = mp.world(RG.bones(), RG.POSES['board'])
    B.update(mp.aim(mp.solve(B, RG.bones(), getattr(RG, 'IK', ())), C.CYL))
    bone = {}
    for o, g, b in m.parts:
        bone.setdefault(o, b if isinstance(b, str) else 'root')
    flat = []
    for mt in ms:
        f = mt.copy()
        n = next(x for x in f.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Normal']
        for l in list(n.links):
            f.node_tree.links.remove(l)
        flat.append(f)
    for o, ob in objs.items():
        if not np.allclose(B[bone[o]][:3, :3], Wm[bone[o]][:3, :3], atol=1e-3):
            for i, f in enumerate(flat):
                ob.data.materials[i] = f
for n, ob in objs.items():
    if 'Glass' in n:
        ob.data.materials.clear()
        ob.data.materials.append(mm.glass('glass'))
        ob.data.polygons.foreach_set('material_index', np.zeros(len(ob.data.polygons), np.int32))
for ob in objs.values():
    ob.location.z += getattr(RG, 'LIFT', 0.)                  # a gun has no feet: stand it clear of the floor
tl.studio('hero')
tl.cycles(int(spp))
print(mm.gpu())
ims = []
hero = ','.join(str(q) for q in getattr(RG, 'CAMERA', (-34, 6, 0, -.9, 4.9, 12.4)))
for v in views.replace('hero', hero).split(';'):
    az, el, x, y, z, s = map(float, v.split(','))
    tl.camera(az, el, (x, y, z), s)
    tl.shot(out + '.t.png', int(w), int(h))
    ims.append(mb.read_img(out + '.t.png'))
os.remove(out + '.t.png')
mb.write_img(out, np.concatenate(ims[::-1], 0))
