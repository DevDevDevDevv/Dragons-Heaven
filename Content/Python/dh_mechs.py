"""Brings the four war machines and Dragon's Fire from ArtCollection into Unreal: textures, materials, skeletal meshes with three detail
levels, and the Blueprints the F6 bench and the code look for.

    import dh_mechs; dh_mechs.mech('Carillon'); dh_mechs.dragon()
"""
import unreal
import dh_vehicle as dv
import dh_materials as dm
from dhkit import *
from dh_materials import M, new_material, lin, MEL, MP

ART = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/'
MECHS = dict(Carillon='Mech03_Carillon', Courser='Mech04_Courser', Thresher='Mech05_Thresher', Theodolite='Mech06_Theodolite')


def glass():
    """windows and lenses: dark, with the sky lying in them in two flat bands"""
    p = ROOT + '/Materials/M_DH_MechGlass'
    if eal.does_asset_exist(p):
        return load(p)
    dm.MPC = dm.make_mpc()
    m = new_material('M_DH_MechGlass')
    g = M(m)
    r = g.node(unreal.MaterialExpressionReflectionVectorWS)
    c = g.custom('float z = R.z + 0.18 * sin(R.x * 5.0 + R.y * 3.0); float3 c = lerp(Deep.rgb, Mid.rgb, smoothstep(0.02, 0.05, z)); return lerp(c, Sky.rgb, smoothstep(0.46, 0.50, z));',
                 [('R', r), ('Deep', g.vp('Deep', lin('#1E2A33'))), ('Mid', g.vp('Mid', lin('#2F6C7C'))), ('Sky', g.vp('Sky', lin('#BFE3DE')))], desc='sky in glass')
    g.out(c, MP.MP_BASE_COLOR)
    g.flat_pbr()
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


def body(short, art, folder, src, sizes, sand):
    tx = dv.textures(art, folder, src=src, small=('B',), grade=(1.25, 1.06))
    mats = [dv.instance('MI_DH_%s_%s' % (short, n), folder, tx, k) for n, k in (('Armour', 'A'), ('Machinery', 'B'))]
    m = dv.skeletal(short, folder, 3, src)
    dv.finish(m, mats, sizes)
    slots(m, dict(Armour=mats[0], Machinery=mats[1], Glass=glass()))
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
    m = body(short, MECHS[short], folder, ART + 'Mecha/', (1.0, 0.34, 0.11), 1.5)
    return blueprint(short, folder, getattr(unreal, 'DH' + short), m)


def dragon():
    folder = ROOT + '/Weapons/DragonsFire'
    m = body('DragonsFire', 'Weapon03_DragonsFire', folder, ART + 'Weapons/', (1.0, 0.30, 0.09), 0)
    return blueprint('DragonsFire', folder, unreal.DHDragonsFire, m)


def all():
    for s in MECHS:
        mech(s)
    dragon()
