"""study.py -- the sea without the game: a page that runs sea.hlsl on the graphics card.

    python study.py out.png "wind=11&high=420&yaw=20&pitch=-14" ["..." ...]     pictures (Edge without a window), several beside one another
    python study.py page out.html                                               the page alone, moving, with sliders

What the page knows of the game: the noise the paints share, the colours of sky.json, the way the airship flies."""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import waves

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'


def parts():
    s = open(os.path.join(HERE, 'sea.hlsl'), encoding='utf-8').read()
    p = re.split(r'(?m)^//# (\w+)$', s)
    return dict(zip(p[1::2], p[2::2]))


WORDS = '''#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
#define float2 vec2
#define float3 vec3
#define float4 vec4
#define lerp mix
#define frac fract
#define saturate(x) clamp(x, 0.0, 1.0)
#define ddx dFdx
#define atan2(y, x) atan(y, x)
#define ddy dFdy
#define Texture2DSampleLevel(T, S, u, l) textureLod(T, u, l)
#define Texture2DSample(T, S, u) texture(T, u)
#define Texture2DSampleBias(T, S, u, b) texture(T, u, b)
'''


def page(shots, live=False):
    P = parts()
    bands = [b[0] for b in waves.BANDS]
    noise = base64.b64encode(open(os.path.join(ROOT, 'ArtCollection/Environment/Textures/T_DH_PaintNoise.png'), 'rb').read()).decode()
    sky = json.load(open(os.path.join(ROOT, 'Content/DragonsHeaven/Data/sky.json'), encoding='utf-8'))
    states = json.load(open(os.path.join(HERE, 'states.json'), encoding='utf-8'))
    field = [WORDS + 'uniform float Now, Wind, Swell, High, Chop, Side, Stay, Breaks; uniform sampler2D Old; uniform int What; in vec2 UV; out vec4 Out;\n#define NUM %d\n#define WINDWAVES %d\n' % (len(waves.table(b)), waves.BANDS[b][3])
             + waves.text(b, True) + '\nvoid main() { float Before = texture(Old, UV).z;\n' + P['FIELD'] + '\nOut = What == 0 ? vec4(D, 1.0) : vec4(S, white, 1.0); }' for b in range(3)]
    LS = '#define L0 %.1f\n#define L1 %.1f\n#define L2 %.1f\n' % tuple(bands)
    vert = WORDS + LS + '''layout(location=0) in vec2 Net; uniform vec3 Eye; uniform vec2 Flow; uniform mat4 VP; uniform sampler2D A0, A1, A2, Noise; out vec3 Heave; out vec3 World;
const float Coarse = 1.0; void main() {''' + P['RING'] + 'vec2 X = at - Flow;' + P['HEAVE'] + '''
Heave = heave; World = vec3(at, 0.0) + heave; gl_Position = VP * vec4(World - Eye, 1.0); gl_Position.z = (1.0 - 2.0 * 1.0 / (1.0 + length(World - Eye) * 0.01)) * gl_Position.w; }'''
    look = 'uniform vec3 SunDir, Day, DeepCalm, DeepStorm, MidCalm, MidStorm, PaleCalm, PaleStorm, WhiteCalm, WhiteStorm, SunColour, Horizon, SkyMid, Zenith, Glow, Haze, HazeSun, Loss; uniform float Wind, Heavy, Gloom, Clear, ShipHigh; uniform vec4 Ship; '
    frag = WORDS + LS + look + 'uniform vec3 Eye; uniform vec2 Flow; uniform sampler2D B0, B1, B2, Noise; in vec3 Heave; in vec3 World; out vec4 Out;\nvoid main() { vec3 V = World - Eye; float Dist = length(V); V /= Dist; float Up = Heave.z; vec3 D = Heave; vec2 X = World.xy - Heave.xy - Flow;\n' + P['LIGHT'] + P['PAINT'] + '\nOut = vec4(pow(max(c, vec3(0.0)), vec3(1.0 / 2.2)), 1.0); }'
    air = WORDS + look + '''uniform mat4 IVP; uniform sampler2D Noise; uniform vec3 Eye, CeilDark, CeilMid, CeilPale; uniform vec2 Flow; uniform float Flash, Lid; in vec2 UV; out vec4 Out; void main() { vec4 q = IVP * vec4(UV * 2.0 - 1.0, 0.5, 1.0); vec3 V = normalize(q.xyz / q.w); float e = max(V.z, 0.0);
vec3 c = mix(Horizon, SkyMid, smoothstep(0.03, 0.30, e)); c = mix(c, Zenith, smoothstep(0.22, 0.75, e)); float a = pow(clamp(dot(V, normalize(SunDir)), 0.0, 1.0), 5.0); c = mix(c, mix(Haze, HazeSun, a * 0.8 * (1.0 - Gloom)), 1.0 - smoothstep(0.0, 0.10, e));
if (V.z > 0.0 && Gloom > 0.05) { float High = Lid - Eye.z, Cover = Gloom; vec2 At = -Flow, FlashAt = vec2(2600.0, 1200.0); vec3 lid; float shown; { vec3 sky = c;''' + P['CEIL'].replace('float3 c = lerp(CeilDark', 'c = lerp(CeilDark') + ''' lid = c; shown = drawn; c = sky; } c = mix(c, lid, shown); }
Out = vec4(pow(c, vec3(1.0 / 2.2)), 1.0); }'''
    full = '#version 300 es\nlayout(location=0) in vec2 p; out vec2 UV; void main() { UV = p * 0.5 + 0.5; gl_Position = vec4(p, 0.9999999, 1.0); }'
    data = dict(field=field, vert=vert, frag=frag, air=air, full=full, sides=bands, rows=[[(6.2831853 * (r[0] ** 2 + r[1] ** 2) ** .5 / waves.BANDS[b][0], r[3]) for r in waves.table(b)[:waves.BANDS[b][3]]] for b in range(3)], sky=sky['keys'] if 'keys' in sky else sky['Keys'], states=states, shots=shots, live=live, noise='data:image/png;base64,' + noise)
    return open(os.path.join(HERE, 'study.html'), encoding='utf-8').read().replace('/*DATA*/', 'const DATA = ' + json.dumps(data) + ';')


def main():
    if sys.argv[1] == 'page':
        open(sys.argv[2], 'w', encoding='utf-8').write(page([''], True)); print('PAGE', sys.argv[2]); return
    out, shots = os.path.abspath(sys.argv[1]), sys.argv[2:] or ['']
    d = tempfile.mkdtemp(prefix='dh_sea_')
    h = os.path.join(d, 'study.html'); open(h, 'w', encoding='utf-8').write(page(shots))
    cols = 1 if len(shots) == 1 else 2
    w, t = (1280, 720) if cols == 1 else (800, 450)
    rows = (len(shots) + cols - 1) // cols
    r = subprocess.run([EDGE, '--headless=new', '--user-data-dir=' + os.path.join(d, 'u'), '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars', '--no-first-run', '--disable-extensions', '--enable-logging=stderr', '--log-level=0',
                        '--window-size=%d,%d' % (w * cols, t * rows), '--virtual-time-budget=4000', '--screenshot=' + out, 'file:///' + h.replace('\\', '/')], capture_output=True, text=True, timeout=240)
    for l in r.stderr.splitlines():
        if 'CONSOLE' in l: print(re.sub(r'^\[[^\]]*\]\s*', '', l)[:900])
    print('PICTURE', out, os.path.exists(out))


if __name__ == '__main__':
    main()
