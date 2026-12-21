"""Brings the Empire trooper from ArtCollection/Characters into Unreal: textures, materials and a skeletal mesh with detail levels.
He is built on Avocet's skeleton, so he is imported onto her Skeleton asset and plays her clips and her Animation Blueprint."""
import unreal
import dh_vehicle as dv
import dh_character as dc
from dhkit import *

DIR = ROOT + '/Characters/Trooper'


def skeletal(lods=3):
    sk = unreal.load_asset(dc.DIR + '/SK_Avocet').get_editor_property('skeleton')
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False, skeleton=sk).items():
        ui.set_editor_property(k, v)
    d = ui.skeletal_mesh_import_data
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('import_morph_targets', False)
    d.set_editor_property('use_t0_as_ref_pose', False)
    m = dv.task(dc.SRC + 'Exports/SK_Trooper_LOD0.fbx', DIR, 'SK_Trooper', ui)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for i in range(1, lods):
        print('LOD', i, sub.import_lod(m, i, '%sExports/SK_Trooper_LOD%d.fbx' % (dc.SRC, i)))
    print('skeleton', m.get_editor_property('skeleton').get_path_name())
    return m


def model(grade=(1.6, 0.98)):
    tx = dv.textures('Character02_Trooper', DIR, src=dc.SRC, small=(), grade=grade)
    mats = [dv.instance('MI_DH_Trooper_' + s, DIR, tx, k, 'M_DH_Mech') for s, k in (('Cloth', 'B'), ('Gear', 'A'))]
    m = skeletal()
    dv.finish(m, mats, (1.0, 0.42, 0.16))
    dv.skirt(mats, m, 0.35)
    return m
