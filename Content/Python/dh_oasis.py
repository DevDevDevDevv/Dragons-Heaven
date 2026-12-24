"""dh_oasis.py -- the five oases far out in the desert (meshes: ArtCollection/Tools/dh_city/make_oasis.py, list: Data/oases.json)

meshes()     brings them in: the solid half in the city's material, the green half in the material of the desert plants, which bends in the wind
place()      sets them down in DH_OpenWorld, in place of what an earlier call set down
hlsl(...)    where they are, for the land material (damp sand along the shore) and for what grows (dh_wild)
all()        meshes, place. The land material is built by dh_world_mat."""
import json
import os
import unreal
import dh_city as c

eal = unreal.EditorAssetLibrary
DIR = c.ROOT + '/World/Oases'
FOLDER = 'DH/Oases'
BOOK = os.path.join(unreal.SystemLibrary.get_project_content_directory(), 'DragonsHeaven', 'Data', 'oases.json')


def book():
    return json.load(open(BOOK, encoding='utf-8'))['oases']


def hlsl():
    """declares Pool (x, y, height of the water, reach; metres) and their number"""
    q = book()
    return 'static const float4 Pool[%d] = {%s};\nstatic const int Pools = %d;\n' % (
        len(q), ', '.join('float4(%.2f, %.2f, %.2f, %.2f)' % (o['at']['x'] / 100, o['at']['y'] / 100, o['at']['z'] / 100, o['radius'] / 100) for o in q), len(q))


def meshes():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    out = []
    for o in book():
        n = o['mesh'].split('.')[-1]
        for name, mat, solid in ((n, c.CITY + '/Materials/M_DH_City', True), (n + '_green', c.ROOT + '/Materials/M_DH_Wild', False)):
            p = DIR + '/' + name
            old = c.load(p) if eal.does_asset_exist(p) else None
            d = old and old.get_editor_property('asset_import_data')
            if isinstance(d, unreal.FbxStaticMeshImportData):
                d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
            c.import_file(os.path.join(c.SRC, 'Exports', name + '.fbx'), DIR, name, c._options(solid))
            sm = c.load(p) if eal.does_asset_exist(p) else None
            if not sm:
                out.append((name, 'MISSING'))
                continue
            sm.set_material(0, c.load(mat))
            ns = sm.get_editor_property('nanite_settings')
            ns.set_editor_property('enabled', solid)
            sm.set_editor_property('nanite_settings', ns)
            sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            eal.save_loaded_asset(sm)
            out.append((name, sm.get_num_triangles(0)))
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return out


def place():
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if 'DH_OpenWorld' not in w.get_path_name():
        raise RuntimeError('open DH_OpenWorld first')
    for a in act.get_all_level_actors():
        if str(a.get_folder_path()) == FOLDER:
            act.destroy_actor(a)
    n = 0
    for o in book():
        name = o['mesh'].split('.')[-1]
        for m, solid in ((name, True), (name + '_green', False)):
            a = act.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(o['at']['x'], o['at']['y'], o['at']['z']))
            a.set_actor_label(m.replace('SM_DH_C_', ''))
            a.set_folder_path(FOLDER)
            s = a.static_mesh_component
            s.set_static_mesh(c.load(DIR + '/' + m))
            s.set_editor_property('affect_distance_field_lighting', False)
            if solid:                                                        # outlined like the city's things; grass is not outlined
                a.set_editor_property('is_spatially_loaded', False)          # a few batches in all, and one sees palms from far away
                s.set_render_custom_depth(True)
                s.set_custom_depth_stencil_value(2)
                s.set_custom_primitive_data_vector4(0, unreal.Vector4(1, 1, 1, .4)) if hasattr(s, 'set_custom_primitive_data_vector4') else None
            else:
                s.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                s.set_editor_property('ld_max_draw_distance', 30000.0)
                s.set_editor_property('world_position_offset_disable_distance', 9000)
            n += 1
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return n


def all():
    return meshes(), place()
