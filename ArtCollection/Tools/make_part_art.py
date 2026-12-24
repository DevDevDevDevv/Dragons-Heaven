"""make_part_art.py -- <all|id,id,...> [size] : the pictures of the parts that fit the Castellan, cut out on nothing with an ink line round them,
into ArtCollection/UI/Watch/T_DH_Part_<id>.png. The parts he is born with are cut from his own finished model; the ones built later are the same with the
pieces of cp_game.py on them, so a picture shows what the game hangs on him. Another part: one line in PARTS."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Matrix, Vector
import make_watch_art as wa
import tk_look as tl
ART = wa.ART
BLEND = os.path.join(ART, 'Mecha', 'Blender', 'Mech07_Castellan.blend')
INSIDE = ('Pilot', 'Backdrop', 'Cabin_Interior', 'Controls', 'Floor', 'Wall_Pads', 'Instrument', 'Overhead', 'Equipment', 'Access_', 'Landing', 'Periscope')
both = lambda *n: [b + s for b in n for s in ('_L', '_R')]
# bones, words that must not stand in an object's name, seen from: turned, from above
ARMOUR = (['chest', 'waist', 'hatch_up', 'hatch_lo'] + both('pauldron', 'hyd_wst', 'hyd_bak'), (), -32, 6)
LEGS = (['pelvis'] + both('thigh', 'shin', 'foot', 'toe', 'skirt_f', 'skirt_s', 'skirt_r') + [b + e for b in both('hyd_ank', 'hyd_anki', 'hyd_ach', 'hyd_kne') for e in ('_a', '_b')], (), -30, 6)
JETS = (both('nozzle', 'vane') + ['backpack'], ('Outriggers', 'Pod_Mount', 'Radiators', 'Pack_Top'), 146, 4)
REACTOR = (['backpack'], ('Outriggers', 'Pod_Mount'), 150, 12)
CANNONS = (both('gun_yaw', 'gun', 'gun_recoil', 'muzzle', 'drum') + [b + e for b in both('hyd_gun') for e in ('_a', '_b')], (), -46, 10)
FOREARM = (['arm_gun', 'forearm_R'], (), -70, 10)
ROCKETS = (['pod'], (), -34, 18)
BLADE = (['shield', 'sword'], (), 58, 6)
HEAD = (['head', 'eyes', 'neck'], (), -30, 6)
PARTS = dict(ArmourPlate=ARMOUR, ArmourComposite=ARMOUR, LegsField=LEGS, LegsLong=LEGS, JetsTwin=JETS, JetsRam=JETS, ReactorOld=REACTOR, ReactorDeep=REACTOR, CannonsTwin=CANNONS, CannonsLong=CANNONS,
             ForearmTwin=FOREARM, ForearmDrum=FOREARM, RocketsEight=ROCKETS, RocketsSeeker=ROCKETS, BladeGarrison=BLADE, SensorsOptic=HEAD, SensorsLong=HEAD, SpecialDragon=None,
             DragonCowl=(("Hood", "Body", "Hinge", "Rear", "Side", "Firing_Box", "Sight"), 52, 14), DragonBarrel=(("Barrel", "Gate"), 34, 14),
             DragonChamber=(("Belly", "Feed", "Pipes", "Tail_Pipes", "Fin_"), 152, -16))
# pieces of the gun itself: which of its objects, seen from: turned, from above
GUN = ("DragonCowl", "DragonBarrel", "DragonChamber")
FIT = json.load(open(os.path.join(ART, 'Mecha', 'Exports', 'Castellan_Parts.json')))


def outline(path, wide):
    """an ink line round the cut, and the paint a little flatter, as if it had been drawn on a cel"""
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    p = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(p)
    p = p.reshape(h, w, 4)
    a = p[..., 3]
    big = a.copy()
    for dy in range(-wide, wide + 1):
        for dx in range(-wide, wide + 1):
            if dx * dx + dy * dy <= wide * wide + 1:
                big = np.maximum(big, np.roll(np.roll(a, dy, 0), dx, 1))
    ink = np.array((.11, .075, .055), np.float32)
    out = np.zeros_like(p)
    out[..., :3] = p[..., :3] * a[..., None] + ink * (1 - a[..., None])
    out[..., 3] = big
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()
    bpy.data.images.remove(im)


def pieces(pid, rig):
    """what cp_game.py made for this part, back on the bones it hangs on"""
    got = []
    mats = None
    for q in FIT.get(pid, []):
        was = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(ART, 'Mecha', 'Exports', q['mesh'] + '.fbx'))
        for o in set(bpy.data.objects) - was:
            if mats is None:
                mats = []
                for k in 'AB':
                    m = bpy.data.materials.new('fit_' + k)
                    m.use_nodes = True
                    nt = m.node_tree
                    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                    for s in ('BaseColor', 'ORM', 'Normal'):
                        t = nt.nodes.new('ShaderNodeTexImage')
                        t.image = bpy.data.images.load(os.path.join(ART, 'Mecha', 'Textures', 'Mech07_Castellan_Parts_%s_%s.png' % (k, s)), check_existing=True)
                        t.image.colorspace_settings.name = 'sRGB' if s == 'BaseColor' else 'Non-Color'
                        if s == 'BaseColor':
                            nt.links.new(t.outputs[0], b.inputs['Base Color'])
                        elif s == 'ORM':
                            c = nt.nodes.new('ShaderNodeSeparateColor')
                            nt.links.new(t.outputs[0], c.inputs[0])
                            nt.links.new(c.outputs[1], b.inputs['Roughness'])
                            nt.links.new(c.outputs[2], b.inputs['Metallic'])
                    mats.append(m)
            for i, s in enumerate(o.data.materials):
                o.data.materials[i] = mats[1 if s and 'Machinery' in s.name else 0]
            head = rig.matrix_world @ rig.data.bones[q['bone']].head_local
            v = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get('co', v)
            M = np.array(o.matrix_world)
            v = v.reshape(-1, 3) @ M[:3, :3].T
            k = .01 if np.ptp(v, 0).max() > 20 else 1.
            r = np.array(Matrix.Rotation(math.radians(-90), 3, 'Z'))
            v = v @ r.T * k + np.array(head)
            o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
            o.data.update()
            o.matrix_world = Matrix()
            got.append(o)
    return got


def sword(shield):
    """his sword has a file of its own: it leans behind the shield"""
    with bpy.data.libraries.load(os.path.join(ART, 'Weapons', 'Blender', 'Weapon04_Curfew.blend')) as (a, b):
        b.objects = [n for n in a.objects if n.split('.')[0] not in ('key', 'fill', 'rim', 'Backdrop', 'StudioPivot')]
    got = [o for o in b.objects if o and o.type == 'MESH' and not o.hide_render]
    for o in b.objects:
        if o:
            bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    box = lambda q: np.array([np.array(o.matrix_world @ Vector(c)) for o in q for c in o.bound_box])
    B, S = box(got), box(shield)
    print('sword', np.round(np.ptp(B, 0), 2), 'shield', np.round(np.ptp(S, 0), 2), flush=True)
    k = int(np.ptp(B, 0).argmax())
    up = Matrix() if k == 2 else Matrix.Rotation(math.radians(90), 4, 'X') if k == 1 else Matrix.Rotation(math.radians(90), 4, 'Y')
    M = Matrix.Translation(Vector(((S.max(0) + S.min(0)) / 2).tolist()) + Vector((.5, 1.1, .2))) @ Matrix.Rotation(math.radians(24), 4, 'Y') @ up @ Matrix.Translation(-Vector(((B.max(0) + B.min(0)) / 2).tolist()))
    for o in b.objects:
        if o and o.parent is None:
            o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()
    return got


def part(pid, size):
    path = os.path.join(wa.OUT, 'T_DH_Part_%s.png' % pid)
    if PARTS[pid] is None:
        f, az, el, roll, _ = wa.WEAPONS['DragonsFire']
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, f))
        obs = [o for o in wa.shown() if o.name.split('.')[0] != 'Backdrop']
    elif pid in GUN:
        names, az, el = PARTS[pid]
        roll = 0
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, wa.WEAPONS["DragonsFire"][0]))
        obs = [o for o in wa.shown() if o.name.split("_", 1)[-1].startswith(names)]
        print(pid, [o.name for o in obs], flush=True)
    else:
        bones, no, az, el = PARTS[pid]
        roll = 0
        bpy.ops.wm.open_mainfile(filepath=BLEND)
        rig = bpy.data.objects['Castellan_Rig']
        obs = [o for o in wa.shown() if len(o.vertex_groups) and o.vertex_groups[0].name in bones and not any(w in o.name for w in INSIDE + tuple(no))]
        # only the pieces of this part that hang on what the picture shows
        FIT[pid] = [q for q in FIT.get(pid, []) if q['bone'] in bones]
        obs += pieces(pid, rig)
    if pid == 'BladeGarrison':
        obs += sword(obs)
    bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = 'FIXED', 5
    for o in wa.shown():
        o.hide_render = o not in obs
    wa.shot(obs, path, size, az, el, roll, spp=40, margin=1.09, exposure=.62, look='AgX - Medium High Contrast')
    outline(path, max(1, round(size / 200)))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    for n in (PARTS if a[0] == 'all' else a[0].split(',')):
        part(n, int(a[1]) if len(a) > 1 else 512)
