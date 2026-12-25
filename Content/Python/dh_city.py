"""dh_city.py -- brings the city into DH_OpenWorld: textures, materials, meshes, and the placement read from city_plan.json.
   textures(); materials(); meshes(part, parts); place()    Geometry and plan come from ArtCollection/Tools/dh_city."""
import json
import math
import os
import unreal
from dhkit import *
import dh_materials as dm
import dh_world_mat as wm

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('/', os.sep).rstrip(os.sep)
SRC = os.path.join(PROJ, 'ArtCollection', 'Environment', 'City')
CITY = ROOT + '/City'
MP = unreal.MaterialProperty
CX, CY = 1400.0, 30.0


def plan():
    return json.load(open(os.path.join(SRC, 'city_plan.json')))


def textures():
    T = unreal.TextureCompressionSettings
    out = []
    for n, srgb, comp in (('T_DH_CitySigns', True, T.TC_DEFAULT), ('T_DH_Paving', False, T.TC_MASKS), ('T_DH_MapCity', True, T.TC_DEFAULT), ('T_DH_MapWorld', True, T.TC_DEFAULT), ('T_DH_MapIcons', True, T.TC_EDITOR_ICON)):
        t = import_texture(os.path.join(SRC, 'Textures', n + '.png'), CITY + '/Textures', n, srgb, comp)
        if n.startswith('T_DH_Map'):
            t.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
            t.set_editor_property('never_stream', True)
            t.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SHARPEN4 if 'City' in n else unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
            t.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
            t.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
            eal.save_loaded_asset(t)
        out.append((n, t.blueprint_get_size_x()))
    return out


CITY_CODE = r'''
float kind = floor(VC.a * 10.0 + 0.5);                                   // 10 wall 9 paint 8 metal 7 dark 6 cloth 5 sign 4 glass 3 lamp 2 leaf 1 goods
float3 c = pow(max(VC.rgb, 0.0), 2.2);
float3 an = abs(N);
float2 uvs = ((an.z > 0.7) ? WP.xy : ((an.x > an.y) ? WP.yz : WP.xz)) * 0.01;
float dist = length(WP - CamPos) * 0.01;
float LocalZ = LP.z * 0.01;
float4 g = Texture2DSample(GrungeTex, GrungeTexSampler, uvs / 11.0 * float2(1, -1));
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, uvs / 11.0 + Data.a);
float4 n2 = Texture2DSample(PaintTex, PaintTexSampler, uvs / 46.0 + Data.a * 3.7);
float own = 0;
float h1 = frac(sin((Id.x * 91.7 + Data.a * 57.3)) * 43758.5453);
float h2 = frac(h1 * 61.803 + Data.a);
if (kind > 9.5)                                                          // walls: every house has its own plaster, patched and washed out over the years
{
    c *= Data.rgb;
    c *= lerp(0.93, 1.05, n2.r);
    c = lerp(c, c * float3(0.86, 0.80, 0.74), smoothstep(0.56, 0.62, n1.g) * 0.55);
    c = lerp(c, Under.rgb * 1.9, smoothstep(0.70, 0.73, n1.r * 0.7 + n2.g * 0.3) * 0.42 * (1 - an.z));
}
else if (kind > 5.5 && kind < 6.5)                                       // cloth: dyed in the city's colours, striped or plain
{
    float t = h1 * 5.999;
    float3 dye = t < 1 ? Cloth1.rgb : t < 2 ? Cloth2.rgb : t < 3 ? Cloth3.rgb : t < 4 ? Cloth4.rgb : t < 5 ? Cloth5.rgb : Cloth6.rgb;
    float s = frac(UV.x * (h2 < 0.5 ? 4.0 : 7.0));
    float stripe = h2 < 0.75 ? smoothstep(0.47, 0.50, s) - smoothstep(0.97, 1.0, s) : (step(0.10, UV.y) - step(0.17, UV.y));
    c = lerp(dye, Cream.rgb, stripe * 0.88) * lerp(0.92, 1.05, n1.r);
}
else if (kind > 4.5 && kind < 5.5)
{
    c = Texture2DSample(SignTex, SignTexSampler, UV).rgb;
    own = lerp(0.12, step(0.45, h1) * 5.0, Night);
}
else if (kind > 3.5 && kind < 4.5)                                       // glass: dusty by day; behind many windows somebody is at home
{
    float2 u = float2(UV.x, 1 - UV.y);                                   // the import turns every second coordinate upside down
    float3 room = lerp(float3(0.045, 0.065, 0.075), float3(0.10, 0.13, 0.14), saturate(u.y * 1.1 + (n1.r - 0.5) * 0.5));
    float home = step(lerp(0.42, 0.26 + 0.42 * Late, Night), h1);
    float3 warm = lerp(float3(0.95, 0.60, 0.24), float3(1.0, 0.80, 0.46), h2);
    float curtain = saturate(smoothstep(0.30, 0.26, u.x) + smoothstep(0.72, 0.76, u.x)) * step(0.5, h2) + step(0.80, u.y) * step(h2, 0.35);
    float px = 0.5 + 0.30 * sin(Time * 0.13 * (0.6 + h2) + h1 * 40.0) * smoothstep(-0.2, 0.5, sin(Time * 0.05 + h2 * 30.0));
    float2 q = u - float2(px, 0.0);
    float body = step(length(q * float2(1.0, 1.0) - float2(0, 0.62)) - 0.085, 0) + step(abs(q.x) - 0.15 + max(0, q.y - 0.30) * 0.35, 0) * step(u.y, 0.54);
    float3 in1 = warm * lerp(0.62, 0.95, u.y);
    in1 = lerp(in1, in1 * 0.22, saturate(body) * step(0.62, h2));
    in1 = lerp(in1, lerp(Cloth1.rgb, Cloth3.rgb, h2) * 0.75, curtain * 0.85);
    c = lerp(room, in1, home);
    own = home * 0.75 * (1 - smoothstep(500.0, 1200.0, dist) * 0.5);
    float size = floor(1.5 - Id.y);
    float seen = (1 - smoothstep(75.0, 120.0, dist)) * step(0.5, size) * step(an.z, 0.8);
    if (seen > 0.001)                                                    // near by there is a real room behind the glass: the line of sight is followed to its walls
    {
        float w = fmod(size, 32.0) * 0.2, h = floor(size / 32.0) * 0.25;
        float h3 = frac(h1 * 917.3 + h2 * 3.1), h4 = frac(h2 * 533.7 + 0.21), h5 = frac(h3 * 271.9 + h1);
        float3 T = normalize(cross(float3(0, 0, 1), N)), B = cross(N, T), E = normalize(WP - CamPos);
        float3 d = float3(dot(E, T), dot(E, B), max(-dot(E, N), 0.02));
        d.xy += step(abs(d.xy), 0.0001) * 0.0002;
        float3 p = float3(u.x * w, u.y * h, 0);
        float3 lo = float3(-0.35 - 0.9 * h3, -0.90, 0), hi = float3(w + 0.35 + 0.9 * h4, h + 0.40, 2.1 + 1.7 * h5);
        float3 t3 = float3(((d.x > 0 ? hi.x : lo.x) - p.x) / d.x, ((d.y > 0 ? hi.y : lo.y) - p.y) / d.y, hi.z / d.z);
        float t = min(t3.x, min(t3.y, t3.z));
        float3 q = p + d * t;
        float up = q.y - lo.y;                                               // metres over the floor
        float3 paint = h3 < 0.3 ? Cream.rgb : h3 < 0.5 ? Cloth5.rgb : h3 < 0.7 ? lerp(Cloth2.rgb, Cream.rgb, 0.45) : h3 < 0.85 ? lerp(Cloth3.rgb, Cream.rgb, 0.4) : lerp(Cloth4.rgb, Cream.rgb, 0.5);
        float3 in2 = paint;
        if (t == t3.z)                                                       // the wall opposite: a dado, a shelf with things on it, a picture, a dark door
        {
            float along = q.x - lo.x, len = hi.x - lo.x;
            in2 = lerp(in2, in2 * 0.62, step(up, 0.95));
            in2 = lerp(in2, Rust.rgb * 0.7, step(abs(up - 0.97), 0.03));
            float2 sh = float2(along - len * (0.25 + 0.4 * h4), up - 1.32);
            float level = floor(sh.y / 0.42), inlevel = frac(sh.y / 0.42) * 0.42, slot = floor(sh.x / 0.17);
            float onshelf = step(abs(sh.x), 0.62) * step(0, sh.y) * step(sh.y, 0.84);
            float r1 = frac(sin(slot * 12.9 + level * 78.2 + h1 * 40.0) * 4375.5);
            float3 thing = r1 < 0.25 ? Cloth1.rgb : r1 < 0.5 ? Cloth2.rgb : r1 < 0.7 ? Cloth3.rgb : r1 < 0.85 ? Cream.rgb : Cloth4.rgb;
            float is = step(inlevel, 0.10 + 0.22 * r1) * step(abs(frac(sh.x / 0.17) - 0.5), 0.30 + 0.12 * r1);
            in2 = lerp(in2, lerp(in2 * 0.7, thing, is), onshelf);
            in2 = lerp(in2, Rust.rgb * 0.55, onshelf * step(inlevel, 0.035));
            float2 pc = float2(along - len * (0.80 - 0.25 * h5), up - 1.75);
            float pic = step(abs(pc.x), 0.24) * step(abs(pc.y), 0.30) * step(0.35, h5) * (1 - onshelf);
            in2 = lerp(in2, step(max(abs(pc.x) - 0.19, abs(pc.y) - 0.25), 0) > 0.5 ? (pc.y > -0.05 + 0.05 * sin(pc.x * 18.0) ? Cloth3.rgb : Cloth2.rgb) : Under.rgb * 0.5, pic);
            float dr = step(abs(along - len * 0.94), 0.42) * step(up, 2.0) * step(h5, 0.35);
            in2 = lerp(in2, in2 * 0.18, dr);
        }
        else if (t == t3.x) { in2 *= 0.80; in2 = lerp(in2, in2 * 0.62, step(up, 0.95)); }
        else if (d.y < 0)                                                    // boards, and a rug
        {
            in2 = Rust.rgb * (0.85 + 0.15 * step(0.08, frac(q.x / 0.24)));
            float2 rg = abs(float2(q.x - w * 0.5, q.z - 1.3)) - float2(0.8, 0.5);
            in2 = lerp(in2, max(rg.x, rg.y) > -0.08 ? Cream.rgb : Cloth1.rgb, step(max(rg.x, rg.y), 0));
        }
        else in2 *= 0.72;
        float3 lamp = float3(w * 0.5 + (h4 - 0.5) * 0.7, hi.y - 0.55, 1.25);
        float3 a2 = q - lamp;
        float light = 0.30 + 1.05 / (1.0 + 0.9 * dot(a2, a2));
        // somebody walks about, a table stands in the middle, and a lamp hangs over it
        float3 m = p + d * (1.75 / d.z);
        float px2 = w * 0.5 + (w * 0.5 + 0.5) * sin(Time * 0.13 * (0.6 + h2) + h1 * 40.0) * smoothstep(-0.2, 0.5, sin(Time * 0.05 + h2 * 30.0));
        float2 b = float2(m.x - px2, m.y - lo.y);
        float skin = step(length((b - float2(0, 1.52)) * float2(1.15, 1.0)), 0.125);
        float hair = step(length((b - float2(0, 1.57)) * float2(1.05, 1.0)), 0.135) * step(1.55, b.y);
        float coat = step(abs(b.x) - 0.21 - 0.05 * saturate(1.3 - b.y) + max(0, b.y - 1.20) * 0.62, 0) * step(b.y, 1.40);
        float here = step(1.75 / d.z, t) * step(0.50, h2);
        float3 who = h5 < 0.33 ? Cloth1.rgb : h5 < 0.66 ? Cloth4.rgb : Cloth6.rgb;
        in2 = lerp(in2, who * 0.8, coat * here);
        in2 = lerp(in2, float3(0.50, 0.29, 0.17), skin * here);
        in2 = lerp(in2, float3(0.05, 0.035, 0.03), hair * here);
        m = p + d * (1.25 / d.z);
        float tb = step(1.25 / d.z, t);
        b = float2(m.x - lamp.x, m.y - lo.y);
        float tab = step(abs(b.x), 0.62) * step(abs(b.y - 0.75), 0.03) + step(abs(abs(b.x) - 0.52), 0.03) * step(b.y, 0.75);
        float jug = step(length((b - float2(0.18, 0.86)) * float2(1.0, 0.75)), 0.085);
        in2 = lerp(in2, Under.rgb * 0.75, saturate(tab) * tb);
        in2 = lerp(in2, Cloth2.rgb, jug * tb);
        float2 lb = float2(m.x - lamp.x, m.y - lamp.y);
        float shade = step(abs(lb.x) - 0.10 + lb.y * 0.7, 0) * step(abs(lb.y), 0.09) * tb;
        float cord = step(abs(lb.x), 0.008) * step(0, lb.y) * tb;
        in2 = lerp(in2, in2 * 0.2, cord);
        float3 day = in2 * float3(0.20, 0.25, 0.28) * lerp(1.5, 0.75, saturate(q.z / 2.5));      // nobody has lit the lamp: only what falls in from outside
        float3 eve = in2 * warm * light * 1.25;
        eve = lerp(eve, float3(1.25, 1.0, 0.66), shade);
        float3 cur = lerp(Cloth1.rgb, Cloth3.rgb, h2) * (0.70 + 0.22 * sin(u.x * w * 42.0));
        float drawn = h4 < 0.55 ? 0.0 : h4 < 0.85 ? 0.17 : 0.34;
        float2 cp = p.xy + d.xy * (0.10 / d.z);
        float cl = saturate(step(cp.x, w * drawn) + step(w * (1 - drawn), cp.x)) * step(0.01, drawn);
        float3 it = lerp(lerp(day, cur * 0.32, cl), lerp(eve, cur * 0.80, cl), home);
        it *= lerp(0.55, 1.0, smoothstep(0.0, 0.07, min(min(u.x * w, (1 - u.x) * w), (1 - u.y) * h)));      // the shadow of the frame
        c = lerp(c, it, seen);
        own = lerp(own, lerp(0.30, 0.80, home), seen);
    }
    own = lerp(own, home * 7.0, Night);                                  // over 3 the painter leaves it its own colour, whatever the hour
    float gl = smoothstep(0.02, 0.0, abs(frac(u.x * 0.8 + u.y * 0.55 + h1) - 0.5) - 0.05);
    c = lerp(c, float3(0.62, 0.72, 0.74), gl * 0.16 * (1 - smoothstep(60.0, 160.0, dist)));
}
else if (kind > 2.5 && kind < 3.5) { own = 1.05 + 6.0 * Night; }
else if (kind > 1.5 && kind < 2.5) { c *= lerp(0.82, 1.12, n1.g); }
if (kind < 0.5)                                                          // water: flat bands that wander on a pool, streaks that run down a fall
{
    float2 w = WP.xy * 0.01;
    float pool = sin(w.x * 5.1 + Time * 1.3 + sin(w.y * 3.7 + Time * 0.9) * 1.6) + sin(w.y * 6.3 - Time * 1.1 + sin(w.x * 2.9 - Time * 0.7) * 1.4);
    float fall = sin(WP.z * 0.16 + Time * 21.0 + sin(atan2(N.y, N.x) * 2.0 + w.x * 3.0) * 1.7);
    float k2 = an.z > 0.6 ? smoothstep(1.05, 1.15, pool) : smoothstep(0.1, 0.25, fall);
    c = lerp(c * 1.05, float3(0.74, 0.88, 0.86), k2 * (an.z > 0.6 ? 0.55 : 0.85) * (1 - smoothstep(60.0, 200.0, dist) * 0.6));
    c = lerp(c, c * 0.72, an.z > 0.6 ? smoothstep(-1.2, -1.35, pool) * 0.5 : 0);
    own = 0.16;
}
if (kind > 5.5 && kind < 9.8 && (kind < 5.9 || kind > 6.1)) { c *= lerp(0.90, 1.06, n1.a); }
// years of weather on everything that is not glass or light
if (kind > 4.5 || (kind < 2.5 && kind > 0.5))
{
    float inside = step(0.5, floor(1.5 - Id.y)) * (kind < 3.5 || kind > 4.5 ? 1.0 : 0.0);      // what stands in a room is marked: no sand lies there, and little wears it
    float soft = kind > 7.5 ? 1.0 : 0.45;
    soft *= 1 - 0.65 * inside;
    float vert = 1 - an.z;
    c = lerp(c, Rust.rgb, g.r * vert * (kind > 7.5 && kind < 8.5 ? 0.75 : 0.30) * soft);
    c = lerp(c, Under.rgb, g.g * 0.24 * soft * (1 - smoothstep(30.0, 140.0, dist)));
    c = lerp(c, c * 0.74, g.b * 0.45 * soft * (1 - smoothstep(30.0, 140.0, dist)));
    float skirt = (1 - smoothstep(0.05, 0.5 + n1.r * 1.5 + Settled * (0.4 + n2.g * 1.2), LocalZ)) * step(-3.0, LocalZ);
    if (kind < 1.5) skirt *= 0.12;      // rugs, cushions and wares lie low, but somebody shakes them out
    float dust = saturate(smoothstep(0.72, 0.97, N.z) * smoothstep(0.30 - 0.22 * Settled, 0.70 - 0.30 * Settled, n1.r + n2.r * 0.4) * (kind < 1.5 ? 0.25 : 0.62 + 0.30 * Settled) + skirt * (0.70 + 0.20 * Settled));
    c = lerp(c, SandCol.rgb, dust * (1 - inside));
}
// what shines, for the painter: glass and still water like a mirror, bare metal and paint a little; sand, rust and age take it away
float bare = 1 - saturate(g.r * 1.3 + smoothstep(0.55, 0.9, N.z) * 0.75 + (1 - smoothstep(0.1, 1.2, LocalZ)) * step(-3.0, LocalZ) * 0.6);
Rough = 1;
if (kind > 3.5 && kind < 4.5) Rough = lerp(0.05, 0.28, smoothstep(0.50, 0.72, n1.g));
else if (kind < 0.5) Rough = an.z > 0.6 ? 0.04 : 1.0;
else if (kind > 7.5 && kind < 8.5) Rough = lerp(0.92, 0.50, bare);
else if (kind > 8.5 && kind < 9.5) Rough = lerp(0.95, 0.66, bare);
else if (kind > 4.5 && kind < 5.5) Rough = 0.74;
Met = step(1.5, Shine) * step(Rough, 0.33);                             // traced mirrors want a true mirror (settings: Reflections, Lumen)
// near by the plaster is not flat: patches, cracks and trowel marks catch the light (settings: Surfaces)
Nrm = N;
[branch] if (Detail > 0.5 && dist < 46.0 && (kind > 6.5 || (kind > 0.5 && kind < 2.5)))
{
    float4 f1 = Texture2DSample(PaintTex, PaintTexSampler, uvs / 2.7 + Data.a * 1.9);
    float4 f2 = Texture2DSample(GrungeTex, GrungeTexSampler, uvs / 3.1 * float2(1, -1) + 0.37);
    float soft = kind > 9.5 ? 1.0 : kind > 7.5 ? 0.35 : 0.55;
    float hgt = (f1.g * 1.5 + f1.b * 0.9 - f2.b * 1.1 - g.b * 1.6 - smoothstep(0.70, 0.73, n1.r * 0.7 + n2.g * 0.3) * 0.9 * step(9.5, kind)) * soft;
    float fade = (1 - smoothstep(16.0, 46.0, dist));
    float3 dx3 = ddx(WP), dy3 = ddy(WP), r1 = cross(dy3, N), r2 = cross(N, dx3);
    float det = dot(dx3, r1);
    float3 slope = sign(det) * (ddx(hgt) * r1 + ddy(hgt) * r2) / max(abs(det), 0.00001);
    slope *= min(1.0, 0.55 / max(length(slope), 0.0001));
    Nrm = normalize(N - slope * fade);
    c *= lerp(1.0, lerp(0.90, 1.07, f1.g) * lerp(1.0, 0.86, f2.b * 0.8), fade * soft);
}
own *= 1 - Met * step(kind, 0.5);                                       // traced water shines by what it mirrors
Own = c * own;
return c;
'''

GROUND_CODE = r'''
float2 p = WP.xy * 0.01;
float dist = length(WP - CamPos) * 0.01;
float4 n1 = Texture2DSample(PaintTex, PaintTexSampler, p / 13.0);
float4 n2 = Texture2DSample(PaintTex, PaintTexSampler, p / 47.0 + 0.31);
float4 n3 = Texture2DSample(PaintTex, PaintTexSampler, p / 240.0 + 0.11);
float4 pv = Texture2DSample(PaveTex, PaveTexSampler, p / 12.0);
float4 pf = Texture2DSample(PaveTex, PaveTexSampler, p / 30.0 + 0.37);
float d = (VC.r - 0.5) * 8.0;                                            // metres inside the paving
float m = (VC.g - 0.5) * 8.0;                                            // the same for the main streets and squares
float3 sand = lerp(SandA.rgb, SandB.rgb, smoothstep(0.35, 0.65, n3.r));
sand = lerp(sand, SandWarm.rgb, smoothstep(0.46, 0.70, n2.g) * 0.45) * lerp(0.965, 1.035, n1.g);
float big = smoothstep(-0.15, 0.15, m);
float joint = lerp(pv.b, pv.r, big);
float tone = lerp(pv.a, pv.g, big);
float near1 = 1 - smoothstep(26.0, 85.0, dist);
float3 st = lerp(StoneA.rgb, StoneB.rgb, smoothstep(0.25, 0.75, tone) * lerp(0.35, 1.0, near1));
st = lerp(st, StoneC.rgb, step(0.86, tone) * 0.55 * near1);
st = lerp(st, lerp(StoneA.rgb, StoneB.rgb, pf.g), (1 - near1) * 0.35);
st *= lerp(0.94, 1.05, n1.r) * lerp(0.95, 1.04, n2.b);
st = lerp(st, JointCol.rgb, joint * 0.62 * (1 - smoothstep(18.0, 60.0, dist)));
float kerb = smoothstep(0.55, 0.62, m) * (1 - smoothstep(1.05, 1.12, m)) * (1 - smoothstep(90.0, 260.0, dist));      // a line of darker stone follows the big streets
st = lerp(st, StoneC.rgb * 0.92, kerb * 0.75);
float wear = smoothstep(1.2, 3.8, d) * smoothstep(0.35, 0.65, n2.r);     // trodden and oiled along the middle
st = lerp(st, st * float3(0.90, 0.87, 0.84), wear * 0.6);
float cover = 1 - smoothstep(-0.2, 1.5, d + (n1.r - 0.5) * 2.4 + (n2.r - 0.5) * 2.2);
cover = max(cover, smoothstep(0.60, 0.74, n1.b * 0.55 + n2.a * 0.45) * 0.80);      // the desert comes back in drifts and tongues
cover = max(cover, joint * smoothstep(0.45, 0.62, n2.g) * 0.7);
cover = max(cover, smoothstep(0.66 - 0.36 * Settled, 0.80 - 0.34 * Settled, n1.b * 0.45 + n2.a * 0.35 + n1.r * 0.20) * step(0.01, Settled) * 0.86);     // what a storm has left (dh_storm)
cover = saturate(cover);
// stones stand out of their joints, worn hollow in the middle; what sand lies on them is rippled (settings: Surfaces)
Nrm = N;
[branch] if (Detail > 0.5 && dist < 60.0)
{
    float4 f1 = Texture2DSample(PaintTex, PaintTexSampler, p / 2.1);
    float4 f2 = Texture2DSample(PaintTex, PaintTexSampler, p / 0.73 + 0.4);
    float hgt = lerp((1 - joint) * 2.0 + tone * 0.9 + f1.g * 1.2 + f2.b * 0.35, f1.b * 1.3 + n1.r * 2.0 + 0.25 * sin((p.x * 0.55 + p.y + (n1.g - 0.5) * 2.4) * 27.0), cover) * lerp(1.0, 0.6, cover);
    float fade = 1 - smoothstep(18.0, 60.0, dist);
    float3 dx3 = ddx(WP), dy3 = ddy(WP), r1 = cross(dy3, N), r2 = cross(N, dx3);
    float det = dot(dx3, r1);
    float3 slope = sign(det) * (ddx(hgt) * r1 + ddy(hgt) * r2) / max(abs(det), 0.00001);
    slope *= min(1.0, 0.45 / max(length(slope), 0.0001));
    Nrm = normalize(N - slope * fade);
    st *= lerp(1.0, lerp(0.88, 1.08, f1.g) * lerp(0.95, 1.04, f2.g), fade);
}
return lerp(st, sand, cover);
'''


def _city_inputs(g):
    out = [('VC', None)]
    vc = g.node(unreal.MaterialExpressionVertexColor)
    rgba = g.node(unreal.MaterialExpressionAppendVector)
    g.link((vc, ''), rgba, 'A')
    g.link((vc, 'A'), rgba, 'B')
    pi = [g.node(unreal.MaterialExpressionPerInstanceCustomData, const_default_value=v, data_index=i) for i, v in enumerate((1.0, 1.0, 1.0, 0.37))]
    a1, a2, a3 = [g.node(unreal.MaterialExpressionAppendVector) for _ in range(3)]
    g.link(pi[0], a1, 'A'), g.link(pi[1], a1, 'B')
    g.link(a1, a2, 'A'), g.link(pi[2], a2, 'B')
    g.link(a2, a3, 'A'), g.link(pi[3], a3, 'B')
    lp = g.node(unreal.MaterialExpressionTransformPosition, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
                transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE)
    g.link(g.wp(), lp)
    col = lambda n, h: g.vp(n, dm.lin(h), 'Colours')
    import dh_night
    return [('Settled', dh_night.ask(g, 'Settled')), ('Shine', dh_night.ask(g, 'Shine')), ('Detail', dh_night.ask(g, 'Detail')), ('Night', dh_night.ask(g, 'Night')), ('Late', dh_night.ask(g, 'Late')), ('VC', rgba), ('N', g.vnorm()), ('WP', g.wp()), ('LP', lp), ('CamPos', g.cam()), ('Data', a3), ('UV', g.uv(0)), ('Id', g.uv(1)), ('Time', g.node(unreal.MaterialExpressionTime)),
            ('GrungeTex', g.tobj('T_DH_Grunge')), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('SignTex', g.node(unreal.MaterialExpressionTextureObject, texture=load(CITY + '/Textures/T_DH_CitySigns'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)),
            ('Rust', g.col('Rust')), ('Under', g.col('Under')), ('SandCol', col('SandCol', wm.LAND_TONES['SandA'])), ('Cream', col('Cream', '#F1E6C8')),
            ('Cloth1', col('Cloth1', '#B7573F')), ('Cloth2', col('Cloth2', '#4F8F88')), ('Cloth3', col('Cloth3', '#D59B3A')), ('Cloth4', col('Cloth4', '#4A5A86')), ('Cloth5', col('Cloth5', '#C98A78')), ('Cloth6', col('Cloth6', '#7C8A4C'))]


def materials():
    dm.MPC = dm.make_mpc()
    m = new_material('M_DH_City', CITY + '/Materials')
    g = dm.M(m)
    e = g.custom(CITY_CODE, _city_inputs(g), desc='DH City Colour')
    more = []
    for name, kind in (('Own', 3), ('Nrm', 3), ('Rough', 1), ('Met', 1)):
        o = unreal.CustomOutput()
        o.set_editor_property('output_name', name)
        o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3 if kind == 3 else unreal.CustomMaterialOutputType.CMOT_FLOAT1)
        more.append(o)
    e.set_editor_property('additional_outputs', more)
    m.set_editor_property('tangent_space_normal', False)
    g.out((e, 'return'), MP.MP_BASE_COLOR)
    g.out((e, 'Own'), MP.MP_EMISSIVE_COLOR)
    g.flat_pbr()
    g.out((e, 'Rough'), MP.MP_ROUGHNESS)
    g.out((e, 'Met'), MP.MP_METALLIC)
    g.out((e, 'Nrm'), MP.MP_NORMAL)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    g.done()
    m = new_material('M_DH_CityGround', CITY + '/Materials')
    g = dm.M(m)
    col = lambda n, h: g.vp(n, dm.lin(h), 'Colours')
    vc = g.node(unreal.MaterialExpressionVertexColor)
    L = wm.LAND_TONES
    import dh_night
    e = g.custom(GROUND_CODE, [('Settled', dh_night.ask(g, 'Settled')), ('Detail', dh_night.ask(g, 'Detail')), ('N', g.vnorm()), ('VC', vc), ('WP', g.wp()), ('CamPos', g.cam()), ('PaintTex', g.tobj('T_DH_PaintNoise')), ('PaveTex', g.node(unreal.MaterialExpressionTextureObject, texture=load(CITY + '/Textures/T_DH_Paving'), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)),
                               ('SandA', col('SandA', L['SandA'])), ('SandB', col('SandB', L['SandB'])), ('SandWarm', col('SandWarm', L['SandWarm'])), ('StoneA', col('StoneA', '#DCC9A4')), ('StoneB', col('StoneB', '#CDB78F')), ('StoneC', col('StoneC', '#B79C78')), ('JointCol', col('JointCol', '#8F7452'))], desc='DH City Ground')
    o = unreal.CustomOutput()
    o.set_editor_property('output_name', 'Nrm')
    o.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    e.set_editor_property('additional_outputs', [o])
    m.set_editor_property('tangent_space_normal', False)
    g.out((e, 'return'), MP.MP_BASE_COLOR)
    g.out((e, 'Nrm'), MP.MP_NORMAL)
    g.flat_pbr()
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NANITE)
    g.done()
    r = []
    for n in ('M_DH_City', 'M_DH_CityGround'):
        s = mel.get_statistics(load(CITY + '/Materials/' + n))
        r.append((n, s.num_pixel_shader_instructions, s.num_samplers))
    return r


def _options(col):
    o = unreal.FbxImportUI()
    o.set_editor_property('import_mesh', True)
    o.set_editor_property('import_as_skeletal', False)
    o.set_editor_property('import_materials', False)
    o.set_editor_property('import_textures', False)
    o.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_STATIC_MESH)
    d = o.get_editor_property('static_mesh_import_data')
    d.set_editor_property('combine_meshes', True)
    d.set_editor_property('auto_generate_collision', False)
    d.set_editor_property('one_convex_hull_per_ucx', True)
    d.set_editor_property('generate_lightmap_u_vs', False)
    d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
    d.set_editor_property('build_nanite', True)
    d.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return o


def names():
    cat = json.load(open(os.path.join(SRC, 'catalog.json')))
    g = json.load(open(os.path.join(SRC, 'ground.json')))
    return ['SM_DH_C_' + n for n in cat] + ['SM_DH_C_terrace_wall'] + [t['n'] for t in g]


def meshes(part=0, parts=1, only=None):
    """imports a share of the meshes, so that no single call runs long"""
    ns = only or names()[part::parts]
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 0')      # the classic importer honours the UCX_ shapes with these options
    out = []
    for n in ns:
        ground = n.startswith('SM_DH_CG_')
        old = load(CITY + '/Meshes/' + n) if eal.does_asset_exist(CITY + '/Meshes/' + n) else None
        d = old and old.get_editor_property('asset_import_data')
        if isinstance(d, unreal.FbxStaticMeshImportData):                     # what the mesh remembers wins over the options: left at 'ignore' it would stretch the old paint over the new shape
            d.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
        import_file(os.path.join(SRC, 'Exports', n + '.fbx'), CITY + '/Meshes', n, _options(not ground))
        sm = load(CITY + '/Meshes/' + n)
        if not sm:
            out.append((n, 'MISSING'))
            continue
        sm.set_material(0, load(CITY + '/Materials/' + ('M_DH_CityGround' if ground else 'M_DH_City')))
        ns_ = sm.get_editor_property('nanite_settings')
        if not ns_.get_editor_property('enabled'):
            ns_.set_editor_property('enabled', True)
            sm.set_editor_property('nanite_settings', ns_)
        bs = sm.get_editor_property('body_setup')
        bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if ground else unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        eal.save_loaded_asset(sm)
        b = sm.get_bounding_box()
        out.append((n, len(sm.static_materials), [round(q) for q in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]))
    unreal.SystemLibrary.execute_console_command(w, 'Interchange.FeatureFlags.Import.FBX 1')
    return out


QUEUE = dict(todo=[], done=[], cb=None)


def queue(ns=None):
    """imports mesh after mesh, one per editor tick, and returns at once; look at QUEUE['done']"""
    q = QUEUE
    q['todo'] = list(ns or names())
    q['done'] = []

    def step(dt):
        if not q['todo']:
            unreal.unregister_slate_post_tick_callback(q['cb'])
            q['cb'] = None
            return
        n = q['todo'].pop(0)
        try:
            q['done'] += meshes(only=[n])
        except Exception as ex:
            q['done'].append((n, 'FAILED ' + str(ex)))
    if q['cb'] is None:
        q['cb'] = unreal.register_slate_post_tick_callback(step)
    return len(q['todo'])


# ---------------------------------------------------------------------------------------------- placement
CELL = 130.0
FOLDER = 'DragonsHeaven/City'
SOLID_THINGS = ('tram', 'station', 'bridge', 'sunwheel', 'fountain', 'stall', 'hauler', 'skiff', 'cart', 'arch', 'billboard', 'planter', 'palms', 'pole', 'lamp', 'bench', 'crate', 'tables', 'barrier', 'pipes', 'rack', 'notice', 'canopy', 'sign', 'bollard', 'jars')
FLAT = ('rug', 'wire', 'bollard', 'banner', 'jars', 'notice', 'sign')              # their shadows are too small to pay for


def _lin(h):
    c = dm.lin(h)
    return [float(c[0]), float(c[1]), float(c[2])]


def clear():
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in act.get_all_level_actors():
        if str(a.get_folder_path()).startswith(FOLDER):
            act.destroy_actor(a)
            n += 1
    return n


def data():
    p = CITY + '/DA_DH_City'
    d = load(p) if eal.does_asset_exist(p) else None
    if not d:
        f = unreal.DataAssetFactory()
        f.set_editor_property('data_asset_class', unreal.DHCityData)
        d = unreal.AssetToolsHelpers.get_asset_tools().create_asset('DA_DH_City', CITY, unreal.DHCityData, f)
    r = d.read_plan(os.path.join(SRC, 'city_plan.json'), os.path.join(SRC, 'city_walk.r16'))
    eal.save_loaded_asset(d)
    return r


def place():
    """the whole city: an actor for every 130 m block, with one batch per kind of house or thing"""
    P = plan()
    cat = json.load(open(os.path.join(SRC, 'catalog.json')))
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    import dh_homes
    own = dh_homes.houses()                                                  # houses one can live in: hollow, and otherwise the same
    cells = {}
    for grp in ('buildings', 'props'):
        for o in P[grp]:
            far = 0 if grp == 'buildings' else cat[o['m']].get('far', 0)
            k = (int(math.floor(o['x'] / CELL)), int(math.floor(o['y'] / CELL)))
            m = own.pop((round(o['x'], 1), round(o['y'], 1)), o['m']) if grp == 'buildings' else o['m']
            cells.setdefault(k, {}).setdefault((m, far, grp), []).append(o)
    if own:
        unreal.log_error('homes.json: no house stands where these should be: %s' % own)
    n = 0
    for (i, j), batches in sorted(cells.items()):
        mid = unreal.Vector((CX + (i + .5) * CELL) * 100, (CY + (j + .5) * CELL) * 100, 0)
        a = act.spawn_actor_from_class(unreal.DHCityCell, mid)
        a.set_actor_label('City_%d_%d' % (i, j))
        a.set_folder_path(FOLDER)
        a.set_editor_property('is_spatially_loaded', False)
        for (m, far, grp), os_ in sorted(batches.items()):
            T, D = [], []
            for o in os_:
                s = o.get('s', (1, 1, 1))
                T.append(unreal.Transform(unreal.Vector((CX + o['x']) * 100, (CY + o['y']) * 100, o['z'] * 100), unreal.Rotator(roll=o.get('roll', 0), pitch=0, yaw=o['yaw']), unreal.Vector(*s)))
                D += _lin(o.get('tint', '#FFFFFF')) + [o.get('seed', .4)]
            big = grp == 'buildings' or m.startswith(('tram', 'station', 'bridge', 'sunwheel', 'arch'))
            a.add_batch(load(CITY + '/Meshes/SM_DH_C_' + m), T, D, float(far), 3 if big else 2, grp == 'buildings' or m.startswith(SOLID_THINGS), not m.startswith(FLAT))
            n += len(T)
    for t in json.load(open(os.path.join(SRC, 'ground.json'))):
        _still(act, t['n'], (CX + t['x'], CY + t['y'], 0), 0)
    _still(act, 'SM_DH_C_terrace_wall', (CX, CY, 0), 3)
    lamps(P, act, cat)
    trams(P, act)
    return len(cells), n


def lamps(P, act, cat, only=None):
    """the warm lamps inside open shops, halls and workshops; they throw no shadows and go out a street away"""
    n = 0
    for o in P["buildings"]:
        f = unreal.Transform(unreal.Vector((CX + o["x"]) * 100, (CY + o["y"]) * 100, o["z"] * 100), unreal.Rotator(roll=0, pitch=0, yaw=o["yaw"]))
        for x, y, z, reach, force in cat[o["m"]].get("lights", []):
            if only and (o["m"] != only or [x, y, z] != cat[only]["lights"][-1][:3]):
                continue
            a = act.spawn_actor_from_class(unreal.PointLight, f.transform_location(unreal.Vector(x * 100, y * 100, z * 100)))
            a.set_actor_label("City_Lamp_%d" % n)
            a.set_editor_property("tags", ["DH_RoomLamp"])                       # DHSky lets them burn stronger by day
            a.set_folder_path(FOLDER)
            a.set_editor_property("is_spatially_loaded", False)
            c = a.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            for k, v in dict(intensity_units=unreal.LightUnits.CANDELAS, intensity=float(force), attenuation_radius=reach * 100., source_radius=20., cast_shadows=False, light_color=unreal.Color(r=255, g=196, b=120, a=255),
                             max_draw_distance=6500. if reach < 12 else 12000., max_distance_fade_range=1500., affects_world=True).items():
                c.set_editor_property(k, v)
            n += 1
    if not only:
        import dh_night
        dh_night.calm()                                                     # and the softer paint inside the guild's hall
    return n


def lamp_new(m):
    """sets down only the last lamp of a house, when one was added to it"""
    return lamps(plan(), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), {m: json.load(open(os.path.join(SRC, 'Exports', m + '.json'))), **{b['m']: {} for b in plan()['buildings'] if b['m'] != m}}, m)


def trams(P, act):
    """four trains on the ring, and the names on the boards of the stations"""
    for i in range(4):
        tr = act.spawn_actor_from_class(unreal.DHTram, unreal.Vector(CX * 100, CY * 100, 0))
        tr.set_actor_label('City_Tram_%d' % i)
        tr.set_folder_path(FOLDER)
        for k, v in dict(is_spatially_loaded=False, city=load(CITY + '/DA_DH_City'), first=i * 2, car=load(CITY + '/Meshes/SM_DH_C_tram_car'),
                         joint=load(CITY + '/Meshes/SM_DH_C_tram_joint'), leaf=load(CITY + '/Meshes/SM_DH_C_tram_door')).items():
            tr.set_editor_property(k, v)
    for i, s in enumerate(P['stops']):
        turn = unreal.Rotator(roll=0, pitch=0, yaw=s['yaw'])
        at = unreal.Transform(unreal.Vector((CX + s['px']) * 100, (CY + s['py']) * 100, s['pz'] * 100), turn)
        for y in (-870, 720):
            for side in (1, -1):
                p = at.transform_location(unreal.Vector(335 + side * 7.2, y, 1294))
                a = act.spawn_actor_from_class(unreal.TextRenderActor, p, unreal.Rotator(roll=0, pitch=0, yaw=s['yaw'] + (0 if side > 0 else 180)))
                a.set_actor_label('City_Stop_%d' % i)
                a.set_folder_path(FOLDER)
                a.set_editor_property('is_spatially_loaded', False)
                c = a.text_render
                for k, v in dict(text=s['n'].upper(), world_size=30., horizontal_alignment=unreal.HorizTextAligment.EHTA_CENTER, vertical_alignment=unreal.VerticalTextAligment.EVRTA_TEXT_CENTER,
                                 text_render_color=unreal.Color(r=52, g=34, b=22, a=255), cast_shadow=False, ld_max_draw_distance=9000.).items():
                    c.set_editor_property(k, v)


def _still(
act, n, at, stencil):
    a = act.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(at[0] * 100, at[1] * 100, at[2] * 100))
    a.set_actor_label(n.replace('SM_DH_', ''))
    a.set_folder_path(FOLDER)
    a.set_editor_property('is_spatially_loaded', False)
    c = a.static_mesh_component
    c.set_static_mesh(load(CITY + '/Meshes/' + n))
    c.set_editor_property('cast_shadow', stencil > 0)
    c.set_editor_property('affect_distance_field_lighting', False)
    c.set_render_custom_depth(True)
    c.set_custom_depth_stencil_value(stencil)
    return a
