"""hv_paint.py -- <prefix> <workdir> <size> : paint both atlases -> <workdir>/tex"""
import sys, os, time, pickle, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mkpaint import *
from palette import PALETTE, MATS
pre, out, size = sys.argv[sys.argv.index('--') + 1:][:3]
size = int(size)
make, P = importlib.import_module(pre + '_model').make, importlib.import_module(pre + '_paint')
t0 = time.time()
m = make()
lay = pickle.load(open(os.path.join(out, 'layout.pkl'), 'rb'))['layout']
td = os.path.join(out, 'tex')
os.makedirs(td, exist_ok=True)
for k in 'AB':
    c = Canvas(out, k, m, lay, size)
    if c.tags:
        P.markings(c)
        print('missed', sorted(c.missed))
    c.detail(rivets=(k == 'A'), dashes=1.0 if k == 'A' else .4, skip=P.SKIP)
    c.composite(PALETTE, MATS, P.wear)
    n = c.object_normals()
    M = c.mask
    save_png(f'{td}/{k}_base.png', np.rint(fill(c.base, M)).astype(np.uint8))
    save_png(f'{td}/{k}_orm.png', np.rint(fill(c.orm, M)).astype(np.uint8))
    save_png(f'{td}/{k}_objn.png', np.rint((fill(n, M) * .5 + .5).clip(0, 1) * 65535).astype(np.uint16), 2)
    save_png(f'{td}/{k}_emit.png', c.emi)
    del c, n
    print('PAINTED', k, round(time.time() - t0), 's', flush=True)
