"""Brings a weapon from ArtCollection/Weapons into Unreal: textures, materials, the mesh, the asset that says where it sits in the
hand and on the back and which moves go with it, and its place among what the Avocet carries. The seats come from the numbers
ArtCollection/Tools/fight_bake.py writes beside the mesh.

    import dh_weapon; dh_weapon.all()
"""
import json
import unreal
import dh_vehicle as dv
import dh_character as dc
from dhkit import *

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Weapons/'
DIR = ROOT + '/Weapons'
# short name: the name of its paint, what the player reads, and the material of each slot of the mesh
WEAPONS = dict(SalvageHook=('Weapon01_SalvageHook', 'Salvage Hook', dict(Head='A', Shaft='B')),
               SignalPistol=('Weapon02_SignalPistol', 'Signal Pistol', dict(Metal='A', Stock='B')),
               DustGun=('Weapon05_DustGun', 'Dust Gun', dict(Metal='A', Stock='B')),
               Repeater=('Weapon06_Repeater', 'Garrison Repeater', dict(Metal='A', Stock='B')),
               Reaver=('Weapon07_Reaver', 'Reaver', dict(Head='A', Shaft='B')),
               WardStaff=('Weapon08_WardStaff', 'Ward Staff', dict(Head='A', Shaft='B')),
               Courier=('Weapon09_Courier', 'Courier', dict(Metal='A', Stock='B')),
               Marshal=('Weapon10_Marshal', 'Marshal', dict(Metal='A', Stock='B')),
               Dromedary=('Weapon11_Dromedary', 'Dromedary', dict(Metal='A', Stock='B')),
               Sweeper=('Weapon12_Sweeper', 'Sweeper', dict(Metal='A', Stock='B')),
               Longreach=('Weapon13_Longreach', 'Longreach', dict(Metal='A', Stock='B')),
               Levy=('Weapon14_Levy', 'Levy', dict(Metal='A', Stock='B')),
               HandBomb=('Weapon15_HandBomb', 'Hand Bomb', dict(Metal='A', Stock='B')),
               RamCharge=('Weapon16_RamCharge', 'Ram Charge', dict(Metal='A', Stock='B')))
# what sort each is: the wheel and the belongings are sorted by it
KINDS = dict(SignalPistol='PISTOL', Courier='PISTOL', Marshal='REVOLVER', Dromedary='REVOLVER', DustGun='SHOTGUN', Sweeper='SHOTGUN',
             Repeater='RIFLE', Longreach='RIFLE', Levy='RIFLE', HandBomb='GRENADE', RamCharge='GRENADE')
# a gun has pieces of its own that move: each is a mesh beside the main one
PIECES = dict(SignalPistol=('Barrel', 'Shell'), DustGun=('Barrel', 'Shell'), Repeater=('Shell',),
              Courier=('Slide', 'Shell'), Marshal=('Crane', 'Drum', 'Shell'), Dromedary=('Barrel', 'Drum', 'Shell'), Sweeper=('Pump', 'Shell'), Longreach=('Bolt', 'Shell'), Levy=('Bolt', 'Shell'))
# What a gun does stands in Content/DragonsHeaven/Data/weapons.json, which is read when a game begins; what is here is only what it is made with.
GUNS = dict(SignalPistol=dict(capacity=1, spare=12, damage=55., stagger=1.7, push=380., shot_speed=15000., shot_gravity=.5, flash=.35, shot_sound='SW_DH_FootPistol',
                              muzzle_effect='NS_DH_MuzzleLight', hit_effect='NS_DH_HitSmall'),
            # both barrels one after the other, a handful of scrap each: murder at arm's length, a sting across the street
            DustGun=dict(capacity=2, spare=24, damage=8., pellets=6, stagger=.42, push=120., shot_speed=11000., shot_gravity=.8, range=4200., spread=4.2, spread_quick=6.5, climb=4., shake=1.8, flash=.42, magazine=True,
                         tracer_width=2.6, tracer_colour=unreal.LinearColor(1., .55, .22, 1.), muzzle_effect='NS_DH_MuzzleLight', hit_effect='NS_DH_HitSmall', shot_sound='SW_DH_FootGun'),
            # as long as the finger is down
            Repeater=dict(capacity=14, spare=84, damage=9., pellets=1, stagger=.34, push=70., shot_speed=19000., shot_gravity=.4, range=9000., spread=.9, spread_quick=2.6, climb=.55, shake=.5, flash=.2, magazine=True, refire=.11,
                          tracer_width=3., tracer_colour=unreal.LinearColor(1., .8, .3, 1.), muzzle_effect='NS_DH_MuzzleLight', hit_effect='NS_DH_HitSmall', shot_sound='SW_DH_FootRepeater'))
for _n in ('Courier', 'Marshal', 'Dromedary', 'Sweeper', 'Longreach', 'Levy'):
    GUNS[_n] = dict(muzzle_effect='NS_DH_MuzzleLight', hit_effect='NS_DH_HitSmall', shot_sound='SW_DH_Foot' + _n)


def clean(folders=None):
    """the paint of the machines lays blown sand on the lowest two metres over the foot of a mesh (dh_materials.MECH_CODE): a whole gun lay under it and looked like brass"""
    n = 0
    for short in folders or WEAPONS:
        for p in dv.eal.list_assets('%s/%s' % (DIR, short), False):
            mi = unreal.load_asset(p)
            if isinstance(mi, unreal.MaterialInstanceConstant):
                unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, 'SkirtBase', 50.0)
                unreal.MaterialEditingLibrary.update_material_instance(mi)
                dv.eal.save_loaded_asset(mi, False)
                n += 1
    print('free of sand:', n)


def mesh(short):
    name, _, slots = WEAPONS[short]
    folder = '%s/%s' % (DIR, short)
    tx = dv.textures(name, folder, atlases=''.join(sorted(set(slots.values()))), src=SRC, small=('A', 'B'))
    mats = {k: dv.instance('MI_%s_%s' % (short, k), folder, tx, k) for k in set(slots.values())}
    clean([short])
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, combine_meshes=True, auto_generate_collision=False,
                     generate_lightmap_u_vs=False, remove_degenerates=True).items():
        d.set_editor_property(k, v)
    first = None
    for part in ('',) + tuple('_' + p for p in PIECES.get(short, ())):
        m = dv.task('%sExports/SM_%s%s.fbx' % (SRC, short, part), folder, 'SM_' + short + part, ui)
        out = []
        for s in m.get_editor_property('static_materials'):
            n = str(s.material_slot_name).split('_')[-1]                     # the slot comes in under the name of its material
            s.set_editor_property('material_interface', mats[slots.get(n, sorted(mats)[0])])
            out.append(s)
        m.set_editor_property('static_materials', out)
        dv.eal.save_loaded_asset(m, False)
        b = m.get_bounds()
        print('SM_' + short + part, [(str(s.material_slot_name), s.material_interface.get_name()) for s in m.static_materials], 'box', b.origin, b.box_extent)
        first = first or m
    return first


def seat(s):
    """where the mesh is, for the figure at rest: its own three axes and its grip, in the space of her mesh"""
    r = unreal.MathLibrary.make_rotation_from_axes(unreal.Vector(*s['x']), unreal.Vector(*s['y']), unreal.Vector(*s['z']))
    return unreal.Transform(location=unreal.Vector(*s['at']), rotation=r, scale=unreal.Vector(1, 1, 1))


def data(short):
    _, label, _ = WEAPONS[short]
    folder = '%s/%s' % (DIR, short)
    p = '%s/DA_%s' % (folder, short)
    if dv.eal.does_asset_exist(p):
        w = unreal.load_asset(p)
    else:
        f = unreal.DataAssetFactory()
        f.set_editor_property('data_asset_class', unreal.DHWeaponData)
        w = dv.tools.create_asset('DA_' + short, folder, unreal.DHWeaponData, f)
    s = json.load(open('%sExports/SM_%s.json' % (SRC, short)))
    w.set_editor_property('kind', getattr(unreal.DHArmKind, KINDS.get(short, 'MELEE')))
    for k, v in dict(display_name=label, mesh=unreal.load_asset('%s/SM_%s' % (folder, short)), prefix=s['prefix'], hand_bone=s['hand']['bone'], hand=seat(s['hand']),      # InHand: Unreal's Python drops the In
                     back_bone=s['back']['bone'], on_back=seat(s['back'])).items():
        w.set_editor_property(k, v)
    if short in GUNS:
        g = dict(GUNS[short])
        for k in ('muzzle_effect', 'hit_effect'):
            g[k] = unreal.load_asset('%s/FX/%s' % (ROOT, g[k]))
        if 'barrel' in s:
            g.update(barrel_mesh=unreal.load_asset('%s/SM_%s_Barrel' % (folder, short)), barrel=seat(s['barrel']), open_angle=s['open'])
        g.update(gun=True, muzzle=seat(s['muzzle']),
                 shell_mesh=unreal.load_asset('%s/SM_%s_Shell' % (folder, short)), chamber=seat(s['chamber']), feed_bone=s['shell_hand']['bone'], shell_in_hand=seat(s['shell_hand']))
        for k, v in g.items():
            w.set_editor_property(k, v)
    # what moves on it, whether it takes both hands, and what is thrown
    parts = []
    for q in s.get('pieces', ()):
        g = unreal.DHGunPiece()
        for k, v in dict(mesh=unreal.load_asset('%s/SM_%s_%s' % (folder, short, q['name'].capitalize())), at=seat(q['at']), on=q['on'], move=unreal.Vector(*q['move']),
                         turn=unreal.Rotator(pitch=q['turn'][0], yaw=q['turn'][1], roll=q['turn'][2]), by=getattr(unreal.DHPieceBy, q['by'].upper()), after=q['after'], takes=q['takes']).items():
            g.set_editor_property(k, v)
        parts.append(g)
    w.set_editor_property('pieces', parts)
    if hasattr(w, 'shell_on'):                                       # (from build 47 on)
        w.set_editor_property('shell_on', s.get('shell_on', -1))
    w.set_editor_property('two_hands', bool(s.get('two')))
    if 'left' in s:
        w.set_editor_property('left_hand', seat(s['left']))
    w.set_editor_property('thrown', KINDS.get(short) == 'GRENADE')
    dv.eal.save_loaded_asset(w, False)
    print('DA_' + short, w.get_editor_property('prefix'), w.get_editor_property('hand'))
    return w


def carry(shorts=('SalvageHook', 'SignalPistol')):
    """what the Avocet sets out with, in the order of its slots"""
    bp = unreal.load_asset(dc.DIR + '/BP_DH_Avocet')
    arms = unreal.get_default_object(bp.generated_class()).get_editor_property('arms')
    arms.set_editor_property('carried', [unreal.load_asset('%s/%s/DA_%s' % (DIR, s, s)) for s in shorts])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    dv.eal.save_loaded_asset(bp, False)
    print('carried', [w.get_name() for w in unreal.get_default_object(bp.generated_class()).get_editor_property('arms').get_editor_property('carried')])


def more(shorts=('Courier', 'Marshal', 'Dromedary', 'Sweeper', 'Longreach', 'Levy', 'HandBomb', 'RamCharge')):
    """the weapons that came with the Gunsmith's"""
    for s in shorts:
        mesh(s)
        data(s)


def all():
    for s in WEAPONS:
        mesh(s)
        data(s)
    carry()
