"""dh_ship.py -- the Imperial airship and its sky: imports the meshes of ArtCollection/Tools/dh_ship and makes their paints. Never while the game plays.

    import dh_ship; dh_ship.materials(); dh_ship.meshes(); dh_ship.sounds()        dh_ship.pin() makes the paint pass again (brush pinned to the ship)

M_DH_Ship is the paint of the city with one difference: everything in it that asks for the place in the world gets the place in the piece, since the ship
moves. The sky round the ship shines by itself (no light falls on it), so the paint pass leaves its colours alone and only adds haze."""
import glob
import os
import unreal
from dhkit import *
import dh_city
import dh_materials as dm
import dh_night
import dh_world_mat as wm

SRC = os.path.join(dh_city.PROJ, 'ArtCollection', 'Environment', 'Ship', 'Exports')
SHIP = ROOT + '/Ship'
MP = unreal.MaterialProperty
PS, VS = unreal.MaterialPositionTransformSource, unreal.MaterialVectorCoordTransformSource
SKIN = {'SM_DH_S_cloud_a': 'M_DH_ShipCloud', 'SM_DH_S_cloud_b': 'M_DH_ShipCloud', 'SM_DH_S_cloud_c': 'M_DH_ShipCloud', 'SM_DH_S_isle': 'M_DH_ShipIsle', 'SM_DH_S_isle_b': 'M_DH_ShipIsle', 'SM_DH_S_isle_c': 'M_DH_ShipIsle', 'SM_DH_S_sea': 'M_DH_ShipSea', 'SM_DH_S_white': 'M_DH_ShipWhite'}
SOFT = ('SM_DH_S_sea', 'SM_DH_S_white', 'SM_DH_S_isle', 'SM_DH_S_isle_b', 'SM_DH_S_isle_c')      # these are no Nanite: flat and huge, or with holes that move


def _once(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('city paint changed, expected once: ' + a[:80])
    return s.replace(a, b)


def _local(g, what):
    e = g.node(unreal.MaterialExpressionTransformPosition, transform_source_type=PS.TRANSFORMPOSSOURCE_WORLD, transform_type=PS.TRANSFORMPOSSOURCE_INSTANCE)
    g.link(what, e)
    return e


# Palette: x richer, y browns towards ochre, z uneven from place to place, w how far the floor goes over into FloorHue. The lightness of the paint stays what it was, but for
# the floor, if FloorHue is lighter or darker than one half
PALETTE = r'''
[branch] if (dot(abs(Palette), 1) > 0.001 && kind > 0.5 && (kind < 3.5 || kind > 4.5)) {
  const float3 LW = float3(0.30, 0.59, 0.11);
  float l0 = max(dot(c, LW), 0.0001), plate = step(8.5, kind);
  float3 k = c / l0;
  float lf = max(dot(FloorHue.rgb, LW), 0.01), floor1 = Palette.w * plate * step(0.7, N.z) * (1 - smoothstep(0.10, 0.25, abs(LocalZ - FloorHue.a)));
  k = lerp(k, FloorHue.rgb / lf, floor1);
  l0 *= lerp(1, lf * 2, floor1);                                          // half as light as white: the floor stays as light as it was drawn
  k = max(1 + (k - 1) * (1 + Palette.x), 0);
  float brown = saturate((k.r - k.g) * 2.2) * saturate((k.g - k.b) * 3.0);
  k.g *= 1 + 0.16 * Palette.y * brown;
  k.b *= 1 - 0.20 * Palette.y * brown * plate;
  float turn = smoothstep(0.36, 0.64, n2.g * 0.6 + n1.b * 0.4) * 2 - 1;
  k *= lerp(float3(1, 1, 1), turn > 0 ? float3(1.06, 1.0, 0.86) : float3(0.92, 1.02, 1.06), abs(turn) * Palette.z * plate);
  c = k * l0 / max(dot(k, LW), 0.01);
}
'''


def _hull():
    m = new_material('M_DH_Ship', SHIP + '/Materials')
    g = dm.M(m)
    n = g.node(unreal.MaterialExpressionTransform, transform_source_type=VS.TRANSFORMSOURCE_WORLD, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_INSTANCE)
    g.link(g.vnorm(), n)
    own = dict(N=n, WP=_local(g, g.wp()), CamPos=_local(g, g.cam()))
    ins = [(k, own.get(k, v)) for k, v in dh_city._city_inputs(g)]
    code = dh_city.CITY_CODE
    # it flies: no sand gathers at its feet, and only a little on its back
    code = _once(code, '(kind < 1.5 ? 0.25 : 0.62 + 0.30 * Settled) + skirt * (0.70 + 0.20 * Settled)', '(kind < 1.5 ? 0.25 : 0.20)')
    code = _once(code, '(1 - smoothstep(0.1, 1.2, LocalZ)) * step(-3.0, LocalZ) * 0.6', '0.0')
    # three hundred metres of dark plates, half of them always in the shade: a little lighter than a house in the same colours
    code = _once(code, 'Own = c * own;\nreturn c;', 'Own = c * own;\nreturn c * 1.35;')
    # the rooms may have a palette of their own (DHAirship::PaintRooms, ship_light.json 'looks'); with zeros nothing changes
    code = _once(code, 'own *= 1 - Met * step(kind, 0.5);', PALETTE + 'own *= 1 - Met * step(kind, 0.5);')
    ins += [('Palette', (g.vp('Palette', (0, 0, 0, 0)), 'RGBA')), ('FloorHue', (g.vp('FloorHue', (1, 1, 1, 1)), 'RGBA'))]
    e = g.custom(code, ins, desc='DH Ship Colour')
    more = []
    for name, kind in (('Own', 3), ('Nrm', 3), ('Rough', 1), ('Met', 1)):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', name)
        o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3 if kind == 3 else unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        more.append(o)
    e.set_editor_property('additional_outputs', more)
    back = g.node(unreal.MaterialExpressionTransform, transform_source_type=VS.TRANSFORMSOURCE_INSTANCE, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.link((e, 'Nrm'), back)
    m.set_editor_property('tangent_space_normal', False)
    g.out((e, 'return'), MP.MP_BASE_COLOR)
    g.out((e, 'Own'), MP.MP_EMISSIVE_COLOR)
    g.flat_pbr()
    g.out((e, 'Rough'), MP.MP_ROUGHNESS)
    g.out((e, 'Met'), MP.MP_METALLIC)
    g.out(back, MP.MP_NORMAL)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    g.done()


CLOUD = r'''
float3 S = normalize(SunDir.xyz), n = normalize(N);
float4 a = Texture2DSample(PaintTex, PaintTexSampler, LP.xz * 0.01 / 90.0 + LP.y * 0.00006);
float4 b = Texture2DSample(PaintTex, PaintTexSampler, LP.xy * 0.01 / 34.0 + 0.3);
float up = saturate(LP.z / 5000.0);
float l = dot(n, S) * 0.62 + n.z * 0.34 + (up - 0.35) * 0.45 + (a.g - 0.5) * 0.42 + (b.r - 0.5) * 0.12;
float t1 = smoothstep(0.10, 0.125, l), t2 = smoothstep(0.52, 0.545, l);
float3 c = lerp(Low.rgb, Mid.rgb, t1);
c = lerp(c, Lit.rgb, t2);
c = lerp(c, Low.rgb * 0.90, smoothstep(-0.30, -0.33, l) * 0.8);
// in a storm no sun falls on them: they are slate, a little paler above, and lightning shows them for a moment
float3 dull = lerp(float3(0.125, 0.185, 0.215), float3(0.27, 0.35, 0.37), t1);
dull = lerp(dull, float3(0.42, 0.50, 0.50), smoothstep(0.80, 0.83, l));
c = lerp(c, dull, saturate(Gloom * 1.15));
c = lerp(c, float3(0.80, 0.90, 1.0), Flash * smoothstep(0.05, 0.6, l) * 0.55);
return c * CloudTint.rgb;
'''

SEA = r'''
float2 p = float2(WP.x, WP.y - Come) * 0.01;                             // metres; whatever is laid on repeats within 4000
float3 V = WP - CamPos; float dist = length(V) * 0.01; V /= dist * 100.0;
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, p / 1000.0);
float4 n2 = Texture2DSample(PaintTex, PaintTexSampler, p / 400.0 + 0.37);
float4 n3 = Texture2DSample(PaintTex, PaintTexSampler, p / float2(100.0, 250.0) + Time * float2(0.004, 0.002));
float3 c = lerp(Deep.rgb, Mid.rgb, smoothstep(0.44, 0.47, n1.g * 0.6 + n2.r * 0.4));
c = lerp(c, Pale.rgb, smoothstep(0.60, 0.63, n1.r * 0.5 + n2.g * 0.5) * 0.7);
// crests: short strokes across the wind, fewer the further off
float2 q = p / float2(40.0, 12.5);
q.x += 0.5 * fmod(abs(floor(q.y)), 2.0);
float2 qi = floor(q), qf = q - qi - 0.5;
float2 id = float2(fmod(fmod(qi.x, 100.0) + 100.0, 100.0), fmod(fmod(qi.y, 320.0) + 320.0, 320.0));
float2 r = frac(sin(float2(dot(id, float2(127.1, 311.7)), dot(id, float2(269.5, 183.3)))) * 43758.5453);
float life = sin(Time * (0.35 + 0.4 * r.y) + r.x * 40.0);
qf += (r - 0.5) * float2(0.5, 0.5);
qf.y += 0.10 * sin(qf.x * 6.0 + r.y * 6.0);
float crest = smoothstep(0.05, 0.02, abs(qf.y) + 0.10 * abs(qf.x)) * step(abs(qf.x), 0.36) * step(0.42 + 0.3 * n2.b, r.x) * smoothstep(0.1, 0.4, life);
c = lerp(c, Foam.rgb, crest * (1 - smoothstep(1500.0, 5200.0, dist)) * 0.9);
// the sun on it, broken into strokes
float3 R = reflect(V, normalize(float3((n3.rg - 0.5) * 0.22, 1)));
float sun = pow(saturate(dot(R, normalize(SunDir.xyz))), 60.0);
c = lerp(c, Foam.rgb * float3(1.05, 1.0, 0.88), smoothstep(0.25, 0.30, sun * (0.5 + n3.b)) * 0.75);
c *= CloudTint.rgb;
// far water sinks into the light above the horizon in washes, as the land does, only bluer for longer
float f = (1 - exp(-max(dist - 700.0, 0.0) / 15000.0)) * 0.97;
float fq = f * 7.0;
f = lerp(f, (floor(fq) + smoothstep(0.30, 0.70, frac(fq))) / 7.0, 0.5);
float sunA = pow(saturate(dot(V, normalize(SunDir.xyz))), 5.0);
return lerp(c, lerp(HazeColor.rgb, HazeSunColor.rgb, sunA * 0.8), f);
'''

# The paint pass would lay the sand's own haze over the water and make a desert of it. It leaves alone what lies beyond 22 km, as the sky does: so the
# water says it is further away than it is, near before far, and still in front of the dome of the sky (30 km from the city, 22.4 from the ship when it looks north).
FAR = r'''
float d = length(WP - CamPos);
return max(2203000.0 + 0.008 * d - d, 0.0);                               // the engine pushes along the line of sight
'''

WHITE = r'''
float3 d = WP - ObjPos;
float a = atan2(d.z, d.x) / 6.2831853;
float along = (d.y - Rush) * 0.01;
float4 n1 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 3.0, along / 400.0), 2);
float4 n2 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 7.0, along / 250.0) + 0.41, 2);
float4 n3 = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(a * 2.0, along / 1000.0) + 0.17, 2);
// ahead and behind the strokes would all run together in one point: there the billows come towards her, or fall back, one layer after another
float ends = smoothstep(0.45, 0.78, abs(d.y) / length(d));
[branch] if (ends > 0.001) {
  float2 u = d.xz / (abs(d.y) + 2000.0);
  float s1 = frac(-sign(d.y) * Rush / 200000.0), s2 = frac(s1 + 0.5), w = abs(2.0 * s1 - 1.0);
  float2 u1 = u * lerp(0.75, 0.16, s1) + 0.13, u2 = u * lerp(0.75, 0.16, s2) + 0.61;
  n1 = lerp(n1, lerp(Texture2DSampleLevel(PaintTex, PaintTexSampler, u1, 2), Texture2DSampleLevel(PaintTex, PaintTexSampler, u2, 2), w), ends);
  n2 = lerp(n2, lerp(Texture2DSampleLevel(PaintTex, PaintTexSampler, u1 * 2.1 + 0.3, 2), Texture2DSampleLevel(PaintTex, PaintTexSampler, u2 * 2.1 + 0.3, 2), w), ends);
  n3 = lerp(n3, lerp(Texture2DSampleLevel(PaintTex, PaintTexSampler, u1 * 0.6 + 0.8, 2), Texture2DSampleLevel(PaintTex, PaintTexSampler, u2 * 0.6 + 0.8, 2), w), ends);
}
float tat = saturate((n1.g * 0.55 + n2.r * 0.25 + n3.b * 0.35 - 0.36) * 2.6);
Hole = step(tat, Cover * 1.12 - 0.04);
// in the middle of a cloud there are no edges: washes that run into one another
float3 c = lerp(Mid.rgb, Lit.rgb, smoothstep(0.32, 0.56, n1.r * 0.5 + n2.g * 0.2 + n3.g * 0.3 + d.z / 60000.0));
c = lerp(c, Low.rgb, smoothstep(0.52, 0.74, n1.b * 0.6 + n3.r * 0.4 - d.z / 50000.0) * 0.5);
return c * CloudTint.rgb;
'''

SURF = 'if (UV.x < 0.5) { return 0.0; }\n' + FAR                                 # only the surf lies on the water; the rock stands before it

ISLE = r'''
float3 S = normalize(SunDir.xyz), n = normalize(N);
float3 q = LP * 0.01;                                                      // metres of the rock, the water at 0
float2 wall = abs(n.x) > abs(n.y) ? q.yz : q.xz;
Hole = 1.0;
if (UV.x > 0.5) {
  // the surf: UV.x - 1 goes from the foot of the rock to where it ends; every wave runs up a little and falls back
  float e = UV.x - 1.0;
  float4 f1 = Texture2DSample(PaintTex, PaintTexSampler, q.xy / 61.0 + 0.13), f2 = Texture2DSample(PaintTex, PaintTexSampler, q.xy / float2(17.0, 23.0) + 0.4), f3 = Texture2DSample(PaintTex, PaintTexSampler, q.xy / 240.0);
  float wash = 0.5 + 0.5 * sin(Time * 0.62 + f3.g * 21.0);
  float reach = 0.24 + 0.16 * wash + 0.32 * Gloom;
  float near1 = reach + (f1.g - 0.5) * 0.55 + (f2.r - 0.5) * 0.30 - e;
  // and now and then a torn line of foam that the last wave has left further out
  float left = abs(e - reach - 0.20 - 0.16 * frac(Time * 0.099 + f3.g * 3.3) + (f1.r - 0.5) * 0.34);
  float torn = step(left, 0.045 * smoothstep(0.42, 0.60, f2.g + (f1.b - 0.5) * 0.6)) * step(e, 0.94);
  Hole = max(step(0.0, near1) * step(0.38, f2.b + near1 * 2.4), torn);
  float3 w = lerp(float3(0.62, 0.75, 0.76), float3(0.93, 0.96, 0.93), step(0.09, near1 + (f2.g - 0.5) * 0.12)) * CloudTint.rgb;
  float3 v = WP - CamPos; float dist = length(v) * 0.01; v /= dist * 100.0;
  float h = (1.0 - exp(-max(dist - 700.0, 0.0) / Clear)) * 0.97;
  return lerp(w, lerp(HazeColor.rgb, HazeSunColor.rgb, pow(saturate(dot(v, S)), 5.0) * 0.8 * (1.0 - 0.92 * Gloom)), h);
}
float4 a = Texture2DSample(PaintTex, PaintTexSampler, wall / 70.0);
float4 b = Texture2DSample(PaintTex, PaintTexSampler, wall / float2(23.0, 61.0) + 0.3);
float4 d = Texture2DSample(PaintTex, PaintTexSampler, wall / float2(31.0, 210.0) + 0.7);
// the sea lies far behind in depth and cannot cover the foot of the rock: it ends here, where the water washes up and down
Hole = step(0.0, q.z - 0.8 - (a.b - 0.5) * 3.0 - (b.g - 0.5) * 2.0 - (0.5 + 1.2 * Gloom) * sin(Time * 0.62 + a.r * 9.0));
float l = dot(n, S) * (1.0 - 0.75 * Gloom) + 0.10 * Gloom + n.z * 0.10 + (a.g - 0.5) * 0.30 + (b.r - 0.5) * 0.16;
float3 c = lerp(Low.rgb, Mid.rgb, smoothstep(0.12, 0.15, l));
c = lerp(c, Lit.rgb, smoothstep(0.50, 0.53, l));
float steep = smoothstep(0.62, 0.50, n.z);
// layers of the stone, and cracks that run down it
c *= 1.0 - 0.17 * steep * smoothstep(0.30, 0.33, abs(frac(q.z / 23.0 + a.r * 0.8 + b.b * 0.12) - 0.5));
c *= 1.0 - 0.20 * steep * smoothstep(0.60, 0.63, d.g + (b.g - 0.5) * 0.15);
// grass where it finds a hold: on the caps and the ledges, hanging over the edge
float grass = smoothstep(0.60, 0.66, n.z + (a.b - 0.5) * 0.45) * step(8.0 + 14.0 * a.r, q.z);
c = lerp(c, lerp(float3(0.115, 0.19, 0.115), float3(0.26, 0.34, 0.13), smoothstep(0.30, 0.33, l)), grass * 0.92);
// wet as high as the waves throw it
c *= lerp(1.0, float3(0.42, 0.50, 0.55), step(q.z + (a.r - 0.5) * 9.0 + (b.g - 0.5) * 5.0, 5.0 + 5.0 * Gloom));
return c * CloudTint.rgb;
'''

ONLY = []


def _shines(name, code, colours, extra, many=True, hole=False, far=None):
    if ONLY and name not in ONLY:
        return
    m = new_material(name, SHIP + '/Materials')
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    g = dm.M(m)
    ins = [(k, v(g)) for k, v in extra] + [('PaintTex', g.tobj('T_DH_PaintNoise')), ('CloudTint', dh_night.ask(g, 'CloudTint')), ('SunDir', g.mpc('SunDir'))] + [(k, g.vp(k, dm.lin(h), 'Colours')) for k, h in colours]
    e = g.custom(code, ins, desc=name)
    if hole:
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', 'Hole')
        o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        e.set_editor_property('additional_outputs', [o])
        m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        g.out((e, 'Hole'), MP.MP_OPACITY_MASK)
        g.out((e, 'return'), MP.MP_EMISSIVE_COLOR)
    else:
        g.out(e, MP.MP_EMISSIVE_COLOR)
    if far:
        g.out(g.custom(far, [('WP', g.wp()), ('CamPos', g.cam()), ('UV', g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=0))], unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='Far'), MP.MP_PIXEL_DEPTH_OFFSET)
    if many:
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
        mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    g.done()


def materials(only=None):
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')
    ONLY[:] = only or []
    only or _hull()
    lp, n = lambda g: _local(g, g.wp()), lambda g: g.vnorm()
    wp, cam, obj = lambda g: g.wp(), lambda g: g.cam(), lambda g: g.objpos()
    now = lambda g: g.node(unreal.MaterialExpressionTime)
    dark = [('Gloom', lambda g: g.sp('Gloom', 0.0)), ('Flash', lambda g: g.sp('Flash', 0.0))]                 # the storm: set by DHShipSky
    white = [('Lit', '#FBF6E8'), ('Mid', '#D5E3E6'), ('Low', '#9FBCCB')]
    _shines('M_DH_ShipCloud', CLOUD, white, [('LP', lp), ('N', n)] + dark)
    _shines('M_DH_ShipIsle', ISLE, [('Lit', '#D9C39A'), ('Mid', '#A98C72'), ('Low', '#5F6B7C')], [('LP', lp), ('N', n), ('WP', wp), ('CamPos', cam), ('Time', now), ('UV', lambda g: g.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=0)),
            ('Clear', lambda g: g.sp('Clear', 20000.0)), ('HazeColor', lambda g: g.mpc('HazeColor')), ('HazeSunColor', lambda g: g.mpc('HazeSunColor'))] + dark, hole=True, far=SURF)
    _shines('M_DH_ShipSea', SEA, [('Deep', '#1F6F86'), ('Mid', '#2F8C9C'), ('Pale', '#5FB3B2'), ('Foam', '#F2F6EA')], [('WP', wp), ('CamPos', cam), ('Time', now), ('Come', lambda g: g.sp('Come', 0.0)), ('HazeColor', lambda g: g.mpc('HazeColor')), ('HazeSunColor', lambda g: g.mpc('HazeSunColor'))], many=False, far=FAR)
    _shines('M_DH_ShipWhite', WHITE, white, [('WP', wp), ('ObjPos', obj), ('Cover', lambda g: g.sp('Cover', 0.0)), ('Rush', lambda g: g.sp('Rush', 0.0))], many=False, hole=True)
    return [(k, s.num_pixel_shader_instructions, s.num_samplers) for k in ('M_DH_Ship', 'M_DH_ShipCloud', 'M_DH_ShipIsle', 'M_DH_ShipSea', 'M_DH_ShipWhite') for s in [mel.get_statistics(load(SHIP + '/Materials/' + k))]]


def meshes(only=None):
    ns = only or [os.path.basename(f)[:-4] for f in sorted(glob.glob(os.path.join(SRC, '*.fbx')))]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    out = []
    for n in ns:
        path = SHIP + '/Meshes/' + n
        old = load(path) if eal.does_asset_exist(path) else None
        d = old and old.get_editor_property('asset_import_data')
        if isinstance(d, unreal.FbxStaticMeshImportData):
            d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
        o = dh_city._options(False)
        soft = n in SOFT
        o.get_editor_property('static_mesh_import_data').set_editor_property('build_nanite', not soft)
        import_file(os.path.join(SRC, n + '.fbx'), SHIP + '/Meshes', n, o)
        sm = load(path)
        if not sm:
            out.append((n, 'MISSING'))
            continue
        sm.set_material(0, load(SHIP + '/Materials/' + SKIN.get(n, 'M_DH_Ship')))
        ns_ = sm.get_editor_property('nanite_settings')
        ns_.set_editor_property('enabled', not soft)
        if n not in SKIN:
            # shots and feet meet the simplified shape, and so do the rays of the sun: with a third of the triangles its back lay in its own shadow
            ns_.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
            ns_.set_editor_property('fallback_percent_triangles', 1.0)
        sm.set_editor_property('nanite_settings', ns_)
        sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(sm)
        b = sm.get_bounding_box()
        out.append((n, sm.get_num_triangles(0), [round(q / 100, 1) for q in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]))
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return out


def sounds():
    import dh_sounds
    dh_sounds.build(dh_sounds.SHIP)


def pin():
    dh_night.params()
    m = wm.make_pp_world()
    s = mel.get_statistics(load(ROOT + '/Materials/PP_DH_PaintWorld'))
    return s.num_pixel_shader_instructions, s.num_samplers
