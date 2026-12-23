"""Brings the war machines and Dragon's Fire from ArtCollection into Unreal: textures, materials, skeletal meshes with three detail
levels, and the Blueprints the F6 bench and the code look for.

    import dh_mechs; dh_mechs.mech('Carillon'); dh_mechs.dragon()
"""
import unreal
import dh_vehicle as dv
import dh_night
import dh_materials as dm
from dhkit import *
from dh_materials import M, new_material, lin, MEL, MP

ART = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/'
MECHS = dict(Tollkeeper='Mech01_Tollkeeper', Carillon='Mech03_Carillon', Courser='Mech04_Courser', Thresher='Mech05_Thresher', Theodolite='Mech06_Theodolite', Castellan='Mech07_Castellan')
WORN = dict(Castellan=('Curfew', 'Weapon04_Curfew'))            # what it carries: part of its mesh, with textures of its own


def glass(anew=False):
    """windows and lenses: dark, with the sky lying in them in two flat bands"""
    p = ROOT + '/Materials/M_DH_MechGlass'
    if eal.does_asset_exist(p) and not anew:
        return load(p)
    dm.MPC = dm.make_mpc()
    m = new_material('M_DH_MechGlass')
    g = M(m)
    r = g.node(unreal.MaterialExpressionReflectionVectorWS)
    c = g.custom('float z = R.z + 0.18 * sin(R.x * 5.0 + R.y * 3.0); float3 c = lerp(Deep.rgb, Mid.rgb, smoothstep(0.02, 0.05, z)); return lerp(c, Sky.rgb, smoothstep(0.46, 0.50, z));',
                 [('R', r), ('Deep', g.vp('Deep', lin('#1E2A33'))), ('Mid', g.vp('Mid', lin('#2F6C7C'))), ('Sky', g.vp('Sky', lin('#BFE3DE')))], desc='sky in glass')
    g.out(c, MP.MP_BASE_COLOR)
    g.flat_pbr()
    g.out(g.const(0.06), MP.MP_ROUGHNESS)              # a mirror, for the painter (dh_rich)
    g.out(g.custom('return step(1.5, Shine);', [('Shine', dh_night.ask(g, 'Shine'))], unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='a true mirror when it is traced'), MP.MP_METALLIC)
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    return g.done()


def heat():
    """the elements in a blade: dull iron, then red, orange and white"""
    p = ROOT + '/Materials/M_DH_BladeHeat'
    if eal.does_asset_exist(p):
        return load(p)
    m = new_material('M_DH_BladeHeat', shading=unreal.MaterialShadingModel.MSM_UNLIT)
    g = M(m)
    c = g.custom('float3 a = lerp(Cold.rgb, Red.rgb, smoothstep(0.03, 0.18, Glow)); a = lerp(a, Hot.rgb, smoothstep(0.22, 0.55, Glow)); return lerp(a, White.rgb, smoothstep(0.66, 0.95, Glow)) * (1.0 + 1.2 * Glow);',
                 [('Glow', g.sp('Glow', 0.0)), ('Cold', g.vp('Cold', lin('#4A4038'))), ('Red', g.vp('Red', lin('#A8381B'))), ('Hot', g.vp('Hot', lin('#FF8A2E'))), ('White', g.vp('White', lin('#FFE9A8')))], desc='heat')
    g.out(c, MP.MP_EMISSIVE_COLOR)
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    return g.done()


def lantern():
    """the glass of a lit lamp: warm all over, brightest where one looks straight in"""
    p = ROOT + '/Materials/M_DH_LanternGlow'
    if eal.does_asset_exist(p):
        return load(p)
    m = new_material('M_DH_LanternGlow', shading=unreal.MaterialShadingModel.MSM_UNLIT)
    g = M(m)
    c = g.custom('float k = saturate(dot(N, V)); return lerp(Rim.rgb, Core.rgb, smoothstep(0.25, 0.75, k)) * Glow;',
                 [('N', g.node(unreal.MaterialExpressionPixelNormalWS)), ('V', g.node(unreal.MaterialExpressionCameraVectorWS)), ('Rim', g.vp('Rim', lin('#E8842C'))), ('Core', g.vp('Core', lin('#FFE3A0'))), ('Glow', g.sp('Glow', 2.2))], desc='lamp')
    g.out(c, MP.MP_EMISSIVE_COLOR)
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    return g.done()


def slots(m, by):
    out = []
    for s in m.get_editor_property('materials'):
        n = str(s.material_slot_name)
        q = unreal.SkeletalMaterial()
        q.set_editor_property('material_slot_name', s.material_slot_name)
        q.set_editor_property('material_interface', next((x for k, x in by.items() if k in n), by['Armour']))
        out.append(q)
    m.set_editor_property('materials', out)
    print('slots', [(str(s.material_slot_name), s.material_interface.get_name()) for s in m.materials])


GRADE = dict(Castellan=(1.34, 1.08))      # brightness, saturation of the paint: his big flat plates turn dark in the shade sooner than the round ones of the others


def body(short, art, folder, src, sizes, sand, worn=None):
    tx = dv.textures(art, folder, src=src, small=('B',), grade=GRADE.get(short, (1.25, 1.06)))
    mats = [dv.instance('MI_DH_%s_%s' % (short, n), folder, tx, k) for n, k in (('Armour', 'A'), ('Machinery', 'B'))]
    m = dv.skeletal(short, folder, 3, src)
    dv.finish(m, mats, sizes)
    by = {}
    if worn:
        n, art2 = worn
        tx = dv.textures(art2, folder, src=ART + 'Weapons/', small=('A', 'B'), grade=(1.25, 1.06))
        by = {n + '_Heat': heat()}
        for s, k in (('Armour', 'A'), ('Machinery', 'B')):
            by['%s_%s' % (n, s)] = dv.instance('MI_DH_%s_%s' % (n, s), folder, tx, k)
        mats += [by[n + '_Armour'], by[n + '_Machinery']]
    slots(m, dict(by, Armour=mats[0], Machinery=mats[1], Glass=glass(), Glow=lantern() if short == 'Tollkeeper' else mats[0]))
    if sand:
        dv.skirt(mats, m, sand)
    else:
        for x in mats:
            MEL.set_material_instance_scalar_parameter_value(x, 'SkirtBase', 50.0)
            MEL.update_material_instance(x)
            eal.save_loaded_asset(x, False)
    eal.save_loaded_asset(m, False)
    b = m.get_bounds()
    print(short, 'middle', b.origin.to_tuple(), 'half', b.box_extent.to_tuple())
    return m


def blueprint(short, folder, parent, m):
    p = dv.blueprint('BP_DH_' + short, folder, parent)
    c = unreal.get_default_object(p.generated_class())
    c.mesh.set_editor_property('skeletal_mesh_asset', m)
    unreal.BlueprintEditorLibrary.compile_blueprint(p)
    eal.save_loaded_asset(p, False)
    print('BP_DH_' + short, c.mesh.get_editor_property('skeletal_mesh_asset').get_name())
    return p


def mech(short):
    folder = '%s/Mecha/%s' % (ROOT, short)
    m = body(short, MECHS[short], folder, ART + 'Mecha/', (1.0, 0.34, 0.11), 1.5, WORN.get(short))
    return blueprint(short, folder, getattr(unreal, 'DH' + short), m)


def dragon():
    folder = ROOT + '/Weapons/DragonsFire'
    m = body('DragonsFire', 'Weapon03_DragonsFire', folder, ART + 'Weapons/', (1.0, 0.30, 0.09), 0)
    return blueprint('DragonsFire', folder, unreal.DHDragonsFire, m)


def all():
    for s in MECHS:
        mech(s)
    dragon()


def parts():
    """what can be seen of the parts fitted to the Castellan: static meshes that the code hangs on his bones (cp_game.py makes them)"""
    import glob, os
    folder = ROOT + '/Mecha/Castellan/Fit'
    tx = dv.textures('Mech07_Castellan_Parts', folder, src=ART + 'Mecha/', small=('A', 'B'), grade=GRADE['Castellan'])
    mats = {n: dv.instance('MI_DH_CastellanParts_' + n, folder, tx, k) for n, k in (('Armour', 'A'), ('Machinery', 'B'))}
    for x in mats.values():
        MEL.set_material_instance_scalar_parameter_value(x, 'SkirtBase', 50.0)
        MEL.update_material_instance(x)
        eal.save_loaded_asset(x, False)
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS, combine_meshes=True, auto_generate_collision=False,
                     generate_lightmap_u_vs=False, remove_degenerates=True).items():
        d.set_editor_property(k, v)
    ed = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for f in sorted(glob.glob(ART + 'Mecha/Exports/SM_DH_Fit_*.fbx')):
        n = os.path.basename(f)[:-4]
        m = dv.task(f, folder, n, ui)
        for i, s in enumerate(m.static_materials):
            m.set_material(i, mats['Machinery' if 'Machinery' in str(s.material_slot_name) else 'Armour'])
        o = unreal.StaticMeshReductionOptions(auto_compute_lod_screen_size=False, reduction_settings=[unreal.StaticMeshReductionSettings(1.0, 1.0), unreal.StaticMeshReductionSettings(0.4, 0.12), unreal.StaticMeshReductionSettings(0.15, 0.04)])
        ed.set_lods(m, o)
        eal.save_loaded_asset(m, False)
        b = m.get_bounds()
        print(n, [str(s.material_slot_name) for s in m.static_materials], [round(x) for x in b.origin.to_tuple()], [round(x) for x in b.box_extent.to_tuple()])
