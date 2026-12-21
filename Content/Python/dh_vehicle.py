"""Brings a machine from ArtCollection/Vehicles into Unreal: textures, materials, skeletal mesh with detail levels, Blueprint."""
import os
import unreal
from dhkit import *

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Vehicles/'
tools = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary


def task(file, folder, name, options=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=file, destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=True, options=options).items():
        t.set_editor_property(k, v)
    tools.import_asset_tasks([t])
    return unreal.load_asset('%s/%s' % (folder, name))


def textures(name, folder, atlases='AB', src=SRC, small=('B',), grade=(1.35, 1.08)):
    """grade: brightness and saturation of the paint. The light tint takes a little off everything, so paint goes in slightly stronger than it looks in Blender"""
    TC = unreal.TextureCompressionSettings
    out = {}
    for k in atlases:
        for s, srgb, comp in (('BaseColor', True, TC.TC_DEFAULT), ('ORM', False, TC.TC_DEFAULT), ('Normal', False, TC.TC_NORMALMAP)):
            t = task('%sTextures/%s_%s_%s.png' % (src, name, k, s), folder + '/Textures', 'T_%s_%s_%s' % (name, k, s))
            t.set_editor_property('srgb', srgb)
            t.set_editor_property('compression_settings', comp)
            if s == 'Normal':
                t.set_editor_property('flip_green_channel', True)
                t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP)
            if s == 'BaseColor':
                t.set_editor_property('adjust_brightness', grade[0])
                t.set_editor_property('adjust_saturation', grade[1])
            t.set_editor_property('max_texture_size', 2048 if (k in small or s != 'BaseColor') else 4096)
            eal.save_loaded_asset(t, False)
            out[k, s] = t
    return out


def instance(name, folder, tx, k, parent='M_DH_Mech'):
    p = '%s/%s' % (folder, name)
    mi = unreal.load_asset(p) if eal.does_asset_exist(p) else tools.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, unreal.load_asset(ROOT + '/Materials/' + parent))
    for par, s in (('BaseColorTex', 'BaseColor'), ('ORMTex', 'ORM'), ('NormalTex', 'Normal')):
        MEL.set_material_instance_texture_parameter_value(mi, par, tx[k, s])
    MEL.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)
    return mi


def skeletal(short, folder, lods=3, src=SRC, morphs=False):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    d = ui.skeletal_mesh_import_data
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('import_morph_targets', morphs)
    d.set_editor_property('use_t0_as_ref_pose', False)
    m = task('%sExports/SK_%s_LOD0.fbx' % (src, short), folder, 'SK_' + short, ui)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for i in range(1, lods):
        print('LOD', i, sub.import_lod(m, i, '%sExports/SK_%s_LOD%d.fbx' % (src, short, i)))
    return m


def blueprint(name, folder, parent):
    p = '%s/%s' % (folder, name)
    if eal.does_asset_exist(p):
        return unreal.load_asset(p)
    f = unreal.BlueprintFactory()
    f.set_editor_property('parent_class', parent)
    return tools.create_asset(name, folder, unreal.Blueprint, f)


def skirt(mats, m, height):
    """how far up the blown sand clings, in metres from the ground"""
    b = m.get_bounds()
    for x in mats:
        MEL.set_material_instance_scalar_parameter_value(x, 'SkirtBase', b.origin.z * 0.01)
        MEL.set_material_instance_scalar_parameter_value(x, 'SkirtScale', height / 1.9)
        MEL.update_material_instance(x)
        eal.save_loaded_asset(x, False)
    print('skirt', round(b.origin.z * 0.01, 2), height)


def fx(n):
    return unreal.load_asset(ROOT + '/FX/' + n)


def tank():
    folder = ROOT + '/Vehicles/Breakwater'
    tx = textures('Vehicle01_Breakwater', folder)
    mats = [instance('MI_DH_Breakwater_Armour', folder, tx, 'A'), instance('MI_DH_Breakwater_Machinery', folder, tx, 'B')]
    m = skeletal('Breakwater', folder)
    finish(m, mats)
    skirt(mats, m, 1.0)
    return m


def finish(m, mats, sizes=(1.0, 0.36, 0.12)):
    slots = m.get_editor_property('materials')
    print('slots', [str(s.material_slot_name) for s in slots])
    out = []
    for s in slots:
        n = str(s.material_slot_name)
        q = unreal.SkeletalMaterial()
        q.set_editor_property('material_slot_name', s.material_slot_name)
        q.set_editor_property('material_interface', next((x for x in mats if x.get_name().split('_')[-1] in n), mats[0]))
        out.append(q)
    m.set_editor_property('materials', out)
    print([x.material_interface.get_name() for x in m.materials])
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    print('screen sizes', list(unreal.DHAssetTools.set_lod_screen_sizes(m, list(sizes))))
    print('lods', sub.get_lod_count(m), [sub.get_num_verts(m, i) for i in range(sub.get_lod_count(m))])
    eal.save_loaded_asset(m, False)


def tank_blueprint():
    folder = ROOT + '/Vehicles/Breakwater'
    bp = blueprint('BP_DH_HoverTank', folder, unreal.DHHoverTank)
    c = unreal.get_default_object(bp.generated_class())
    c.mesh.set_editor_property('skeletal_mesh_asset', unreal.load_asset(folder + '/SK_Breakwater'))
    c.set_editor_property('dust_effect', fx('NS_DH_Wake'))
    c.set_editor_property('jet_effect', fx('NS_DH_Jet'))
    c.set_editor_property('wreck_effect', fx('NS_DH_Wreck'))
    c.health.set_editor_property('explosion_effect', fx('NS_DH_Explosion'))
    c.main_gun.set_editor_property('muzzle_effect', fx('NS_DH_MuzzleHeavy'))
    c.main_gun.set_editor_property('hit_effect', fx('NS_DH_Explosion'))
    for g in (c.roof_gun, c.nose_guns):
        g.set_editor_property('muzzle_effect', fx('NS_DH_MuzzleLight'))
        g.set_editor_property('hit_effect', fx('NS_DH_HitSmall'))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    return bp


def speeder():
    folder = ROOT + '/Vehicles/Whimbrel'
    tx = textures('Vehicle02_Whimbrel', folder)
    mats = [instance('MI_DH_Whimbrel_Armour', folder, tx, 'A'), instance('MI_DH_Whimbrel_Machinery', folder, tx, 'B')]
    m = skeletal('Whimbrel', folder)
    finish(m, mats, (1.0, 0.30, 0.10))
    skirt(mats, m, 0.7)
    return m


def speeder_blueprint():
    folder = ROOT + '/Vehicles/Whimbrel'
    bp = blueprint('BP_DH_Speeder', folder, unreal.DHSpeeder)
    c = unreal.get_default_object(bp.generated_class())
    c.mesh.set_editor_property('skeletal_mesh_asset', unreal.load_asset(folder + '/SK_Whimbrel'))
    c.set_editor_property('dust_effect', fx('NS_DH_Wake'))
    c.set_editor_property('jet_effect', fx('NS_DH_JetSmall'))
    c.set_editor_property('wreck_effect', fx('NS_DH_Wreck'))
    c.health.set_editor_property('explosion_effect', fx('NS_DH_Explosion'))
    c.gun.set_editor_property('muzzle_effect', fx('NS_DH_MuzzleLight'))
    c.gun.set_editor_property('hit_effect', fx('NS_DH_HitSmall'))
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp, False)
    return bp
