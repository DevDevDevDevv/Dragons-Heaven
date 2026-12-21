"""mkpack.py [out root] [LOD0,LOD1,LOD2] [extras 0/1] : the game asset.
Triangulated detail levels with baked tangent normal maps and their own texture sizes, one game skeleton, every clip baked
-> /Blender, textures -> /Textures, clip list with gameplay events -> /Animations; extras: master file and animator's rig"""
import sys, os, time, pickle, shutil, json
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mechkit import *
import mkblend as mb, mkvis, mkgame as mg, tk_look as tl, tk_rig, tk_pose as tp, tk_anim as ta, tk_yield as ty, tk_clips
from tk_model import make
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = a[0] if a and a[0] != '-' else r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection'
LODS = a[1].split(',') if len(a) > 1 else ['LOD0', 'LOD1', 'LOD2']
EXTRAS = int(a[2]) if len(a) > 2 else 1
NAME, SHORT = 'Mech01_Tollkeeper', 'Tollkeeper'
SRC = os.path.join(W, 'tex')
TEX = os.path.join(ROOT, 'Mecha', 'Textures')
DIV = {'LOD0': 1, 'LOD1': 2, 'LOD2': 4}
t0 = time.time()
say = lambda *q: print('PACK', round(time.time() - t0), *q, flush=True)
for d in ('Blender', 'Textures', 'Animations', 'Rigs', 'Exports'):
    os.makedirs(os.path.join(ROOT, 'Mecha', d), exist_ok=True)


def tex_set(lod, full):
    """file names of one level's texture set, made from the painted masters"""
    size = full // DIV[lod]
    pre = NAME + ('' if lod == 'LOD0' else '_' + lod)
    T = {k: {q: os.path.join(TEX, f'{pre}_{k}_{q}.png') for q in ('BaseColor', 'ORM', 'Normal')} for k in 'AB'}
    T['B']['Emissive'] = os.path.join(TEX, f'{pre}_B_Emissive.png')
    for k in 'AB':
        mg.reduce(os.path.join(SRC, f'TK_{k}_base.png'), T[k]['BaseColor'], size, True)
        mg.reduce(os.path.join(SRC, f'TK_{k}_orm.png'), T[k]['ORM'], size, False)
    tmp = os.path.join(W, 'emit_full.png')
    mg.emissive(os.path.join(SRC, 'TK_B_base.png'), os.path.join(SRC, 'TK_B_emit.png'), tmp)
    mg.reduce(tmp, T['B']['Emissive'], size, True)
    return T, size


def level(lod, D, full):
    sc = bpy.context.scene
    coll = bpy.data.collections.new(f'{SHORT}_{lod}')
    sc.collection.children.link(coll)
    T, size = tex_set(lod, full)
    m = make(lod)
    m.chart_k = D['chart_k']
    objs = mb.build(m, coll=coll, tex=4096, pad_px=4, layout=D['layout'], suffix='_' + lod)
    vis = mkvis.rigid_visibility(objs, m, rays=40, grow=1 if lod == 'LOD0' else 0)
    for n, ob in objs.items():
        ob.data.attributes.new('hidden', 'INT', 'FACE').data.foreach_set('value', (~vis[n]).astype(np.int32))
        mg.triangulate(ob)
    obs = list(objs.values())
    mg.bake_normals(obs, {k: os.path.join(SRC, f'TK_{k}_objn.png') for k in 'AB'}, {k: T[k]['Normal'] for k in 'AB'}, size, spp=4 * DIV[lod] ** 2)
    sfx = '' if lod == 'LOD0' else '_' + lod
    mats = [mg.game_material(f'{SHORT}_Paint{sfx}', T['A']), mg.game_material(f'{SHORT}_Machinery{sfx}', T['B'])]
    for ob in obs:
        mg.delete_faces(ob, mg.face_attr(ob.data, 'hidden') == 1)
        mg.assign(ob, mats)
    if lod != 'LOD0':                      # far levels are one mesh: two draw calls for the whole machine
        obs = [mg.join(obs, f'{SHORT}_{lod}')]
        assert len(coll.objects) == 1, ('join left', len(coll.objects))
    for ob in obs:
        mg.finish_normals(ob)
    tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    say(lod, tris, 'tris in', len(obs), 'objects, textures', size)
    return coll, obs, tris


def events(c, p, Y):
    """frames a game wants to know about: footfalls, shots, impacts"""
    ev = {}
    for S in 'LR':
        z = ta.low(p, Y, ta.FEET[S])
        prev = np.roll(z[:-1], 1) if c.loop else np.concatenate([[z[0]], z[:-2]])
        f = np.nonzero((z[:-1] <= .012) & (prev > .012))[0]
        if len(f):
            ev['foot_' + S] = [int(q) for q in f]
    for k, nm in (('shots', 'autogun_shot'), ('hit', 'ram_impact'), ('fire', 'cannon_fire')):
        if k in c.meta:
            v = c.meta[k]
            ev[nm] = [int(q) for q in (v if isinstance(v, (list, tuple)) else [v])]
    return ev


def check_keys(rig, act, p):
    """the baked keys must put every bone where the solver had it"""
    tp.use(rig, act)
    worst = 0.
    for f in sorted({0, p.c.n // 3, (2 * p.c.n) // 3, p.c.n}):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for pb in rig.pose.bones:
            R, t = p.D[pb.name][0][f], p.D[pb.name][1][f]
            M = np.array(pb.matrix)
            e = float(np.linalg.norm(M[:3, 3] - (R @ tp.HEAD[pb.name] + t)))
            e = max(e, float(np.abs(R @ np.array(pb.bone.matrix_local.to_3x3()) - M[:3, :3]).max()))
            worst = max(worst, e)
    return worst


def view_setup(L):
    for lod, (coll, obs, tris) in L.items():
        if lod != LODS[0]:
            coll.hide_viewport = True
            coll.hide_render = True
    for scr in bpy.data.screens:
        for ar in scr.areas:
            for sp in ar.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL'


mb.reset()
sc = bpy.context.scene
full = bpy.data.images.load(os.path.join(SRC, 'TK_A_base.png')).size[0]
D = pickle.load(open(os.path.join(W, 'layout.pkl'), 'rb'))
L = {lod: level(lod, D, full) for lod in LODS}
rig = tk_rig.make_armature(SHORT, controls=False)
for coll, obs, tris in L.values():
    for o in obs:
        md = o.modifiers.new('Armature', 'ARMATURE')
        md.object = rig
        o.parent = rig
say('skeleton', len(rig.data.bones), 'bones')
Y = ty.Yield('LOD1')
ad = rig.animation_data_create()
solved = []
for k, fn in tk_clips.CLIPS.items():
    c = fn()
    solved.append((c, ta.finish(c, Y)))
loc = set().union(*(tp.moved_bones(p) for c, p in solved)) & {b.name for b in rig.data.bones}
say('bones keyed for location in every clip:', sorted(loc))
man, worst = [], 0.
for c, p in solved:
    act = tp.game_keys(rig, p, loc=loc)
    worst = max(worst, check_keys(rig, act, p))
    tr = ad.nla_tracks.new()
    tr.name = act.name
    st = tr.strips.new(act.name, 0, act)
    st.action_slot = act.slots[0]
    tr.mute = True
    e = dict(name=c.name, frames=c.n, seconds=round(c.n / c.fps, 3), fps=c.fps, loop=bool(c.loop),
             forward_m=round(float(-(c['root_y'][-1] - c['root_y'][0])), 3), side_m=round(float(c['root_x'][-1] - c['root_x'][0]), 3), turn_left_deg=round(float(c['root_yaw'][-1] - c['root_yaw'][0]), 1),
             events=events(c, p, Y))
    if c.meta.get('speed'):
        e['in_place_speed_m_s'] = c.meta['speed']
    man.append(e)
say(len(man), 'clips keyed; worst difference between keys and solver', f'{worst * 1000:.3f} mm')
json.dump(dict(asset=NAME, units='metres', up='Z in Blender, Y in glTF', forward='-Y in Blender, +Z in glTF', skeleton_bones=len(rig.data.bones), detail_levels={k: v[2] for k, v in L.items()},
               sockets=['muzzle_cannon', 'eject_cannon', 'muzzle_autogun_R', 'ram_tip_L', 'lantern_light', 'exhaust', 'step_L', 'step_R'], clips=man),
          open(os.path.join(ROOT, 'Mecha', 'Animations', NAME + '_clips.json'), 'w'), indent=1)
tp.use(rig, bpy.data.actions['idle-loop'])
sc.frame_set(0)
sc.render.fps = 30
sc.frame_start, sc.frame_end = 0, 180
tl.studio('hero')
tl.camera(-32, 7, (0, -.1, 6.3), 14.4)
view_setup(L)
path = os.path.join(ROOT, 'Mecha', 'Blender', NAME + '.blend')
bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
if os.path.exists(path + '1'):
    os.remove(path + '1')
say('SAVED', path, round(os.path.getsize(path) / 1e6, 1), 'MB', {k: v[2] for k, v in L.items()})
