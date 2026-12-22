"""contact.py <out.png> <columns> <width of one> <pictures...> : several pictures on one sheet, first one top left"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, mkblend as mb
out, cols, w = sys.argv[1 + sys.argv.index('--'):][:3]
cols, w = int(cols), int(w)
ims = []
for f in sys.argv[sys.argv.index('--') + 4:]:
    a = mb.read_img(f)
    k = max(a.shape[1] // w, 1)                                   # averaged down by whole steps, then picked
    a = a[:a.shape[0] // k * k, :a.shape[1] // k * k]
    a = a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
    h = int(round(a.shape[0] * w / a.shape[1]))
    ims.append(a[(np.arange(h) * a.shape[0] / h).astype(int)][:, (np.arange(w) * a.shape[1] / w).astype(int)])
h = max(a.shape[0] for a in ims)
ims = [np.concatenate([np.ones((h - a.shape[0], w, a.shape[2])), a]) for a in ims]
ims += [np.ones_like(ims[0])] * (-len(ims) % cols)
rows = [np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)]
mb.write_img(out, np.concatenate(rows[::-1], 0).astype(np.float32))
