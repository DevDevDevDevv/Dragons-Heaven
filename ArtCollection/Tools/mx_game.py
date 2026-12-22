"""mx_game.py -- <prefix> <workdir> : the crewed mechs as game assets. One FBX per detail level in Mecha/Exports, on the full rig plus marker
bones for everything that shoots or burns. The finished .blend and its textures are not touched.

A marker bone sits at the mouth of a tube or nozzle and points the way it blows. Its name says what it is: rkt_N, chin, jet_N, saw_N."""
import sys, os, time, pickle, importlib, math, json
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix, Vector
import mkblend as mb, mkvis, mkgame as mg
from kit import *
pre, wd = sys.argv[sys.argv.index('--') + 1:][:2]
MD, RG = importlib.import_module(pre + '_model'), importlib.import_module(pre + '_rig')
C = importlib.import_module(pre + '_common')
SHORT = MD.SHORT
OUT = os.path.join(os.path.dirname(W), getattr(MD, 'FOLDER', 'Mecha'), 'Exports')
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
say = lambda *q: print('GAME', round(time.time() - t0), *q, flush=True)
D = pickle.load(open(os.path.join(wd, 'layout.pkl'), 'rb'))


def courser():
    m = []
    D_ = unit(v3(.03, -1, .10))
    F = fr(v3(1.22, -.62, 6.66), Z, D_)
    for i in range(3):
        for j in range(2):
            m.append((f'rkt_{len(m) + 1}', xf(F, (-.175 + .175 * i, -.088 + .176 * j, .46)), D_, 'chest'))
    c = unit(v3(.03, -1, -.07))
    m.append(('chin', v3(-.36, -2.74, 5.10) + c * .84, c, 'chest'))
    for i, (q, b) in enumerate(((C.NR, 'pod_R'), (C.NL[0], 'pod_L'), (C.NL[1], 'pod_L'))):
        m.append((f'jet_{i + 1}', v3(*q['c']) + q['d'] * q['b'], q['d'], b))
    F = frame(C.sh(.98, -.36), C.SHD, C.KAX)
    for i, (s, S_) in enumerate(((1, 'L'), (-1, 'R'))):
        m.append((f'jet_{i + 4}', xf(F, (0, 0, .72)) * v3(s, 1, 1), C.SHD * v3(s, 1, 1), 'shin_' + S_))
    return m


def carillon():
    m = []
    n = unit(v3(-.46, -.89, 0))
    c = [(-2.50, .98, 5.40), (-2.60, .98, 5.90), (-2.70, .98, 6.80), (-2.82, 1.02, 7.80), (-2.88, 1.05, 8.36)]
    rr = [(.44, .27), (.62, .38), (.66, .40), (.60, .34), (.30, .17)]
    xx = np.cross(Z, n)
    L = Loft(c, rr, [2.4, 2.6, 2.7, 2.5, 2.2], x=xx if xx[0] > 0 else -xx, y=-n, phase=.25)
    for i in range(4):
        for j in range(2):
            F = L.frame(.335 + .130 * i, .5 + (j - .5) * .118, .10)
            m.append((f'rkt_{len(m) + 1}', F[:3, 3], F[:3, 2], 'chest'))
    # the great bells round its shins blow downwards
    for i, (s, S_) in enumerate(((1, 'L'), (-1, 'R'))):
        m.append((f'jet_{i + 1}', xf(C.LEG, (0, .10, .46)) * v3(s, 1, 1), v3(0, 0, -1), 'shin_' + S_))
    m += [('jet_3', v3(2.58, 3.10, 6.80), unit(v3(.06, .1, 1)), 'chest'), ('jet_4', v3(2.48, 2.84, 5.36), unit(v3(.4, .2, 1)), 'chest')]
    return m


def thresher():
    m = []
    for x in (-.125, .125):
        for z in (-.085, .165):
            m.append((f'rkt_{len(m) + 1}', C.J['mor'] + v3(x, -1.56, z + .07), unit(v3(0, -1, .06)), 'mortar_recoil'))
    d = unit(v3(.42, .62, 1))
    for i in range(5):                                            # mouths of the exhaust comb
        y, x = -.02 + .30 * i, 1.28 - .045 * i
        b = C.top(x, y, -.05)
        m.append((f'jet_{i + 1}', b + v3(.03, .02, .22) + d * (.78 + (.16, .30, .34, .24, .06)[i]), d, 'hull'))
    B = {o: g for o, g, b in MD.make('LOD2').parts if b == 'sickle'}
    P = np.concatenate([g.pos() for g in B.values()])
    tip = P[P[:, 2].argmin()]
    a = C.B2
    mid = (a + tip) / 2 + v3(0, -1.0, .35)                        # the blade bows forward
    for i, t in enumerate((.12, .34, .56, .78, 1.)):
        p = a * (1 - t) ** 2 + mid * 2 * t * (1 - t) + tip * t * t
        m.append((f'saw_{i + 1}', p, unit(tip - a), 'sickle'))
    return m


def theodolite():
    m = []
    for i, x in enumerate((.42, .74, 1.06)):
        d = unit(v3(.12 + .05 * i, .20, 1.))
        m.append((f'rkt_{i + 1}', v3(x, 2.80, 7.10) + d * 2.05, d, 'yaw'))
    d = unit(v3(-1, .1, .12))
    c = v3(-1.16, 2.0, 8.16)
    for i, y in enumerate((-.26, .02)):
        m.append((f'jet_{i + 1}', c + v3(-.76, y + .07, .82), d, 'yaw'))
    return m


def castellan():
    m = []
    F = frame(RG.POD + v3(0, .02, .30), unit(v3(0, -.62, .78)), X)
    for i in range(4):
        for j in range(2):
            m.append((f'rkt_{len(m) + 1}', xf(F, (-.345 + .23 * i, -.115 + .23 * j, .36)), F[:3, 2], 'pod'))
    for s, S_ in ((1, 'L'), (-1, 'R')):
        m.append((f'jet_{S_}', (RG.NOZ + RG.NOZD * .74) * v3(s, 1, 1), RG.NOZD * v3(s, 1, 1), 'nozzle_' + S_))
    for i, y in enumerate((-.105, .105)):
        m.append((f'agun_{i + 1}', C.FA(2.22, .66, y) * v3(-1, 1, 1), C.FD * v3(-1, 1, 1), 'arm_gun'))
    B = fr((2.36, .16, 9.42), v3(.0, 1, .0), v3(.62, -.28, 1))
    for i in range(2):
        for j in range(3):
            F = B @ T(-.10 + .20 * i, -.21 + .21 * j, .02) @ R('X', 14 * (j - 1))
            m.append((f'smoke_{i * 3 + j + 1}', xf(F, (0, 0, .30)) * v3(-1, 1, 1), F[:3, 2] * v3(-1, 1, 1), 'pauldron_R'))
    return m


EXTRA = dict(cs=courser, cr=carillon, ts=thresher, td=theodolite, ca=castellan).get(pre, list)()
# a weapon that is worn is part of the same mesh: its bones hang on the bone named here, it keeps its own textures, and what glows has a slot of its own
WORN = dict(ca=('cf', 'pelvis', ('Blade.Heat',))).get(pre)
BONES = list(RG.bones()) + [(n, np.asarray(p, float), np.asarray(p, float) + unit(np.asarray(d, float)) * .3, b) for n, p, d, b in EXTRA]
if WORN:
    MD2 = importlib.import_module(WORN[0] + '_model')
    D2 = pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(wd)), 'dh_' + WORN[0], 'layout.pkl'), 'rb'))
    BONES += [(n, h, t, WORN[1] if p == 'root' else p) for n, h, t, p in importlib.import_module(WORN[0] + '_rig').bones() if n != 'root']
have = {b[0] for b in BONES}
assert len(have) == len(BONES)
mb.reset()
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = .01
R_ = Matrix.Rotation(math.radians(90), 3, 'Z')
arm = bpy.data.armatures.new('Armature')
rig = bpy.data.objects.new('Armature', arm)
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for n, h, t, p in BONES:
    e = arm.edit_bones.new(n)
    e.head, e.tail = R_ @ Vector(h) * 100, R_ @ Vector(t) * 100
    e.align_roll(Vector((0, 0, 1)))
    e.use_connect = False
    if p:
        e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')

# what C++ wants to know and cannot read off the skeleton
u = lambda p: [round(float(q), 3) for q in (-p[1] * 100, -p[0] * 100, p[2] * 100)]    # Unreal: X ahead, Y to the right, Z up, in cm
json.dump(dict(cylinders=sorted(C.CYL), bones={n: dict(at=u(h), to=u(t), parent=p) for n, h, t, p in BONES}),
          open(os.path.join(OUT, f'SK_{SHORT}.json'), 'w'), indent=0)


def pieces(MD, D, lod, third, special):
    """one model as separate meshes without what can never be seen; the parts named in special wear the third material"""
    m = MD.make(lod)
    m.chart_k = D['chart_k']
    objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'], suffix='_' + lod)
    vis = mkvis.rigid_visibility(objs, m, rays=32, grow=1 if lod == 'LOD0' else 0)
    mats = [bpy.data.materials.get(f'MI_{MD.SHORT}_{q}') or bpy.data.materials.new(f'MI_{MD.SHORT}_{q}') for q in ('Armour', 'Machinery', third)]
    obs = []
    for n, ob in objs.items():
        ob.data.attributes.new('hidden', 'INT', 'FACE').data.foreach_set('value', (~vis[n]).astype(np.int32))
        mg.triangulate(ob)
        mg.delete_faces(ob, mg.face_attr(ob.data, 'hidden') == 1)
        if not len(ob.data.polygons):
            bpy.data.objects.remove(ob)
            continue
        mg.assign(ob, mats)
        if any(q in n for q in special):
            ob.data.polygons.foreach_set('material_index', np.full(len(ob.data.polygons), 2, np.int32))
        obs.append(ob)
    return obs


for i, lod in enumerate(('LOD0', 'LOD1', 'LOD2')):
    obs = pieces(MD, D, lod, 'Glass', ('Glass',))
    if WORN:
        more = pieces(MD2, D2, lod, 'Heat', WORN[2])
        for ob in more:
            if 'root' in ob.vertex_groups:
                ob.vertex_groups['root'].name = WORN[1]
        obs += more
    j = mg.join(obs, f'SK_{SHORT}')
    me = j.data
    a = me.attributes[mg.KEEP]
    cn = np.empty(len(me.loops) * 3, np.float32)
    a.data.foreach_get('vector', cn)
    me.transform(R_.to_4x4() @ Matrix.Scale(100, 4))
    a.data.foreach_set('vector', (cn.reshape(-1, 3) @ np.array(R_).T).astype(np.float32).ravel())
    mg.finish_normals(j)
    if mg.KEEP in me.attributes:
        me.attributes.remove(me.attributes[mg.KEEP])
    miss = {g.name for g in j.vertex_groups} - have
    assert not miss, miss
    j.parent = rig
    j.modifiers.new('Armature', 'ARMATURE').object = rig
    bpy.ops.object.select_all(action='DESELECT')
    j.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    f = os.path.join(OUT, f'SK_{SHORT}_{lod}.fbx')
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type='FACE',
                             use_tspace=True, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.)
    say(lod, len(me.polygons), 'tris', len(me.vertices), 'verts', round(os.path.getsize(f) / 1e6, 1), 'MB', [s.name for s in me.materials])
    bpy.data.objects.remove(j)
