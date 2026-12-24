"""dh_homes.py -- the homes that can be hers, in the editor

furniture(only=None)   the pieces of furniture and the leaves of the front doors, to City/Homes
shells()               the hollow houses, to City/Meshes; dh_city.place() sets them down instead of the solid ones
ghost()                the see-through skin of a piece that is being placed
all()                  the three of them. Then, once: dh_city.clear(), dh_city.place()
The meshes come from make_homes.py, and so do furniture.json and homes.json."""
import json
import os
import unreal
import dh_city as c

eal, mel = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
HOMES = c.CITY + '/Homes'
DATA = os.path.join(unreal.SystemLibrary.get_project_content_directory(), 'DragonsHeaven', 'Data')


def _read(n):
    return json.load(open(os.path.join(DATA, n), encoding='utf-8'))


def houses():
    """where a hollow house stands in place of a solid one: (x, y) in the plan, to a tenth of a metre -> its mesh"""
    return {(round(h['at']['x'] / 100 - c.CX, 1), round(h['at']['y'] / 100 - c.CY, 1)): h['shell'] for h in _read('homes.json')['homes']}


def names():
    return [p['mesh'].split('.')[-1] for p in _read('furniture.json')['pieces']] + sorted({s['leaf'].split('.')[-1] for s in _read('homes.json')['shells']})


def furniture(only=None):
    ns = [n for n in names() if not only or n in only]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    bad = []
    for n in ns:
        p = HOMES + '/' + n
        old = c.load(p) if eal.does_asset_exist(p) else None
        d = old and old.get_editor_property('asset_import_data')
        if isinstance(d, unreal.FbxStaticMeshImportData):
            d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
        c.import_file(os.path.join(c.SRC, 'Exports', n + '.fbx'), HOMES, n, c._options(True))
        sm = c.load(p) if eal.does_asset_exist(p) else None
        if not sm:
            bad.append(n)
            continue
        sm.set_material(0, c.load(c.CITY + '/Materials/M_DH_City'))
        s = sm.get_editor_property('nanite_settings')                        # few triangles, and the see-through skin wants a common mesh
        if s.get_editor_property('enabled'):
            s.set_editor_property('enabled', False)
            sm.set_editor_property('nanite_settings', s)
        eal.save_loaded_asset(sm)
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return len(ns) - len(bad), 'missing', bad


def shells():
    out = c.meshes(only=['SM_DH_C_' + s['id'] for s in _read('homes.json')['shells']])
    for s in _read('homes.json')['shells']:
        sm = c.load(c.CITY + '/Meshes/SM_DH_C_' + s['id'])
        # a picture hangs on the wall one sees and not in the window beside it: fine rays have to meet the wall itself
        sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
        n = sm.get_editor_property('nanite_settings')
        n.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.RELATIVE_ERROR)
        n.set_editor_property('fallback_relative_error', 0.)
        sm.set_editor_property('nanite_settings', n)
        eal.save_loaded_asset(sm)
    return out


def ghost():
    p = HOMES + '/M_DH_Ghost'
    m = c.load(p) if eal.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_DH_Ghost', HOMES, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    t = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 0)
    t.set_editor_property('parameter_name', 'Tone'), t.set_editor_property('default_value', unreal.LinearColor(.16, .62, .50, 1))
    f = mel.create_material_expression(m, unreal.MaterialExpressionFresnel, -500, 260)
    f.set_editor_property('exponent', 2.), f.set_editor_property('base_reflect_fraction', .0)
    a = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -250, 260)
    a.set_editor_property('const_a', .34), a.set_editor_property('const_b', .85)
    mel.connect_material_expressions(f, '', a, 'Alpha')
    mel.connect_material_property(t, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR), mel.connect_material_property(a, '', unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return p


def all():
    return ghost(), shells(), furniture()
