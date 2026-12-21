"""hv_look.py -- <prefix> <workdir> <out.png> <w> <h> <spp> <az,el,tx,ty,tz,scale[;...]> [lod] : textured studio pictures"""
import sys, os, importlib, pickle, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, tk_look as tl
a = sys.argv[sys.argv.index('--') + 1:]
pre, wd, out, w, h, spp, views = a[:7]
mb.reset()
m = importlib.import_module(pre + '_model').make(a[7] if len(a) > 7 else 'MASTER')
D = pickle.load(open(os.path.join(wd, 'layout.pkl'), 'rb'))
m.chart_k = D['chart_k']
objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'])
td = os.path.join(wd, 'tex')
for k in 'AB':
    for s in ('base', 'orm', 'objn', 'emit'):
        q = os.path.join(td, f'XX_{k}_{s}.png')
        if os.path.exists(q):
            os.remove(q)
        os.link(os.path.join(td, f'{k}_{s}.png'), q)
tl.apply(objs.values(), td, pre='XX')
tl.studio('hero')
tl.cycles(int(spp))
ims = []
for v in views.split(';'):
    az, el, x, y, z, s = map(float, v.split(','))
    tl.camera(az, el, (x, y, z), s)
    tl.shot(out + '.t.png', int(w), int(h))
    ims.append(mb.read_img(out + '.t.png'))
os.remove(out + '.t.png')
mb.write_img(out, np.concatenate(ims[::-1], 0))
