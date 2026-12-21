"""tex_prev.py <outname> <view> [w h spp texdir]  quick textured Cycles preview of the bake scene"""
import sys, os, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, tk_look as tl
a = sys.argv[sys.argv.index('--') + 1:]
out, view = a[0], a[1].split('+')
w, h, spp = (int(q) for q in (a[2:5] if len(a) > 4 else (800, 1100, 16)))
tex = os.path.join(W, a[5]) if len(a) > 5 else os.path.join(W, 'tex')
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, 'tk_bake.blend'))
tl.apply([o for o in bpy.data.objects if o.type == 'MESH'], tex)
tl.studio('hero')
tl.cycles(spp)
V = {
    'q': dict(az=-32, el=7, target=(0, -.1, 6.3), scale=14.4),
    'ql': dict(az=36, el=9, target=(0, -.1, 6.3), scale=14.4),
    'rear': dict(az=150, el=10, target=(0, -.1, 6.3), scale=14.4),
    'front': dict(az=0, el=3, target=(0, -.1, 6.3), scale=14.4),
    'sho': dict(az=42, el=12, target=(2.2, 0, 7.6), scale=4.6),
    'head': dict(az=-28, el=4, target=(0, -1.6, 6.9), scale=3.6),
    'chest': dict(az=12, el=6, target=(0, 0, 7.1), scale=5.2),
    'legs': dict(az=24, el=8, target=(0, 0, 2.6), scale=6.4),
    'legr': dict(az=-40, el=8, target=(-.6, 0, 2.6), scale=5.6),
    'back': dict(az=168, el=10, target=(0, .4, 7.2), scale=5.6),
    'under': dict(az=20, el=-28, target=(0, 0, 5.0), scale=7.0),
    'feet': dict(az=30, el=22, target=(.2, -.3, .8), scale=4.6),
    'hand': dict(az=40, el=6, target=(2.65, -.5, 3.4), scale=2.6),
    'arm': dict(az=62, el=6, target=(2.7, 0, 5.0), scale=5.0),
    'tail': dict(az=130, el=14, target=(0, 1.7, 3.2), scale=5.6),
}
for v in view:
    t = time.time()
    tl.camera(**V[v])
    tl.shot(os.path.join(W, f'{out}_{v}.png'), w, h)
    print('SHOT', v, round(time.time() - t, 1), 's', flush=True)
