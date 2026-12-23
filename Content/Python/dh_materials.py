"""Painterly Dragon's Heaven materials: weather collection, sand, rock, industrial, mech, sky, post-process."""
import unreal
from dhkit import *

MAT = ROOT + '/Materials'
TEX = ROOT + '/Textures'
ST = unreal.MaterialSamplerType
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def lin(hexs, a=1.0):
    h = hexs.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


PAL = dict(
    SandA='#E8CC78', SandB='#F0DA92', SandWarm='#DDB25A', SandSlip='#D8AC54', Crest='#F8ECBC', PanCol='#E6D3A0',
    HardCol='#EBDBA6', HardWarm='#DEC07C', FleckCol='#A67C3C', CrackCol='#98703E', GravelCol='#C99C5C', PebbleDark='#8C6038',
    PebblePale='#F0E2B4', WadiCol='#F0E5C0', LineCol='#B08238', StreakCol='#F9F0CC',
    RockA='#CF9550', RockB='#B06F3C', RockC='#E6BE78', RockLine='#5E3A24',
    Rust='#8E4E2C', Under='#5C4A40',
)

SCALARS = [('WindStrength', 0.35), ('WindTime', 0.0), ('Storm', 0.0), ('HazeDensity', 0.00030), ('HazeMax', 0.96),
           ('LineStrength', 0.9), ('HatchStrength', 0.55), ('LitThreshold', 0.22), ('SunRef', 1.0), ('Exposure', 1.0),
           ('DebugMode', 0.0), ('Gust', 0.5)]
VECTORS = [('WindDir', (0.26, 0.9656, 0.0, 0.0)), ('SunDir', (-0.35, -0.85, 0.40, 0.0)),
           ('LitTint', (1.0, 1.0, 1.0, 1.0)), ('ShadowTint', (0.56, 0.49, 0.60, 1.0)),
           ('HazeColor', lin('#E9E1BC')), ('HazeSunColor', lin('#F6EBC2')),
           ('SkyZenith', lin('#2C74BC')), ('SkyMid', lin('#6FB2DA')), ('SkyHorizon', lin('#E3E6CB')),
           ('InkColor', lin('#3A2418')), ('StormSkyA', lin('#D2A46C')), ('StormSkyB', lin('#8C6E93')),
           ('SunGlow', lin('#FFE9B0')), ('DustColor', lin('#EBD49A'))]


def make_mpc():
    path = MAT + '/MPC_DH_Weather'
    if eal.does_asset_exist(path):
        return load(path)
    mpc = at.create_asset('MPC_DH_Weather', MAT, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    sc = []
    for n, v in SCALARS:
        p = unreal.CollectionScalarParameter()
        p.set_editor_property('parameter_name', n)
        p.set_editor_property('default_value', v)
        sc.append(p)
    vc = []
    for n, v in VECTORS:
        p = unreal.CollectionVectorParameter()
        p.set_editor_property('parameter_name', n)
        p.set_editor_property('default_value', unreal.LinearColor(*v))
        vc.append(p)
    mpc.set_editor_property('scalar_parameters', sc)
    mpc.set_editor_property('vector_parameters', vc)
    eal.save_loaded_asset(mpc)
    return mpc


MPC = None


def tex(name):
    return load(TEX + '/' + name)


class M(G):
    """Material builder with shortcuts for this project."""

    def mpc(self, name):
        e = self.node(unreal.MaterialExpressionCollectionParameter)
        e.set_editor_property('collection', MPC)
        e.set_editor_property('parameter_name', name)
        return e

    def tobj(self, tname, stype=ST.SAMPLERTYPE_MASKS):
        return self.node(unreal.MaterialExpressionTextureObject, texture=tex(tname), sampler_type=stype)

    def wp(self):
        return self.node(unreal.MaterialExpressionWorldPosition)

    def cam(self):
        return self.node(unreal.MaterialExpressionCameraPositionWS)

    def objpos(self):
        return self.node(unreal.MaterialExpressionObjectPositionWS)

    def vnorm(self):
        return self.node(unreal.MaterialExpressionVertexNormalWS)

    def uv(self, idx):
        return self.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=idx)

    def col(self, name, key=None, group='Colours'):
        return self.vp(name, lin(PAL[key or name]), group)

    def flat_pbr(self):
        self.out(self.const(1.0), MP.MP_ROUGHNESS)
        self.out(self.const(0.0), MP.MP_SPECULAR)
        self.out(self.const(0.0), MP.MP_METALLIC)


# ------------------------------------------------------------------ sand
SAND_CODE = r'''
float2 p = WP.xy * 0.01;
float2 wd = normalize(WindDir.xy + 1e-5);
float2 wq = float2(wd.y, -wd.x);
float along = dot(p, wd);
float across = dot(p, wq);
float dist = length(WP - CamPos) * 0.01;
float slip = UV1.x, crest = UV1.y, pan = saturate(UV2.x), windward = UV2.y;
float gravel = saturate(UV3.x) * pan, wadi = saturate(UV3.y) * smoothstep(0.2, 0.6, pan);   // drift meshes have no UV3: pan is 0 there
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, p / 37.0);
float4 n2 = Texture2DSample(PaintTex, PaintTexSampler, p / 9.0 + 0.31);
float4 n3 = Texture2DSample(PaintTex, PaintTexSampler, p / 240.0 + 0.11);
float4 gA = Texture2DSample(GroundTex, GroundTexSampler, p / 11.0);
float4 gB = Texture2DSample(GroundTex, GroundTexSampler, p / 43.0 + 0.37);
float4 gC = Texture2DSample(GroundTex, GroundTexSampler, p / 190.0 + 0.71);
float nearF = 1 - smoothstep(22.0, 70.0, dist);
float midF = smoothstep(18.0, 60.0, dist) * (1 - smoothstep(260.0, 650.0, dist));
float farF = smoothstep(200.0, 500.0, dist) * (1 - smoothstep(1500.0, 3000.0, dist));
float brush = lerp(gB.a, gC.a, smoothstep(60.0, 240.0, dist));
// ---- loose dune sand: straw yellow laid in broad warm and pale washes
float3 c = lerp(SandA.rgb, SandB.rgb, smoothstep(0.35, 0.65, n3.r));
c = lerp(c, SandWarm.rgb, smoothstep(0.42, 0.72, brush) * 0.60);
c = lerp(c, SandSlip.rgb, slip * 0.85);
c *= lerp(0.965, 1.035, n1.g);
c = lerp(c, Crest.rgb, smoothstep(0.5, 0.9, crest) * (1 - slip) * 0.75);
// wind ripples up close, long ripple trains farther out
float2 rb = float2(across, along);
float4 rN = Texture2DSample(RippleTex, RippleTexSampler, rb / 3.4);
float4 rF = Texture2DSample(RippleTex, RippleTexSampler, rb / 34.0);
float patch = smoothstep(0.50, 0.78, n1.r);
float lineN = rN.r * (1 - smoothstep(25.0, 70.0, dist)) * patch;
float lineF = rF.r * smoothstep(20.0, 60.0, dist) * (1 - smoothstep(350.0, 900.0, dist)) * smoothstep(0.4, 0.6, n3.g);
float lines = saturate(lineN + lineF * 0.8) * (0.35 + 0.65 * windward) * (1 - slip);
// pen contour lines that follow the dune forms (drawn at constant screen width, broken into strokes)
float hz = WP.z * 0.01;
float cv = hz / ContourStep + (n1.b - 0.5) * 0.30 + (n3.b - 0.5) * 0.6;
float fw = max(fwidth(cv), 1e-5);
float cl = 1 - smoothstep(0.55, 1.25, abs(frac(cv) - 0.5) / fw);
cl *= smoothstep(0.0015, 0.008, fw) * (1 - smoothstep(0.20, 0.45, fw));
cl *= smoothstep(0.36, 0.52, n2.r + (gB.a - 0.5) * 0.3);
cl *= saturate(windward * 0.9 + slip * 0.55 + crest * 0.5) * smoothstep(12.0, 40.0, dist) * (1 - smoothstep(900.0, 2200.0, dist));
// stipple flecks: little clusters of dashes scattered over the sand
float fleck = gA.r * nearF + gB.r * midF * 0.85 + gC.r * farF * 0.6;
float fleckPatch = smoothstep(0.30, 0.55, n2.g * 0.6 + n1.a * 0.4 + 0.12);
// slip faces: fine avalanche runnels down the slope
float run = Texture2DSample(StreakTex, StreakTexSampler, float2(along / 9.0 - WindTime * 0.07, across / 2.6)).g * slip * (0.45 + 0.9 * WindStrength) * (1 - smoothstep(60.0, 220.0, dist));   // sand trickling down the lee face
c = lerp(c, LineCol.rgb, saturate(lines * 0.36 + cl * 0.62 + run * 0.30));
c = lerp(c, FleckCol.rgb, fleck * fleckPatch * 0.42 * (1 - slip));
// drawn grains: fine dark and pale specks in the sand close to the eye, thinning out with distance
float4 gG = Texture2DSample(GroundTex, GroundTexSampler, p / 2.3 + 0.19);
float4 gH = Texture2DSample(GroundTex, GroundTexSampler, p / 6.1 + 0.53);
float grainN = smoothstep(0.40, 0.55, gG.g) * (1 - smoothstep(7.0, 26.0, dist));
float grainM = smoothstep(0.42, 0.58, gH.g) * smoothstep(5.0, 16.0, dist) * (1 - smoothstep(30.0, 80.0, dist));
float grain = saturate(grainN + grainM) * (0.45 + 0.55 * smoothstep(0.35, 0.6, n2.b));
c = lerp(c, lerp(FleckCol.rgb, Crest.rgb, step(0.5, frac(gG.a * 7.0 + gH.a * 3.0))), grain * 0.38);
c = lerp(c, FleckCol.rgb, gG.r * (1 - smoothstep(6.0, 20.0, dist)) * 0.30);
// ---- hard-packed ground: pale, scoured, flecked; no tiled crack pattern
float3 hc = lerp(HardCol.rgb, HardWarm.rgb, smoothstep(0.38, 0.70, brush) * 0.65);
hc *= lerp(0.965, 1.03, n1.g);
float scour = Texture2DSample(StreakTex, StreakTexSampler, float2(along / 27.0, across / 6.5)).g;
hc = lerp(hc, hc * float3(0.93, 0.91, 0.86), smoothstep(0.35, 0.8, scour) * 0.55 * (1 - smoothstep(80.0, 300.0, dist)));
hc = lerp(hc, FleckCol.rgb, fleck * (0.35 + 0.45 * fleckPatch) * 0.60);
float crackPatch = smoothstep(0.55, 0.75, n1.a);
float crack = (gA.b * nearF + gB.b * midF * 0.9) * (0.25 + 0.75 * crackPatch);
hc = lerp(hc, CrackCol.rgb, crack * 0.75);
// gravel lag: warm brown ground peppered with dark and pale stones
float3 gc = GravelCol.rgb * lerp(0.93, 1.05, n1.g);
float pebA = gA.g * nearF, pebB = gB.g * midF;
float peb = saturate(pebA + pebB);
float pshade = saturate(pebA * 1.0 + pebB);
gc = lerp(gc, lerp(PebbleDark.rgb, PebblePale.rgb, step(0.74, pshade)), step(0.42, peb) * 0.85);
gc = lerp(gc, PebbleDark.rgb, gC.g * farF * 0.35);
float gm = smoothstep(0.34, 0.62, gravel + (n2.r - 0.5) * 0.45 + (gB.a - 0.5) * 0.25);
hc = lerp(hc, gc, gm);
// dry wash floor: pale silt, curled mud cracks only here
float4 ck = Texture2DSample(CrackTex, CrackTexSampler, p / 3.2);
float mudPatch = smoothstep(0.52, 0.66, n1.b + (gB.a - 0.5) * 0.3);
float3 wc = WadiCol.rgb * lerp(1.0, lerp(0.95, 1.04, ck.g), mudPatch) * lerp(0.97, 1.03, n1.g);
wc = lerp(wc, CrackCol.rgb, ck.r * mudPatch * (1 - smoothstep(30.0, 100.0, dist)) * 0.55);
wc = lerp(wc, FleckCol.rgb, fleck * 0.45);
wc = lerp(wc, wc * float3(0.92, 0.90, 0.84), smoothstep(0.4, 0.8, Texture2DSample(StreakTex, StreakTexSampler, float2(p.x / 21.0, p.y / 5.0)).r) * 0.5);
float wm = smoothstep(0.30, 0.65, wadi + (n2.r - 0.5) * 0.3);
hc = lerp(hc, wc, wm);
// the open desert is sand: hard ground only survives as gravel lag and on the floor of the dry wash
float panMask = smoothstep(0.50, 0.78, gm * 0.0 + (n1.r - 0.5) * 0.30 + (gB.a - 0.5) * 0.20);
c = lerp(c, hc, panMask);
// a thin rippled veneer of sand feathers over the edge of the hard ground
float edge = saturate(panMask * (1 - panMask) * 4.0);
c = lerp(c, SandB.rgb, edge * (0.25 + 0.5 * rN.r) * 0.6);
// ---- sand on the move: streaks that race downwind, thicker in gusts, on crests and over open hard ground
float snake = 1.5 * sin(along / 11.0 - WindTime * 0.9 + across * 0.21) + 0.6 * sin(along / 3.7 - WindTime * 1.7 + across * 0.5);
float2 suv = float2(along / 46.0 - WindTime * 0.11, (across + snake) / 9.0);
float2 suv2 = float2(along / 19.0 - WindTime * 0.21, (across + snake * 0.6) / 4.3 + 0.37);
float4 s1 = Texture2DSample(StreakTex, StreakTexSampler, suv);
float4 s2 = Texture2DSample(StreakTex, StreakTexSampler, suv2);
float gust = Texture2DSample(StreakTex, StreakTexSampler, float2(along / 420.0 - WindTime * 0.035, across / 300.0)).a;
float gustF = smoothstep(0.35, 0.75, gust);
float streak = saturate(s1.r * 0.9 + s2.g * 0.6);
float sAmt = saturate(WindStrength * (0.25 + 0.9 * gustF) * (0.35 + 0.5 * windward + 1.2 * crest + 0.45 * panMask) + Storm * 0.6);
streak = saturate(streak * sAmt * 1.4) * (1 - smoothstep(250.0, 700.0, dist));
c = lerp(c, StreakCol.rgb, streak * 0.75);
return c;
'''

SAND_NORMAL = r'''
float2 p = WP.xy * 0.01;
float2 wd = normalize(WindDir.xy + 1e-5);
float2 wq = float2(wd.y, -wd.x);
float dist = length(WP - CamPos) * 0.01;
float4 rN = Texture2DSample(RippleTex, RippleTexSampler, float2(dot(p, wq), dot(p, wd)) / 3.4);
float fade = (1 - smoothstep(15.0, 60.0, dist)) * (1 - saturate(UV2.x)) * Strength;
float2 nxy = (rN.gb * 2 - 1) * fade;
float2 w = wq * nxy.x + wd * nxy.y;
return normalize(float3(w.x, -w.y, 1));
'''


def make_sand():
    m = new_material('M_DH_Sand')
    g = M(m)
    wp, cam = g.wp(), g.cam()
    ins = [('WP', wp), ('CamPos', cam), ('UV1', g.uv(1)), ('UV2', g.uv(2)), ('UV3', g.uv(3)),
           ('WindDir', g.mpc('WindDir')), ('WindStrength', g.mpc('WindStrength')), ('WindTime', g.mpc('WindTime')), ('Storm', g.mpc('Storm')),
           ('PaintTex', g.tobj('T_DH_PaintNoise')), ('RippleTex', g.tobj('T_DH_Ripple')), ('CrackTex', g.tobj('T_DH_Crack')),
           ('StreakTex', g.tobj('T_DH_WindStreak')), ('GroundTex', g.tobj('T_DH_Ground')), ('ContourStep', g.sp('ContourStep', 1.6))]
    for k in ('SandA', 'SandB', 'SandWarm', 'SandSlip', 'Crest', 'HardCol', 'HardWarm', 'FleckCol', 'CrackCol', 'GravelCol', 'PebbleDark',
              'PebblePale', 'WadiCol', 'LineCol', 'StreakCol'):
        ins.append((k, g.col(k)))
    c = g.custom(SAND_CODE, ins, desc='DH Sand Colour')
    g.out(c, MP.MP_BASE_COLOR)
    n = g.custom(SAND_NORMAL, [('WP', wp), ('CamPos', cam), ('UV2', g.uv(2)), ('WindDir', g.mpc('WindDir')),
                               ('RippleTex', g.tobj('T_DH_Ripple')), ('Strength', g.sp('RippleNormal', 0.20))], desc='DH Sand Normal')
    g.out(n, MP.MP_NORMAL)
    g.flat_pbr()
    return g.done()


# ------------------------------------------------------------------ rock
ROCK_CODE = r'''
float z = WP.z * 0.01;
float3 an = abs(N);
float2 side = ((an.x > an.y) ? float2(WP.y, WP.z) : float2(WP.x, WP.z)) * 0.01;
float dist = length(WP - CamPos) * 0.01;
float LocalZ = (WP.z - ObjPos.z) * 0.01;
float4 st = Texture2DSample(StrataTex, StrataTexSampler, float2(side.x / (28.0 * Scale), -z / (20.0 * Scale)));
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, side / (11.0 * Scale));
float band = saturate(st.r * 0.6 + UV1.x * 0.4);
float3 c = lerp(RockA.rgb, RockB.rgb, smoothstep(0.3, 0.5, band));
c = lerp(c, RockC.rgb, smoothstep(0.68, 0.8, band));
c *= lerp(0.93, 1.06, n1.g);
c *= lerp(0.90, 1.0, saturate(UV1.y));
c = lerp(c, RockLine.rgb, saturate(st.g * 0.7 + st.b * 0.6) * (1 - smoothstep(150.0 * Scale, 500.0 * Scale, dist)) * 0.8);
float top = smoothstep(0.55, 0.85, N.z);
float skirt = 1 - smoothstep(0.3 * Scale, (2.2 + n1.r * 2.5) * Scale, LocalZ);
float sand = saturate(top * (0.55 + 0.45 * n1.r) + skirt);
c = lerp(c, SandCol.rgb * lerp(0.96, 1.04, n1.g), sand);
return c;
'''


def make_rock():
    m = new_material('M_DH_Rock')
    g = M(m)
    ins = [('WP', g.wp()), ('CamPos', g.cam()), ('ObjPos', g.objpos()), ('N', g.vnorm()), ('UV1', g.uv(1)),
           ('StrataTex', g.tobj('T_DH_Strata')), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('Scale', g.sp('Scale', 1.0)),
           ('RockA', g.col('RockA')), ('RockB', g.col('RockB')), ('RockC', g.col('RockC')), ('RockLine', g.col('RockLine')),
           ('SandCol', g.col('SandCol', 'SandA'))]
    g.out(g.custom(ROCK_CODE, ins, desc='DH Rock Colour'), MP.MP_BASE_COLOR)
    g.flat_pbr()
    return g.done()


# ------------------------------------------------------------------ industrial
IND_CODE = r'''
float3 an = abs(N);
float2 uvs = ((an.z > 0.7) ? WP.xy : ((an.x > an.y) ? WP.yz : WP.xz)) * 0.01;
float dist = length(WP - CamPos) * 0.01;
float LocalZ = (WP.z - ObjPos.z) * 0.01;
float4 g = Texture2DSample(GrungeTex, GrungeTexSampler, uvs / TexScale * float2(1, -1));
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, uvs / (TexScale * 1.7));
float3 c = Paint.rgb * lerp(0.90, 1.07, g.a);
c = lerp(c, c * 1.10 + 0.02, smoothstep(0.3, 0.9, N.z) * 0.5);
float vert = 1 - an.z;
c = lerp(c, Rust.rgb, g.r * vert * Wear);
c = lerp(c, Under.rgb, g.g * Wear * 0.9);
c = lerp(c, c * 0.55, g.b * 0.8 * (1 - smoothstep(13.0 * TexScale, 50.0 * TexScale, dist)));
float skirt = 1 - smoothstep(0.2 * SkirtScale, (1.4 + n1.r * 2.0) * SkirtScale, LocalZ);
float dust = saturate(smoothstep(0.6, 0.95, N.z) * n1.r * 0.9 + skirt) * SandAmt;
c = lerp(c, SandCol.rgb, dust);
return c;
'''


def make_industrial():
    m = new_material('M_DH_Industrial')
    g = M(m)
    ins = [('WP', g.wp()), ('CamPos', g.cam()), ('ObjPos', g.objpos()), ('N', g.vnorm()),
           ('GrungeTex', g.tobj('T_DH_Grunge')), ('PaintTex', g.tobj('T_DH_PaintNoise')),
           ('Paint', g.vp('Paint', lin('#E4DCC4'), 'Colours')), ('Rust', g.col('Rust')), ('Under', g.col('Under')),
           ('SandCol', g.col('SandCol', 'SandA')), ('Wear', g.sp('Wear', 0.8)), ('TexScale', g.sp('TexScale', 6.0)),
           ('SandAmt', g.sp('SandAmt', 0.85)), ('SkirtScale', g.sp('SkirtScale', 1.0))]
    g.out(g.custom(IND_CODE, ins, desc='DH Industrial Colour'), MP.MP_BASE_COLOR)
    g.flat_pbr()
    return g.done()


PAINTS = dict(DH_Ivory='#E6DEC6', DH_Red='#B7573F', DH_Blue='#6F90A6', DH_Green='#7F875A', DH_Bronze='#93804E',
              DH_Gray='#A1978A', DH_Charcoal='#4D4741', DH_Stone='#D6AC62', DH_Teal='#5FA59B')


def make_paint_instances(parent):
    out = {}
    for name, hx in PAINTS.items():
        city = name in ('DH_Stone', 'DH_Teal')
        p = ROOT + '/Meshes/' + name
        folder = ROOT + '/Meshes' if eal.does_asset_exist(p) else MAT
        out[name] = mi(name, parent, folder, scalars=dict(Wear=0.55 if city else 0.85), vectors=dict(Paint=lin(hx)))
    # large-scale variants for the far city
    for name in ('DH_Stone', 'DH_Teal', 'DH_Ivory', 'DH_Red', 'DH_Bronze', 'DH_Charcoal', 'DH_Green'):
        out[name + '_City'] = mi(name + '_City', parent, MAT, scalars=dict(Wear=0.5, TexScale=70.0, SandAmt=0.5, SkirtScale=14.0),
                                 vectors=dict(Paint=lin(PAINTS[name])))
    return out


# ------------------------------------------------------------------ mech
MECH_CODE = r'''
float LocalZ = ((WP.z - ObjPos.z) * 0.01 + SkirtBase) / SkirtScale;    // made for 13 m mechs; people and vehicles set a lower, shorter skirt
float3 c = Base.rgb * lerp(0.72, 1.0, ORM.r);
c = lerp(c, c * 0.85 + 0.05, ORM.b * 0.6);
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, WP.xy * 0.01 / 3.0);
float skirt = 1 - smoothstep(0.1, 1.3 + n1.r * 1.2, LocalZ);
skirt = max(skirt, Settled * 0.62 * smoothstep(0.46, 0.66, n1.r * 0.6 + n1.g * 0.4 + (1 - smoothstep(1.0, 9.0, LocalZ)) * 0.10));      // what a storm has left (dh_storm)
c = lerp(c, SandCol.rgb, skirt * 0.55);
return c;
'''


def _settled(g):
    import dh_night
    return dh_night.ask(g, 'Settled')


def make_mech():
    m = new_material('M_DH_Mech')
    g = M(m)
    wp = g.wp()
    MT = ROOT + '/Mech/Mech01_Tollkeeper_LOD1/Textures/Mech01_Tollkeeper_LOD1_A_'

    def tparam(pname, suffix):
        t = load(MT + suffix)
        cs = t.get_editor_property('compression_settings')
        if cs == unreal.TextureCompressionSettings.TC_NORMALMAP:
            stype = ST.SAMPLERTYPE_NORMAL
        elif cs == unreal.TextureCompressionSettings.TC_MASKS:
            stype = ST.SAMPLERTYPE_MASKS
        else:
            stype = ST.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else ST.SAMPLERTYPE_LINEAR_COLOR
        return g.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=pname, texture=t, sampler_type=stype)

    base = tparam('BaseColorTex', 'BaseColor')
    orm = tparam('ORMTex', 'ORM')
    nrm = tparam('NormalTex', 'Normal')
    c = g.custom(MECH_CODE, [('Settled', _settled(g)), ('WP', wp), ('ObjPos', g.objpos()), ('Base', base), ('ORM', orm),
                             ('PaintTex', g.tobj('T_DH_PaintNoise')), ('SandCol', g.col('SandCol', 'SandA')), ('SkirtBase', g.sp('SkirtBase', 0.0)), ('SkirtScale', g.sp('SkirtScale', 1.0))], desc='DH Mech Colour')
    g.out(c, MP.MP_BASE_COLOR)
    # keep only a hint of the baked normal detail so the ink pass draws form edges, not every rivet
    nn = g.custom('return normalize(lerp(float3(0, 0, 1), N.xyz, Amount));', [('N', nrm), ('Amount', g.sp('NormalAmount', 0.22))], desc='soft normal')
    g.out(nn, MP.MP_NORMAL)
    g.flat_pbr()
    # Gloss: 0 for cloth and skin, 1 for machines. What the texture calls smooth or bare metal then takes a stroke of light from the painter (dh_rich)
    g.out(g.custom('return lerp(1.0, clamp(0.96 - 0.42 * (1 - ORM.g) - 0.26 * ORM.b, 0.42, 0.92), Gloss * lerp(0.4, 1.0, ORM.r));', [('ORM', orm), ('Gloss', g.sp('Gloss', 0.0))], out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='what shines'), MP.MP_ROUGHNESS)
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    return g.done(), base, orm, nrm


FACE_CODE = r'''
float3 c = Base.rgb * lerp(0.72, 1.0, ORM.r);
float l = dot(c, float3(0.30, 0.59, 0.11));
return saturate(lerp(float3(l, l, l), c, Sat) * Tint.rgb);      // skin wants a gentler colour than the grade the rest of the figure gets
'''


def make_face():
    """Skin and eyes of a drawn face. The same paint as M_DH_Mech, but the surface carries its own light, so the paint pass
    always gives it the lit tone: a cel painter keeps a face in one clean colour, and hair never streaks it with shadow.
    What shadow a face has (under the fringe, under the chin, on the neck) is drawn into its texture."""
    m = new_material('M_DH_Face')
    g = M(m)
    MT = ROOT + '/Mech/Mech01_Tollkeeper_LOD1/Textures/Mech01_Tollkeeper_LOD1_A_'

    def tparam(pname, suffix):
        t = load(MT + suffix)
        cs = t.get_editor_property('compression_settings')
        if cs == unreal.TextureCompressionSettings.TC_NORMALMAP:
            stype = ST.SAMPLERTYPE_NORMAL
        elif cs == unreal.TextureCompressionSettings.TC_MASKS:
            stype = ST.SAMPLERTYPE_MASKS
        else:
            stype = ST.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else ST.SAMPLERTYPE_LINEAR_COLOR
        return g.node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name=pname, texture=t, sampler_type=stype)

    base, orm, nrm = tparam('BaseColorTex', 'BaseColor'), tparam('ORMTex', 'ORM'), tparam('NormalTex', 'Normal')
    c = g.custom(FACE_CODE, [('Base', base), ('ORM', orm), ('Sat', g.sp('Sat', 1.0)), ('Tint', g.vp('Tint', (1.0, 1.0, 1.0, 1.0)))], desc='DH Face Colour')
    g.out(c, MP.MP_BASE_COLOR)
    g.out(g.custom('return C.rgb * A;', [('C', c), ('A', g.sp('SelfLight', 0.9))], desc='own light'), MP.MP_EMISSIVE_COLOR)
    nn = g.custom('return normalize(lerp(float3(0, 0, 1), N.xyz, Amount));', [('N', nrm), ('Amount', g.sp('NormalAmount', 0.06))], desc='soft normal')
    g.out(nn, MP.MP_NORMAL)
    g.flat_pbr()
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_MORPH_TARGETS)
    return g.done()


# ------------------------------------------------------------------ sky
SKY_CODE = r'''
float3 d = normalize(WP - CamPos);
float e = asin(clamp(d.z, -1.0, 1.0));
float az = atan2(d.y, d.x);
float t = saturate(e / 1.5708);
float3 sky = lerp(SkyHorizon.rgb, SkyMid.rgb, smoothstep(0.0, 0.20, t));
sky = lerp(sky, SkyZenith.rgb, smoothstep(0.12, 0.70, t));
// a cool band between the haze and the blue, so that the sand glows against it
float bandw = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(az / 6.2831853 * 2.0 + 0.2, 0.3), 0).a - 0.5;
float eb = e + bandw * 0.05;
sky = lerp(sky, BandTint.rgb, smoothstep(0.03, 0.10, eb) * (1 - smoothstep(0.11, 0.27, eb)) * BandAmount * (1 - Storm));
float3 sd = normalize(SunDir.xyz);
float sa = saturate(dot(d, sd));
sky += SunGlow.rgb * (pow(sa, 2.0) * 0.07 + pow(sa, 5.0) * 0.22 + pow(sa, 60.0) * 0.25) * (1 - Storm);
// night: stars that keep their places, a pale river of small ones across the sky
[branch] if (Night > 0.01) {
  float up = smoothstep(0.04, 0.30, e) * Night * (1 - Storm);
  float river = dot(d, normalize(float3(0.55, -0.42, 0.42)));
  float haze2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, d.xy * 0.8 + d.z * 0.3, 0).b;
  river = exp(-river * river * 26.0) * smoothstep(0.30, 0.75, haze2);
  sky += float3(0.030, 0.034, 0.062) * (floor(river * 3.0 + 0.5) / 3.0) * up;
  for (int k = 0; k < 2; k++) {
    float grid = k ? 95.0 : 46.0;
    float3 q = d * grid, ci = floor(q);
    float3 rn = frac(sin(float3(dot(ci, float3(127.1, 311.7, 74.7)), dot(ci, float3(269.5, 183.3, 246.1)), dot(ci, float3(113.5, 271.9, 124.6)))) * 43758.5453);
    float3 at = normalize(ci + 0.25 + 0.5 * rn);
    float is = step(k ? 0.90 - river * 0.16 : 0.945, frac(rn.x * 7.31 + rn.y * 3.17));
    float r = (k ? 0.0011 : 0.0019) * (0.6 + 0.7 * rn.z);
    float far = length(d - at);
    float star = (1 - smoothstep(r * 0.55, r, far)) * is * (0.75 + 0.25 * sin(WindTime * 2.3 + rn.y * 40.0));
    sky += lerp(float3(0.62, 0.74, 1.0), float3(1.0, 0.86, 0.66), step(0.7, rn.z)) * star * (k ? 0.45 : 0.9) * up;
  }
}
// high thin wisps and a far row of small cumulus behind the main clouds
float4 cw = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(e * 1.30 + 0.13, az / 6.2831853 * 2.0 + 0.37 + WindTime * 0.0005), 0);
float4 cw2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(e * 3.10 + 0.41, az / 6.2831853 * 4.0 + WindTime * 0.0009), 0);
float wisp = cw.b * 0.70 + cw2.b * 0.30;
wisp = smoothstep(0.50, 0.58, wisp) * 0.55 + smoothstep(0.62, 0.68, wisp) * 0.45;       // brushed cirrus in two flat tones
sky = lerp(sky, lerp(sky, float3(1.0, 0.98, 0.93) * CloudTint.rgb, 0.40), wisp * smoothstep(0.30, 0.46, e) * (1 - smoothstep(0.75, 1.05, e)) * (1 - Storm));
// long thin streaks lying level, higher up: a few flat strokes of a broad dry brush
float4 st1 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(e * 0.52 + 0.27, az / 6.2831853 * 3.0 + 0.71 + WindTime * 0.0006), 0);
float4 st2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(e * 1.05 + 0.55, az / 6.2831853 * 5.0 + 0.11 + WindTime * 0.0009), 0);
float strk = smoothstep(0.45, 0.62, st1.r) * smoothstep(0.42, 0.56, st1.a) + smoothstep(0.50, 0.66, st2.r) * smoothstep(0.50, 0.62, st2.a) * 0.45;
strk *= smoothstep(0.34, 0.50, e) * (1 - smoothstep(0.95, 1.25, e));
sky = lerp(sky, float3(0.93, 0.93, 0.92) * CloudTint.rgb, saturate(strk) * StreakAmount * (1 - Storm));
float4 cs = Texture2DSampleLevel(CloudTex, CloudTexSampler, float2(az / 6.2831853 * 2.0 + 0.61 + WindTime * 0.0002, 1 - saturate(e / 0.24)), 0);
float lcs = dot(cs.rgb, float3(0.30, 0.59, 0.11));
cs.rgb = lerp(cs.rgb, CloudUnder.rgb * (lcs / dot(CloudUnder.rgb, float3(0.30, 0.59, 0.11))), (1 - smoothstep(0.45, 0.85, lcs)) * UnderAmount);
sky = lerp(sky, lerp(cs.rgb * CloudTint.rgb, DustColor.rgb, 0.35), cs.a * smoothstep(0.0, 0.01, e) * 0.85 * (1 - Storm * 0.6));
float v = 1 - saturate(e / 0.60);
float u = az / 6.2831853 + WindTime * 0.00035;
float4 cl = Texture2DSampleLevel(CloudTex, CloudTexSampler, float2(u, v * 0.999), 0);
float ca = cl.a * smoothstep(0.0, 0.012, e);
// the shaded undersides lean to a soft blue violet; the lit tops stay cream
float lcl = dot(cl.rgb, float3(0.30, 0.59, 0.11));
cl.rgb = lerp(cl.rgb, CloudUnder.rgb * (lcl / dot(CloudUnder.rgb, float3(0.30, 0.59, 0.11))) * 1.04, (1 - smoothstep(0.45, 0.85, lcl)) * UnderAmount);
float3 cc = lerp(cl.rgb * CloudTint.rgb, HazeColor.rgb, (1 - smoothstep(0.0, 0.10, t)) * 0.5);
sky = lerp(sky, cc, ca * (1 - Storm * 0.6));
float isMoon = step(0.5, Night);                                      // the lamp changes from one to the other out of sight
float disc = lerp(smoothstep(0.99930, 0.99950, sa), smoothstep(0.99868, 0.99878, sa), isMoon);
float halo = lerp(smoothstep(0.9958, 0.9962, sa) * 0.30, smoothstep(0.9935, 0.9942, sa) * 0.16 + smoothstep(0.985, 0.986, sa) * 0.07, isMoon);
float3 face = lerp(float3(1.0, 0.965, 0.82), SunGlow.rgb, 0.45 * smoothstep(0.30, 0.02, sd.z));
[branch] if (isMoon > 0.5) {
  float3 mx = normalize(cross(sd, float3(0, 0, 1))), my = cross(mx, sd);
  float2 mp = float2(dot(d, mx), dot(d, my)) / 0.051;
  float2 mw = mp + 0.05 * sin(mp.yx * float2(9.0, 7.0) + 1.0);
  float seas = min(min(length((mw - float2(0.30, 0.38)) * float2(1.0, 1.25)) - 0.27, length(mw - float2(0.02, 0.06)) - 0.20), min(length((mw - float2(0.42, -0.10)) * float2(1.3, 1.0)) - 0.22, length(mw - float2(0.16, -0.52)) - 0.12));
  face = lerp(float3(0.96, 0.97, 0.92), float3(0.72, 0.76, 0.84), 1 - smoothstep(-0.02, 0.02, seas));
  face = lerp(face, float3(0.26, 0.31, 0.50), smoothstep(0.93, 0.97, length(mp + float2(0.34, 0.16))));       // the side turned away
}
sky = lerp(sky, lerp(face, float3(0.55, 0.64, 0.86), isMoon * (1 - disc)), saturate(disc + halo) * (1 - Storm * 0.9) * (1 - ca * 0.9));
// storm: long veils of sand sweeping across the sky, painted in a few flat violet and ochre tones
float azt = az / 6.2831853;  // whole turns, so every multiplier below is an integer and the wrap at +-180 degrees has no seam
float2 vuv = float2(azt * 3.0 + e * 0.9 + WindTime * 0.006, e * 2.6 - azt * 2.0 - WindTime * 0.0015);
float4 sv = Texture2DSampleLevel(StreakTex, StreakTexSampler, vuv, 0);
float4 sv2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, vuv * float2(2.0, 1.5) + float2(WindTime * 0.011, 0.31), 0);
float4 sv3 = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(azt * 2.0 + WindTime * 0.003, e * 1.1), 0);
float swirl = saturate(sv.r * 0.75 + sv2.g * 0.45 + sv3.b * 0.45 - 0.25 + t * 0.55);
swirl = floor(swirl * 3.0 + 0.5) / 3.0;
float3 stormc = lerp(StormSkyA.rgb, lerp(StormSkyA.rgb * 0.82, StormSkyB.rgb, 0.55), swirl);
sky = lerp(sky, stormc, Storm * (0.80 + 0.20 * sv3.b));
// dust hanging low over the desert: a warm band that thins upward in soft steps
float dn = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(azt * 4.0 + WindTime * 0.002, e * 3.0), 0).b;
float dband = exp(-max(e, 0.0) / (0.045 + 0.035 * dn));
dband = lerp(dband, floor(dband * 4.0 + 0.5) / 4.0, 0.45);
sky = lerp(sky, lerp(DustColor.rgb, HazeColor.rgb, 0.35), dband * 0.80 * (1 - Storm));
float hb = lerp(0.03, 0.42, Storm);
sky = lerp(HazeColor.rgb, sky, smoothstep(-0.015, hb, e));
return sky;
'''


def make_sky():
    m = new_material('M_DH_Sky', shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    g = M(m)
    ins = [('WP', g.wp()), ('CamPos', g.cam()), ('CloudTex', g.tobj('T_DH_Clouds', ST.SAMPLERTYPE_COLOR)),
           ('StreakTex', g.tobj('T_DH_WindStreak'))]
    for k in ('SunDir', 'SkyZenith', 'SkyMid', 'SkyHorizon', 'HazeColor', 'SunGlow', 'StormSkyA', 'StormSkyB', 'Storm', 'WindTime', 'DustColor'):
        ins.append((k, g.mpc(k)))
    import dh_night
    ins += [(k, dh_night.ask(g, k)) for k in ('Night', 'CloudTint', 'BandTint')]
    ins += [('CloudUnder', g.vp('CloudUnder', lin('#A6A4C2'))),
            ('BandAmount', g.sp('BandAmount', 0.55)), ('StreakAmount', g.sp('StreakAmount', 0.34)), ('UnderAmount', g.sp('UnderAmount', 0.55))]
    g.out(g.custom(SKY_CODE, ins, desc='DH Sky'), MP.MP_EMISSIVE_COLOR)
    return g.done()


# ------------------------------------------------------------------ post process
PP_CODE = r'''
float3 scene = SceneColor.rgb;
float depth = Depth.r;
if (length(WP - CamPos) > SkyDist) return scene;
float2 uv = GetDefaultSceneTextureUV(Parameters, 1);
float2 px = GetSceneTextureViewSize(1).zw;
float3 Nn = normalize(Normal.xyz);
float3 Vd = normalize(WP - CamPos);
float distM = length(WP - CamPos) * 0.01;
float sten = Stencil.r;
float isRock = step(0.5, sten) * step(sten, 1.5);
float isMech = step(1.5, sten) * step(sten, 2.5);
float isCity = step(2.5, sten);
float isTerr = 1 - step(0.5, sten);
// world projected paint noise, brush strokes and hatching (stable under camera moves)
float3 an = abs(Nn);
float2 wuv = ((an.z > 0.6) ? WP.xy : ((an.x > an.y) ? WP.yz : WP.xz)) * 0.01;
float4 nz1 = Texture2DSampleLevel(PaintTex, PaintTexSampler, wuv / 14.0, 0);
float4 nz2 = Texture2DSampleLevel(PaintTex, PaintTexSampler, wuv / 3.1 + 0.37, 0);
float4 hN = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 2.6, 0);
float4 hF = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 21.0, 0);
float4 hFF = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 160.0, 0);
float nearW = 1 - smoothstep(18.0, 55.0, distM);
float farW = smoothstep(280.0, 700.0, distM);
float4 hat = lerp(lerp(hF, hFF, farW), hN, nearW);
float4 brN = Texture2DSampleLevel(BrushTex, BrushTexSampler, wuv / 6.0, 0);
float4 brF = Texture2DSampleLevel(BrushTex, BrushTexSampler, wuv / 55.0 + 0.23, 0);
float4 br = lerp(brN, brF, smoothstep(35.0, 160.0, distM));
// ---- light term: how much sun reaches this pixel (albedo divided out)
float lb = dot(BaseColor.rgb, float3(0.30, 0.59, 0.11));
float ls = dot(scene, float3(0.30, 0.59, 0.11));
float L = ls / (max(lb, 0.02) * SunRef);
float wob = (nz1.g - 0.5) * 0.14 + (nz2.b - 0.5) * 0.05 + (br.r - 0.5) * 0.06;
float Lw = L + wob;
float lit = smoothstep(LitThreshold - 0.02, LitThreshold + 0.02, Lw);
// dry brush: the edge of a shadow shape breaks into dragged strokes
float eb = smoothstep(LitThreshold - 0.09, LitThreshold, Lw) * (1 - smoothstep(LitThreshold, LitThreshold + 0.09, Lw));
lit = saturate(lit + (br.g - 0.30) * eb * 0.9);
float hi = smoothstep(0.80, 0.84, L + wob * 0.6);
// shadow paint is chosen per surface, the way a cel painter would: ochre on sand, red-brown on rock, olive-teal on built things
float3 shC = ShadowTint.rgb * (isTerr * float3(1.22, 1.14, 0.72) + isRock * float3(1.02, 0.92, 0.78) + (isMech + isCity) * float3(0.80, 1.08, 1.02));
float3 tone = lerp(shC, LitTint.rgb, lit);
// a half-tone step on rock and built forms so round shapes turn in three flat tones
float mid = (1 - smoothstep(LitThreshold + 0.03, LitThreshold + 0.19, Lw)) * lit * (1 - isTerr);
tone = lerp(tone, lerp(shC, LitTint.rgb, 0.62), mid * 0.8);
tone *= 1.0 + hi * float3(0.09, 0.07, 0.01);
float3 col = BaseColor.rgb * tone;
if (lb < 0.004) col = scene;
// brush strokes and blotchy washes inside the flat tones, drifting a little warm and cool
float bw = 1 - smoothstep(600.0, 2000.0, distM);
col *= 1.0 + ((br.r - 0.5) * 0.085 + (br.b - 0.5) * 0.075) * bw;
col = lerp(col, col * float3(1.035, 1.0, 0.93), (br.b - 0.5) * 1.2 * bw);
// ---- haze colour (needed for far ink too): low dust is warmer than the high haze
float hz = WP.z * 0.01;
float sunA = pow(saturate(dot(Vd, normalize(SunDir.xyz))), 5.0);
float3 hc = lerp(HazeColor.rgb, HazeSunColor.rgb, sunA * 0.8);
hc = lerp(lerp(DustColor.rgb, hc, saturate(hz / 70.0 + 0.35)), hc, Storm);
// ---- pen hatching inside shadow shapes, selective by surface class, drawn in the local ink colour
float3 inkLocal = lerp(InkColor.rgb, col * float3(0.34, 0.26, 0.21), 0.36);
float classH = lerp(0.30, 0.85, isRock) + isMech * 0.35 + isCity * 0.4;
float hm = hat.r * (1 - lit) * HatchStrength * classH;
hm = max(hm, hat.b * lit * isRock * 0.35 * HatchStrength);
col = lerp(col, lerp(col * float3(0.62, 0.56, 0.60), inkLocal, 0.35), saturate(hm));
// ---- ink: thick-thin silhouette strokes, fine broken inner lines, all tinted by the paint underneath
float pres = saturate(0.15 + 1.1 * nz1.r);
float thin = lerp(1.0, 0.6, saturate(distM / 500.0));
float w1 = 0.85 * LineWidth * thin * (0.8 + 0.4 * nz2.g);
float w2 = w1 * (1.5 + 2.2 * pres * pres);
float2 o = px * w1;
float2 o2 = px * w2;
float i0 = 1.0 / depth;
float iL = 1.0 / SceneTextureLookup(uv + float2(-o.x, 0), 1, false).r;
float iR = 1.0 / SceneTextureLookup(uv + float2(o.x, 0), 1, false).r;
float iU = 1.0 / SceneTextureLookup(uv + float2(0, -o.y), 1, false).r;
float iD = 1.0 / SceneTextureLookup(uv + float2(0, o.y), 1, false).r;
float jL = 1.0 / SceneTextureLookup(uv + float2(-o2.x, 0), 1, false).r;
float jR = 1.0 / SceneTextureLookup(uv + float2(o2.x, 0), 1, false).r;
float jU = 1.0 / SceneTextureLookup(uv + float2(0, -o2.y), 1, false).r;
float jD = 1.0 / SceneTextureLookup(uv + float2(0, o2.y), 1, false).r;
float lap = (max(iL + iR - 2 * i0, 0) + max(iU + iD - 2 * i0, 0)) * depth;
float lap2 = (max(jL + jR - 2 * i0, 0) + max(jU + jD - 2 * i0, 0)) * depth;
float eD = smoothstep(0.010, 0.030, lap);
float eD2 = smoothstep(0.06, 0.16, lap2);
// the near side of a big depth jump also takes a line, so dune crests and roofs read against the sky
float gFar = max(max(1 - iL / i0, 1 - iR / i0), max(1 - iU / i0, 1 - iD / i0));
float eSil = smoothstep(0.55, 0.80, gFar);
float3 nL = SceneTextureLookup(uv + float2(-o.x, 0), 8, false).xyz;
float3 nR = SceneTextureLookup(uv + float2(o.x, 0), 8, false).xyz;
float3 nU = SceneTextureLookup(uv + float2(0, -o.y), 8, false).xyz;
float3 nD = SceneTextureLookup(uv + float2(0, o.y), 8, false).xyz;
float nd = max(1 - dot(nL, nR), 1 - dot(nU, nD));
float eN = smoothstep(0.22, 0.55, nd) * saturate(isRock * 0.8 * (1 - smoothstep(120.0, 420.0, distM)) + isCity * 0.7 * (1 - smoothstep(1200.0, 2600.0, distM)));
eN = max(eN, smoothstep(0.55, 0.95, nd) * isMech * (1 - smoothstep(120.0, 420.0, distM)));
float sL = SceneTextureLookup(uv + float2(-o.x, 0), 25, false).r;
float sR = SceneTextureLookup(uv + float2(o.x, 0), 25, false).r;
float sU = SceneTextureLookup(uv + float2(0, -o.y), 25, false).r;
float sD = SceneTextureLookup(uv + float2(0, o.y), 25, false).r;
float eS = saturate(abs(sL - sR) + abs(sU - sD));
float inkSil = saturate(max(eD2, eSil));
float inkFine = saturate(max(max(eD, eS * 0.85), eN * 0.75));
inkFine *= lerp(1.0, smoothstep(0.16, 0.30, nz2.r), 0.55);          // the pen lifts now and then
float ink = saturate(max(inkSil, inkFine * (0.62 + 0.38 * pres))) * LineStrength;
ink *= lerp(1.0, 0.55, saturate(distM / 2600.0));
float3 inkC = lerp(inkLocal, InkColor.rgb, inkSil * 0.55);
inkC = lerp(inkC, hc * 0.55, saturate(distM / 3000.0) * 0.5);
col = lerp(col, inkC, ink);
// ---- painted atmospheric perspective: far things lose colour contrast first, then sink into stepped washes of haze
float kf = lerp(1.0, 0.30, saturate(hz / 280.0));
float fog = 1 - exp(-distM * HazeDensity * kf);
float2 puv = float2(atan2(Vd.y, Vd.x) / 6.2831853 * 9.0 + WindTime * 0.02, Vd.z * 2.4 - WindTime * 0.004);
float puff = Texture2DSampleLevel(StreakTex, StreakTexSampler, puv, 0).b;
fog = saturate(fog * lerp(1.0, 0.55 + 0.9 * puff, Storm)) * HazeMax;
float lumc = dot(col, float3(0.30, 0.59, 0.11));
col = lerp(col, lerp(float3(lumc, lumc, lumc), col, 0.70), saturate(fog * 1.3));
float fq = fog * 6.0;
float fogS = (floor(fq) + smoothstep(0.30, 0.70, frac(fq))) / 6.0;
fog = lerp(fog, fogS, 0.5 * (1 - Storm));
col = lerp(col, hc, fog);
if (DebugMode > 0.5) col = float3(L, lit, ink);
return col;
'''

PP_GRAIN = r'''
float2 suv = ScreenUV * float2(1.78, 1.0) * 2.3;
float4 g = Texture2DSampleLevel(PaintTex, PaintTexSampler, suv, 0);
float3 c = Col * (1.0 + (g.b - 0.5) * 0.07 + (g.g - 0.5) * 0.05);
return c;
'''


def make_pp():
    m = new_material('PP_DH_Paint', domain=unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    g = M(m)

    def st(sid):
        return g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=sid)

    S = unreal.SceneTextureId
    ins = [('SceneColor', st(S.PPI_POST_PROCESS_INPUT0)), ('BaseColor', st(S.PPI_BASE_COLOR)), ('Normal', st(S.PPI_WORLD_NORMAL)),
           ('Depth', st(S.PPI_SCENE_DEPTH)), ('Stencil', st(S.PPI_CUSTOM_STENCIL)), ('WP', g.wp()), ('CamPos', g.cam()),
           ('PaintTex', g.tobj('T_DH_PaintNoise')), ('HatchTex', g.tobj('T_DH_Hatch')), ('StreakTex', g.tobj('T_DH_WindStreak')),
           ('BrushTex', g.tobj('T_DH_Brush')), ('LineWidth', g.sp('LineWidth', 0.85)), ('SkyDist', g.sp('SkyDist', 1100000.0))]
    for k in ('LitTint', 'ShadowTint', 'HazeColor', 'HazeSunColor', 'DustColor', 'SunDir', 'InkColor', 'HazeDensity', 'HazeMax', 'Storm',
              'WindTime', 'LineStrength', 'HatchStrength', 'LitThreshold', 'SunRef', 'DebugMode'):
        ins.append((k, g.mpc(k)))
    c = g.custom(PP_CODE, ins, desc='DH Paint')
    sp = g.node(unreal.MaterialExpressionScreenPosition)
    c2 = g.custom(PP_GRAIN, [('Col', c), ('ScreenUV', sp), ('PaintTex', g.tobj('T_DH_PaintNoise'))], desc='DH Grain')
    g.out(c2, MP.MP_EMISSIVE_COLOR)
    g.done()

    m2 = new_material('PP_DH_Display', domain=unreal.MaterialDomain.MD_POST_PROCESS)
    m2.set_editor_property('blendable_location', unreal.BlendableLocation.BL_REPLACING_TONEMAPPER)
    g2 = M(m2)
    sc = g2.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=S.PPI_POST_PROCESS_INPUT0)
    c3 = g2.custom('return saturate(SceneColor.rgb * Exposure);', [('SceneColor', sc), ('Exposure', g2.mpc('Exposure'))], desc='DH Display')
    g2.out(c3, MP.MP_EMISSIVE_COLOR)
    g2.done()
    return m, m2


# ------------------------------------------------------------------ particles and decals
def make_fx_materials(dust_only=False):
    import dh_night
    BM = unreal.BlendMode
    out = {}
    for name, tname in (('M_DH_Dust', 'T_DH_Puff'), ('M_DH_Streak', 'T_DH_StreakSprite')):
        m = new_material(name, folder=ROOT + '/FX', blend=BM.BLEND_TRANSLUCENT, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
        m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
        g = M(m)
        t = g.node(unreal.MaterialExpressionTextureSample, texture=tex(tname), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR)
        if name == 'M_DH_Streak':
            # velocity aligned sprites point their V axis along the motion; the streak texture runs along U
            sw = g.custom('return UV.yx;', [('UV', g.uv(0))], out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT2, desc='swap uv')
            g.link(sw, t, 'UVs')
        pc = g.node(unreal.MaterialExpressionParticleColor)
        df = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=60.0)
        code_c = 'return PC.rgb * lerp(0.80, 1.06, Tex.r) * lerp(float3(1,1,1), float3(0.94, 0.80, 0.64), Storm) * FxTint;'
        c = g.custom(code_c, [('PC', pc), ('Tex', (t, 'RGBA')), ('Storm', g.mpc('Storm')), ('FxTint', dh_night.ask(g, 'FxTint'))], desc='FX colour')
        g.out(c, MP.MP_EMISSIVE_COLOR)
        a = g.custom('return saturate(Tex.a * PCA) * DF;', [('Tex', (t, 'RGBA')), ('PCA', (pc, 'A')), ('DF', df)],
                     out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='FX alpha')
        g.out(a, MP.MP_OPACITY)
        MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES)
        out[name] = g.done()
    # cel-shaded dust for footsteps, impacts and spindrift: hard scalloped edge, two flat tones, a darker rim line
    m = new_material('M_DH_DustCel', folder=ROOT + '/FX', blend=BM.BLEND_TRANSLUCENT, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
    m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
    g = M(m)
    t = g.node(unreal.MaterialExpressionTextureSample, texture=tex('T_DH_Puff'), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR)
    pc = g.node(unreal.MaterialExpressionParticleColor)
    df = g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=25.0)
    cel = r'''
float A = Tex.a * saturate(PCA * 1.9);
float3 lit = PC.rgb * 1.04;
float3 shd = PC.rgb * float3(0.80, 0.72, 0.66);
float3 c = lerp(shd, lit, smoothstep(0.42, 0.48, Tex.r));
float rim = 1 - smoothstep(0.22, 0.30, A);
c = lerp(c, PC.rgb * float3(0.60, 0.50, 0.44), rim * 0.85);
return c * lerp(float3(1,1,1), float3(0.86, 0.70, 0.52), Storm) * FxTint;
'''
    g.out(g.custom(cel, [('PC', pc), ('PCA', (pc, 'A')), ('Tex', (t, 'RGBA')), ('Storm', g.mpc('Storm')), ('FxTint', dh_night.ask(g, 'FxTint'))], desc='cel dust colour'), MP.MP_EMISSIVE_COLOR)
    a = g.custom('float A = Tex.a * saturate(PCA * 1.9); return smoothstep(0.17, 0.22, A) * 0.92 * DF;', [('Tex', (t, 'RGBA')), ('PCA', (pc, 'A')), ('DF', df)],
                 out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='cel dust alpha')
    g.out(a, MP.MP_OPACITY)
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES)
    out['M_DH_DustCel'] = g.done()
    if dust_only:
        return out
    # footprint decal: pressed-in sole with a raised rim, fades over its lifetime
    m = new_material('M_DH_Footprint', folder=ROOT + '/FX', domain=unreal.MaterialDomain.MD_DEFERRED_DECAL, blend=BM.BLEND_TRANSLUCENT)
    g = M(m)
    t = g.node(unreal.MaterialExpressionTextureSample, texture=tex('T_DH_Footprint'), sampler_type=ST.SAMPLERTYPE_MASKS)
    life = g.node(unreal.MaterialExpressionDecalLifetimeOpacity)
    c = g.custom('return lerp(Rim.rgb, Deep.rgb, smoothstep(0.15, 0.6, Tex.b));',
                 [('Tex', (t, 'RGBA')), ('Rim', g.vp('Rim', lin('#F0D488'))), ('Deep', g.vp('Deep', lin('#B98C40')))], desc='print colour')
    g.out(c, MP.MP_BASE_COLOR)
    n = g.custom('float2 n = (Tex.rg * 2 - 1) * 1.6; return normalize(float3(n, 1));', [('Tex', (t, 'RGBA'))], desc='print normal')
    g.out(n, MP.MP_NORMAL)
    a = g.custom('return saturate(Tex.a * Life * Strength);', [('Tex', (t, 'RGBA')), ('Life', life), ('Strength', g.sp('Strength', 0.95))],
                 out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='print alpha')
    g.out(a, MP.MP_OPACITY)
    g.out(g.const(1.0), MP.MP_ROUGHNESS)
    out['M_DH_Footprint'] = g.done()
    return out


TRACK_CODE = r'''
float2 p = WP.xy * 0.01;
float4 n = Texture2DSample(PaintTex, PaintTexSampler, p / 2.3);
float4 g = Texture2DSample(GroundTex, GroundTexSampler, p / 5.0);
float f = smoothstep(0.30, 0.70, UV1.x + (n.r - 0.5) * 0.35);
float3 c = lerp(Rim.rgb, Floor.rgb, f);
c = lerp(c, Fleck.rgb, g.r * 0.35 * (1 - f));
c *= lerp(0.95, 1.05, n.g);
return c;
'''

# the wind fills a print in: its age is counted in WindTime, which runs faster the harder it blows
TRACK_FILL = 'return saturate((WindTime - Born) / max(FillTime, 0.01));'
TRACK_WPO = 'float k = smoothstep(0.0, 1.0, Fill); return float3(0, 0, -UV2.x * 10.0 * k * 0.9);'
TRACK_MASK = r'''
float2 p = WP.xy * 0.01;
float n = Texture2DSample(PaintTex, PaintTexSampler, p / 1.7).r * 0.6 + Texture2DSample(PaintTex, PaintTexSampler, p / 0.45).g * 0.4;
// drifting sand eats the print from the outside in, in ragged patches
float keep = 1.0 - Fill * (1.0 + 0.35 * UV2.y) + (n - 0.5) * 0.7 * smoothstep(0.0, 0.25, Fill);
return keep;
'''


def make_track():
    """Sand pushed up around a footprint (pale, loose) and the pressed floor inside it (darker, packed); the wind slowly fills it in."""
    m = new_material('M_DH_Track', folder=ROOT + '/FX', blend=unreal.BlendMode.BLEND_MASKED)
    g = M(m)
    c = g.custom(TRACK_CODE, [('WP', g.wp()), ('UV1', g.uv(1)), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('GroundTex', g.tobj('T_DH_Ground')),
                              ('Rim', g.vp('Rim', lin('#F3E4AE'))), ('Floor', g.vp('Floor', lin('#DCC080'))), ('Fleck', g.vp('Fleck', lin('#A67C3C')))],
                 desc='DH Track')
    g.out(c, MP.MP_BASE_COLOR)
    born = g.node(unreal.MaterialExpressionPerInstanceCustomData, data_index=0, const_default_value=0.0)
    fill = g.custom(TRACK_FILL, [('WindTime', g.mpc('WindTime')), ('Born', born), ('FillTime', g.sp('FillTime', 42.0))],
                    out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='print age')
    g.out(g.custom(TRACK_WPO, [('Fill', fill), ('UV2', g.uv(2))], desc='fill in'), MP.MP_WORLD_POSITION_OFFSET)
    g.out(g.custom(TRACK_MASK, [('WP', g.wp()), ('Fill', fill), ('UV2', g.uv(2)), ('PaintTex', g.tobj('T_DH_PaintNoise'))],
                   out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, desc='dissolve'), MP.MP_OPACITY_MASK)
    g.flat_pbr()
    MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    return g.done()


def build_all():
    global MPC
    MPC = make_mpc()
    res = {}
    res['sand'] = make_sand()
    res['rock'] = make_rock()
    res['ind'] = make_industrial()
    res['paints'] = make_paint_instances(res['ind'])
    res['mech'] = make_mech()[0]
    res['sky'] = make_sky()
    res['pp'] = make_pp()
    res['fx'] = make_fx_materials()
    return res


def ensure_params():
    """Add any weather collection parameters that are listed above but missing from the saved asset."""
    mpc = load(MAT + '/MPC_DH_Weather')
    sc = list(mpc.get_editor_property('scalar_parameters'))
    vc = list(mpc.get_editor_property('vector_parameters'))
    have = set(str(p.get_editor_property('parameter_name')) for p in sc + vc)
    added = []
    for n, v in SCALARS:
        if n not in have:
            p = unreal.CollectionScalarParameter()
            p.set_editor_property('parameter_name', n)
            p.set_editor_property('default_value', v)
            sc.append(p)
            added.append(n)
    for n, v in VECTORS:
        if n not in have:
            p = unreal.CollectionVectorParameter()
            p.set_editor_property('parameter_name', n)
            p.set_editor_property('default_value', unreal.LinearColor(*v))
            vc.append(p)
            added.append(n)
    if added:
        mpc.set_editor_property('scalar_parameters', sc)
        mpc.set_editor_property('vector_parameters', vc)
        eal.save_loaded_asset(mpc)
    return added


def set_w(**kw):
    """Set weather collection values on the editor world (preview) -- scalars or 3/4-tuples."""
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mpc = load(MAT + '/MPC_DH_Weather')
    for k, v in kw.items():
        if isinstance(v, (int, float)):
            unreal.MaterialLibrary.set_scalar_parameter_value(w, mpc, k, float(v))
        else:
            v = tuple(v) + (1.0,) * (4 - len(v))
            unreal.MaterialLibrary.set_vector_parameter_value(w, mpc, k, unreal.LinearColor(*v))


def set_default(**kw):
    """Change the stored defaults of the weather collection (keeps parameter ids)."""
    mpc = load(MAT + '/MPC_DH_Weather')
    sc = list(mpc.get_editor_property('scalar_parameters'))
    vc = list(mpc.get_editor_property('vector_parameters'))
    for p in sc:
        n = str(p.get_editor_property('parameter_name'))
        if n in kw:
            p.set_editor_property('default_value', float(kw[n]))
    for p in vc:
        n = str(p.get_editor_property('parameter_name'))
        if n in kw:
            v = tuple(kw[n]) + (1.0,) * (4 - len(kw[n]))
            p.set_editor_property('default_value', unreal.LinearColor(*v))
    mpc.set_editor_property('scalar_parameters', sc)
    mpc.set_editor_property('vector_parameters', vc)
    eal.save_loaded_asset(mpc)
