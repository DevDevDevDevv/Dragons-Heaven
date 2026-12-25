"""fight_bake.py -- [clip,clip]
Bakes the fighting clips of av_fight.py onto the game skeleton and writes one FBX for each to Characters/Exports, with a list beside them
(A_Avocet_Fight.json) of what the game has to know and a clip cannot say: how far she travels at each frame, when the blow lands, when the
next move may begin. The clips are in place: the game moves her by the travel, and may shorten it."""
import sys, os, json, math, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Matrix
import mkblend as mb
import av_build as AB, av_anim as A, av_fight as F
a = sys.argv[sys.argv.index('--') + 1:]
FPS = 60
ROOT = os.path.join(os.path.dirname(W), 'Characters')
t0 = time.time()
mb.reset()
sc = bpy.context.scene
sc.render.fps = FPS
sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
RM = Matrix.Rotation(math.radians(90), 3, 'Z')
arm = AB.armature('Armature', RM, 100.)
arm.animation_data_create()
C = F.clips()
names = a[0].split(',') if a else list(C)
path = os.path.join(ROOT, 'Exports', 'A_Avocet_Fight.json')
book = json.load(open(path)) if os.path.exists(path) and a else {}
for n in names:
    c = C[n]
    N = int(round(c.T * FPS))
    act = bpy.data.actions.new('A_Avocet_Fight_' + n)
    arm.animation_data.action = act
    last = {}
    for i in range(N + 1):
        A.apply(arm, c.pose((i % N) / N if c.loop else i / N), RM, 100., i, last)
    if hasattr(arm.animation_data, 'action_slot') and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    sc.frame_start, sc.frame_end = 0, N
    for o in bpy.context.selected_objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    f = os.path.join(ROOT, 'Exports', f'A_Avocet_Fight_{n}.fbx')
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP', apply_unit_scale=True, global_scale=1.,
                             object_types={'ARMATURE'}, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                             bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.)
    tr = [c.root(i / FPS) for i in range(N + 1)]
    if "tool" in c.meta:
        # a blow with a tool lands with a point of the tool, and with the shaft behind that point for whoever stands too close
        def at(p, which):
            R, o = p.tool
            return o + R @ np.array(F.TOOL[which])
        w = [at(c.pose(t / c.T), c.meta["tool"]) for t in np.linspace(c.marks["hit0"], c.marks["hit1"], 9)]
        far = max(w, key=lambda q: -q[1])
        c.meta.update(reach=float(-far[1]) - c.meta.get("past", .12), height=float(far[2]), radius=.05)
        way, way2 = [], []
        for i in range(int(math.ceil((c.marks["hit1"] - c.marks["hit0"]) * FPS - 1e-6)) + 1):
            p = c.pose(min(c.marks["hit0"] + i / FPS, c.T) / c.T)
            for q, v in ((way, at(p, c.meta["tool"])), (way2, at(p, c.meta.get("tool2", "shaft")))):
                q.append([round(float(-v[1]) * 100, 2), round(float(-v[0]) * 100, 2), round(float(v[2]) * 100, 2)])
        c.meta.update(path=way, path2=way2)
    elif "limb" in c.meta:
        # how far ahead of her the fist or the sole gets while the blow is live, and how high, measured from the clip itself
        w = [c.pose(t / c.T).world(c.meta["limb"])[1] for t in np.linspace(c.marks["hit0"], c.marks["hit1"], 9)]
        far = max(w, key=lambda q: -q[1])
        c.meta.update(reach=float(-far[1]) + (.10 if c.meta["limb"].startswith("foot") else .08), height=float(far[2]))
        # and the whole way the knuckles or the sole go in that time, a point for each frame, in the game's space (cm: ahead, to her right, up)
        way = []
        for i in range(int(math.ceil((c.marks["hit1"] - c.marks["hit0"]) * FPS - 1e-6)) + 1):
            p = c.pose(min(c.marks["hit0"] + i / FPS, c.T) / c.T)
            o = p.world(c.meta["limb"])[1]
            if "point" in c.meta:                                            # a gun swung or thrust: a place on it, in the pistol's own axes
                tip = p.tool[1] + p.tool[0] @ F.WG.hand(np.array(c.meta["point"], float))
            elif c.meta["limb"].startswith("foot"):
                tip = o + np.array((0., -.10, 0.))
            elif not c.meta["limb"].startswith("hand"):                      # an elbow, a knee, a shoulder: the joint itself, and the flesh before it
                tip = o + np.array((0., -.05, 0.))
            else:
                e = p.world(c.meta["limb"].replace("hand", "lowerarm"))[1]
                tip = o + (o - e) / np.linalg.norm(o - e) * .08
            way.append([round(float(-tip[1]) * 100, 2), round(float(-tip[0]) * 100, 2), round(float(tip[2]) * 100, 2)])
        c.meta.update(path=way)
        if "point" in c.meta:
            far = max(way, key=lambda q: q[0])
            c.meta.update(reach=far[0] / 100., height=far[2] / 100.)
    book[n] = dict(length=round(c.T, 4), loop=bool(c.loop), fps=FPS,
                   travel=[[round(float(q[0]) * 100, 2), round(float(q[1]) * 100, 2)] for q in tr],           # cm ahead, cm to her right
                   **{k: (round(float(v), 4) if isinstance(v, (int, float, np.floating)) else v) for k, v in c.meta.items()},
                   marks={k: round(float(v), 4) for k, v in c.marks.items()})
    print('BAKE', n, N, 'frames', round(os.path.getsize(f) / 1e3), 'kB', flush=True)
# where the hook sits in her hand and on her back, for the game: the mesh's own axes and its grip in the space of her mesh at rest (cm).
# She is turned to face +x on her way into the game and the hook is not; the game's importer turns y over for both
CG = np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1.]])
FL = np.diag([1., -1, 1])


def seat(T, o, bone):
    R = CG @ T @ FL
    return dict(bone=bone, at=[round(float(v) * 100, 3) for v in CG @ np.asarray(o, float)], **{k: [round(float(v), 5) for v in R[:, i]] for i, k in enumerate('xyz')})


def part(o, A=np.eye(3)):
    """a piece of a weapon in the space of the piece it hangs on"""
    R = FL @ np.asarray(A) @ FL
    return dict(at=[round(float(v) * 100, 3) for v in FL @ np.asarray(o, float)], **{k: [round(float(v), 5) for v in R[:, i]] for i, k in enumerate('xyz')})


WX = os.path.join(os.path.dirname(W), 'Weapons', 'Exports')
inhand = seat(F.TOOL0, F.GRIP0 * (-1, 1, 1), 'hand_grip_r')
json.dump(dict(prefix='Hook_', hand=inhand, back=seat(*F.BSEAT, 'spine_03')), open(os.path.join(WX, 'SM_SalvageHook.json'), 'w'), indent=1)
# the pistol: its seat is the holster; the barrel turns about its hinge, a shell lies in the breech or in her left hand, and the shot leaves at the muzzle
WG, RG = F.WG, F.RG
fingers = np.stack([RG.HX, np.cross(RG.PALM, RG.HX), RG.PALM], 1)
json.dump(dict(prefix='Pistol_', hand=inhand, back=seat(*F.PSEAT, 'holster'), barrel=part(WG.hand(WG.HINGE), WG.RT.T), open=WG.OPEN, chamber=part(WG.CHAMBER),
               muzzle=part(WG.MUZZLE, WG.RT.T), shell_hand=seat(fingers, RG.hp(.092, .018, .030), 'hand_l')), open(os.path.join(WX, 'SM_SignalPistol.json'), 'w'), indent=1)
open(path, 'w').write('{\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in book.items()) + '\n}\n')
print('BAKE', len(names), 'clips', round(time.time() - t0, 1), 's', path)
