"""Painted fire for the Dragon's Heaven machines: muzzle flashes, explosions, exhaust flames, burning wrecks.

Run with DH_Desert or an empty level open: build_all() rebuilds every material and Niagara system below.
"""
import unreal
from dhkit import *
import dh_fx
from dh_fx import Sys, F, B, Curve, _burst, _drift, mat, SAND, PALE, DUST, ALPHA, GROW, SPEED_MIN, SPEED_MAX, FADE, FADE_FAST
from dh_materials import M, new_material, tex, MEL, MP, ST

SMOKE = dh_fx._lin('#C9B89C')
SOOT = dh_fx._lin('#8B7766')          # warm slate: shadows in it stay readable
HOT = [(0.0, 1.0), (0.25, 0.86), (0.6, 0.45), (1.0, 0.0)]
HOT_SLOW = [(0.0, 1.0), (0.18, 0.80), (0.42, 0.36), (0.8, 0.22), (1.0, 0.0)]

FIRE = r'''
// heat falls with the particle's alpha; every band is one flat coat of paint
float h = PCA + (Tex.r - 0.5) * 0.42 + (Tex.a - 0.7) * 0.25;
float3 c = float3(0.075, 0.050, 0.042);
c = lerp(c, float3(0.165, 0.115, 0.090), smoothstep(0.10, 0.13, Tex.r - 0.35));
c = lerp(c, float3(0.46, 0.075, 0.020), smoothstep(0.30, 0.33, h));
c = lerp(c, float3(0.98, 0.235, 0.030), smoothstep(0.42, 0.45, h));
c = lerp(c, float3(1.35, 0.62, 0.10), smoothstep(0.60, 0.63, h));
c = lerp(c, float3(1.9, 1.55, 0.80), smoothstep(0.80, 0.84, h));
return c * PC.rgb;
'''
STAR = r'''
// a hand-inked flash: a hot core with long and short spikes
float2 p = UV * 2 - 1;
float r = length(p), a = atan2(p.y, p.x);
float s = pow(abs(cos(a * 2)), 14) * 0.62 + pow(abs(cos(a * 2 + 0.785)), 22) * 0.30 + pow(abs(cos(a * 5 + 1.1)), 8) * 0.10;
float edge = (0.20 + s * 0.78) * lerp(0.75, 1, saturate(PCA));
float body = 1 - smoothstep(edge * 0.93, edge, r);
float core = 1 - smoothstep(edge * 0.52, edge * 0.58, r);
return float4(lerp(float3(1.5, 0.52, 0.09), float3(2.3, 2.0, 1.25), core), body);
'''
RING = r'''
float r = length(UV * 2 - 1);
float w = 0.05 + 0.12 * PCA;
float body = smoothstep(0.96 - w, 0.97 - w, r) * (1 - smoothstep(0.96, 0.98, r));
return float4(float3(1.0, 0.93, 0.76), body * saturate(PCA * 1.6) * 0.55);
'''


def build_materials():
    F1, F4 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT4

    def start(name):
        m = new_material(name, folder=ROOT + '/FX', blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True)
        m.set_editor_property('translucency_pass', unreal.MaterialTranslucencyPass.MTP_AFTER_DOF)
        MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES)
        g = M(m)
        return g, g.node(unreal.MaterialExpressionParticleColor), g.node(unreal.MaterialExpressionDepthFade, fade_distance_default=20.0)
    g, pc, df = start('M_DH_FireCel')
    t = g.node(unreal.MaterialExpressionTextureSample, texture=tex('T_DH_Puff'), sampler_type=ST.SAMPLERTYPE_LINEAR_COLOR)
    ins = [('PC', pc), ('PCA', (pc, 'A')), ('Tex', (t, 'RGBA'))]
    g.out(g.custom(FIRE, ins, desc='painted fire'), MP.MP_EMISSIVE_COLOR)
    g.out(g.custom('float A = Tex.a * saturate(0.35 + PCA * 2.6) * saturate(PCA * 9); return smoothstep(0.26, 0.31, A) * DF;', ins + [('DF', df)], out_type=F1, desc='fire edge'), MP.MP_OPACITY)
    g.done()
    for name, code in (('M_DH_Flash', STAR), ('M_DH_Shock', RING)):
        g, pc, df = start(name)
        c = g.custom(code, [('UV', g.uv(0)), ('PCA', (pc, 'A'))], out_type=F4, desc=name)
        g.out(g.custom('return S.rgb;', [('S', c)], desc='colour'), MP.MP_EMISSIVE_COLOR)
        g.out(g.custom('return S.a;', [('S', c)], out_type=F1, desc='shape'), MP.MP_OPACITY)
        g.done()


def one(s, name, count, life, size, material, grow=(0.6, 1.0, 1.1), alpha=((0.0, 1.0), (1.0, 0.0))):
    """sprites that stand still: flashes and rings"""
    e = _burst(s, name, count, life, (1, 1, 1, 1), size, 1.0, (0, 0), (0, 0, 0), 0.0, grow, material=material, fade=list(alpha), offset_z=0.0)
    return e


def cone(e, speed, angle, local=True):
    e.set('AddVelocity', [('Velocity Mode', 'In Cone'), ('Cone Axis', (1, 0, 0)), ('Cone Angle', angle), ('Rotation Coordinate Space', 'Local')])
    e.set('AddVelocity', [(SPEED_MIN, F(speed[0])), (SPEED_MAX, F(speed[1]))])
    return e


def burst_cone(s, name, count, life, color, size, speed, angle, drag, grow, material, gravity=(0, 0, 0), streak=False, fade=FADE_FAST, radius=6.0):
    e = _burst(s, name, count, life, color, size, radius, speed, gravity, drag, grow, material=material, streak=streak, fade=fade, offset_z=0.0)
    e.set('ShapeLocation', [('Non Uniform Scale', (1.0, 1.0, 1.0))])
    return cone(e, speed, angle)


W1 = (1.0, 1.0, 1.0, 1.0)


def muzzle_heavy():
    s = Sys('NS_DH_MuzzleHeavy')
    one(s, 'Star', 2, (0.07, 0.12), (420, 760), 'M_DH_Flash')
    one(s, 'Shock', 1, (0.28, 0.30), (900, 920), 'M_DH_Shock', grow=(0.15, 0.75, 1.0))
    burst_cone(s, 'Tongue', 22, (0.16, 0.42), W1, (70, 190), (500, 4200), 13, 7.0, (0.6, 1.3, 1.5), 'M_DH_FireCel', fade=HOT)
    burst_cone(s, 'Brake', 14, (0.14, 0.30), W1, (60, 130), (900, 2000), 85, 8.0, (0.6, 1.2, 1.3), 'M_DH_FireCel', fade=HOT)
    burst_cone(s, 'Smoke', 18, (1.1, 2.6), SMOKE + (0.6,), (130, 280), (200, 2400), 22, 3.2, (0.5, 1.5, 2.3), 'M_DH_DustCel', gravity=(60, 220, 60))
    burst_cone(s, 'Sparks', 26, (0.2, 0.5), (1.0, 0.75, 0.35, 1.0), (4, 40, 8, 120), (1200, 5200), 16, 2.0, (1, 1, .4), None, gravity=(0, 0, -600), streak=True)
    return s.finish()


def muzzle_light():
    s = Sys('NS_DH_MuzzleLight', True)
    one(s, 'Star', 1, (0.035, 0.05), (60, 105), 'M_DH_Flash')
    burst_cone(s, 'Tongue', 4, (0.04, 0.09), W1, (12, 30), (300, 1300), 9, 5.0, (0.7, 1.2, 1.0), 'M_DH_FireCel', fade=HOT, radius=1.0)
    burst_cone(s, 'Smoke', 1, (0.35, 0.6), SMOKE + (0.35,), (26, 46), (100, 300), 20, 3.0, (0.6, 1.5, 2.0), 'M_DH_DustCel', radius=1.0)
    return s.finish()


def explosion(name='NS_DH_Explosion', k=1.0):
    s = Sys(name)
    q = lambda *a: tuple(x * k for x in a)
    one(s, 'Star', 2, (0.09, 0.15), q(1100, 1600), 'M_DH_Flash')
    one(s, 'Shock', 1, (0.45, 0.47), q(2100, 2110), 'M_DH_Shock', grow=(0.12, 0.72, 1.0))
    e = _burst(s, 'Sand', 16, (1.3, 2.4), SAND + (0.62,), q(240, 430), 190 * k, q(900, 2100), (0, 0, 10), 2.6, (0.4, 1.4, 2.2), offset_z=-12.0 * k)
    e.set('ShapeLocation', [('Non Uniform Scale', (1.0, 1.0, 0.06))])
    _burst(s, 'Smoke', int(16 * k ** .5), (2.2, 4.2), SOOT + (0.66,), q(280, 520), 120 * k, q(200, 700), (70, 260, 230), 1.6, (0.2, 1.2, 2.4), offset_z=-200.0 * k)
    _burst(s, 'Fireball', int(34 * k ** .5), (0.6, 1.5), W1, q(230, 470), 120 * k, q(300, 1500), (0, 0, 320), 3.0, (0.45, 1.3, 1.6), material='M_DH_FireCel', fade=HOT_SLOW, offset_z=-90.0 * k)
    _burst(s, 'Debris', 60, (0.7, 1.7), dh_fx._lin('#4A3A30') + (1.0,), (10, 34, 26, 90), 90 * k, q(900, 2700), (0, 0, -980), 0.35, (1.0, 1.0, 0.7), streak=True, offset_z=-160.0 * k)
    _burst(s, 'Embers', 36, (0.5, 1.3), (1.0, 0.62, 0.22, 1.0), (5, 22, 10, 70), 80 * k, q(700, 2400), (0, 0, -520), 0.8, (1.0, 1.0, 0.3), streak=True, offset_z=-130.0 * k)
    return s.finish()


def hit_small():
    s = Sys('NS_DH_HitSmall')
    one(s, 'Star', 1, (0.04, 0.07), (60, 110), 'M_DH_Flash')
    _burst(s, 'Puff', 4, (0.4, 0.9), SAND + (0.6,), (40, 90), 10, (60, 240), (0, 0, 60), 2.0, (0.5, 1.4, 2.0), offset_z=-20.0)
    _burst(s, 'Kick', 10, (0.3, 0.7), PALE + (0.95,), (5, 24, 12, 70), 8, (300, 900), (0, 0, -980), 0.5, (1.0, 1.0, 0.5), streak=True, offset_z=-30.0)
    return s.finish()


def hit_body():
    """a bullet that strikes somebody: a hand's breadth of dust and a few grains"""
    s = Sys('NS_DH_HitBody', True)
    one(s, 'Star', 1, (0.035, 0.055), (24, 42), 'M_DH_Flash')
    _burst(s, 'Puff', 2, (0.18, 0.36), SAND + (0.5,), (12, 24), 4, (30, 130), (0, 0, 40), 2.6, (0.5, 1.2, 1.7), offset_z=-6.0)
    _burst(s, 'Kick', 7, (0.18, 0.42), PALE + (0.95,), (2, 9, 5, 28), 4, (200, 620), (0, 0, -900), 0.8, (1.0, 1.0, 0.4), streak=True, offset_z=-8.0)
    return s.finish()


def hit_hard():
    """a bullet on steel, planks, plaster or paving, where there is no sand to throw up: a star, sparks and a few chips. No wisp: at night the paint makes a blue spot of it"""
    s = Sys('NS_DH_HitHard', True)
    one(s, 'Star', 1, (0.05, 0.08), (44, 80), 'M_DH_Flash')
    burst_cone(s, 'Sparks', 14, (0.14, 0.38), (3.4, 1.9, 0.62, 1.0), (3, 14, 6, 46), (260, 1000), 62, 1.8, (1, 1, .3), None, gravity=(-500, 0, 0), streak=True, radius=2.0)
    burst_cone(s, 'Chips', 6, (0.18, 0.42), dh_fx._lin('#8F877C') + (0.95,), (2, 8, 5, 20), (160, 480), 58, 1.0, (1, 1, .5), None, gravity=(-620, 0, 0), streak=True, radius=2.0)
    return s.finish()


def small():
    """the effects of people's guns and fists, which must go along with a ship in flight"""
    out = [(f.__name__, str(f())[:300]) for f in (muzzle_light, hit_body, hit_hard)]
    blows()
    return out


def blow(name, k, puffs, bits, star):
    """a fist or a boot that lands: dust beaten out of cloth and a few grains, the size of a hand and gone in a third of a second"""
    s = Sys(name, True)
    if star:
        one(s, 'Star', 1, (0.035, 0.055), (24, 38), 'M_DH_Flash')
    _burst(s, 'Puff', puffs, (0.18, 0.42), SAND + (0.5,), (7 * k, 15 * k), 3, (25, 95 * k), (0, 0, 30), 3.0, (0.5, 1.2, 1.7), offset_z=-4.0)
    _burst(s, 'Grains', bits, (0.16, 0.38), PALE + (0.95,), (1.2, 7, 2.6, 20 * k), 3, (130, 380 * k), (0, 0, -760), 1.0, (1.0, 1.0, 0.4), streak=True, offset_z=-5.0)
    return s.finish()


def parry():
    """a blow beaten aside: a star, a thin ring that opens, and a fan of sparks"""
    s = Sys('NS_DH_Parry', True)
    one(s, 'Star', 2, (0.07, 0.12), (78, 128), 'M_DH_Flash')
    one(s, 'Ring', 1, (0.14, 0.16), (170, 174), 'M_DH_Shock', grow=(0.2, 0.85, 1.0), alpha=((0.0, 0.42), (1.0, 0.0)))
    burst_cone(s, 'Needles', 14, (0.10, 0.18), (3.0, 2.3, 1.1, 1.0), (5, 60, 10, 150), (700, 1500), 88, 4.5, (1, 1, .3), None, gravity=(0, 0, 0), streak=True, radius=4.0)
    burst_cone(s, 'Sparks', 46, (0.22, 0.60), (2.6, 1.05, 0.22, 1.0), (4, 16, 8, 52), (220, 900), 80, 1.9, (1, 1, .3), None, gravity=(0, 0, -1100), streak=True, radius=3.0)
    return s.finish()


def scuff():
    """the ground under someone driven back by a hard blow"""
    s = Sys('NS_DH_BlowScuff', True)
    _burst(s, 'Puff', 6, (0.4, 0.9), SAND + (0.45,), (16, 34), 16, (40, 150), (0, 0, 24), 2.6, (0.5, 1.3, 1.9), offset_z=-10.0)
    return s.finish()


def blows():
    blow('NS_DH_BlowLight', 1.0, 3, 7, False)
    blow('NS_DH_BlowHeavy', 1.5, 5, 15, True)
    scuff()
    parry()


def jet(name='NS_DH_Jet', k=1.0):
    """exhaust flame, carried with the machine: long tongues that overlap into one ragged shape"""
    s = Sys(name).user(Rate=20.0, Speed=700.0, Size=45.0)
    for n, life, w, l, ang in (('Flame', (0.09, 0.20), 52, 150, 5.0), ('Core', (0.04, 0.09), 34, 110, 2.0)):
        e = _drift(s, n, 'User.Rate', life, W1, (w * k * .8, l * k * .7, w * k * 1.1, l * k * 1.2), (10 * k, 22 * k, 22 * k), None, streak=True, fade=HOT if n == 'Flame' else [(0, 1.0), (1, 0.8)], vel=(1000, 0, 0))
        e.renderer(Material=mat('M_DH_FireCel'), Alignment='VelocityAligned')
        e.data(bLocalSpace=True)
        e.set('AddVelocity', [('Velocity Mode', 'In Cone'), ('Cone Axis', (1, 0, 0)), ('Cone Angle', ang), ('Rotation Coordinate Space', 'Simulation'), ('Velocity Speed', 'User.Speed')])
    return s.finish()


def jet_small():
    return jet('NS_DH_JetSmall', 0.55)


def wreck():
    s = Sys('NS_DH_Wreck').user(WindVelocity=(150, 560, 420))
    _drift(s, 'Flames', 26.0, (0.5, 1.1), W1, (120, 260), (420, 220, 60), 'M_DH_FireCel', gravity=(0, 0, 320), drag=1.2, fade=HOT_SLOW, vel=(40, 160, 160))
    _drift(s, 'Smoke', 9.0, (3.5, 6.5), SOOT + (0.5,), (200, 400), (260, 160, 80), 'M_DH_DustCel', gravity=(0, 0, 60), drag=0.25)
    return s.finish()


def build_all():
    build_materials()
    for f in (muzzle_heavy, muzzle_light, explosion, hit_small, jet, jet_small, wreck):
        print(f.__name__, str(f())[:400])
