"""Brings the clothes from ArtCollection/Characters/Clothing into Unreal: paint, materials, meshes on her skeleton, and the item book.
Order: base() once, then wear(names) in small lots, then her(), then book(). Docs/Clothing.md says how a new garment is made"""
import json
import shutil
import unreal
import dh_character as dc
import dh_vehicle as dv
from dhkit import *
import dh_materials as dm

ART = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'ArtCollection/'
SRC = ART + 'Characters/Clothing/'
DIR = ROOT + '/Clothing'
BOOK = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + 'DragonsHeaven/Data/clothing.json'
HATS = ('WideHat', 'HeadWrap', 'FieldCap', 'Headset')
MP = unreal.MaterialProperty
TC = unreal.TextureCompressionSettings

COLOUR = r'''
// the paint is kept as it lies on the palette: a part of its own (A) and what each of the three dyes adds (B)
float3 K1 = pow(max(Main.rgb, 0), 1 / 2.2), K2 = pow(max(Second.rgb, 0), 1 / 2.2), K3 = pow(max(Trim.rgb, 0), 1 / 2.2);
float2 u = UV1 * float2(1, 1);
float2 w = max(fwidth(u), 1e-5);
int kind = (int)round(Weave);
if (kind > 0) {
  float p = 0, q = 0;
  #define LINE(x, pitch, width, fw) (1 - smoothstep(width - fw / pitch, width + fw / pitch, abs(frac((x) / (pitch)) - 0.5) * 2))
  if (kind == 1) { p = LINE(u.y, 0.026, 0.24, w.y); }
  else if (kind == 2) { p = LINE(u.x, 0.085, 0.34, w.x); q = LINE(u.x + 0.0425, 0.085, 0.06, w.x); }
  else if (kind == 3) { p = 0.5 * LINE(u.x, 0.046, 0.42, w.x) + 0.5 * LINE(u.y, 0.046, 0.42, w.y); q = max(LINE(u.x + 0.023, 0.046, 0.05, w.x), LINE(u.y + 0.023, 0.046, 0.05, w.y)) * 0.7; }
  else if (kind == 4) { float d = abs(frac(u.x / 0.060) - 0.5) + abs(frac(u.y / 0.044) - 0.5); float f = (w.x + w.y) / 0.05;
    p = 1 - smoothstep(0.045, 0.045 + f, abs(d - 0.36)); q = 1 - smoothstep(0.12, 0.12 + f, d); }
  else { float z = u.x / 0.060 + abs(frac(u.y / 0.050) - 0.5) * 0.9; float f = (w.x + w.y) / 0.055; float s = abs(frac(z) - 0.5) * 2;
    p = 1 - smoothstep(0.36, 0.36 + 2 * f, s); q = 1 - smoothstep(0.05, 0.05 + 2 * f, abs(s - 0.62)); }
  float far = saturate(1.6 - max(w.x, w.y) / 0.016);      // too small to see: the mean of it
  K1 = lerp(K1, K2, lerp(0.3, p, far) * 0.92);
  K1 = lerp(K1, K3, q * far * 0.9);
}
float3 c = A.rgb + 1.8 * (B.r * K1 + B.g * K2 + B.b * K3);
c = pow(max(c, 0), 2.2) * Grade;
float l = dot(c, float3(0.3, 0.59, 0.11));                // the painted light burns out pale cloth and shouts in strong dyes: both a little calmer
c = max(lerp(l.xxx, c, 0.84), 0) / (1 + 0.60 * max(0, l - 0.42));
'''
OWN = r'''
// her own clothes keep their painting: what is there of the old dye (Key) is taken out and the new one put in
float3 K0 = pow(max(Key.rgb, 0), 1 / 2.2), K1 = pow(max(Main.rgb, 0), 1 / 2.2);
float3 t = pow(max(Base.rgb / Grade, 0), 1 / 2.2);
float b = dot(t, K0) / dot(K0, K0);
float3 rest = t - b * K0;
float s = 1 - smoothstep(0.14, 0.34, length(rest) / (length(t) + 0.05));
float3 c = pow(max(lerp(t, b * K1 + rest, s), 0), 2.2) * Grade;
'''
FINISH = r'''
float LocalZ = ((WP.z - ObjPos.z) * 0.01 + SkirtBase) / SkirtScale;
c *= lerp(0.72, 1.0, ORM.r);
c = lerp(c, c * 0.85 + 0.05, ORM.b * 0.6);
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, WP.xy * 0.01 / 3.0);
float skirt = 1 - smoothstep(0.1, 1.3 + n1.r * 1.2, LocalZ);
skirt = max(skirt, Settled * 0.62 * smoothstep(0.46, 0.66, n1.r * 0.6 + n1.g * 0.4 + (1 - smoothstep(1.0, 9.0, LocalZ)) * 0.10));
return lerp(c, SandCol.rgb, skirt * 0.55);
'''


def picture(g, k):
    """one painted sheet of a garment"""
    t = dv.task('%sTextures/T_Wear_%s_%s.png' % (SRC, g, k), DIR + '/Textures', 'T_Wear_%s_%s' % (g, k))
    skin = g == 'Skin' and k == 'A'
    t.set_editor_property('srgb', skin)
    t.set_editor_property('compression_settings', TC.TC_NORMALMAP if k == 'N' else TC.TC_BC7 if k in 'AB' and not skin else TC.TC_DEFAULT)
    if k == 'N':
        t.set_editor_property('flip_green_channel', True)
        t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_CHARACTER_NORMAL_MAP)
    if skin:
        t.set_editor_property('adjust_brightness', 1.6)
        t.set_editor_property('adjust_saturation', .98)
    eal.save_loaded_asset(t, False)
    return t


def master(name, code, first, own=False):
    m = new_material(name, DIR if not own else dc.DIR, two_sided=True)
    g = dm.M(m)
    S = lambda n, t, s: g.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=n, texture=t, sampler_type=s)
    LC, N = dm.ST.SAMPLERTYPE_LINEAR_COLOR, dm.ST.SAMPLERTYPE_NORMAL
    orm, nrm = S('ORMTex', first['ORM'], LC), S('NormalTex', first['N'], N)
    ins = [('Main', g.vp('Main', (.35, .30, .22, 1))), ('Second', g.vp('Second', (.5, .45, .35, 1))), ('Trim', g.vp('Trim', (.2, .12, .08, 1))), ('Grade', g.sp('Grade', 1.6))]
    if own:
        ins += [('Key', g.vp('Key', (1, 1, 1, 1))), ('Base', S('BaseColorTex', first['A'], dm.ST.SAMPLERTYPE_COLOR))]
    else:
        ins += [('A', S('PaintATex', first['A'], LC)), ('B', S('PaintBTex', first['B'], LC)), ('UV1', g.uv(1)), ('Weave', g.sp('Weave', 0))]
    ins += [('Settled', dm._settled(g)), ('WP', g.wp()), ('ObjPos', g.objpos()), ('ORM', orm), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('SandCol', g.col('SandCol', 'SandA')), ('SkirtBase', g.sp('SkirtBase', 0.95)), ('SkirtScale', g.sp('SkirtScale', 0.35 / 1.9))]
    g.out(g.custom(code + FINISH, ins, desc='DH Cloth Colour'), MP.MP_BASE_COLOR)
    g.out(g.custom('return normalize(lerp(float3(0, 0, 1), N.xyz, Amount));', [('N', nrm), ('Amount', g.sp('NormalAmount', 0.22))], desc='soft normal'), MP.MP_NORMAL)
    g.flat_pbr()
    # Gloss is the shine of the cloth; what is metal shines on its own
    g.out(g.custom('return lerp(1.0, clamp(0.96 - 0.42 * (1 - ORM.g) - 0.26 * ORM.b, 0.42, 0.92), max(Gloss, step(0.3, ORM.b)) * lerp(0.4, 1.0, ORM.r));', [('ORM', orm), ('Gloss', g.sp('Gloss', 0.0))],
                   out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='what shines'), MP.MP_ROUGHNESS)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS)
    return g.done()


def base():
    """the two materials, and the one for her own clothes in other colours"""
    first = {k: picture('LinenShirt', k) for k in ('A', 'B', 'ORM', 'N')}
    m = master('M_DH_Garment', COLOUR, first)
    T = {k: load(dc.DIR + '/Textures/T_Character01_Avocet_B_' + s) for k, s in (('A', 'BaseColor'), ('ORM', 'ORM'), ('N', 'Normal'))}
    o = master('M_DH_GarmentOwn', OWN, T, True)
    body = load(dc.DIR + '/SK_Avocet').get_bounds()
    sk = dict(SkirtBase=body.origin.z * .01, SkirtScale=.35 / 1.9)
    i = mi('MI_DH_Avocet_ClothDyed', o, dc.DIR, scalars=sk, textures=dict(BaseColorTex=T['A'], ORMTex=T['ORM'], NormalTex=T['N']))
    eal.save_loaded_asset(i, False)
    print('materials', [mel.get_statistics(x).num_pixel_shader_instructions for x in (m, o)], sk)


GLASS = r'''
// tinted glass that is seen through: what lies behind it is multiplied by its colour, so eyes stay eyes by day and by night. Deeper where the glass
// turns away, and one slanted streak where the light slides over it
float3 n = normalize(N), v = normalize(V), r = reflect(-v, n);
float f = pow(1 - saturate(dot(n, v)), 2);
float s = r.z * 1.3 + dot(r, normalize(cross(v, float3(0, 0, 1)))) * .8;
float streak = smoothstep(.02, 0, abs(s - .62) - .10) + .7 * smoothstep(.02, 0, abs(s - .90) - .035);
return lerp(lerp(Glass.rgb, Glass.rgb * .55, f), Shine.rgb, saturate(streak) * .5);
'''


def glass():
    """the visor's glass. Drawn after the painting pass, which would paint the skin behind it anew and lose the tint"""
    m = new_material('M_DH_Glass', DIR)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MODULATE)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    g = dm.M(m)
    g.out(g.custom(GLASS, [('N', g.node(unreal.MaterialExpressionVertexNormalWS)), ('V', g.node(unreal.MaterialExpressionCameraVectorWS)), ('Glass', g.vp('Glass', (1.0, .60, .26, 1))), ('Shine', g.vp('Shine', (1.5, 1.35, 1.1, 1)))],
                   desc='DH Glass'), MP.MP_EMISSIVE_COLOR)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    return g.done()


LINES = r'''
// the mouth and the shadow under the nose, drawn once more over the painted ones. Both are finer than a dot of the picture as soon as she stands a few
// steps away, and a face without them is an empty mask: so they never get thinner than Reach dots, up to a limit
float3 c = Base.rgb;
if (Amount <= 0) return c;
float2 p = (UV - Mouth.xy) / Mouth.zw;                          // metres from the middle of the mouth, across and up
float d = length(float2(ddx(p.y), ddy(p.y)));                   // metres in one dot of the picture
float e = sqrt(saturate(1 - p.x * p.x / (.0112 * .0112)));
float h = clamp(d * Reach, .00062, .0021);
float k = smoothstep(.6, -.6, (abs(p.y) - h * e) / max(d, .0002)) * step(.05, e);
c = lerp(c, Ink.rgb, k * Amount);
float2 q = (UV - Nose.xy) / Nose.zw;
float far = saturate((d - .0008) / .0016);                      // close by the painted mark does
float2 r = float2(clamp(d * 1.1, .0024, .0042), clamp(d * Reach * .8, .0007, .0017));
q = (q - float2(.0030, -.0010)) / r;
c = lerp(c, c * Shadow.rgb, smoothstep(1.25, .75, length(q)) * far * Amount);
return c;
'''
# where the mouth and the nose lie on her painted sheet: place, and units of the sheet in a metre across and up (ArtCollection/Tools/dh_wear/wr_face.py)
FACE = dict(Mouth=(.32621, .82746, .7081, -1.2866), Nose=(.32621, .79498, .6009, -1.5234))


def face():
    """her own skin only: M_DH_Face draws mouth and nose so that they hold at the distance she is played from"""
    b = load(ROOT + '/Materials/M_DH_Face')
    colour = [x for x in mel.get_inputs_for_material_expression(b, mel.get_material_property_input_node(b, MP.MP_BASE_COLOR)) if isinstance(x, unreal.MaterialExpressionCustom)][0]
    old = mel.get_inputs_for_material_expression(b, colour)[0]
    g = dm.M(b)
    if isinstance(old, unreal.MaterialExpressionCustom):
        old.set_editor_property('code', LINES)
        for x in mel.get_inputs_for_material_expression(b, old):
            if isinstance(x, unreal.MaterialExpressionVectorParameter) and str(x.get_editor_property('parameter_name')) in FACE:
                g.link(x, old, str(x.get_editor_property('parameter_name')), 'RGBA')          # all four numbers, not the colour alone
    else:
        n = g.custom(LINES, [('Base', old), ('UV', g.uv(0)), ('Mouth', (g.vp('Mouth', (0, 0, 1, 1)), 'RGBA')), ('Nose', (g.vp('Nose', (0, 0, 1, 1)), 'RGBA')), ('Ink', g.vp('Ink', (.050, .014, .012, 1))),
                             ('Shadow', g.vp('NoseShadow', (.50, .30, .25, 1))), ('Reach', g.sp('Reach', .8)), ('Amount', g.sp('Lines', 0.0))], desc='DH Face Lines')
        print('joined', mel.connect_material_expressions(n, '', colour, 'Base'))
    mel.recompile_material(b)
    eal.save_loaded_asset(b, False)
    i = load(dc.DIR + '/MI_DH_Avocet_Skin')
    for k, v in FACE.items():
        mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*v))
    mel.set_material_instance_scalar_parameter_value(i, 'Lines', 1.0)
    mel.update_material_instance(i)
    eal.save_loaded_asset(i, False)
    print('FACE', [mel.get_statistics(x).num_pixel_shader_instructions for x in (b, i)])


def material(g):
    t = {k: picture(g, k) for k in (('A', 'ORM', 'N') if g == 'Skin' else ('A', 'B', 'ORM', 'N'))}
    if g == 'Skin':
        i = mi('MI_Wear_Skin', load(ROOT + '/Materials/M_DH_Face'), DIR, scalars=dict(Sat=.66), vectors=dict(Tint=(1.10, 1.10, 1.10, 1)), textures=dict(BaseColorTex=t['A'], ORMTex=t['ORM'], NormalTex=t['N']))
    else:
        i = mi('MI_Wear_' + g, load(DIR + '/M_DH_Garment'), DIR, scalars=dict(SkirtBase=load(dc.DIR + '/SK_Avocet').get_bounds().origin.z * .01), textures=dict(PaintATex=t['A'], PaintBTex=t['B'], ORMTex=t['ORM'], NormalTex=t['N']))
    eal.save_loaded_asset(i, False)
    return i


def mesh(g, m=None):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_materials=False, import_textures=False, import_animations=False, create_physics_asset=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH, automated_import_should_detect_type=False, skeleton=load(dc.DIR + '/SK_Avocet').get_editor_property('skeleton')).items():
        ui.set_editor_property(k, v)
    d = ui.skeletal_mesh_import_data
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property('import_morph_targets', False)
    d.set_editor_property('use_t0_as_ref_pose', False)
    d.set_editor_property('update_skeleton_reference_pose', False)
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    s = dv.task('%sExports/SK_Wear_%s.fbx' % (SRC, g), DIR, 'SK_Wear_' + g, ui)
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 1')
    m, hair = m or load(DIR + '/MI_Wear_' + g), load(dc.DIR + '/MI_DH_Avocet_Hair')
    out = []
    for x in s.get_editor_property('materials'):
        x.set_editor_property('material_interface', hair if str(x.material_slot_name).startswith('W_Hair') else load(DIR + '/M_DH_Glass') if str(x.material_slot_name).startswith('W_Glass') else m)
        out.append(x)
    s.set_editor_property('materials', out)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    sub.regenerate_lod(s, 3, False, False)
    unreal.DHAssetTools.set_lod_screen_sizes(s, [1.0, .42, .16])
    eal.save_loaded_asset(s, False)
    return [str(x.material_slot_name) for x in out], [sub.get_num_verts(s, i) for i in range(sub.get_lod_count(s))], len(s.get_editor_property('skeleton').get_name())


def wear(names, meshes_only=False):
    for g in names.split('+'):
        print(g, mesh(g, None if meshes_only else material(g)))


def her():
    """her body again, with its clothes in parts that can be taken off (ArtCollection/Tools/dh_wear/wr_split.py). Reimport, not import: that keeps
    skeleton, face shapes and the materials of slots that stay"""
    m = load(dc.DIR + '/SK_Avocet')
    p = unreal.ImportAssetParameters()
    p.set_editor_property('is_automated', True)
    unreal.InterchangeManager.get_interchange_manager_scripted().reimport_asset(m, p)
    sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for i in (1, 2):
        print('LOD', i, sub.import_lod(m, i, '%sExports/SK_Avocet_LOD%d.fbx' % (dc.SRC, i)))
    out = []
    for x in m.get_editor_property('materials'):                                  # MI_Avocet_Cloth_Sleeve: paint, part
        x.set_editor_property('material_interface', load(dc.DIR + '/MI_DH_Avocet_' + str(x.material_slot_name).split('_')[2]))
        out.append(x)
    m.set_editor_property('materials', out)
    unreal.DHAssetTools.set_lod_screen_sizes(m, [1.0, .42, .16])
    eal.save_loaded_asset(m, False)
    print([str(x.material_slot_name) for x in out], 'face shapes', len(m.get_all_morph_target_names()))


def book():
    """the item book, once everything in it exists"""
    b = json.load(open(ART + 'Tools/dh_wear/_book.json', encoding='utf8'))
    lost = [g['mesh'] for g in b['garments'] if g.get('mesh') and not eal.does_asset_exist(g['mesh'].split('.')[0])]
    assert not lost, lost
    shutil.copyfile(ART + 'Tools/dh_wear/_book.json', BOOK)
    print(len(b['garments']), 'garments in the book')
