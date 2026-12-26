"""Engines: the materials of what stands in the nozzles, of the exhaust, of the hot air behind it and of the light it throws. UDHEngineComponent (DHEngine.cpp) puts them on the
machines; colours, sizes and strengths are in Data/engines.json, written by table() below or by hand, and dh.Engines reads them again in play.

    import dh_engine; dh_engine.build()          meshes and materials, never while the game plays
    dh_engine.table()                            writes engines.json out of KINDS and MACHINES

M_DH_Engine       what stands in the nozzle. Vertex colour: paint, alpha in tenths what it is (10 paint, 8 metal, 7 dark, 3 conduit, 2 lamp, 1 core); UV0: turns, gets hot.
                  What glows has no base colour, so the paint pass leaves it as it is; hot metal goes over into glow in brushed steps.
M_DH_EnginePlume  the exhaust: solid paint in four steps, with knots, torn at its end.
M_DH_EngineAir    hot air as it is drawn: a few pale strokes that waver.
M_DH_EngineWash   the light, painted: a ball round the nozzle; what lies in it takes the colour of the fire in brushed steps by how near it is and how far it is turned to it.
                  It reads the same buffers as the paint pass and lies on top of it, so it shows in full sunlight too, where the paint pass asks lights only for their strength."""
import json
import os
import unreal
import dh_materials as dm
import dh_night
from dh_blast import NOISE, import_file, grow
from dh_fire import Sys, W1, SOOT, _drift, mat
from dhkit import ROOT, load, new_material, eal, mel

FX = ROOT + '/FX'
HOME = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = HOME + 'ArtCollection/FX/Exports/'
JSON = HOME + 'Content/DragonsHeaven/Data/engines.json'
MESHES = ['SM_DH_Engine_' + n for n in ('Bell', 'Pod', 'Twin', 'Basket', 'Reed', 'Tusk', 'Mantle', 'Hearth', 'Lift', 'Tank', 'Pipe', 'Ship', 'Rudder')] + ['SM_DH_EngineFlame', 'SM_DH_EngineWash']
F1, F3, F4 = (getattr(unreal.CustomMaterialOutputType, 'CMOT_FLOAT%d' % i) for i in (1, 3, 4))
SM, BM, MP = unreal.MaterialShadingModel, unreal.BlendMode, unreal.MaterialProperty

STEPS = r'''
float3 warm = lerp(Mid.rgb, Core.rgb, 0.55);
#define DHFIRE(h) lerp(lerp(lerp(Edge.rgb, Mid.rgb, smoothstep(0.40, 0.45, (h))), warm, smoothstep(0.62, 0.67, (h))), Core.rgb, smoothstep(0.84, 0.89, (h)))
'''

TURN = r'''
float s, c;
sincos(Turn, s, c);
float2 q = LP.yz;
return UV0.x > 0.5 ? float3(0, q.x * c - q.y * s - q.x, q.x * s + q.y * c - q.y) : float3(0, 0, 0);
'''

# rgb what shines, a how much of the place shines
BODY_GLOW = STEPS + r'''
float kind = floor(VC.a * 10.0 + 0.5);
float a = atan2(LP.z, LP.y) / 6.2831853, x = LP.x * 0.01 / Unit;
float f = saturate(dot(normalize(VN), normalize(Cam)));
float n = N.f3(float3(LP.x * Grain - Flow * 2.4, LP.yz * Grain) + Seed * 7.0);
float E = saturate(Life * (kind < 1.5 ? 0.50 : 0.36) + Power * 0.80);
float3 col = 0;
float on = 0;
if (kind < 1.5)                                                // the core: boiling paint, brightest where one looks straight into it
{
  float h = f * 0.52 + (n - 0.5) * 0.85 + 0.10 + E * 0.42;
  col = lerp(Edge.rgb * 0.30, DHFIRE(h), smoothstep(0.02, 0.20, E)) * lerp(0.95, 1.12, saturate(Power));
  on = 1;
}
else if (kind < 2.5)                                           // small lamps burn as soon as somebody is in it
{
  col = lerp(Edge.rgb * 0.22, lerp(Mid.rgb, Core.rgb, step(0.45, f)), Life);
  on = 1;
}
else if (kind < 3.5)                                           // conduits: beads of light run along them, faster the harder it works
{
  float b = frac(x * Dense - Flow + floor(a * 12.0 + 0.5) * 0.37 + Seed);
  float bead = smoothstep(0.0, 0.10, b) * (1 - smoothstep(0.22, 0.60, b));
  col = lerp(Edge.rgb * 0.35, lerp(Edge.rgb, Mid.rgb, 0.75), E);
  col = lerp(col, lerp(Mid.rgb, Core.rgb, saturate(0.35 + E * 0.6)), bead * saturate(0.25 + E));
  col *= lerp(0.62, 1.0, smoothstep(0.34, 0.42, f + (n - 0.5) * 0.2));
  on = 1;
}
else                                                           // metal takes up heat and gives it back slowly
{
  float h = (1 - UV0.y) * Heat * 1.18 + (n - 0.5) * 0.34 * saturate(Heat * 2.0) - (kind > 9.5 ? 0.12 : 0.0);
  on = smoothstep(0.44, 0.47, h);
  col = lerp(Edge.rgb * 0.62, lerp(Edge.rgb, Mid.rgb, 0.55), smoothstep(0.62, 0.66, h));
  col = lerp(col, warm, smoothstep(0.84, 0.88, h));
}
return float4(col, on);
'''

BODY_PAINT = r'''
float kind = floor(VC.a * 10.0 + 0.5);
float a = atan2(LP.z, LP.y) / 6.2831853;
float4 t = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 2.0 + Seed, LP.x * 0.006 / Unit), 0);
float4 t2 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 5.0, LP.x * 0.021 / Unit + Seed), 0);
float3 c = VC.rgb * lerp(0.80, 1.12, t.g);
c = lerp(c, float3(0.20, 0.17, 0.145), smoothstep(0.60, 0.64, t2.b) * step(9.5, kind) * 0.8);          // paint has come off
c = lerp(c, c * float3(0.44, 0.36, 0.32), smoothstep(0.42, 0.56, t.b + (1 - UV0.y) * 0.22) * 0.42 * saturate(1.10 - UV0.y));        // soot and burnt colours
c = lerp(c, c * float3(0.92, 0.80, 1.10), smoothstep(0.52, 0.56, t2.g) * step(kind, 8.5) * step(7.5, kind) * (1 - UV0.y) * 0.7);
return c * (1 - G.a);
'''

# the outline of the exhaust, as a share of its radius
SHAPE = r'''
float u = UV0.x;
float knot = cos((u * Knots - Flow * 0.35) * 6.2831853) * 0.5 + 0.5;
float2 rim = float2(cos(UV0.y * 6.2831853), sin(UV0.y * 6.2831853));
'''
PLUME_WPO = SHAPE + r'''
float n = N.n(float3(u * 3.0 - Flow * 5.0, rim * 1.3 + Seed * 9.0)) - 0.5;
float r = lerp(Throat, 1.0, smoothstep(0.0, 0.14, u)) * pow(saturate(1.0 - u), Taper) * (1.0 + Flare * u);
r *= 1.0 - Pinch * knot * (1.0 - u) * smoothstep(0.02, 0.16, u);
r *= 1.0 + n * Wave * (0.15 + u);
return normalize(VN) * Rad * (r - 1.0);
'''
PLUME_COL = SHAPE + STEPS + r'''
float f = saturate(dot(normalize(VN), normalize(Cam)));
float n = N.f3(float3(u * 3.4 - Flow * 6.0, rim * 1.6 + Seed * 9.0));
float h = (1.0 - u) * 0.62 + f * 0.36 + (n - 0.5) * 0.75 + Pinch * (knot - 0.35) * (1.0 - u * 0.7) * 1.5 - 0.13 + saturate(Power) * 0.10;
return DHFIRE(h);
'''
PLUME_MASK = SHAPE + r'''
float n = N.f3(float3(u * 4.2 - Flow * 7.0, rim * 1.9 + Seed * 9.0 + 3.0));
return 0.5 + (n * Tear + 1.10 - 0.55 * Tear - u * 1.02) * 4.0;
'''

AIR_WPO = r'''
float u = UV0.x;
float n = N.n(float3(u * 3.0 - T * 2.6, UV0.y * 6.0, Seed)) - 0.5;
return normalize(VN) * Rad * (lerp(0.55, 1.25, u) * (1.0 + n * 0.5 * u) - 1.0);
'''
AIR = r'''
float u = UV0.x;
float w = (N.n(float3(u * 4.0 - T * 3.2, UV0.y * 5.0, Seed)) - 0.5) * 0.16;
float k = (UV0.y + w) * 11.0;
float strand = abs(frac(k) - 0.5) * 2.0;
float whole = smoothstep(0.50, 0.60, N.n(float3(u * 6.0 - T * 4.4, floor(k) * 3.1, Seed + 5.0)));
float f = saturate(dot(normalize(VN), normalize(Cam)));
return (1.0 - smoothstep(0.07, 0.20, strand)) * whole * saturate(Power) * 0.34 * smoothstep(0.02, 0.22, u) * (1.0 - smoothstep(0.55, 1.0, u)) * smoothstep(0.10, 0.45, f);
'''

WASH = r'''
float3 ray = WP - CamPos;
float3 P = CamPos + ray * (SD.r / max(PD, 1.0));
float3 rd = normalize(ray), ax = normalize(Axis);
float lb = dot(Base.rgb, float3(0.30, 0.59, 0.11));
// ---- what lies about: how near, and is it turned to the fire; the fire is as long as the exhaust
float3 v = Pos + ax * clamp(dot(P - Pos, ax), 0.0, Long) - P;
float d = length(v);
float3 Nn = normalize(Norm.xyz);
float turned = saturate(dot(Nn, v / max(d, 1.0)) * 0.66 + 0.34);
float3 an = abs(Nn);
float2 on = (an.z > max(an.x, an.y) ? P.xy : an.x > an.y ? P.yz : P.xz) / 420.0;
float4 br = Texture2DSampleLevel(PaintTex, PaintTexSampler, on, 0);
float fall = saturate(1.0 - d / Radius);
float L = fall * fall * turned * Power * Gain * lerp(0.76, 1.0, Night) * (1.0 + (br.g - 0.5) * 0.55 + (br.b - 0.5) * 0.3);
float s = 0.30 * smoothstep(0.050, 0.075, L) + 0.28 * smoothstep(0.17, 0.21, L) + 0.24 * smoothstep(0.40, 0.46, L) + 0.18 * smoothstep(0.80, 0.90, L);
s *= Cover * lerp(0.82, 1.0, Night) * step(0.004, lb) * step(d, Radius);
float3 hue = lerp(Far.rgb, Light.rgb, smoothstep(0.15, 0.55, L));
hue = lerp(hue, lerp(Light.rgb, Core.rgb, 0.55), smoothstep(0.55, 1.30, L));
// red light in the violet shadow of the day turns pink on the sand: there it goes over to gold
hue = lerp(hue, float3(1.0, 0.76, 0.38) * max(hue.r, 0.8), (1.0 - Night) * 0.62 * saturate(Nn.z * 1.6 - 0.6) * step(Light.b, Light.r * 0.8));
float3 lit = Base.rgb * hue * lerp(1.15, 1.45, smoothstep(0.3, 1.0, L)) + hue * 0.035;
// ---- a breath of it in the air
float3 c = Pos + ax * Long * 0.3 - CamPos;
float t = dot(c, rd);
float h = length(c - rd * t);
float air = pow(saturate(1.0 - h / (Radius * 0.42)), 3.0) * Air * saturate(Power) * smoothstep(-Radius * 0.1, Radius * 0.1, length(ray) * SD.r / max(PD, 1.0) - t);
float whole = s + air * (1.0 - s);
return float4((lit * s + Light.rgb * air * (1.0 - s)) / max(whole, 0.001), whole);
'''


def _own(g, name, index, value=0.0):
    """a number that every part has for itself (DHEngine.cpp sets it)"""
    e = g.sp(name, value)
    e.set_editor_property('use_custom_primitive_data', True)
    e.set_editor_property('primitive_data_index', index)
    return e


def _hues(g, names):
    d = dict(Core=(1, .93, .72, 1), Mid=(1, .56, .14, 1), Edge=(.72, .14, .03, 1), Light=(1, .50, .17, 1), Far=(.80, .22, .06, 1))
    return [(k, g.vp(k, d[k])) for k in names]


def _begin(name, blend, shading, two=False, after=False):
    m = new_material(name, folder=FX, blend=blend, shading=shading, two_sided=two)
    if after:
        m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    return m, dm.M(m)


def _local(g):
    return g.node(unreal.MaterialExpressionLocalPosition)


def _to_world(g, e):
    t = g.node(unreal.MaterialExpressionTransform)
    t.set_editor_property('transform_source_type', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
    t.set_editor_property('transform_type', unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.link(e, t)
    return t


def body():
    m, g = _begin('M_DH_Engine', BM.BLEND_OPAQUE, SM.MSM_DEFAULT_LIT)
    vc = g.node(unreal.MaterialExpressionVertexColor)
    lp, uv, seed = _local(g), g.uv(0), _own(g, 'Seed', 1)
    v4 = g.custom('return float4(A, B);', [('A', vc), ('B', (vc, 'A'))], out_type=F4, desc='paint and kind')
    unit = g.sp('Unit', 1.0)
    glow = g.custom(NOISE + BODY_GLOW, [('VC', v4), ('LP', lp), ('UV0', uv), ('VN', g.vnorm()), ('Cam', g.node(unreal.MaterialExpressionCameraVectorWS)), ('Power', _own(g, 'Power', 0)),
                                        ('Seed', seed), ('Heat', _own(g, 'Heat', 3)), ('Life', _own(g, 'Life', 4)), ('Flow', _own(g, 'Flow', 5)), ('Grain', g.sp('Grain', 0.09)),
                                        ('Dense', g.sp('Dense', 3.0)), ('Unit', unit)] + _hues(g, ('Core', 'Mid', 'Edge')), out_type=F4, desc='DH Engine glow')
    g.out(g.custom('return G.rgb * G.a * 1.0;', [('G', glow)], desc='shines'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom(BODY_PAINT, [('VC', v4), ('LP', lp), ('UV0', uv), ('Seed', seed), ('Unit', unit), ('G', glow), ('PaintTex', g.tobj('T_DH_PaintNoise'))], desc='DH Engine paint'), MP.MP_BASE_COLOR)
    g.flat_pbr()
    g.out(g.custom('return VC.a > 0.95 ? 0.80 : 0.62;', [('VC', v4)], out_type=F1, desc='metal takes strokes of light'), MP.MP_ROUGHNESS)
    g.out(_to_world(g, g.custom(TURN, [('LP', lp), ('UV0', uv), ('Turn', _own(g, 'Turn', 2))], desc='turns')), MP.MP_WORLD_POSITION_OFFSET)
    return g.done()


def plume():
    m, g = _begin('M_DH_EnginePlume', BM.BLEND_MASKED, SM.MSM_UNLIT)
    ins = [('UV0', g.uv(0)), ('Seed', _own(g, 'Seed', 1)), ('Flow', _own(g, 'Flow', 5)), ('Knots', g.sp('Knots', 3.0)), ('Pinch', g.sp('Pinch', 0.3))]
    vn = ('VN', g.vnorm())
    power = ('Power', _own(g, 'Power', 0))
    g.out(g.custom(NOISE + PLUME_COL, ins + [vn, power, ('Cam', g.node(unreal.MaterialExpressionCameraVectorWS))] + _hues(g, ('Core', 'Mid', 'Edge')), desc='flame'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom(NOISE + PLUME_MASK, ins + [('Tear', g.sp('Tear', 1.0))], out_type=F1, desc='torn'), MP.MP_OPACITY_MASK)
    g.out(g.custom(NOISE + PLUME_WPO, ins + [vn, ('Rad', _own(g, 'Rad', 2, 30.0)), ('Throat', g.sp('Throat', 0.66)), ('Taper', g.sp('Taper', 0.62)), ('Flare', g.sp('Flare', 0.0)), ('Wave', g.sp('Wave', 0.5))],
                   desc='tongue'), MP.MP_WORLD_POSITION_OFFSET)
    return g.done()


def air():
    m, g = _begin('M_DH_EngineAir', BM.BLEND_TRANSLUCENT, SM.MSM_UNLIT, after=True)
    t, seed, uv, vn = g.node(unreal.MaterialExpressionTime), _own(g, 'Seed', 1), g.uv(0), g.vnorm()
    g.out(g.custom('return H.rgb * FxTint.rgb;', [('H', g.vp('Haze', (.93, .84, .66, 1))), ('FxTint', dh_night.ask(g, 'FxTint'))], desc='pale'), MP.MP_EMISSIVE_COLOR)
    df = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=30.0)
    a = g.custom(NOISE + AIR, [('UV0', uv), ('VN', vn), ('Cam', g.node(unreal.MaterialExpressionCameraVectorWS)), ('T', t), ('Seed', seed), ('Power', _own(g, 'Power', 0))], out_type=F1, desc='strokes')
    g.out(g.custom('return A * DF;', [('A', a), ('DF', df)], out_type=F1, desc='soft'), MP.MP_OPACITY)
    g.out(g.custom(NOISE + AIR_WPO, [('UV0', uv), ('VN', vn), ('T', t), ('Seed', seed), ('Rad', _own(g, 'Rad', 2, 30.0))], desc='widens'), MP.MP_WORLD_POSITION_OFFSET)
    return g.done()


def wash():
    m, g = _begin('M_DH_EngineWash', BM.BLEND_TRANSLUCENT, SM.MSM_UNLIT, after=True)
    m.set_editor_property('disable_depth_test', True)
    S = unreal.SceneTextureId
    st = lambda i: g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=i)
    c = g.custom(WASH, [('WP', g.wp()), ('CamPos', g.cam()), ('SD', st(S.PPI_SCENE_DEPTH)), ('Base', st(S.PPI_BASE_COLOR)), ('Norm', st(S.PPI_WORLD_NORMAL)), ('PD', g.node(unreal.MaterialExpressionPixelDepth)),
                        ('Pos', g.objpos()), ('Axis', _to_world(g, g.vec(1, 0, 0))), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('Power', _own(g, 'Power', 0)), ('Radius', _own(g, 'Radius', 1, 1000.0)),
                        ('Long', _own(g, 'Long', 2, 100.0)), ('Gain', g.sp('Gain', 1.6)), ('Cover', g.sp('Cover', 0.92)), ('Air', g.sp('Air', 0.16)), ('Night', dh_night.ask(g, 'Night'))] + _hues(g, ('Light', 'Far', 'Core')), out_type=F4, desc='DH Engine light')
    g.out(g.custom('return C.rgb;', [('C', c)], desc='colour'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom('return saturate(C.a);', [('C', c)], out_type=F1, desc='cover'), MP.MP_OPACITY)
    return g.done()


def breath():
    """what an engine throws out: sparks that fly on behind and go out, and puffs of soot that grow and thin away"""
    s = Sys('NS_DH_EngineBreath').user(Rate=0.0, SootRate=0.0, Speed=1500.0, Size=60.0)
    e = _drift(s, 'Sparks', 'User.Rate', (0.30, 0.95), W1, (4, 14, 7, 34), (9, 9, 9), None, streak=True, gravity=(0, 0, 90), drag=1.5, fade=[(0, 1.0), (0.55, 0.8), (1, 0.0)], vel=(0, 0, 0))
    e.renderer(Material=mat('M_DH_FireCel'), Alignment='VelocityAligned')
    e.set('AddVelocity', [('Velocity Mode', 'In Cone'), ('Cone Axis', (1, 0, 0)), ('Cone Angle', 17.0), ('Rotation Coordinate Space', 'Local'), ('Velocity Speed', 'User.Speed')])
    e = _drift(s, 'Soot', 'User.SootRate', (0.7, 1.5), SOOT + (0.42,), (10, 20), (8, 8, 8), 'M_DH_DustCel', gravity=(0, 0, 160), drag=2.2, fade=[(0, 0.0), (0.18, 1.0), (0.6, 0.55), (1, 0.0)], vel=(0, 0, 0))
    e.set('InitializeParticle', [('Sprite Size Mode', 'Uniform'), ('Uniform Sprite Size', 'User.Size')])
    e.set('AddVelocity', [('Velocity Mode', 'In Cone'), ('Cone Axis', (1, 0, 0)), ('Cone Angle', 9.0), ('Rotation Coordinate Space', 'Local'), ('Velocity Speed', 'User.Speed')])
    grow(e, (0.5, 1.5, 3.0))
    return s.finish()


def meshes(only=None):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False,
                     mesh_type_to_import=unreal.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False).items():
        ui.set_editor_property(k, v)
    d = ui.static_mesh_import_data
    for k, v in dict(normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
                     remove_degenerates=True, vertex_color_import_option=unreal.VertexColorImportOption.REPLACE).items():
        d.set_editor_property(k, v)
    for n in MESHES:
        if only is not None and n not in only and n.split('_')[-1] not in only:
            continue
        import_file(SRC + n + '.fbx', FX + '/Meshes', n, ui)
        m = load(FX + '/Meshes/' + n)
        if os.path.exists(SRC + n + '_LOD1.fbx'):
            print('LOD1', unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).import_lod(m, 1, SRC + n + '_LOD1.fbx'))
        m.set_material(0, load(FX + ('/M_DH_EnginePlume' if n.endswith('Flame') else '/M_DH_EngineWash' if n.endswith('Wash') else '/M_DH_Engine')))
        eal.save_loaded_asset(m, False)
        b = m.get_bounds()
        print(n, 'middle', [round(q, 1) for q in b.origin.to_tuple()], 'half', [round(q, 1) for q in b.box_extent.to_tuple()])


def materials(only=None):
    dm.MPC = dm.MPC or load(ROOT + '/Materials/MPC_DH_Weather')
    for f in (body, plume, air, wash):
        if only is None or f.__name__ in only:
            m = f()
            s = mel.get_statistics(m)
            print(m.get_name(), 'instructions', s.num_pixel_shader_instructions, 'samplers', s.num_samplers)


def build():
    materials()
    meshes()
    print(breath())
    table()


# ------------------------------------------------------------------------------------------------ the table
def _k(core, mid, edge, light, far, **k):
    paint = dict(Core=core, Mid=mid, Edge=edge, Light=light, Far=far)
    paint.update(k.pop('paint', {}))
    return dict(k, paint=paint)


AMBER = ((1, .93, .70), (1, .54, .13), (.70, .13, .03), (1, .50, .17), (.95, .40, .16))
SEA = ((1, .97, .82), (.56, .79, .67), (.15, .37, .40), (.56, 1, .80), (.34, .76, .70))
COAL = ((1, .82, .42), (.95, .29, .05), (.42, .05, .03), (1, .36, .10), (.85, .30, .13))
SULPHUR = ((1, .97, .72), (.94, .69, .16), (.50, .23, .04), (1, .70, .24), (.85, .50, .16))
ROSE = ((1, .92, .74), (1, .45, .20), (.58, .10, .09), (1, .49, .22), (.92, .40, .20))
STRAW = ((1, 1, .88), (.98, .84, .46), (.56, .37, .16), (1, .86, .52), (.90, .62, .32))
LAMP = ((1, .92, .74), (1, .80, .54), (.6, .4, .2), (1, .48, .17), (.9, .4, .2))     # the real lamps: as red as the paint pass wants a lamp to be at night (pale things ask for more red than green); by day in_sun holds them back
FURNACE = ((1, .87, .53), (.99, .41, .08), (.48, .08, .05), (1, .42, .12), (.85, .36, .16))

KINDS = {
    'Bell': _k(*AMBER, sparks=16, blow=2300, mouth=29, long=8.5, long_idle=.5, wide=1.0, wide_idle=.62, spin=1.2, shimmer=1., paint=dict(Knots=3.2, Pinch=.34, Taper=.58, Dense=4.)),
    'Pod': _k(*SEA, mouth=30, **{'from': -4}, long=11.5, long_idle=.7, wide=.80, wide_idle=.5, spin=3.2, flow=1.5, shiver=.07, shimmer=1., paint=dict(Knots=5., Pinch=.46, Taper=.46, Wave=.22, Tear=.6, Dense=5.)),
    'Twin': _k(*SEA, mouth=17, long=8., long_idle=.4, wide=.85, spin=0, flow=1.5, shiver=.08, paint=dict(Knots=4., Pinch=.4, Taper=.5, Wave=.25, Tear=.7, Dense=8.)),
    'Basket': _k(*COAL, sparks=22, soot=9, blow=900, puff=34, mouth=8.5, **{'from': 14}, long=11., long_idle=2.2, wide=1.7, wide_idle=.9, spin=0, strokes=2.6, shiver=.22, shimmer=.7, paint=dict(Knots=1., Pinch=.05, Taper=.8, Wave=1.1, Tear=1.7, Throat=.5, Dense=8., Grain=.2)),
    'Reed': _k(*SULPHUR, sparks=9, soot=5, blow=1100, puff=34, mouth=10, **{'from': 2}, long=13., long_idle=2., wide=1.05, wide_idle=.7, spin=0, strokes=1.7, shimmer=.7, paint=dict(Knots=2., Pinch=.15, Taper=.7, Wave=.6, Tear=1.1, Dense=7., Grain=.16)),
    'Tusk': _k(*ROSE, sparks=12, soot=8, blow=800, puff=38, mouth=11, **{'from': 9}, long=8., long_idle=1.6, wide=1.3, wide_idle=.7, spin=0, strokes=.9, shimmer=.7, paint=dict(Knots=1., Pinch=.0, Taper=.9, Wave=.9, Tear=1.4, Throat=.45, Dense=9., Grain=.16)),
    'Mantle': _k(*STRAW, mouth=6, **{'from': 13}, long=9., long_idle=1.6, wide=1., wide_idle=.7, spin=0, shiver=.06, shimmer=.5, paint=dict(Knots=2., Pinch=.1, Taper=1.0, Wave=.3, Tear=.7, Dense=12., Grain=.2)),
    'Lift': _k(*STRAW, sparks=8, blow=1500, mouth=28, **{'from': -4}, long=5.5, long_idle=.5, wide=1.15, wide_idle=.8, spin=0, shimmer=.8, paint=dict(Knots=2.5, Pinch=.2, Taper=.55, Wave=.4, Tear=.9, Flare=.25, Throat=.8, Dense=5.)),
    'HearthRose': _k(*ROSE, mesh='SM_DH_Engine_Hearth', mouth=34, long=1.6, long_idle=.4, wide=1.9, wide_idle=1., spin=0, shiver=.2, shimmer=.8, paint=dict(Knots=1.5, Pinch=.1, Taper=.35, Wave=.9, Tear=1.5, Flare=.7, Throat=.9, Dense=5.)),
    'HearthSulphur': _k(*SULPHUR, mesh='SM_DH_Engine_Hearth', mouth=34, long=1.6, long_idle=.4, wide=1.9, wide_idle=1., spin=0, shiver=.2, shimmer=.8, paint=dict(Knots=1.5, Pinch=.1, Taper=.35, Wave=.9, Tear=1.5, Flare=.7, Throat=.9, Dense=5.)),
    'Tank': _k(*AMBER, sparks=14, soot=4, blow=1500, puff=60, mouth=36, **{'from': -8}, long=8., long_idle=.9, wide=.98, wide_idle=.72, spin=1.8, shimmer=1., paint=dict(Knots=2.4, Pinch=.26, Taper=.62, Wave=.55, Tear=1.1, Dense=4.)),
    'Pipe': _k(*ROSE, sparks=14, blow=1700, mouth=5.5, **{'from': 1}, long=20., long_idle=4., wide=1.15, wide_idle=.7, spin=4., flow=1.6, shiver=.10, shimmer=.8, paint=dict(Knots=6., Pinch=.42, Taper=.6, Wave=.3, Tear=.8, Dense=16., Grain=.3)),
    'Lamp': _k(*LAMP),
    'Rudder': _k(*FURNACE, mouth=92, long=5., long_idle=1., wide=.8, wide_idle=.7, spin=.2, flow=.3, shiver=.02, paint=dict(Knots=2., Pinch=.2, Taper=.7, Wave=.35, Tear=1., Dense=2.4, Grain=.05)),
    'Ship': _k(*FURNACE, mouth=92, **{'from': 30}, long=9., long_idle=1.2, wide=.85, wide_idle=.7, spin=.14, flow=.22, shiver=.02, paint=dict(Knots=3., Pinch=.22, Taper=.6, Wave=.35, Tear=1., Dense=2.4, Grain=.035)),
}


# what each nozzle does beyond standing where ArtCollection/FX/Exports/parts.json has it (Agent 7's list: bone, kind, scale, offset, way)
MORE = {
    'Castellan': [dict(idle=.6), dict(idle=.6, phase=.4)],
    'Courser': [dict(idle=1), dict(idle=1, phase=.3), dict(idle=.8, phase=.6), dict(phase=.2), dict(phase=.7)],
    'Thresher': [dict(idle=1, phase=q, breath=k) for q, k in ((0, 1), (.6, 0), (.2, 1), (.8, 0), (.4, 1))],
    'Carillon': [dict(kind='HearthRose'), dict(kind='HearthRose', phase=.5), dict(idle=1), dict(idle=1, phase=.45)],
    'Theodolite': [dict(idle=1), dict(idle=1, phase=.5), {}, dict(phase=.5)],
    'Tollkeeper': [dict(idle=1), dict(idle=.4, phase=.4, breath=0), dict(idle=.4, phase=.8, breath=0), dict(idle=1, phase=.2), dict(idle=.4, phase=.6, breath=0), dict(kind='HearthSulphur'), dict(kind='HearthSulphur', phase=.5)],
    'Breakwater': [dict(idle=1), dict(idle=1, phase=.5)],
    'Whimbrel': [dict(idle=1), dict(idle=1, phase=.5)],
}


def lights(name, n):
    """soft: the painted light only, at each group of nozzles. real: the one lamp of the machine, which gives strength, shadows of the paint pass, and light in smoke"""
    def soft(i, of, radius, long, paint=1., out=10, by=(0, 0, 0), **k):
        return dict(dict(k, bone=n[i].get('bone', ''), kind=n[i]['kind'], way=n[i]['way'], at=[round(p + q, 1) for p, q in zip(n[i]['at'], by)], of=of), strength=0, radius=radius, long=long, paint=paint, out=out)

    def real(i, of, strength, radius, out=110, by=(0, 0, 0), **k):
        return dict(soft(i, of, radius, 0, 0, out, by), strength=strength, **dict(dict(kind='Lamp'), **k))
    return {
        'Castellan': lambda: [soft(0, [0], 900, 230), soft(1, [1], 900, 230), real(0, [0, 1], 9, 1700, 120, (0, 46, 0))],
        'Courser': lambda: [soft(0, [0], 820, 260), soft(1, [1, 2], 700, 200, by=(0, 0, -38)), soft(3, [3], 520, 120), soft(4, [4], 520, 120), real(0, [0, 1, 2], 8, 1500, 90, (0, -190, 0), kind='Pod')],
        'Thresher': lambda: [soft(2, [0, 1, 2, 3, 4], 620, 90, 1.1), real(2, [0, 2, 4], 6, 1300, 70)],
        'Carillon': lambda: [soft(0, [0], 720, 20, 1.2, 0), soft(1, [1], 720, 20, 1.2, 0), soft(2, [2], 380, 60), soft(3, [3], 330, 60), real(0, [0, 1], 8, 1500, 0, (-60, 209, 60))],
        'Theodolite': lambda: [soft(2, [2], 800, 150), soft(3, [3], 800, 150), soft(0, [0, 1], 260, 30, by=(-14, 0, 0)), real(2, [2, 3], 8, 1700, 120, (0, 100, 0))],
        'Tollkeeper': lambda: [soft(1, [0, 1, 2], 520, 90), soft(4, [3, 4], 520, 90), soft(5, [5], 620, 20, 1.2, 0), soft(6, [6], 620, 20, 1.2, 0), real(1, [0, 1, 2, 3, 4], 8, 1600, 110, (0, 60, 0))],
        'Breakwater': lambda: [soft(0, [0], 620, 180), soft(1, [1], 620, 180), real(0, [0, 1], 7, 1300, 100, (0, 60, 20))],
        'Whimbrel': lambda: [soft(0, [0, 1], 330, 90, by=(0, 53, 0)), real(0, [0, 1], 4, 750, 50, (0, 53, 15))],
        'Airship': lambda: [dict(kind='Ship', way=[-1, 0, 0], of=[i for i, q in enumerate(n) if q['kind'] == 'Ship' and q['at'][1] * s > 0], at=[-15200, s * 6300, 3400], strength=9, radius=9000, paint=1, long=2500, out=900, seen=90000, source=300)
                            for s in (1, -1)],
    }[name]()


def machines():
    with open(SRC + 'parts.json', encoding='utf-8') as f:
        parts = json.load(f)
    m = {}
    for name, rows in parts.items():
        n = []
        for i, q in enumerate(rows):
            ship = name == 'Airship'
            d = dict(kind=q['kind'], at=q['at'] if ship else q['offset'], way=q['way'], scale=q['scale'])
            d.update({} if ship else dict(bone=q['bone']))
            d.update(dict(idle=.3, phase=round((i * .37) % 1, 2)) if ship else MORE[name][i])
            n.append(d)
        m[name] = dict(dict(seen=250000) if name == 'Airship' else {}, nozzles=n, lights=lights(name, n))
    return m


def table():
    with open(JSON, 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n "in_sun": 0.12,\n "kinds": {\n' + ',\n'.join('  %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in KINDS.items()) + '\n },\n "machines": {\n')
        f.write(',\n'.join('  %s: {%s "nozzles": [\n   %s],\n   "lights": [\n   %s]}' % (json.dumps(k), ''.join('%s: %s, ' % (json.dumps(a), json.dumps(b)) for a, b in v.items() if a not in ('nozzles', 'lights')),
                                                                                  ',\n   '.join(map(json.dumps, v['nozzles'])), ',\n   '.join(map(json.dumps, v['lights']))) for k, v in machines().items()))
        f.write('\n }\n}\n')
    print('engines.json', len(KINDS), 'kinds', {k: len(v['nozzles']) for k, v in machines().items()})
