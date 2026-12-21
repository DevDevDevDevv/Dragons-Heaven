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
WEAPONS = dict(SalvageHook=('Weapon01_SalvageHook', 'Salvage Hook', dict(Head='A', Shaft='B')))


def mesh(short):
    name, _, slots = WEAPONS[short]
    folder = '%s/%s' % (DIR, short)
    tx = dv.textures(name, folder, atlases=''.join(sorted(set(slots.values()))), src=SRC, small=('A', 'B'))
    mats = {k: dv.instance('MI_%s_%s' % (short, k), folder, tx, k) for k in set(slots.values())}
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, combine_meshes=True, auto_generate_collision=False,
                     generate_lightmap_u_vs=False, remove_degenerates=True).items():
        d.set_editor_property(k, v)
    m = dv.task('%sExports/SM_%s.fbx' % (SRC, short), folder, 'SM_' + short, ui)
    out = []
    for s in m.get_editor_property('static_materials'):
        n = str(s.material_slot_name)
        s.set_editor_property('material_interface', mats[slots.get(n, sorted(mats)[0])])
        out.append(s)
    m.set_editor_property('static_materials', out)
    dv.eal.save_loaded_asset(m, False)
    b = m.get_bounds()
    print('SM_' + short, [(str(s.material_slot_name), s.material_interface.get_name()) for s in m.static_materials], 'box', b.origin, b.box_extent)
    return m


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
    for k, v in dict(display_name=label, mesh=unreal.load_asset('%s/SM_%s' % (folder, short)), prefix=s['prefix'], hand_bone=s['hand']['bone'], hand=seat(s['hand']),      # InHand: Unreal's Python drops the In
                     back_bone=s['back']['bone'], on_back=seat(s['back'])).items():
        w.set_editor_property(k, v)
    dv.eal.save_loaded_asset(w, False)
    print('DA_' + short, w.get_editor_property('prefix'), w.get_editor_property('hand'))
    return w


def carry(shorts=('SalvageHook',)):
    """what the Avocet sets out with, in the order of its slots"""
    bp = unreal.load_asset(dc.DIR + '/BP_DH_Avocet')
    arms = unreal.get_default_object(bp.generated_class()).get_editor_property('arms')
    arms.set_editor_property('carried', [unreal.load_asset('%s/%s/DA_%s' % (DIR, s, s)) for s in shorts])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    dv.eal.save_loaded_asset(bp, False)
    print('carried', [w.get_name() for w in unreal.get_default_object(bp.generated_class()).get_editor_property('arms').get_editor_property('carried')])


def all():
    for s in WEAPONS:
        mesh(s)
        data(s)
    carry()
