"""mx_paint.py -- <prefix> <workdir> <size> : paints both atlases of a crewed mech -> <workdir>/tex
Also holds camo(): brushed blotches laid over the base coat before any marking goes on."""
import sys, os, time, pickle, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
from mkpaint import *
from palette import PALETTE, MATS
RED, INK, WHT, BLU, OCH = '#8B4034', '#37322E', '#D8CFB9', '#51657A', '#A57F41'


def camo(c, color, on=('ivory',), f=.9, thr=.10, soft=.05, alpha=.85, seed=0, squash=(1., 1., 1.), rag=.30, where=None, chunk=1 << 20):
    """mottling: a field of noise over the machine's own space, cut at thr, with ragged brush edges. on = which base coats it covers"""
    ids = [MATS.index(k) for k in on]
    pos = np.load(os.path.join(c.src, f'bk_pos_{c.key}.npy'), mmap_mode='r').reshape(-1, 3)
    flat = np.nonzero((np.isin(c.paint, ids) & c.mask).ravel())[0]
    D, A = c.dec.reshape(-1, 3), c.deca.reshape(-1)
    col = hexs(color) * 255
    sq = np.asarray(squash, F32)
    n = 0
    for s in range(0, len(flat), chunk):
        ix = flat[s:s + chunk]
        P = pos[ix].astype(F32)
        q = fbm(P * sq, f, 3, 60 + seed) + rag * .22 * fbm(P, f * 6., 3, 70 + seed)
        a = sst(thr - soft, thr + soft, q) * alpha
        if where is not None:
            a = a * where(P)
        k = a > .01
        ix, a = ix[k], a[k]
        o = A[ix].astype(F32) / 255
        na = a + o * (1 - a)
        D[ix] = ((col[None] * a[:, None] + D[ix].astype(F32) * (o * (1 - a))[:, None]) / np.maximum(na, 1e-4)[:, None]).astype(np.uint8)
        A[ix] = (na * 255).astype(np.uint8)
        n += len(ix)
    print(f'CAMO {c.key} {color}: {n / max(len(flat), 1):.2f} of {on}')


def main():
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
        if hasattr(P, 'coat'):
            P.coat(c)
        if c.tags:
            P.markings(c)
            print('missed', sorted(c.missed))
        c.detail(rivets=(k == 'A'), dashes=1.0 if k == 'A' else .4, skip=P.SKIP)
        c.composite(getattr(P, 'PALETTE', PALETTE), MATS, P.wear, look=getattr(P, 'LOOK', None))
        n = c.object_normals()
        M = c.mask
        save_png(f'{td}/{k}_base.png', np.rint(fill(c.base, M)).astype(np.uint8))
        save_png(f'{td}/{k}_orm.png', np.rint(fill(c.orm, M)).astype(np.uint8))
        save_png(f'{td}/{k}_objn.png', np.rint((fill(n, M) * .5 + .5).clip(0, 1) * 65535).astype(np.uint16), 2)
        save_png(f'{td}/{k}_emit.png', c.emi)
        del c, n
        print('PAINTED', k, round(time.time() - t0), 's', flush=True)


if __name__ == '__main__':
    main()
