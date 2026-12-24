"""wr_look.py -- <out.png> <outfit;outfit;...> [pose@t,az,el/...] [scale,z]   outfits in plain colours on her, side by side
outfit: names joined by +; her first clothes by their region (Jacket, Legs, Boot ...), or first, for all of them"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
import json, wr_split, wr_wear as W, wr_mesh as M, mkblend as mb, tk_look as tl, av_anim, ck, av_cover, av_rest, av_sneak
a = sys.argv[sys.argv.index('--') + 1:]
_b = os.path.join(HERE, '_book.json')
BOOK = json.load(open(_b if os.path.exists(_b) else os.path.join(TOOLS, '..', '..', 'Content', 'DragonsHeaven', 'Data', 'clothing.json'), encoding='utf8'))
GAR = {g['id']: g for g in BOOK['garments']}
COL = dict(main='#A9744F', second='#D9CBA6', trim='#7F3B33', skin='#E2AE8B', leather='#6B4430', strap='#52341F', metal='#8A8578', bronze='#9A7A42', steel='#8C877C', frame='#5F5B55', sole='#2E2622', cord='#D8CBA8',
           horn='#4A3A2C', rubber='#2B2927', lamp='#F2A53A', glass='#B4702A', lining='#35302C', hair='#35606A')
rig, obs = open_her()
names = wr_split.split(obs[:1])
o = obs[0]
sc = bpy.context.scene
PAINT = 'paint' in a[4:]
mb.workbench('TEXTURE' if PAINT else 'MATERIAL', cavity=not PAINT)
for c in o.users_collection:
    c.hide_viewport = c.hide_render = True
views = [v.split(',') for v in (a[2] if len(a) > 2 else 'Idle@0,-28,5/Idle@0,150,6').split('/')]
s, z = map(float, (a[3] if len(a) > 3 else '1.95,.88').split(','))
rows = []
for spec in a[1].split(';'):
    tint = {q.split(':')[0]: int((q.split(':') + ['0'])[1]) for q in spec.split('+')}
    on = list(tint)
    mine = [g for g in on]
    shown = M.resolve(on, GAR)
    made = []
    q = M.pick(o, [n for n in names if M.last(n) in shown['SK'] or n[10:] in ('Skin', 'Hair', 'Eyes') and n[10:] not in shown['off']])
    made.append(q)
    for g, regs in shown['on'].items():
        P = [p for p in W.build(g) if p.region in regs]
        if P:
            m = M.plain(P, g, COL) if not PAINT else M.painted(P, g, GAR[g]['tints'][tint[g]] if g in tint else None)
            wr_rig = m.modifiers.new('Armature', 'ARMATURE')
            wr_rig.object = rig
            made.append(m)
        if g in W.WEAR and any(hasattr(p, 'hair') for p in P):
            h = M.pressed(o, P[0].hair)
            made.append(h)
    row = []
    for pose, az, el in views:
        av_anim.still(rig, q, pose)
        tl.camera(float(az), float(el), (0, .02, z), s)
        tl.shot(a[0] + '.t.png', int(400 * min(1.3, max(.55 / s * 1.95, .9))), 760)
        row.append(mb.read_img(a[0] + '.t.png'))
    rows.append(np.concatenate(row, 1))
    for m in made:
        bpy.data.objects.remove(m)
    print('OUTFIT', spec, shown['on'].keys(), 'parts of her own', sorted(shown['SK']), flush=True)
os.remove(a[0] + '.t.png')
n = int(np.ceil(len(rows) / (1 if len(rows) < 3 else 2)))
if len(rows) > 2:
    rows += [np.zeros_like(rows[0])] * (2 * n - len(rows))
    im = np.concatenate([np.concatenate(rows[n:], 1), np.concatenate(rows[:n], 1)], 0)
else:
    im = np.concatenate(rows, 1)
mb.write_img(a[0], im)
