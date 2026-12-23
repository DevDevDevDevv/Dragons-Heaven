"""make_wear_art.py -- <all|missing|id,id,...>     the pictures of her clothes for the watch and the House of Cloth, cut out on nothing
into ArtCollection/UI/Watch/T_DH_Item_<garment>.png (256 px). It reads what dh_wear has built and painted and changes none of it. The ids are those of
clothing.json. Beside them T_DH_Item_Watch.png, the watch itself, when 'Watch' is asked for."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'dh_wear')]
import json, time
import bpy, numpy as np
from mathutils import Vector
import make_watch_art as wa
from wr_lib import open_her
import wr_split, wr_wear as W, wr_mesh as M

BOOK = json.load(open(os.path.join(HERE, '..', '..', 'Content', 'DragonsHeaven', 'Data', 'clothing.json'), encoding='utf8'))
_b = os.path.join(HERE, 'dh_wear', '_book.json')
if os.path.exists(_b):                                                  # what is being made and not in the game yet
    BOOK = json.load(open(_b, encoding='utf8'))
GAR = {g['id']: g for g in BOOK['garments']}
# seen from: turned, from above
VIEW = dict(Head=(-32, 10), Upper=(-20, 4), Lower=(-24, 4), Feet=(-52, 16), Hands=(-24, 6), Outer=(-22, 5), Neck=(-22, 14), Waist=(-24, 14), Face=(-34, 6), Back=(152, 8))

a = sys.argv[sys.argv.index('--') + 1:]
out = lambda n: os.path.join(wa.OUT, 'T_DH_Item_%s.png' % n)
ids = list(GAR) if a[0] == 'all' else [n for n in GAR if not os.path.exists(out(n))] if a[0] == 'missing' else a[0].split(',')
def side_by_side(m):
    """a pair for the hands hangs far apart on her: here both hang down, one beside the other"""
    n = len(m.data.vertices)
    V = np.empty(n * 3, np.float32)
    m.data.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    for s in (-1, 1):
        k = V[:, 0] * s > 0
        Q = V[k] - V[k].mean(0)
        d = np.linalg.eigh(Q.T @ Q)[1][:, 2]
        d *= np.sign(d[0] * s)                                           # from the elbow to the fingers
        R = np.array(Vector(d.tolist()).rotation_difference(Vector((0, 0, -1))).to_matrix())
        Q = Q @ R.T
        Q[:, 2] -= Q[:, 2].max()
        Q[:, 0] += s * (np.ptp(Q[:, 0]) * .5 + .012) - (Q[:, 0].max() + Q[:, 0].min()) / 2
        V[k] = Q
    m.data.vertices.foreach_set("co", V.ravel())
    m.data.update()


if 'Watch' in ids:
    ids.remove('Watch')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(wa.ART, 'Weapons', 'Blender', 'Gear01_Watch.blend'))
    bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = 'FIXED', 3
    wa.shot([o for o in wa.shown() if o.name.split('.')[0] != 'Backdrop'], out('Watch'), 256, -24, 42, spp=64, exposure=.45)
    if not ids:
        sys.exit()
rig, obs = open_her()
paint = bpy.data.materials['MI_Avocet_Cloth']                              # cloth and gear share one painting
paint.use_fake_user = True
names = wr_split.split(obs[:1])
o = obs[0]
sc = bpy.context.scene
sc.render.threads_mode, sc.render.threads = 'FIXED', 3                   # others work beside this
if o.data.shape_keys:
    o.shape_key_clear()
for q in list(bpy.context.scene.objects):
    if q.type == 'MESH':
        q.hide_render = True
for g in ids:
    t, d, made = time.time(), GAR[g], []
    if d.get('own'):
        made.append(M.pick(o, [n for n in names if M.last(n) in d['own']]))
        for i in range(len(made[-1].data.materials)):
            made[-1].data.materials[i] = paint
    if d.get('mesh'):
        n = os.path.basename(d['mesh']).split('.')[-1].replace('SK_Wear_', '')
        P = [p for p in W.build(n) if not p.region.endswith('Alt')]
        made.append(M.painted(P, n, d['tints'][0]))
    for m in made:
        for k in list(m.modifiers):
            m.modifiers.remove(k)
        m.hide_render = m.hide_viewport = False
        m.hide_set(False)
    if d["slot"] == "Hands" and made:
        side_by_side(made[0])
    if made and all(len(m.data.polygons) for m in made):
        wa.shot(made, out(g), 256, *VIEW[d.get('place') or d['slot']], spp=48, exposure=.45)
        print('WEAR', g, sum(len(m.data.polygons) for m in made), 'polygons, %.1f s' % (time.time() - t), flush=True)
    else:
        print('WEAR', g, 'NOTHING TO SEE', d.get('own'), d.get('mesh'), flush=True)
    for m in made:
        bpy.data.objects.remove(m)
