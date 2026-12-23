"""Brings the people one may have to fight from ArtCollection/Characters into Unreal: raiders, their chief, the harbour gang's two kinds. They are
built on the Avocet's skeleton like the trooper (dh_trooper.py) and play her clips. What each of them carries and how they fight is written in
Content/DragonsHeaven/Data/factions.json."""
import unreal
import dh_vehicle as dv
import dh_character as dc
from dhkit import *

# short name: the name of its paint, and the colour that catches the light on it
WHO = dict(Raider=('Character03_Raider', (1.0, 0.36, 0.14)), RaiderChief=('Character04_RaiderChief', (1.0, 0.36, 0.14)),
           GangTough=('Character05_GangTough', (1.0, 0.62, 0.24)), GangMask=('Character06_GangMask', (1.0, 0.62, 0.24)))


def skeletal(short, folder, lods=3):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False,
                     skeleton=unreal.load_asset(dc.DIR + '/SK_Avocet').get_editor_property('skeleton')).items():
        ui.set_editor_property(k, v)
    d = ui.skeletal_mesh_import_data
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('import_morph_targets', False)
    d.set_editor_property('use_t0_as_ref_pose', False)
    m = dv.task('%sExports/SK_%s_LOD0.fbx' % (dc.SRC, short), folder, 'SK_' + short, ui)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for i in range(1, lods):
        sub.import_lod(m, i, '%sExports/SK_%s_LOD%d.fbx' % (dc.SRC, short, i))
    return m


def model(short, grade=(1.6, 0.98)):
    name, rim = WHO[short]
    folder = '%s/Characters/%s' % (ROOT, short)
    tx = dv.textures(name, folder, src=dc.SRC, small=(), grade=grade)
    mats = [dv.instance('MI_DH_%s_%s' % (short, s), folder, tx, k, 'M_DH_Mech') for s, k in (('Cloth', 'B'), ('Gear', 'A'))]
    m = skeletal(short, folder)
    dv.finish(m, mats, rim)
    dv.skirt(mats, m, 0.35)
    print('RUFFIAN', short, [(str(s.material_slot_name), s.material_interface.get_name()) for s in m.materials], m.get_editor_property('skeleton').get_name(), m.get_bounds().box_extent)
    return m


def all():
    for s in WHO:
        model(s)
