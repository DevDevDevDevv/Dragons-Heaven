"""What the higher graphics settings add to the open world's paint pass. All of it is still paint: every step has a brushed edge, nothing is smooth
the way a photograph is. dh_world_mat.fast_pp_code() runs its text through paint(), the display pass its text through display().

Rich        (Depth of light: 0, 1, 2) form inside the flat tones. In the shade the sky falls from above and lit ground throws warm light back up;
            in the sun a form turns toward the light; the edge of a shadow glows; far country lies in drifting layers of dust.
Bounce      1: colour of what stands near by and in the light, thrown into the shade (found in the picture itself). 2: the same from Lumen's light.
Crease      3: corner shading also at the size of rooms and machines.
CloudShade  shadows of clouds that wander over the country.
Shine       1: glass and water mirror what the picture shows, and the painted sky; painted metal takes a stroke of light. 2: mirrors traced by Lumen.
Beams       light that falls past the edges of things when the sun or the moon is in the picture.
Grade       a deeper range from dark to light in the finished picture.
Soft        1 when rays are traced: the edges of the sun's shadows widen with the distance to what throws them.
"""
from dhkit import *
import dh_materials as dm

LUM = 'float3(0.30, 0.59, 0.11)'

WIDE = r'''
// ---- corner shading at the size of rooms and machines, and the colour of lit things near by
float wide = 0;
float3 thrown = 0;
[branch] if ((Crease > 2.5 || (Bounce > 0.5 && L < LitThreshold + 0.10)) && distM < 420.0 && lb > 0.004) {      // for its colour alone only the shade asks
  float R = 240.0;
  float pr = clamp(R / depth * 0.69 / px.y, 6.0, 0.16 / px.y);
  float turn0 = br.b * 5.0 + nz2.g * 3.0;                              // the pattern turns with the brush, so what it misses looks like strokes
  int nw = Crease > 2.5 ? 12 : 8;
  [loop] for (int k = 0; k < nw; k++) {
    float a3 = k * 2.39996 + turn0;
    float2 of3 = float2(cos(a3), sin(a3)) * pr * sqrt((k + 0.6) / nw) * ((k % 3) == 2 ? 2.4 : 1.0);         // every third looks farther, for colour only
    float2 su3 = ClampSceneTextureUV(uv + of3 * px, 1);
    float3 v3 = (V0 + Vx * of3.x + Vy * of3.y) * SceneTextureLookup(su3, 1, false).r - V0 * depth;
    float len3 = max(length(v3), 1.0);
    float fall = 1 - smoothstep(R * 0.45, R * 1.25, len3);
    float up3 = saturate(dot(v3 / len3, Nn) - 0.12);
    wide += up3 * fall;
    [branch] if (Bounce > 0.5) thrown += min(SceneTextureLookup(su3, 14, false).rgb / SunRef, 1.2) * saturate(up3 * 1.6) * (1 - smoothstep(R * 1.2, R * 3.4, len3));
  }
  float nearby = 1 - smoothstep(260.0, 420.0, distM);
  wide = smoothstep(0.04, 0.30, wide / nw + (br.r - 0.5) * 0.05) * nearby * step(2.5, Crease);
  thrown *= nearby / nw;
}
'''

SOFT = r'''
// ---- traced shadows: how much of the sun's disc a place can see. Sharp where something stands on the ground, softer the farther it falls, in brushed steps
[branch] if (Soft > 0.01 && lb > 0.004) {
  float3 S5 = normalize(SunDir.xyz);
  float full5 = saturate(dot(Nn, S5)) * max(1.0, 0.3987 / max(S5.z, 0.05));
  float seen5 = saturate(L / max(full5, 0.05)) + ((br.r - 0.5) * 0.22 + (nz2.g - 0.5) * 0.14) * 0.9;
  float st5 = saturate(seen5 * 1.16 - 0.08) * 4.0;
  st5 = (floor(st5) + smoothstep(0.22, 0.78, frac(st5))) / 4.0;
  lit = lerp(lit, st5, Soft * smoothstep(LitThreshold + 0.05, LitThreshold + 0.20, full5) * (1 - saturate(lampP * 2.0)) * (1 - Storm));
}
'''

CLOUDS = r'''
// ---- shadows of clouds wander over the country; their edges are dragged by a dry brush
float veil = 0;
[branch] if (CloudShade > 0.01 && Storm < 0.95) {
  float3 s4 = normalize(SunDir.xyz);
  float2 cq = WP.xy * 0.01 + s4.xy / max(s4.z, 0.22) * (1400.0 - WP.z * 0.01) + WindDir.xy * WindTime * 5.0;
  float4 k1 = Texture2DSampleLevel(StreakTex, StreakTexSampler, cq / float2(5200.0, 3900.0), 0);
  float4 k2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, cq.yx / float2(1900.0, 1500.0) + 0.31, 0);
  float kk = k1.a * 0.62 + k2.b * 0.38 + (br.r - 0.5) * 0.035 + (nz1.g - 0.5) * 0.02;
  veil = smoothstep(0.535, 0.560, kk) * 0.72 + smoothstep(0.575, 0.60, kk) * 0.28;
  veil *= CloudShade * (1 - Storm) * (1 - 0.7 * Night) * smoothstep(0.08, 0.2, s4.z);
}
'''

FORM = r'''
// ---- form inside the flat tones
float3 S3 = normalize(SunDir.xyz);
float stroke = (br.r - 0.5) * 0.34 + (nz2.g - 0.5) * 0.18 + (nz1.b - 0.5) * 0.10;
col = lerp(col, BaseColor.rgb * lerp(shC, LitTint.rgb, isTerr * 0.34 + 0.22) * float3(0.95, 0.98, 1.06), veil * lit * (1 - glow) * lerp(1.0, 0.80, isTerr));
[branch] if (Rich > 0.01) {
  float deep = min(Rich, 1.0) * lerp(0.85, 1.0, saturate(Rich - 1)) * (1 - glow);
  float own2 = isMech * smoothstep(0.86, 0.92, L);                    // a drawn face carries its own light and stays one clean colour
  // the shade: cool from the open sky above, warm from the ground below, and more of it on sides that look at sunlit country
  float upw = saturate(Nn.z * 0.5 + 0.5 + stroke * 0.32);
  float side = saturate(dot(normalize(Nn.xy + 0.0001), normalize(S3.xy + 0.0001)) * 0.5 + 0.5 + stroke * 0.3) * (1 - abs(Nn.z));
  float3 skyL = SkyMid.rgb / max(dot(SkyMid.rgb, float3(0.30, 0.59, 0.11)), 0.02), sandL = DustColor.rgb / max(dot(DustColor.rgb, float3(0.30, 0.59, 0.11)), 0.02);
  float3 amb = lerp(sandL, skyL, smoothstep(0.30, 0.80, upw));
  amb = lerp(float3(1, 1, 1), amb, lerp(0.55, 0.16, isTerr) * (1 - 0.6 * Night));
  float level = lerp(0.90, 1.32, smoothstep(0.05, 0.95, upw)) + side * 0.34;
  level = lerp(level, floor(level * 7.0 + 0.5) / 7.0, 0.45);          // steps, but soft ones
  float shade = (1 - lit) * (1 - saturate(lampP * 2.0)) * (1 - own2);
  col *= lerp(float3(1, 1, 1), amb * level, shade * deep * lerp(1.0, 0.55, isTerr));
  // the sun: a form turns toward it; dunes show their backs and hollows
  float face3 = saturate(dot(Nn, S3) + stroke * 0.30);
  float turnT = lerp(lerp(0.84, 0.90, nearW), 1.15, smoothstep(0.16, 0.74, face3 / max(S3.z * 1.35, 0.35) * 0.62)), turnM = lerp(0.88, 1.12, smoothstep(LitThreshold, 0.86, L + stroke * 0.25));
  col *= lerp(1.0, lerp(turnM, turnT, isTerr), lit * deep * (1 - 0.6 * Storm) * (1 - saturate(lampP * 2.0)));
  // where light runs out it glows
  float rimL = (1 - 0.85 * Soft) * lit * (1 - smoothstep(LitThreshold + 0.01, LitThreshold + 0.11, Lw)) * (1 - own2) * (1 - Storm) * (1 - Night);
  col *= 1 + rimL * float3(0.30, 0.07, -0.12) * deep * lerp(1.0, 0.45, isTerr);
}
col *= 1 - wide * lerp(0.34, 0.24, lit) * (1 - glow);
col += BaseColor.rgb * thrown * float3(1.10, 1.0, 0.88) * 2.5 * (1 - lit) * step(0.5, Bounce) * (Bounce > 1.5 ? 0.55 : 1.0) * (1 - glow) * (1 - 0.5 * Storm);
'''

# Lumen's light, painted: how much comes in, in three brushed steps, and in which colour
LUMEN = r'''
[branch] if (Bounce > 1.5) {
  float3 bc = scene / (max(BaseColor.rgb, 0.03) * SunRef);
  float bl = dot(bc, float3(0.30, 0.59, 0.11));
  float3 hue = clamp(bc / max(bl, 0.004), 0.45, 1.9);
  float in3 = saturate(bl * 5.5 + stroke * 0.22);
  in3 = lerp(in3, floor(in3 * 4.0 + 0.5) / 4.0, 0.5);
  float open = (1 - lit) * (1 - glow) * (1 - saturate(lampP * 2.0));
  col = lerp(col, col * lerp(float3(1, 1, 1), hue, 0.62 * smoothstep(0.03, 0.30, in3)) * lerp(0.96, 1.50, in3), open);
}
'''

SHINE = r'''
// ---- mirrors: glass and water show what is in the picture and, past its edge, a painted sky. Painted metal takes strokes of light; what is matt or dusty takes nothing
[branch] if (Shine > 0.01 && distM < 1400.0 && isTerr < 0.5) {
  float rough = SceneTextureLookup(uv, 11, false).r;
  [branch] if (rough < 0.88) {
    float glassy = 1 - smoothstep(0.33, 0.37, rough);
    float sheen = (1 - glassy) * saturate((0.88 - rough) / 0.38);
    float3 Rv = reflect(Vd, Nn);
    Rv = normalize(Rv + (float3(nz2.g, nz1.g, nz2.b) - 0.5) * lerp(0.42, 0.07, glassy));
    float fres = pow(1 - saturate(dot(-Vd, Nn)), 3.5);
    float re = Rv.z + (br.r - 0.5) * 0.10;
    float3 hc0 = lerp(HazeColor.rgb, HazeSunColor.rgb, pow(saturate(dot(Rv, S3)), 4.0) * 0.8);
    float3 env = lerp(DustColor.rgb * lerp(0.55, 0.40, Night), hc0, smoothstep(-0.34, -0.04, re));
    env = lerp(env, SkyMid.rgb, smoothstep(0.03, 0.26, re));
    env = lerp(env, SkyZenith.rgb, smoothstep(0.24, 0.70, re));
    float4 cst = Texture2DSampleLevel(StreakTex, StreakTexSampler, float2(re * 0.9 + 0.2, atan2(Rv.y, Rv.x) / 6.2831853 * 3.0), 0);
    env = lerp(env, float3(0.96, 0.95, 0.92) * lerp(1.0, 0.25, Night), smoothstep(0.50, 0.58, cst.b) * 0.38 * smoothstep(0.05, 0.2, re) * (1 - Storm));
    env = lerp(env, HazeColor.rgb, Storm * 0.85);
    float3 seen = env;
    float mirror = 0, got = 0;
    [branch] if (glassy > 0.5 && distM < 420.0) {
      float3 P0 = WP - CamPos;
      float t3 = 18.0 + distM * 1.2, st3 = t3;
      float2 at3 = 0;
      [loop] for (int m = 0; m < 26; m++) {
        float4 cp = mul(float4(P0 + Rv * t3, 1), ResolvedView.TranslatedWorldToClip);
        if (cp.w < 5.0) break;
        float2 vp3 = cp.xy / cp.w * float2(0.5, -0.5) + 0.5;
        if (any(vp3 < 0.004) || any(vp3 > 0.996)) break;
        float dz = cp.w - SceneTextureLookup(ViewportUVToSceneTextureUV(vp3, 1), 1, false).r;
        if (dz > 0) {
          if (dz < st3 * 1.6 + 30.0) {
            float lo = t3 - st3, hi3 = t3;
            [loop] for (int q3 = 0; q3 < 5; q3++) {
              float mi = (lo + hi3) * 0.5;
              float4 c3 = mul(float4(P0 + Rv * mi, 1), ResolvedView.TranslatedWorldToClip);
              vp3 = c3.xy / c3.w * float2(0.5, -0.5) + 0.5;
              if (c3.w > SceneTextureLookup(ViewportUVToSceneTextureUV(vp3, 1), 1, false).r) hi3 = mi; else lo = mi;
            }
            at3 = vp3;
            got = 1;
          }
          break;
        }
        st3 *= 1.28;
        t3 += st3;
      }
      [branch] if (got > 0.5) {
        float2 tu = ViewportUVToSceneTextureUV(at3, 1);
        float3 tb = SceneTextureLookup(tu, 5, false).rgb, ts = SceneTextureLookup(tu, 14, false).rgb / SunRef;
        float tl = dot(tb, float3(0.30, 0.59, 0.11));
        float tL = dot(ts, float3(0.30, 0.59, 0.11)) / max(tl, 0.02);
        float3 tc = tb * lerp(shC, LitTint.rgb, smoothstep(LitThreshold - 0.03, LitThreshold + 0.03, tL + wob));
        tc = lerp(tc, ts, max(step(tl, 0.004), Night * smoothstep(0.25, 0.6, tL)));
        float2 ed = smoothstep(0.0, 0.10, at3) * smoothstep(0.0, 0.10, 1 - at3);
        seen = lerp(env, tc, ed.x * ed.y);
      }
    }
    [branch] if (Shine > 1.5) {                                        // what stands outside the picture is traced by Lumen; the sky and what is in the picture stay paint
      float3 tr = scene / (max(BaseColor.rgb, 0.02) * SunRef);
      mirror = glassy * step(0.5, SceneTextureLookup(uv, 7, false).r);
      seen = lerp(seen, min(tr, 1.6), smoothstep(0.03, 0.14, dot(tr, float3(0.30, 0.59, 0.11))) * mirror * (1 - 0.8 * got));
      col = lerp(col, BaseColor.rgb * LitTint.rgb * lerp(0.72, 0.30, Night), mirror * saturate(1 - L * 2.0));       // a mirror has no sunlight of its own to judge by
    }
    float lum3 = dot(seen, float3(0.30, 0.59, 0.11));
    seen = lerp(seen, seen * (floor(lum3 * 9.0 + 0.5 + stroke) / 9.0) / max(lum3, 0.02), 0.35);
    float glassA = glassy * lerp(lerp(0.20, 0.34, mirror), 0.90, saturate(fres + stroke * 0.10)) * (1 - 0.85 * Night * smoothstep(0.6, 1.6, L));
    col = lerp(col, seen, glassA * min(Shine, 1.0));
    // the sun on glass, a hard bright cut; on paint, one or two strokes that follow the form
    float3 Hv = normalize(S3 - Vd);
    float nh = saturate(dot(Nn, Hv));
    float sunny = smoothstep(0.12, 0.3, lit) * (1 - Storm) * (1 - 0.6 * Night);
    float cut = smoothstep(0.50, 0.58, pow(nh, lerp(26.0, 90.0, sheen)) + stroke * 0.42);
    float broad = smoothstep(0.42, 0.60, pow(nh, 9.0) + stroke * 0.36);
    col = lerp(col, BaseColor.rgb * env * 2.1, sheen * lerp(0.12, 0.40, fres) * min(Shine, 1.0));
    col = lerp(col, lerp(BaseColor.rgb * 1.5, LitTint.rgb * float3(1.0, 0.94, 0.80), 0.34) * float3(1.04, 1.0, 0.93), broad * sheen * sunny * 0.55);
    col = lerp(col, LitTint.rgb * float3(1.06, 1.0, 0.86), cut * sheen * sunny * 0.85);
    col = lerp(col, float3(1.1, 1.04, 0.90) * LitTint.rgb, glassy * lerp(1.0, smoothstep(0.52, 0.66, nz2.g * 0.6 + nz1.r * 0.4 + saturate(nh - 0.998) * 60.0), step(0.9, Nn.z)) * smoothstep(0.9930, 0.9975, nh + stroke * 0.003) * (1 - Storm) * (1 - Night));
  }
}
'''

AIR = r'''
// ---- far country lies in layers: dust that drifts through the hollows, thin on the ridges
[branch] if (Rich > 0.01 && distM > 120.0 && Storm < 0.98) {
  float2 aq = WP.xy * 0.01 + WindDir.xy * WindTime * 3.0;
  float d1 = Texture2DSampleLevel(StreakTex, StreakTexSampler, aq / float2(2600.0, 1500.0), 0).a, d2 = Texture2DSampleLevel(StreakTex, StreakTexSampler, aq.yx / float2(900.0, 620.0) + 0.4, 0).b;
  float lie = smoothstep(0.42, 0.62, d1 * 0.6 + d2 * 0.4) * exp(-max(hz - 6.0, 0.0) / 26.0);
  fog = saturate(fog + lie * 0.20 * min(Rich, 1.0) * smoothstep(120.0, 900.0, distM) * (1 - Storm));
}
'''


def _once(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('paint code changed, expected once: ' + a[:70])
    return s.replace(a, b)


def _after(s, a, b):
    return _once(s, a, a + b)


def paint(s):
    s = _once(s, 'float Lw = L + wob - crease * 0.50;', WIDE + 'float Lw = L + wob - crease * 0.50;')
    s = _after(s, 'lit = saturate(lit + (br.g - 0.30) * eb * 0.9);', SOFT)
    s = _once(s, 'smoothstep(0.01, 0.12, band) * (1 - Storm));', 'smoothstep(0.01, 0.12, band) * (1 - Storm) * (1 - 0.75 * Soft));')
    s = _after(s, 'lit = max(lit, saturate(lampP * 1.7));', CLOUDS)
    s = _after(s, 'col *= 1 - crease * 0.30;', FORM)
    # the old bounce light and mirrors make room for these
    i, j = s.index('[branch] if (Bounce > 0.01) {'), s.index('if (lb < 0.004) col = scene;')
    s = s[:i] + LUMEN + s[j:]
    s = _once(s, 'col = lerp(col, BaseColor.rgb * 1.15, glow);', 'col = lerp(col, BaseColor.rgb * 1.15, glow);' + SHINE)
    s = _after(s, 'fog = saturate(fog * lerp(1.0, 0.55 + 0.9 * puff, Storm)) * HazeMax;', AIR)
    return s


def inputs(g):
    import dh_night
    S = unreal.SceneTextureId
    return [(k, dh_night.ask(g, k)) for k in ('Rich', 'CloudShade', 'Soft')] + [(k, g.mpc(k)) for k in ('SkyMid', 'SkyZenith', 'WindDir')] + \
        [('RoughTex', g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=S.PPI_ROUGHNESS))]


# ---------------------------------------------------------------------------------------------- the display pass
BEAMS = r'''
// ---- light that falls past the edges of things
[branch] if (Beams > 0.01) {
  float3 sd = normalize(SunDir.xyz);
  float4 sc = mul(float4(sd * 1000000.0, 1), ResolvedView.TranslatedWorldToClip);
  [branch] if (sc.w > 0) {
    float2 sp = sc.xy / sc.w * float2(0.5, -0.5) + 0.5;
    float asp = px.y / px.x;
    float off = length(max(abs(sp - 0.5) - 0.5, 0) * float2(asp, 1.0));            // how far outside the picture it stands
    float inn = (1 - smoothstep(0.05, 0.75, off)) * (1 - Storm * 0.75);
    [branch] if (inn > 0.01) {
      float2 way = sp - su;
      float far2 = length(way * float2(asp, 1.0));
      way *= min(1.0, 0.85 / max(far2, 0.001));
      float2 seedp = su * float2(asp, 1.0) / px.y;
      float jit = frac(52.9829189 * frac(dot(su / px, float2(0.06711056, 0.00583715))));
      float open3 = 0, sum3 = 0;
      [loop] for (int k = 0; k < 22; k++) {
        float t = (k + jit) / 22.0;
        float2 q = su + way * t;
        float w = 1 - t * 0.55;
        [branch] if (all(q > 0.002) && all(q < 0.998)) open3 += step(1500000.0, SceneTextureLookup(ViewportUVToSceneTextureUV(q, 1), 1, false).r) * w;
        else open3 += w * 0.8;
        sum3 += w;
      }
      open3 /= sum3;
      // the air is not even: broad soft rays round the lamp in the sky
      float ang = atan2(way.y, way.x * asp);
      float rays = Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(ang * 0.42, 0.13 + Now * 0.0016), 2).g * 0.6 + Texture2DSampleLevel(PaintTex, PaintTexSampler, float2(ang * 1.1 + 0.4, 0.61 - Now * 0.0023), 2).b * 0.4;
      float shaft = smoothstep(0.02, 0.95, open3) * lerp(0.62, 1.30, smoothstep(0.36, 0.64, rays)) * (1 - smoothstep(0.10, 1.25, far2));
      float low = 1 - smoothstep(0.15, 0.62, sd.z);
      float3 warm = SunGlow.rgb * lerp(0.26, 0.44, low);
      c = 1 - (1 - saturate(c)) * (1 - saturate(warm * shaft * inn * Beams));
    }
  }
}
'''

GRADE = r'''
[branch] if (Grade > 0.01) {
  float3 x = saturate(c);
  float3 curve = x * x * (3 - 2 * x);
  c = lerp(x, curve, 0.20 * Grade);
  float ln = dot(c, float3(0.30, 0.59, 0.11));
  c = lerp(ln.xxx, c, 1 + 0.05 * Grade);
  c *= lerp(float3(1, 1, 1), lerp(float3(0.98, 0.99, 1.04), float3(1.02, 1.0, 0.98), smoothstep(0.05, 0.55, ln)) * 1.14, Grade);
}
'''


def display(s):
    s = _once(s, 'c = saturate(c * Exposure);', 'c = saturate(c * Exposure);\n' + GRADE + BEAMS)
    return s


def display_inputs(g):
    import dh_night
    return [(k, dh_night.ask(g, k)) for k in ('Beams', 'Grade')] + [(k, g.mpc(k)) for k in ('SunDir', 'SunGlow', 'Storm')] + \
        [('DepthTex', g.node(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_SCENE_DEPTH))]


# ---------------------------------------------------------------------------------------------- what shines
def gloss():
    """machines and their weapons take light on their paint and bare metal; people's cloth and skin do not"""
    out = []
    for root, k in (('/Mecha', 1.0), ('/Vehicles', 1.0), ('/Weapons', 1.0), ('/Characters', 0.0)):
        for p in eal.list_assets(ROOT + root, True):
            n = p.split('.')[-1]
            if not n.startswith('MI_') or not (n.endswith(('_Armour', '_Machinery', '_A', '_B', '_Gear'))):
                continue
            v = 0.55 if n.endswith('_Gear') else k
            i = load(p.split('.')[0])
            if 'Gloss' not in [str(q) for q in mel.get_scalar_parameter_names(i)]:
                continue
            mel.set_material_instance_scalar_parameter_value(i, 'Gloss', v)
            mel.update_material_instance(i)
            eal.save_loaded_asset(i)
            out.append(n)
    for n in ('MI_DH_Mech_A', 'MI_DH_Mech_B'):
        i = load(ROOT + '/Materials/' + n)
        mel.set_material_instance_scalar_parameter_value(i, 'Gloss', 1.0)
        eal.save_loaded_asset(i)
        out.append(n)
    return out
