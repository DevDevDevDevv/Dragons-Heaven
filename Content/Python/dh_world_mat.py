"""Open-world ground materials. One painted ground, three sources for its surface masks:
  M_DH_Land      landscape paint layers (Slip, Crest, Windward, Rock, Gravel, Wadi, Path)
  M_DH_LandFar   mesh UV channels (the mountain ring beyond the landscape)
  M_DH_LandHLOD  one low-resolution world mask texture (distant stand-ins for unloaded landscape)
The sand itself is the same code as M_DH_Sand, so DH_Desert and the open world share one look.
"""
import unreal
from dhkit import *
import dh_materials as dm
import dh_ink
import dh_night
import dh_day
import dh_oasis
import dh_rich
import dh_storm

LAYERS = ('Slip', 'Crest', 'Windward', 'Rock', 'Gravel', 'Wadi', 'Path')
F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1


def _swap(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('sand code changed, expected once: ' + a[:70])
    return s.replace(a, b)


def land_code():
    s = hand_drawn(dm.SAND_CODE)
    s = _swap(s, 'float slip = UV1.x, crest = UV1.y, pan = saturate(UV2.x), windward = UV2.y;',
              'float slip = mSlip, crest = mCrest, windward = mWind, pan = saturate(mGravel + mWadi);')
    s = _swap(s, 'float gravel = saturate(UV3.x) * pan, wadi = saturate(UV3.y) * smoothstep(0.2, 0.6, pan);', 'float gravel = saturate(mGravel), wadi = saturate(mWadi);')
    i = s.index('float panMask = ')
    j = s.index('\n', i)
    s = s[:i] + 'float panMask = saturate(max(gm, wm));' + s[j:]
    k = s.index('// ---- sand on the move')
    extra = r'''
// ---- old roads: packed sand, a touch darker and warmer, half buried where the wind crosses them
float pm = smoothstep(0.35, 0.70, mPath + (n2.r - 0.5) * 0.55) * (0.55 + 0.45 * smoothstep(0.35, 0.60, n1.b));
float3 pc = lerp(SandSlip.rgb, GravelCol.rgb, 0.35) * lerp(0.95, 1.05, n2.g);
pc = lerp(pc, PebbleDark.rgb, fleck * 0.45);
c = lerp(c, pc, pm * 0.80);
// ---- bare rock on steep ground: flat strata bands that run level through the whole country
float3 an = abs(N);
float2 side = ((an.x > an.y) ? float2(WP.y, WP.z) : float2(WP.x, WP.z)) * 0.01;
float zb = WP.z * 0.01 + (n3.g - 0.5) * 7.0 + (n1.b - 0.5) * 0.5;
float4 stN = Texture2DSample(StrataTex, StrataTexSampler, float2(side.x / 120.0, -zb / 34.0));
float4 stF = Texture2DSample(StrataTex, StrataTexSampler, float2(side.x / 640.0 + 0.3, -zb / 150.0));
float4 rn = Texture2DSample(PaintTex, PaintTexSampler, side / 17.0);
float bandv = saturate(lerp(stN.r, stF.r, smoothstep(160.0, 700.0, dist) * 0.65 + 0.2));
float3 rc = lerp(RockA.rgb, RockB.rgb, smoothstep(0.30, 0.50, bandv));
rc = lerp(rc, RockC.rgb, smoothstep(0.66, 0.80, bandv));
rc *= lerp(0.92, 1.07, rn.g);
float rl = lerp(saturate(stN.g * 0.7 + stN.b * 0.6), saturate(stF.g * 0.7 + stF.b * 0.5), smoothstep(250.0, 800.0, dist));
rc = lerp(rc, RockLine.rgb, rl * 0.75 * (1 - smoothstep(1500.0, 3600.0, dist)));
// sand rests on the ledges
rc = lerp(rc, SandA.rgb * lerp(0.95, 1.04, n1.g), smoothstep(0.80, 0.92, N.z + (n2.r - 0.5) * 0.16));
float steep = 1 - smoothstep(0.66, 0.76, N.z + (n2.g - 0.5) * 0.10);
float rk = max(smoothstep(0.34, 0.58, mRock + (n2.r - 0.5) * 0.40 + (gB.a - 0.5) * 0.20), steep) * (1 - pm);
c = lerp(c, rc, rk);
panMask *= 1 - rk;
windward *= 1 - rk;
'''
    s = s[:k] + extra + s[k:]
    # along the water of an oasis the sand is dark and damp, and above that there is a green breath on it
    e = s.rindex('return c;')
    s = s[:e] + r'''[branch] if (dist < 900.0) for (int o = 0; o < Pools; o++)
{
    float od = length(p - Pool[o].xy), oh = WP.z * 0.01 - Pool[o].z + (n1.g - 0.5) * 0.30;
    if (od < Pool[o].w)
    {
        float rim = 1 - smoothstep(Pool[o].w * 0.75, Pool[o].w, od);
        c *= lerp(1.0, float3(0.86, 0.96, 0.70), rim * (1 - smoothstep(0.7, 2.6, oh)) * (0.45 + 0.55 * smoothstep(0.40, 0.60, n2.g)));
        c *= lerp(1.0, float3(0.66, 0.60, 0.52), rim * (1 - smoothstep(0.10, 0.42, oh)));
    }
}
''' + s[e:]
    s = dh_oasis.hlsl() + s
    # drifting streaks do not climb rock
    s = _swap(s, 'c = lerp(c, StreakCol.rgb, streak * 0.75);', 'c = lerp(c, StreakCol.rgb, streak * 0.75 * (1 - rk * 0.85));')
    return s


# The open world's sand is drawn by hand: ripples and contour strokes wander with smooth, broad noise, so neither rows nor tiles can be made out.
WANDER = 'float4 wb = %s;\nfloat2 rb = float2(%s) + (wb.ba - 0.5) * 5.0;'
WUV = 'p / float2(190.0, 105.0) + 0.17'
STROKES = r'''float cv = hz / ContourStep + (wb.b - 0.5) * 0.6 + (wb.a - 0.5) * 2.2;
float fw = max(fwidth(cv), 1e-5);
float cid = floor(cv);                                              // every stroke level has its own hand: where it is lifted and how hard it presses
float chs = frac(sin(cid * 12.9898) * 43758.547);
float4 wl = Texture2DSampleGrad(StreakTex, StreakTexSampler, p.yx / float2(260.0, 150.0) + chs * float2(3.7, 1.9), ddx(p.yx) / float2(260.0, 150.0), ddy(p.yx) / float2(260.0, 150.0));
float press = smoothstep(0.44, 0.66, wl.b * 0.65 + wl.a * 0.35 + (chs - 0.5) * 0.10);
float cl = 1 - smoothstep(0.25 + 0.45 * press, 0.70 + 0.75 * press, abs(frac(cv) - 0.5) / fw);
cl *= smoothstep(0.0015, 0.008, fw) * (1 - smoothstep(0.16, 0.38, fw));
cl *= press * smoothstep(0.0015, 0.012, 1 - N.z);                      // nothing to follow on level sand
'''


def hand_drawn(s):
    s = _swap(s, 'float2 rb = float2(across, along);', WANDER % ('Texture2DSampleGrad(StreakTex, StreakTexSampler, %s, ddx(p) * 0.08, ddy(p) * 0.08)' % WUV, 'across, along'))
    # two long ripple trains of different size and lie, handing over to each other
    s = _swap(s, 'float4 rF = Texture2DSample(RippleTex, RippleTexSampler, rb / 34.0);',
              'float2 rbF = rb + (wb.ab - 0.5) * 16.0;\n'
              'float4 rF = lerp(Texture2DSample(RippleTex, RippleTexSampler, rbF / 34.0), Texture2DSample(RippleTex, RippleTexSampler, '
              'float2(dot(rbF, float2(0.956, 0.292)), dot(rbF, float2(-0.292, 0.956))) / 47.0 + 0.41), smoothstep(0.42, 0.58, wb.a));')
    a, b = s.index('float cv = '), s.index('cl *= saturate(windward * 0.9')
    s = s[:a] + STROKES + s[b:]
    return _swap(s, 'lines * 0.36 + cl * 0.62 + run * 0.30', 'lines * 0.32 + cl * 0.50 + run * 0.30')


LAND_NORMAL = _swap(dm.SAND_NORMAL, 'float4 rN = Texture2DSample(RippleTex, RippleTexSampler, float2(dot(p, wq), dot(p, wd)) / 3.4);',
                    WANDER % ('Texture2DSampleLevel(StreakTex, StreakTexSampler, %s, 0)' % WUV, 'dot(p, wq), dot(p, wd)')
                    + '\nfloat4 rN = Texture2DSample(RippleTex, RippleTexSampler, rb / 3.4);')
LAND_NORMAL = LAND_NORMAL.replace('(1 - saturate(UV2.x)) * Strength', '(1 - saturate(mGravel + mWadi + mRock + mPath * 0.5)) * Strength')


def _masks(g, source):
    """Dictionary of the seven surface masks for the chosen source."""
    if source == 'land':
        return {k: g.node(unreal.MaterialExpressionLandscapeLayerSample, parameter_name=k, preview_weight=0.0) for k in LAYERS}
    if source == 'far':
        u1, u2, u3 = g.uv(1), g.uv(2), g.uv(3)
        pick = lambda u, c: g.custom('return saturate(UV.%s);' % c, [('UV', u)], out_type=F1, desc='mask ' + c)
        z = g.const(0.0)
        return dict(Slip=pick(u1, 'x'), Crest=pick(u1, 'y'), Rock=pick(u2, 'x'), Windward=pick(u2, 'y'), Gravel=pick(u3, 'x'), Wadi=pick(u3, 'y'), Path=z)
    # hlod: R rock, G slip, B wash
    wp = g.wp()
    tx = g.tobj('T_DH_WorldMask')
    m = g.custom('return Texture2DSampleLevel(Mask, MaskSampler, saturate(WP.xy / 812800.0 + 0.5), 0).rgb;', [('WP', wp), ('Mask', tx)], desc='world mask')
    pick = lambda c: g.custom('return M.%s;' % c, [('M', m)], out_type=F1, desc='mask ' + c)
    z = g.const(0.0)
    return dict(Slip=pick('g'), Crest=z, Rock=pick('r'), Windward=g.custom('return 0.35 * (1 - M.r);', [('M', m)], out_type=F1, desc='windward'), Gravel=z, Wadi=pick('b'), Path=z)


def make(name, source):
    m = new_material(name)
    g = dm.M(m)
    mk = _masks(g, source)
    wp, cam = g.wp(), g.cam()
    nrm = g.node(unreal.MaterialExpressionPixelNormalWS if source == 'land' else unreal.MaterialExpressionVertexNormalWS)
    ins = [('WP', wp), ('CamPos', cam), ('N', nrm), ('mSlip', mk['Slip']), ('mCrest', mk['Crest']), ('mWind', mk['Windward']),
           ('mRock', mk['Rock']), ('mGravel', mk['Gravel']), ('mWadi', mk['Wadi']), ('mPath', mk['Path']),
           ('WindDir', g.mpc('WindDir')), ('WindStrength', g.mpc('WindStrength')), ('WindTime', g.mpc('WindTime')), ('Storm', g.mpc('Storm')),
           ('PaintTex', g.tobj('T_DH_PaintNoise')), ('RippleTex', g.tobj('T_DH_Ripple')), ('CrackTex', g.tobj('T_DH_Crack')),
           ('StreakTex', g.tobj('T_DH_WindStreak')), ('GroundTex', g.tobj('T_DH_Ground')), ('StrataTex', g.tobj('T_DH_Strata')),
           ('ContourStep', g.sp('ContourStep', 1.6))]
    for k in ('SandA', 'SandB', 'SandWarm', 'SandSlip', 'Crest', 'HardCol', 'HardWarm', 'FleckCol', 'CrackCol', 'GravelCol', 'PebbleDark',
              'PebblePale', 'WadiCol', 'LineCol', 'StreakCol', 'RockA', 'RockB', 'RockC', 'RockLine'):
        ins.append((k, g.col(k)))
    g.out(g.custom(fast_land_code(), ins, desc='DH Land Colour'), dm.MP.MP_BASE_COLOR)
    if source == 'land':
        n = g.custom(fast_normal(), [('WP', wp), ('CamPos', cam), ('mGravel', mk['Gravel']), ('mWadi', mk['Wadi']), ('mRock', mk['Rock']), ('mPath', mk['Path']),
                                   ('WindDir', g.mpc('WindDir')), ('RippleTex', g.tobj('T_DH_Ripple')), ('StreakTex', g.tobj('T_DH_WindStreak')), ('Detail', dh_night.ask(g, 'Detail')), ('Strength', g.sp('RippleNormal', 0.15))], desc='DH Land Normal')
        g.out(n, dm.MP.MP_NORMAL)
        import dh_wild
        if eal.does_asset_exist(dh_wild.DIR + '/GT_DH_Grass'):
            dh_wild.output(g, mk, wp, nrm)
    g.flat_pbr()
    return g.done()


def build(which=('land', 'far', 'hlod')):
    dm.MPC = load(dm.MAT + '/MPC_DH_Weather')
    names = dict(land='M_DH_Land', far='M_DH_LandFar', hlod='M_DH_LandHLOD')
    out = {}
    for w in which:
        out[w] = make(names[w], w)
    return out


# The tones the user approved in DH_Desert (pale straw sand). The paint pass deepens every colour, so these start lighter than they look.
LAND_TONES = dict(SandA='#EBDBA6', SandB='#F1E5BC', SandWarm='#E6CC92', SandSlip='#E2C283', GravelCol='#D6B078', LineCol='#B98F4C', FleckCol='#A67C3C', PebbleDark='#A77C4C')


def instances():
    out = {}
    for n in ('Land', 'LandFar', 'LandHLOD'):
        if eal.does_asset_exist(dm.MAT + '/M_DH_' + n):
            out[n] = mi('MI_DH_' + n, load(dm.MAT + '/M_DH_' + n), vectors={k: dm.lin(v) for k, v in LAND_TONES.items()})
    return out


# ---------------------------------------------------------------------------------------------- fast versions (same picture, less work)
def fast_land_code():
    """land_code() with every texture that only matters near the eye, on rock, or on hard ground read only where it is used."""
    s = land_code()
    s = s.replace('float dist = length(WP - CamPos) * 0.01;', 'float dist = length(WP - CamPos) * 0.01;\nfloat2 gx = ddx(p), gy = ddy(p);\nfloat2 rx = float2(dot(gx, wq), dot(gx, wd)), ry = float2(dot(gy, wq), dot(gy, wd));\n'
                  'float3 wx = ddx(WP) * 0.01, wy = ddy(WP) * 0.01;', 1)

    def near(line_start, decl, cond, body):
        nonlocal s
        i = s.index(line_start)
        j = s.index('\n', i)
        s = s[:i] + '%s\n[branch] if (%s) { %s }' % (decl, cond, body) + s[j:]

    near('float4 gA = ', 'float4 gA = 0;', 'dist < 70.0', 'gA = Texture2DSampleGrad(GroundTex, GroundTexSampler, p / 11.0, gx / 11.0, gy / 11.0);')
    near('float4 rN = ', 'float4 rN = float4(0.4, 0.5, 0.5, 0);', 'dist < 70.0', 'rN = Texture2DSampleGrad(RippleTex, RippleTexSampler, rb / 3.4, rx / 3.4, ry / 3.4);')
    near('float run = ', 'float run = 0;', 'slip > 0.01 && dist < 220.0',
         'run = Texture2DSampleGrad(StreakTex, StreakTexSampler, float2(along / 9.0 - WindTime * 0.07, across / 2.6), rx.yx / float2(9.0, 2.6), ry.yx / float2(9.0, 2.6)).g '
         '* slip * (0.45 + 0.9 * WindStrength) * (1 - smoothstep(60.0, 220.0, dist));')
    near('float4 gG = ', 'float4 gG = 0, gH = 0;', 'dist < 80.0',
         'gG = Texture2DSampleGrad(GroundTex, GroundTexSampler, p / 2.3 + 0.19, gx / 2.3, gy / 2.3); gH = Texture2DSampleGrad(GroundTex, GroundTexSampler, p / 6.1 + 0.53, gx / 6.1, gy / 6.1);')
    i = s.index('float4 gH = Texture2DSample(')
    s = s[:i] + s[s.index('\n', i) + 1:]
    # the whole hard-ground block runs only on gravel and dry wash
    a, b = s.index('float3 hc = lerp(HardCol'), s.index('float panMask = ')
    blk = s[a:b].replace('float3 hc = ', 'hc = ', 1).replace('float gm = ', 'gm = ', 1).replace('float wm = ', 'wm = ', 1)
    for old, new in (('Texture2DSample(StreakTex, StreakTexSampler, float2(along / 27.0, across / 6.5))',
                      'Texture2DSampleGrad(StreakTex, StreakTexSampler, float2(along / 27.0, across / 6.5), rx.yx / float2(27.0, 6.5), ry.yx / float2(27.0, 6.5))'),
                     ('Texture2DSample(CrackTex, CrackTexSampler, p / 3.2)', 'Texture2DSampleGrad(CrackTex, CrackTexSampler, p / 3.2, gx / 3.2, gy / 3.2)'),
                     ('Texture2DSample(StreakTex, StreakTexSampler, float2(p.x / 21.0, p.y / 5.0))',
                      'Texture2DSampleGrad(StreakTex, StreakTexSampler, float2(p.x / 21.0, p.y / 5.0), gx / float2(21.0, 5.0), gy / float2(21.0, 5.0))')):
        blk = _swap(blk, old, new)
    s = s[:a] + 'float3 hc = c; float gm = 0, wm = 0;\n[branch] if (gravel > 0.004 || wadi > 0.10) {\n' + blk + '}\n' + s[b:]
    # strata only where there is rock
    a, b = s.index('float3 an = abs(N);'), s.index('panMask *= 1 - rk;')
    blk = s[a:b]
    blk = _swap(blk, 'float rk = ', 'rk = ')
    for tex, uv, div in (('stN', 'float2(side.x / 120.0, -zb / 34.0)', '120.0, 34.0'), ('stF', 'float2(side.x / 640.0 + 0.3, -zb / 150.0)', '640.0, 150.0')):
        blk = _swap(blk, 'Texture2DSample(StrataTex, StrataTexSampler, %s)' % uv, 'Texture2DSampleGrad(StrataTex, StrataTexSampler, %s, sx / float2(%s), sy / float2(%s))' % (uv, div, div))
    blk = _swap(blk, 'Texture2DSample(PaintTex, PaintTexSampler, side / 17.0)', 'Texture2DSampleGrad(PaintTex, PaintTexSampler, side / 17.0, sx / 17.0, sy / 17.0)')
    blk = _swap(blk, 'float zb = ', 'float2 sx = (an.x > an.y) ? wx.yz : wx.xz, sy = (an.x > an.y) ? wy.yz : wy.xz;\nfloat zb = ')
    s = s[:a] + 'float rk = 0;\n[branch] if (mRock > 0.02 || N.z < 0.83) {\n' + blk + '}\n' + s[b:]
    # drifting streaks end at 700 m
    near('float4 s1 = ', 'float4 s1 = 0, s2 = 0; float gust = 0;', 'dist < 700.0',
         's1 = Texture2DSampleGrad(StreakTex, StreakTexSampler, suv, rx.yx / float2(46.0, 9.0), ry.yx / float2(46.0, 9.0)); '
         's2 = Texture2DSampleGrad(StreakTex, StreakTexSampler, suv2, rx.yx / float2(19.0, 4.3), ry.yx / float2(19.0, 4.3)); '
         'gust = Texture2DSampleGrad(StreakTex, StreakTexSampler, float2(along / 420.0 - WindTime * 0.035, across / 300.0), rx.yx / float2(420.0, 300.0), ry.yx / float2(420.0, 300.0)).a;')
    for st in ('float4 s2 = Texture2DSample(', 'float gust = Texture2DSample('):
        i = s.index(st)
        s = s[:i] + s[s.index('\n', i) + 1:]
    return s


# settings, Surfaces: beyond the ripples at her feet the wind has laid longer ones, a stride and a house wide; low light finds them
RIDGES = r'''float2 long2 = 0;
[branch] if (Detail > 0.5) {
  float bare = 1 - saturate(mGravel + mWadi + mRock + mPath * 0.5);
  float2 ga = gx * 3.4, gb = gy * 3.4;
  float4 rM = Texture2DSampleGrad(RippleTex, RippleTexSampler, rb / 13.0 + 0.27, ga / 13.0, gb / 13.0);
  float4 rL = Texture2DSampleGrad(RippleTex, RippleTexSampler, float2(dot(rb, float2(0.97, 0.24)), dot(rb, float2(-0.24, 0.97))) / 52.0, ga / 52.0, gb / 52.0);
  float4 where = Texture2DSampleLevel(StreakTex, StreakTexSampler, p / float2(310.0, 240.0) + 0.6, 0);
  long2 = ((rM.gb * 2 - 1) * 0.10 * smoothstep(6.0, 26.0, dist) * (1 - smoothstep(90.0, 210.0, dist)) + (rL.gb * 2 - 1) * 0.13 * smoothstep(40.0, 110.0, dist) * (1 - smoothstep(260.0, 420.0, dist))) * bare * smoothstep(0.36, 0.60, where.b);
}
'''


def fast_normal():
    s = LAND_NORMAL
    i = s.index('float4 rN = ')
    j = s.index('\n', i)
    s = s[:i] + '[branch] if (dist > 60.0) return float3(0, 0, 1);\n' + s[i:j].replace('Texture2DSample(', 'Texture2DSampleGrad(').replace('/ 3.4);', '/ 3.4, gx, gy);') + s[j:]
    s = _swap(s, 'if (dist > 60.0) return float3(0, 0, 1);', 'if (dist > lerp(60.0, 420.0, saturate(Detail))) return float3(0, 0, 1);')
    s = _swap(s, 'float fade = (1 - smoothstep(15.0, 60.0, dist))', RIDGES + 'float fade = (1 - smoothstep(lerp(15.0, 30.0, saturate(Detail)), lerp(60.0, 120.0, saturate(Detail)), dist))')
    s = _swap(s, 'float2 nxy = (rN.gb * 2 - 1) * fade;', 'float2 nxy = (rN.gb * 2 - 1) * fade + long2;')
    return s.replace('float dist = length(WP - CamPos) * 0.01;', 'float dist = length(WP - CamPos) * 0.01;\nfloat2 px_ = ddx(p) / 3.4, py_ = ddy(p) / 3.4;\n'
                     'float2 gx = float2(dot(px_, wq), dot(px_, wd)), gy = float2(dot(py_, wq), dot(py_, wd));', 1)


def fast_pp_code():
    """The same paint pass for the open world. The terrain no longer has to be drawn a second time into custom depth: an object's
    outline class only counts where that object is the nearest thing at the pixel."""
    s = dm.PP_CODE
    s = _swap(s, 'float sten = Stencil.r;', 'float sten = Stencil.r * step(CDepth.r, depth * 1.002 + 6.0);')
    for a, d in (('sL', 'iL'), ('sR', 'iR'), ('sU', 'iU'), ('sD', 'iD')):
        i = s.index('float %s = SceneTextureLookup(' % a)
        j = s.index('\n', i)
        ln = s[i:j]
        s = s[:i] + ln[:-1] + ' * step(%s, 1.002 / %s + 6.0);' % (ln[ln.index('SceneTextureLookup'):-1].replace(', 25, false)', ', 13, false)'), d) + s[j:]
    # terrain (most of the screen) never uses the normal-based inner lines
    a, b = s.index('float3 nL = SceneTextureLookup('), s.index('float nd = max(')
    blk = s[a:b]
    for n in ('nL', 'nR', 'nU', 'nD'):
        blk = blk.replace('float3 %s = ' % n, '%s = ' % n, 1)
    s = s[:a] + 'float3 nL = Nn, nR = Nn, nU = Nn, nD = Nn;\n[branch] if (sten > 0.5 && distM < 2600.0) {\n' + blk + '}\n' + s[b:]
    s = _swap(s, 'float4 brN = Texture2DSampleLevel(BrushTex, BrushTexSampler, wuv / 6.0, 0);', 'float4 brN = 0.5, brF = 0.5;\n'
              '[branch] if (distM < 160.0) brN = Texture2DSampleLevel(BrushTex, BrushTexSampler, wuv / 6.0, 0);')
    s = _swap(s, 'float4 brF = Texture2DSampleLevel(BrushTex, BrushTexSampler, wuv / 55.0 + 0.23, 0);',
              '[branch] if (distM > 35.0) brF = Texture2DSampleLevel(BrushTex, BrushTexSampler, wuv / 55.0 + 0.23, 0);')
    s = _swap(s, 'float4 hN = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 2.6, 0);', 'float4 hN = 0, hF = 0, hFF = 0;\n'
              '[branch] if (distM < 55.0) hN = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 2.6, 0);')
    s = _swap(s, 'float4 hF = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 21.0, 0);',
              '[branch] if (distM > 18.0 && distM < 700.0) hF = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 21.0, 0);')
    s = _swap(s, 'float4 hFF = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 160.0, 0);',
              '[branch] if (distM > 280.0) hFF = Texture2DSampleLevel(HatchTex, HatchTexSampler, wuv / 160.0, 0);')
    # read the paint textures at the size they appear on screen: far pixels used to fetch full-size texels at random, which is slow and shimmers
    s = _swap(s, 'float4 nz1 = ', 'float fp = distM * 2.0 * tan(radians(36.0)) * px.y / max(abs(dot(Nn, Vd)), 0.15);\n'
              '#define DHMIP(tiles) max(0.0, log2(max(fp * TexSize / (tiles), 1.0)) - 1.6)\nfloat4 nz1 = ')
    import re
    s = re.sub(r'(wuv / ([0-9.]+)(?: \+ [0-9.]+)?), 0\)', lambda m: '%s, DHMIP(%s))' % (m.group(1), m.group(2)), s)
    # neighbour classes: the second read is only needed near a built thing or a rock
    i, j = s.index('float sL = '), s.index('float eS = ')
    raw = ['float %s = SceneTextureLookup(uv + float2(%s), 25, false).r;' % (n, o) for n, o in (('sL', '-o.x, 0'), ('sR', 'o.x, 0'), ('sU', '0, -o.y'), ('sD', '0, o.y'))]
    chk = ['%s *= step(SceneTextureLookup(uv + float2(%s), 13, false).r, 1.002 / %s + 6.0);' % (n, o, d)
           for n, o, d in (('sL', '-o.x, 0', 'iL'), ('sR', 'o.x, 0', 'iR'), ('sU', '0, -o.y', 'iU'), ('sD', '0, o.y', 'iD'))]
    s = s[:i] + '\n'.join(raw) + '\n[branch] if (sL + sR + sU + sD > 0.5) {\n' + '\n'.join(chk) + '\n}\n' + s[j:]
    s = _swap(s, 'float puff = Texture2DSampleLevel(StreakTex, StreakTexSampler, puv, 0).b;',
              'float puff = 0.5;\n[branch] if (Storm > 0.001) puff = Texture2DSampleLevel(StreakTex, StreakTexSampler, puv, 0).b;')
    # the settings menu's extras, painted rather than blended: creases pull the shadow shape inward, bounce light warms the shadow tone in
    # soft washes, reflections show on glass and bare metal only
    s = _swap(s, 'float Lw = L + wob;', CREASE + 'float Lw = L + wob - crease * 0.50;')
    s = _swap(s, 'if (lb < 0.004) col = scene;', 'col *= 1 - crease * 0.30;\n'
              '[branch] if (Bounce > 0.01) {\n  float3 bc = scene / (max(lb, 0.02) * SunRef);\n  float bl = saturate(dot(bc, float3(0.30, 0.59, 0.11)) * 5.0);\n'
              '  bl = smoothstep(0.06, 0.45, bl + wob * 0.5);\n  col += BaseColor.rgb * float3(0.20, 0.15, 0.09) * bl * (1 - lit) * Bounce;\n}\n'
              '[branch] if (Shine > 0.01) {\n  float mt = SceneTextureLookup(uv, 7, false).r;\n  col = lerp(col, scene * 1.5, smoothstep(0.5, 0.9, mt) * 0.65 * Shine);\n}\n'
              'if (lb < 0.004) col = scene;')
    return pin(dh_storm.paint(dh_day.paint(dh_rich.paint(dh_night.paint(dh_ink.repaint(s))))))


def pin(s):
    """brush, pen and paint grain are laid on by the place in the world. Aboard the airship, which moves, they are laid on by the place in the ship instead
    (allowed by dev on 24 December 2026). Ride: where the ship is and how far it reaches, all 0 without one (ADHAirship::Noise): then WQ is WP, to the bit."""
    s = _swap(s, 'float2 wuv = ((an.z > 0.6) ? WP.xy : ((an.x > an.y) ? WP.yz : WP.xz)) * 0.01;',
              'float3 WQ = WP;\n[branch] if (Ride.w > 1.0 && sten > 0.5 && length(WP - Ride.xyz) < Ride.w) WQ = WP - Ride.xyz;\n'
              'float2 wuv = ((an.z > 0.6) ? WQ.xy : ((an.x > an.y) ? WQ.yz : WQ.xz)) * 0.01;')
    s = _swap(s, 'float2 wp2 = WP.xy * 0.01;', 'float2 wp2 = WQ.xy * 0.01;')
    s = _swap(s, 'WP.yz * 0.01 + sw, aSide, sz, mp)', 'WQ.yz * 0.01 + sw, aSide, sz, mp)')
    s = _swap(s, 'WP.xz * 0.01 + sw, aSide + 0.35, sz, mp)', 'WQ.xz * 0.01 + sw, aSide + 0.35, sz, mp)')
    return _swap(s, 'lerp(WP, float3(fl, fromPawn.z)', 'lerp(WQ, float3(fl, fromPawn.z)')


CREASE = r'''float crease = 0;
float3 V0 = (WP - CamPos) / depth;
float3 Vx = ddx(V0), Vy = ddy(V0);
[branch] if (Crease > 0.01 && distM < 500.0 && lb > 0.004 && sten > 0.5) {
  // how much of the space just in front of this surface is filled by something nearer, checked on rings around the pixel
  float pxr = clamp(80.0 / depth * 0.69 / px.y, 3.0, 54.0);
  float pn = dot(WP - CamPos, Nn);
  int n = Crease > 1.5 ? 14 : 7;
  [loop] for (int k = 0; k < n; k++) {
    float an2 = k * 2.39996 + 0.6;
    float rr2 = pxr * sqrt((k + 0.7) / n);
    float2 of = float2(cos(an2), sin(an2)) * rr2;
    float3 r2 = V0 + Vx * of.x + Vy * of.y;
    float ex = pn / min(dot(r2, Nn), -0.02);              // depth the flat surface would have there
    float gap = min(ex, depth * 2.0) - SceneTextureLookup(uv + of * px, 1, false).r;
    crease += smoothstep(3.0, 22.0, gap) * (1 - smoothstep(160.0, 340.0, gap));
  }
  crease = smoothstep(0.10, 0.50, crease / n) * (1 - smoothstep(250.0, 500.0, distM));
}
'''


DISPLAY = r'''
float2 uv = GetDefaultSceneTextureUV(Parameters, 14);
float2 px = GetSceneTextureViewSize(14).zw;
float2 su = GetViewportUV(Parameters);
float3 c = SceneColor.rgb;
float3 gl = Glow.rgb * Exposure;
[branch] if (Retro > 0.01) {
  // a painted cel seen through a lens: a little soft, light spilling warm from the brightest paint
  float2 r = 1.1 * px * max(1.0 / (px.y * 1080.0), 1.0);
  float3 s = SceneTextureLookup(uv + float2(r.x, r.y * 0.4), 14, false).rgb + SceneTextureLookup(uv - float2(r.x, r.y * 0.4), 14, false).rgb
           + SceneTextureLookup(uv + float2(-r.x * 0.4, r.y), 14, false).rgb + SceneTextureLookup(uv + float2(r.x * 0.4, -r.y), 14, false).rgb;
  c = lerp(c, s * 0.25, 0.26 * Retro);
  gl *= lerp(float3(1, 1, 1), float3(1.20, 0.86, 0.62), Retro);
}
c = saturate(c * Exposure);
c = 1 - (1 - c) * (1 - saturate(gl));
[branch] if (Retro > 0.01) {
  float2 pu = su * float2(px.y / px.x, 1.0);
  float4 paper = Texture2DSampleLevel(PaintTex, PaintTexSampler, pu * 1.25, 0);
  float2 hop = frac(floor(Now * 12.0) * float2(0.3719, 0.7237));                 // a new frame of film twelve times a second
  float film = Texture2DSampleLevel(PaintTex, PaintTexSampler, pu * 1.05 + hop, 0).b - 0.5;
  float lum = dot(c, float3(0.30, 0.59, 0.11));
  c = lerp(c, lerp(lum.xxx, c, 0.94) * float3(0.965, 0.945, 0.905) + float3(0.034, 0.026, 0.032), Retro);      // blacks a little milky, whites a little cream
  c *= 1 + Retro * (film * 0.13 + (paper.b - 0.5) * 0.10 + (paper.g - 0.5) * 0.07);
}
float2 vv = (su - 0.5) * float2(1.12, 1.0);
c *= lerp(float3(1, 1, 1), float3(0.84, 0.75, 0.64), smoothstep(0.40, 0.80, length(vv)) * Vignette);
return saturate(c);
'''


def make_display_world():
    """PP_DH_DisplayWorld: the plain display pass plus the engine's glow, which is black unless the settings menu turns it on."""
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')      # only set by a full material build otherwise
    S = unreal.SceneTextureId
    m = dm.new_material('PP_DH_DisplayWorld', domain=unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_REPLACING_TONEMAPPER)
    g = dm.M(m)
    a = g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=S.PPI_POST_PROCESS_INPUT0)
    b = g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=S.PPI_POST_PROCESS_INPUT2)
    g.out(g.custom(dh_rich.display(DISPLAY), dh_rich.display_inputs(g) + [('SceneColor', a), ('Glow', b), ('Exposure', g.mpc('Exposure')), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('Now', g.node(unreal.MaterialExpressionTime)),
                             ('Vignette', g.sp('Vignette', 0.55)),
                             ('Retro', g.node(unreal.MaterialExpressionCollectionParameter, collection=graphics_params(), parameter_name='Retro'))], desc='DH Display'),
          dm.MP.MP_EMISSIVE_COLOR)
    return g.done()


def graphics_params():
    """MPC_DH_Graphics: how strongly the menu's extras show, where the player's machine stands (Anchor, w: how far it reaches in cm) and which way it
    faces (Turn: cos, sin), and the hour (dh_night)."""
    return dh_night.params()


def make_pp_world():
    """PP_DH_PaintWorld: the open world's own paint pass, so DH_Desert keeps PP_DH_Paint exactly as it is."""
    dm.MPC = dm.MPC or dm.load(dm.ROOT + '/Materials/MPC_DH_Weather')      # only set by a full material build otherwise
    S = unreal.SceneTextureId
    m = dm.new_material('PP_DH_PaintWorld', domain=unreal.MaterialDomain.MD_POST_PROCESS)
    m.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
    g = dm.M(m)
    st = lambda sid: g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=sid)
    ins = [('SceneColor', st(S.PPI_POST_PROCESS_INPUT0)), ('BaseColor', st(S.PPI_BASE_COLOR)), ('Normal', st(S.PPI_WORLD_NORMAL)),
           ('Depth', st(S.PPI_SCENE_DEPTH)), ('Stencil', st(S.PPI_CUSTOM_STENCIL)), ('CDepth', st(S.PPI_CUSTOM_DEPTH)), ('WP', g.wp()), ('CamPos', g.cam()),
           ('PaintTex', g.tobj('T_DH_PaintNoise')), ('HatchTex', g.tobj('T_DH_Hatch')), ('StreakTex', g.tobj('T_DH_WindStreak')),
           ('BrushTex', g.tobj('T_DH_Brush')), ('LineWidth', g.sp('LineWidth', 0.85)), ('SkyDist', g.sp('SkyDist', 2200000.0)), ('TexSize', g.const(1024.0))]
    for k in ('LitTint', 'ShadowTint', 'HazeColor', 'HazeSunColor', 'DustColor', 'SunDir', 'InkColor', 'HazeDensity', 'HazeMax', 'Storm',
              'WindTime', 'LineStrength', 'HatchStrength', 'LitThreshold', 'SunRef', 'DebugMode'):
        ins.append((k, g.mpc(k)))
    col = graphics_params()
    for k in ('Crease', 'Bounce', 'Shine', 'Retro', 'Anchor', 'Turn'):
        ins.append((k, g.node(unreal.MaterialExpressionCollectionParameter, collection=col, parameter_name=k)))
    ins += [('MetalTex', st(S.PPI_METALLIC))]      # named so the engine binds them; read in the code
    ins += dh_ink.inputs(g) + dh_night.inputs(g) + dh_rich.inputs(g) + dh_day.inputs(g) + dh_storm.inputs(g)
    c = g.custom(fast_pp_code(), ins, desc='DH Paint World')
    sp = g.node(unreal.MaterialExpressionScreenPosition)
    c2 = g.custom(dm.PP_GRAIN, [('Col', c), ('ScreenUV', sp), ('PaintTex', g.tobj('T_DH_PaintNoise'))], desc='DH Grain')
    g.out(c2, dm.MP.MP_EMISSIVE_COLOR)
    return g.done()
