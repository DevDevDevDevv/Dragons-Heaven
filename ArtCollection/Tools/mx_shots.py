"""mx_shots.py -- "<prefix> <spp> <scale> [names|all] [outdir]" : photographs a finished .blend, without changing it.
<prefix>_shots.py holds SHOTS = {name: dict(state, cam, size)}:
  state ('rest',) | ('entry', seconds) | ('exit', seconds) | ('pose', {bone: tuple}) , optional third item: extra bones to set on top
  cam   ('o', az, el, x, y, z, height) long lens from outside | ('p', eye, target, lens in mm)
  sheet=[state, state, ...] with cols: several states side by side in one picture
With scale < 1 everything also goes on one contact sheet, <outdir>/_sheet.png"""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Vector
import mkblend as mb, tk_look as tl, mx_mat as mm, mx_anim as ma
a = sys.argv[sys.argv.index('--') + 1:]
pre, spp, k = a[0], int(a[1]), float(a[2])
MD, RG, SH = (importlib.import_module(pre + s) for s in ('_model', '_rig', '_shots'))
NAME, SHORT = MD.NAME, MD.SHORT
names = list(SH.SHOTS) if len(a) < 4 or a[3] == 'all' else a[3].split(',')
out = a[4] if len(a) > 4 else os.path.join(os.path.dirname(W), 'Presentation', 'Mecha', NAME)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(W), 'Mecha', 'Blender', NAME + '.blend'))
sc = bpy.context.scene
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and 'Pilot' not in o.name)
prig = bpy.data.objects[SHORT + '_Pilot_Rig']
pilot = [o for o in bpy.data.objects if o.name.startswith(SHORT + '_Pilot')]
tl.cycles(spp)
print(mm.gpu())
sc.view_settings.exposure = .3
piv = bpy.data.objects['StudioPivot']
back = bpy.data.objects['Backdrop']
key0 = {o.name: o.data.energy for o in bpy.data.objects if o.type == 'LIGHT'}


def state(s):
    kind = s[0]
    for r in (rig, prig):
        for t in r.animation_data.nla_tracks:
            t.mute = kind in ('pose', 'rest')
    for o in pilot:
        o.hide_render = False
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    if kind in ('entry', 'exit'):
        st = 1 if kind == 'entry' else next(q.frame_start for t in rig.animation_data.nla_tracks for q in t.strips if '_Exit' in q.name)
        sc.frame_set(int(round(st + s[1] * ma.FPS)))
    else:
        for o in pilot:
            o.hide_render = True
        q = dict(RG.POSES.get(s[1], {})) if len(s) > 1 and isinstance(s[1], str) else dict(s[1]) if len(s) > 1 else {}
        for b, v in q.items():
            ma.set_pose(rig.pose.bones[b], v)
    if len(s) > 2:
        for b, v in s[2].items():
            ma.set_pose(rig.pose.bones[b], v)
    bpy.context.view_layer.update()


def camera(c):
    if c[0] == 'o':
        return tl.camera(c[1], c[2], c[3:6], c[6])
    eye, to = Vector(c[1]), Vector(c[2])
    d = eye - to
    az = np.degrees(np.arctan2(d.x, -d.y))
    cam = tl.camera(az, 10, to, None, lens=c[3])
    mb.look(cam, eye, to)
    cam.data.lens = c[3]
    cam.data.clip_start = .02
    back.hide_render = d.z < 0
    return cam


def fit(im, h):
    """box-shrink to height h"""
    H, W_ = im.shape[:2]
    w = max(1, round(W_ * h / H))
    y = np.clip(((np.arange(h) + .5) * H / h).astype(int), 0, H - 1)
    x = np.clip(((np.arange(w) + .5) * W_ / w).astype(int), 0, W_ - 1)
    return im[y][:, x]


pics = []
for n in names:
    q = SH.SHOTS[n]
    t0 = time.time()
    w, h = (int(round(v * k / 2)) * 2 for v in q['size'])
    path = os.path.join(out, f'{NAME}_{n}.png') if k >= 1 else os.path.join(out, f'_{n}.png')
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.data.energy = key0[o.name] * q.get('light', 1.) if o.name in key0 else o.data.energy
    lamp = None
    if q.get('lamp'):                                           # a small extra light, for interiors
        p, e, *to = q['lamp']                                   # where, how strong, and (if not at what the camera looks at) aimed where
        lamp = tl.area('lamp', p, to[0] if to else q['cam'][2] if q['cam'][0] == 'p' else q['cam'][3:6], .6, e, (1., .93, .82))
    if 'sheet' in q:
        ims = []
        for i, s in enumerate(q['sheet']):
            state(s)
            c = q['cams'][i] if 'cams' in q else q['cam']
            camera(c)
            tl.shot(path + '.t.png', w, h)
            ims.append(mb.read_img(path + '.t.png'))
        os.remove(path + '.t.png')
        cols = q['cols']
        rows = [np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)]
        mb.write_img(path, np.concatenate(rows[::-1], 0))
    else:
        state(q['state'])
        camera(q['cam'])
        tl.shot(path, w, h)
    if lamp:
        bpy.data.objects.remove(lamp)
    print('SHOT', n, w, h, round(time.time() - t0), 's')
    if k < 1:
        pics.append(fit(mb.read_img(path), 520))
        os.remove(path)
if pics:
    row, rows, x = [], [], 0
    for im in pics:
        if x + im.shape[1] > 2000 and row:
            rows.append(np.concatenate(row, 1))
            row, x = [], 0
        row.append(im)
        x += im.shape[1]
    rows.append(np.concatenate(row, 1))
    W_ = max(r.shape[1] for r in rows)
    rows = [np.concatenate([r, np.zeros((520, W_ - r.shape[1], 4), np.float32) + .2], 1) for r in rows]
    mb.write_img(os.path.join(out, '_sheet.png'), np.concatenate(rows[::-1], 0))
    print('SHEET', os.path.join(out, '_sheet.png'))
