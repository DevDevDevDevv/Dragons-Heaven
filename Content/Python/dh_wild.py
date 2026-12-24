"""Dry grass, thorn, stones: what the open desert carries near the eye. Meshes from ArtCollection/Tools/dh_city/cityflora.py, spread by the
landscape itself around the player (grass types), so nothing is placed by hand and nothing is kept in the map. How thick and how far: the
setting Plants and stones (DHGraphicsOptions.cpp).

    import dh_wild; dh_wild.build()        meshes, material, grass types, then the land material that says where they grow. Never while playing."""
import os
from dhkit import *
import dh_materials as dm
from dh_materials import MP

DIR = ROOT + '/World/Flora'
F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
# kind: [(mesh, how many on 100 square metres where it grows thickest, from here on it shrinks, here it is gone (metres), size from, to, throws a shadow)]
KINDS = dict(
    Grass=[('grass_a', 44, 45, 62, .8, 1.35, 0), ('grass_b', 12, 95, 125, .75, 1.3, 1), ('grass_c', 50, 24, 34, .8, 1.4, 0)],
    # each of these is a clump of its own: two or three bushes and the stone they grew behind
    Scrub=[('tuft_a', 8.0, 105, 135, .8, 1.35, 1), ('tuft_b', 6.0, 115, 145, .8, 1.4, 1), ('tuft_c', 5.0, 105, 135, .8, 1.35, 1), ('tuft_d', 3.0, 90, 115, .8, 1.3, 1)],
    Stones=[('stones_a', 14, 40, 56, .7, 1.7, 0), ('stones_b', 5.0, 90, 120, .7, 2.3, 1), ('stones_c', 11, 36, 48, .7, 1.8, 0)])

COLOUR = r'''
float3 c = pow(max(VC.rgb, 0.0), 2.2) * (VC.a < 0.5 ? 1.45 : 1.12);
float own = frac(Own * 7.31);
c *= lerp(0.84, 1.12, own) * lerp(float3(1.03, 1.0, 0.94), float3(0.97, 1.01, 1.03), frac(Own * 3.17));
float4 n = Texture2DSampleLevel(PaintTex, PaintTexSampler, WP.xy / 900.0, 2);
return saturate(c * lerp(0.90, 1.08, n.g));
'''
# bends with the wind that drives the sand; what stands far off sinks away instead of vanishing
SWAY = r'''
float h = max(UV.y, 0.0);
float2 wd = normalize(WindDir.xy + 0.0001);
float gust = Texture2DSampleLevel(PaintTex, PaintTexSampler, (Root.xy * 0.01 - wd * WindTime * 6.0) / 46.0, 0).r;
float flutter = sin(Time * (5.0 + 3.0 * UV.x) + UV.x * 6.28 + Root.x * 0.02) * 0.35;
float push = h * h * (6.0 + 34.0 * WindStrength + 40.0 * Storm) * (saturate(gust * 2.2 - 0.6) * 1.4 + 0.25 + flutter * (0.4 + WindStrength));
float3 bend = float3(wd * push, -push * push * 0.004 / max(h, 0.1));
return bend + (Root - WP) * (1 - Fade) + float3(0, 0, -4.0) * (1 - Fade);
'''


def material():
    dm.MPC = dm.MPC or load(ROOT + '/Materials/MPC_DH_Weather')
    m = new_material('M_DH_Wild', two_sided=True)
    m.set_editor_property('two_sided', True)
    g = dm.M(m)
    v3 = g.node(unreal.MaterialExpressionVertexColor)
    vc = g.node(unreal.MaterialExpressionAppendVector)
    g.link((v3, ''), vc, 'A')
    g.link((v3, 'A'), vc, 'B')
    own = g.node(unreal.MaterialExpressionPerInstanceRandom)
    g.out(g.custom(COLOUR, [('VC', vc), ('Own', own), ('WP', g.wp()), ('PaintTex', g.tobj('T_DH_PaintNoise'))], desc='wild colour'), MP.MP_BASE_COLOR)
    m.set_editor_property('tangent_space_normal', False)
    g.out(g.custom('return normalize(lerp(N, float3(0, 0, 1), VC.a < 0.5 ? 0.72 : 0.0));', [('N', g.vnorm()), ('VC', vc)], desc='grass is lit like the ground it stands on'), MP.MP_NORMAL)
    root = g.node(unreal.MaterialExpressionTransformPosition, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE,
                  transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    mel.connect_material_expressions(g.node(unreal.MaterialExpressionConstant3Vector), '', root, '')
    g.out(g.custom(SWAY, [('UV', g.uv(0)), ('Root', root), ('WP', g.wp()), ('Fade', g.node(unreal.MaterialExpressionPerInstanceFadeAmount)), ('WindDir', g.mpc('WindDir')), ('WindStrength', g.mpc('WindStrength')),
                          ('WindTime', g.mpc('WindTime')), ('Storm', g.mpc('Storm')), ('Time', g.node(unreal.MaterialExpressionTime)), ('PaintTex', g.tobj('T_DH_PaintNoise'))], desc='wind'), MP.MP_WORLD_POSITION_OFFSET)
    g.flat_pbr()
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    return g.done()


def meshes():
    import dh_city
    out = []
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')
    mat = load(ROOT + '/Materials/M_DH_Wild')
    for rows in KINDS.values():
        for r in rows:
            n = 'SM_DH_Wild_' + r[0]
            import_file(os.path.join(dh_city.SRC, 'Exports', 'SM_DH_C_wild_' + r[0] + '.fbx'), DIR, n, dh_city._options(False))
            sm = load(DIR + '/' + n)
            sm.set_material(0, mat)
            ns = sm.get_editor_property('nanite_settings')
            ns.set_editor_property('enabled', False)
            sm.set_editor_property('nanite_settings', ns)
            eal.save_loaded_asset(sm)
            out.append((n, sm.get_num_triangles(0)))
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return out


def types():
    out = {}
    for kind, rows in KINDS.items():
        name = 'GT_DH_' + kind
        t = load(DIR + '/' + name) if eal.does_asset_exist(DIR + '/' + name) else at.create_asset(name, DIR, unreal.LandscapeGrassType, unreal.LandscapeGrassTypeFactory())
        vs = []
        for mesh, many, a, b, s0, s1, shadow in rows:
            v = unreal.GrassVariety()
            v.set_editor_property('grass_mesh', load(DIR + '/SM_DH_Wild_' + mesh))
            for k, q in (('grass_density', many / 10.0), ('start_cull_distance', int(a * 100)), ('end_cull_distance', int(b * 100))):
                pp = v.get_editor_property(k)
                pp.set_editor_property('default', q)
                v.set_editor_property(k, pp)
            iv = unreal.FloatInterval()
            iv.set_editor_property('min', s0)
            iv.set_editor_property('max', s1)
            v.set_editor_property('scaling', unreal.GrassScaling.UNIFORM)
            v.set_editor_property('scale_x', iv)
            v.set_editor_property('random_rotation', True)
            v.set_editor_property('align_to_surface', True)
            v.set_editor_property('use_grid', True)
            v.set_editor_property('placement_jitter', 1.0)
            v.set_editor_property('cast_dynamic_shadow', bool(shadow))
            v.set_editor_property('instance_world_position_offset_disable_distance', 5000)
            v.set_editor_property('shadow_cache_invalidation_behavior', unreal.ShadowCacheInvalidationBehavior.STATIC)
            vs.append(v)
        t.set_editor_property('grass_varieties', vs)
        t.set_editor_property('enable_density_scaling', True)
        eal.save_loaded_asset(t)
        out[kind] = t
    return out


# where: in small groups with open ground between them. The desert is cut into squares of 18 m; a square carries one group or none, somewhere inside it.
# Broad noise and the ground say how likely that is: dry washes and gravel most, the foot of rocks and of dune ridges more than the open flat, moving dunes,
# roads, bare rock and the city nothing. All three kinds ask the same squares, so that bushes, grass and stones stand together. The landscape knows
# one value every 2 m: a group cannot be drawn smaller than about 2.5 m across.
WHERE = r'''
float2 p = WP.xy * 0.01;
float4 a = Texture2DSampleLevel(StreakTex, StreakTexSampler, p / float2(330.0, 260.0) + 0.57, 0);
float4 b = Texture2DSampleLevel(PaintTex, PaintTexSampler, p / 47.0, 0);
float moving = saturate(mSlip * 2.0 + mCrest * 1.6), hard = saturate(mGravel + mWadi);
float foot = smoothstep(0.03, 0.15, mRock) * (1 - smoothstep(0.35, 0.6, mRock)) + smoothstep(0.03, 0.12, mCrest) * (1 - smoothstep(0.25, 0.45, mCrest));
float likely = smoothstep(0.42, 0.60, a.b * 0.62 + b.g * 0.38) * (0.55 * (1 - moving) + 0.40 * hard) + 0.80 * saturate(foot);
float grow = 0;
float2 home = floor(p / 18.0);
for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++)
{
	float2 c = home + float2(i, j);
	float4 h = frac(sin(float4(dot(c, float2(127.1, 311.7)), dot(c, float2(269.5, 183.3)), dot(c, float2(419.2, 371.9)), dot(c, float2(91.7, 227.3)))) * 43758.5453);
	float2 at = (c + 0.15 + 0.7 * h.xy) * 18.0 + (h.wz - 0.5) * %s;
	float r = %s * lerp(0.75, 1.25, h.w);
	grow = max(grow, step(h.z, likely * %s) * (1 - smoothstep(r * 0.5, r, length(p - at))));
}
float open = (1 - saturate(moving * 0.9)) * (1 - saturate(mPath * 2.5));
// round the water of an oasis it grows in thick patches, less and less up the slope; under the water nothing
float lush = 0, dry = 1;
for (int k = 0; k < Pools; k++)
{
	float d = length(p - Pool[k].xy), h = WP.z * 0.01 - Pool[k].z;
	if (d < Pool[k].w)
	{
		dry = min(dry, smoothstep(0.02, 0.12, h));
		lush = (1 - smoothstep(Pool[k].w * 0.70, Pool[k].w, d)) * (1 - smoothstep(1.4, 3.6, h)) * smoothstep(0.40, 0.56, b.g * 0.6 + b.r * 0.4) * %s;
	}
}
float town = smoothstep(545.0, 600.0, length(p - float2(1400.0, 30.0)));
return max(saturate(grow) * open, saturate(lush)) * dry * town * (1 - saturate(mRock * 1.4)) * smoothstep(0.80, 0.92, N.z);
'''
# how far a kind stands beside the middle of the group (m), how wide it spreads (m), how many of the groups have it, how thick it stands round an oasis
GROUND = dict(Grass=('1.0', 3.0, 1.0, 1.0), Scrub=('0.0', 2.1, 1.0, 0.16), Stones=('2.6', 2.4, 0.8, 0.25))


def output(g, masks, wp, nrm):
    """the land material tells the landscape where each kind grows"""
    import dh_oasis
    e = g.node(unreal.MaterialExpressionLandscapeGrassOutput)
    rows = []
    for k in KINDS:
        i = unreal.GrassInput()
        i.set_editor_property('name', k)
        i.set_editor_property('grass_type', load(DIR + '/GT_DH_' + k))
        rows.append(i)
    e.set_editor_property('grass_types', rows)
    for k in KINDS:
        q = GROUND[k]
        w = g.custom(dh_oasis.hlsl() + WHERE % tuple(q), [('WP', wp), ('N', nrm)] + [('m' + n, masks[n]) for n in ('Slip', 'Crest', 'Rock', 'Gravel', 'Wadi', 'Path')] +
                     [('StreakTex', g.tobj('T_DH_WindStreak')), ('PaintTex', g.tobj('T_DH_PaintNoise'))], out_type=F1, desc='where grows ' + k)
        if not mel.connect_material_expressions(w, '', e, k):
            raise RuntimeError('grass output did not take ' + k)


def build(what=('material', 'meshes', 'types', 'land')):
    out = []
    if 'material' in what:
        out.append(str(material()))
    if 'meshes' in what:
        out.append(meshes())
    if 'types' in what:
        out.append(sorted(types()))
    if 'land' in what:
        import dh_world_mat as wm
        wm.build()
        wm.instances()
    print('WILD', out)
