"""The civilians: brings the pieces and clips of ArtCollection/Characters/Civilians into Unreal, mixes their one material, and files everything in DA_DH_Civil.

    dh_people.material(); dh_people.queue()      # one piece or clip per editor tick; look at QUEUE['done']
    dh_people.providers(part, parts)             # what lets the graphics card play the clips for a whole crowd
    dh_people.kit()"""
import json
import os
import unreal
import dh_vehicle as dv
import dh_materials as dm
from dhkit import *

SRC = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/Characters/Civilians/'
DIR = ROOT + '/Characters/Civilians'
MP = unreal.MaterialProperty
mel = unreal.MaterialEditingLibrary
CLIPS = ['Idle_A', 'Idle_B', 'Idle_C', 'Idle_Old', 'Talk_A', 'Talk_B', 'Listen', 'Sit_A', 'Sit_Talk', 'Sit_Eat', 'Sell', 'Buy', 'Bench', 'Crank', 'Guard', 'Wave', 'Look', 'Startle',
         'Walk_F', 'Walk_M', 'Walk_Old', 'Carry', 'Flee']                  # the order of EDHCivilClip in DHCivilKit.h


def book():
    return json.load(open(SRC + 'civil.json'))


CODE = r'''
#define UNPACK(V) pow(float3(floor((V) / 65536.0), floor(frac((V) / 65536.0) * 256.0 + 0.001), frac((V) / 256.0) * 256.0) / 255.0, 2.2)
float slot = floor(VC.a * 25.0 + 0.5);
float3 sh = pow(max(VC.rgb, 0.0), 2.2);                                  // painted into the piece: hollows darker, cheeks warmer
Own = 0;
float3 skin = UNPACK(D0);
float3 c = sh;
if (slot < 0.5) { return c; }                                            // a colour of its own: metal, wood, ink
if (slot < 1.5) { c = skin * lerp(float3(1, 1, 1), sh, 0.85); Own = c * 0.70; return c; }
if (slot > 11.5)                                                         // drawn on the skin: lines and lips
{
    float dark = 1 - smoothstep(0.10, 0.34, dot(skin, float3(0.33, 0.33, 0.34)));    // on dark skin the lines go darker still, the lips lighter
    c = slot < 12.5 ? skin * lerp(float3(0.52, 0.42, 0.42), float3(0.30, 0.24, 0.26), dark) : lerp(skin, lerp(float3(0.55, 0.12, 0.09), float3(0.58, 0.24, 0.19), dark), 0.45);
    Own = c * 0.62; return c;
}
if (slot > 10.5) { c = float3(0.86, 0.82, 0.74) * lerp(1.0, 0.72, smoothstep(0.62, 1.0, UV.y) * 0); Own = c * 0.66; return c; }
if (slot > 9.5)                                                          // the iris: dark above, a pupil, one spark of light
{
    float2 p = (UV - 0.5) * 2.0;
    c = UNPACK(D8) * lerp(1.45, 0.42, smoothstep(0.10, 0.80, UV.y));
    c = lerp(c, float3(0.012, 0.012, 0.016), 1 - smoothstep(0.88, 1.0, length(p * float2(2.3, 2.0) + float2(0, -0.15))));
    c = lerp(c, float3(0.02, 0.018, 0.02), smoothstep(0.80, 0.94, length(p)));
    c = lerp(c, float3(0.95, 0.94, 0.90), 1 - smoothstep(0.75, 1.0, length((p - float2(-0.36, 0.44)) * float2(4.2, 3.4))));
    Own = c * 0.70; return c;
}
if (slot > 8.5) { c = UNPACK(D1) * 0.55; Own = c * 0.3; return c; }      // brows
if (slot < 2.5)                                                          // hair: a few flat tones along the locks
{
    c = UNPACK(D1);
    float l = dot(sh, float3(0.33, 0.33, 0.34));
    float gl = smoothstep(0.30, 0.55, sin(UV.x * 34.0 + sin(UV.y * 190.0) * 0.8)) * Near;
    return c * lerp(0.42, 1.06, l) * (1 + 0.18 * gl);
}
float3 main = UNPACK(D2), sec = UNPACK(D3);
c = slot < 3.5 ? main : slot < 4.5 ? sec : slot < 5.5 ? UNPACK(D4) : slot < 6.5 ? UNPACK(D5) : slot < 7.5 ? UNPACK(D6) : UNPACK(D7);
float pat = slot < 3.5 ? fmod(D9, 8.0) : (slot > 5.5 && slot < 6.5) ? floor(D9 / 8.0) : 0;
if (pat > 0.5 && Near > 0.01)                                            // woven and printed cloth, in metres of cloth
{
    float2 u = UV + D10 * 0.01;
    float k = 0;
    if (pat < 1.5) { k = smoothstep(0.30, 0.36, abs(frac(u.y / 0.058) - 0.5)); }                                                    // stripes down
    else if (pat < 2.5) { k = smoothstep(0.36, 0.40, abs(frac(u.x / 0.090) - 0.5)); }                                               // bands round
    else if (pat < 3.5) { k = 0.5 * step(0.30, abs(frac(u.y / 0.085) - 0.5)) + 0.5 * step(0.30, abs(frac(u.x / 0.085) - 0.5)); }    // check
    else if (pat < 4.5) { float2 q = abs(frac(u / 0.074 + float2(0, 0.5 * step(0.5, frac(u.x / 0.148)))) - 0.5); k = 1 - smoothstep(0.17, 0.21, q.x + q.y); }   // lozenges
    else if (pat < 5.5) { k = 1 - smoothstep(0.10, 0.14, abs(frac(u.x / 0.11 + abs(frac(u.y / 0.09) - 0.5) * 0.7) - 0.5)); }         // zigzag
    float3 pc = slot < 3.5 ? sec : c * 0.60;
    c = lerp(c, lerp(c, pc, 0.80), k * Near);
}
float l2 = dot(sh, float3(0.33, 0.33, 0.34));
c *= lerp(0.46, 1.04, l2);
Own = c * 0.10;                                                          // cloth holds a little light, so that nobody is a black shape in the shade
return c;
'''


def material():
    dm.MPC = dm.make_mpc()
    m = new_material('M_DH_Civil', DIR)
    g = dm.M(m)
    vc = g.node(unreal.MaterialExpressionVertexColor)
    rgba = g.node(unreal.MaterialExpressionAppendVector)
    g.link((vc, ''), rgba, 'A')
    g.link((vc, 'A'), rgba, 'B')
    start = (0xE3AD86, 0x4A342A, 0x8E6A8E, 0xE6DCC4, 0xC99A3A, 0x6D7F8C, 0x6B4430, 0xB7573F, 0x3F7F86, 0, 5)
    ins = [('VC', rgba), ('UV', g.uv(0))]
    for i, v in enumerate(start):                       # one figure of a crowd brings its colours with its instance, a figure of its own with its component
        a = g.node(unreal.MaterialExpressionPerInstanceCustomData, const_default_value=-1.0, data_index=i)
        b = g.node(unreal.MaterialExpressionScalarParameter, parameter_name='Data%d' % i, default_value=float(v), use_custom_primitive_data=True, primitive_data_index=i)
        ins.append(('D%d' % i, g.custom('return A < 0 ? B : A;', [('A', a), ('B', b)], out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='colour %d' % i)))
    near = g.custom('return 1 - smoothstep(900.0, 2600.0, length(WP - CamPos));', [('WP', g.wp()), ('CamPos', g.cam())], out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='near')
    ins.append(('Near', near))
    e = g.custom(CODE, ins, desc='DH Civilian Colour')
    o = unreal.CustomOutput()
    o.set_editor_property('output_name', 'Own')
    o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    e.set_editor_property('additional_outputs', [o])
    g.out((e, 'return'), MP.MP_BASE_COLOR)
    g.out((e, 'Own'), MP.MP_EMISSIVE_COLOR)
    g.flat_pbr()
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS)          # faces that speak and blink: without it they are drawn in plain grey
    for u in ('MATUSAGE_INSTANCED_SKINNED_MESH', 'MATUSAGE_INSTANCED_STATIC_MESHES'):
        if hasattr(unreal.MaterialUsage, u):
            print(u, mel.set_material_usage(m, getattr(unreal.MaterialUsage, u)))
    g.done()
    s = mel.get_statistics(load(DIR + '/M_DH_Civil'))
    return s.num_pixel_shader_instructions


def levels(m):
    """hair, face and clothes of a person change their detail at the same distances, 4, 9 and 20 metres, whatever the size of the piece"""
    r = m.get_bounds().sphere_radius / 100
    unreal.DHAssetTools.set_lod_screen_sizes(m, [1.0] + [round(2.0 * r / d, 4) for d in (4., 9., 20.)])


def piece(n):
    ui = unreal.FbxImportUI()
    first = eal.does_asset_exist(DIR + '/Pieces/SK_Civ_face_f1')
    kw = dict(import_mesh=True, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False,
              mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False)
    if first:
        kw['skeleton'] = load(DIR + '/Pieces/SK_Civ_face_f1').get_editor_property('skeleton')
    for k, v in kw.items():
        ui.set_editor_property(k, v)
    d = ui.skeletal_mesh_import_data
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
    d.set_editor_property('import_morph_targets', n[:5] in ('face_', 'beard'))
    d.set_editor_property('use_t0_as_ref_pose', False)
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    old = load(DIR + "/Pieces/SK_Civ_" + n) if eal.does_asset_exist(DIR + "/Pieces/SK_Civ_" + n) else None
    if old:                                              # what is imported over an old piece follows the old piece's own settings
        old.get_editor_property("asset_import_data").set_editor_property("import_morph_targets", n[:5] in ("face_", "beard"))
    m = dv.task('%sExports/SK_Civ_%s.fbx' % (SRC, n), DIR + '/Pieces', 'SK_Civ_' + n, ui)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    ms = []
    for x in m.get_editor_property('materials'):
        x.set_editor_property('material_interface', load(DIR + '/M_DH_Civil'))
        ms.append(x)                                  # the elements are copies: the list has to be built anew
    m.set_editor_property('materials', ms)
    b = sub.get_lod_build_settings(m, 0)
    b.set_editor_property('optimize_for_instancing', True)
    b.set_editor_property('recompute_normals', False)
    b.set_editor_property('recompute_tangents', False)
    sub.set_lod_build_settings(m, 0, b)
    if n[:5] == 'face_':                                 # faces are drawn anew for each distance (cv_head.LODS): a thinned face loses its eyes and brows
        sub.regenerate_lod(m, 1, False, False)
        for i in (1, 2, 3):
            sub.import_lod(m, i, '%sExports/SK_Civ_%s_L%d.fbx' % (SRC, n, i))
            b = sub.get_lod_build_settings(m, i)
            b.set_editor_property('recompute_normals', False)
            b.set_editor_property('recompute_tangents', False)
            sub.set_lod_build_settings(m, i, b)
    else:
        sub.regenerate_lod(m, 4, False, False)
    for i in range(1, 4):
        b = sub.get_lod_build_settings(m, i)
        b.set_editor_property('optimize_for_instancing', True)
        sub.set_lod_build_settings(m, i, b)
    levels(m)
    eal.save_loaded_asset(m, False)
    return n, [sub.get_num_verts(m, i) for i in range(sub.get_lod_count(m))]


def clip(n):
    sk = load(DIR + '/Pieces/SK_Civ_face_f1').get_editor_property('skeleton')
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=False, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=True, create_physics_asset=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION, automated_import_should_detect_type=False, skeleton=sk).items():
        ui.set_editor_property(k, v)
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    a = dv.task('%sExports/A_Civ_%s.fbx' % (SRC, n), DIR + '/Animations', 'A_Civ_' + n, ui)
    return n, a and round(a.get_play_length(), 3)


QUEUE = dict(todo=[], done=[], cb=None)


def queue(ns=None):
    q = QUEUE
    q['todo'] = list(ns) if ns else ['p:' + n for n in book()['pieces']] + ['c:' + n for n in CLIPS]
    q['done'] = []

    def step(dt):
        if not q['todo']:
            unreal.unregister_slate_post_tick_callback(q['cb'])
            q['cb'] = None
            return
        n = q['todo'].pop(0)
        try:
            q['done'].append(piece(n[2:]) if n[0] == 'p' else clip(n[2:]))
        except Exception as ex:
            q['done'].append((n, 'FAILED ' + str(ex)))
    if q['cb'] is None:
        q['cb'] = unreal.register_slate_post_tick_callback(step)
    return len(q['todo'])


def providers(part=0, parts=1):
    out = []
    for n in book()['pieces'][part::parts]:
        p = '%s/Crowd/CP_Civ_%s' % (DIR, n)
        if eal.does_asset_exist(p):
            a = load(p)
        else:
            a = dv.tools.create_asset('CP_Civ_' + n, DIR + '/Crowd', unreal.AnimSequenceTransformProviderData, None)
        seq = []
        for c in CLIPS:
            s = unreal.AnimSequenceTransformProviderSequence()
            s.set_editor_property('sequence', load('%s/Animations/A_Civ_%s' % (DIR, c)))
            seq.append(s)
        a.set_editor_property('skinned_asset', load(DIR + '/Pieces/SK_Civ_' + n))
        a.set_editor_property('sequences', seq)
        a.set_editor_property('bounds_quality', unreal.AnimSequenceBoundsQuality.CONSERVATIVE)      # the finer kinds read the upload memory back: 30 ms a frame for 1,500 tracks
        eal.save_loaded_asset(a, False)
        out.append(n)
    return len(out)


def kit():
    """DA_DH_Civil: everything the crowd needs, in one place."""
    import importlib
    import dh_talk
    importlib.reload(dh_talk)
    b = book()
    p = DIR + '/DA_DH_Civil'
    a = load(p) if eal.does_asset_exist(p) else dv.tools.create_asset('DA_DH_Civil', DIR, unreal.DHCivilKit, None)
    ps = []
    for n in b['pieces']:
        e = unreal.DHCivilPiece()
        e.set_editor_property('name', n)
        e.set_editor_property('mesh', load(DIR + '/Pieces/SK_Civ_' + n))
        e.set_editor_property('crowd', load(DIR + '/Crowd/CP_Civ_' + n))
        ps.append(e)
    a.set_editor_property('pieces', ps)
    a.set_editor_property('clips', [load(DIR + '/Animations/A_Civ_' + c) for c in CLIPS])
    a.set_editor_property('speeds', [float((b['clips'][c].get('speed') or 0) * 100) for c in CLIPS])
    a.set_editor_property('women_names', dh_talk.WOMEN)
    a.set_editor_property('men_names', dh_talk.MEN)
    a.set_editor_property('family_names', dh_talk.FAMILY)
    a.set_editor_property('lines', dh_talk.lines())
    a.set_editor_property('asks', dh_talk.asks())
    eal.save_loaded_asset(a, False)
    return len(ps), len(dh_talk.lines()), list(a.get_editor_property('speeds'))
