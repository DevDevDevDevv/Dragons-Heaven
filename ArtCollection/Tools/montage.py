"""montage.py out.png cols img1 img2 ... (run with blender --python) tiles images of equal size"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, mkblend as mb
a = sys.argv[sys.argv.index('--') + 1:]
out, cols, fs = a[0], int(a[1]), a[2:]
im = [mb.read_img(os.path.join(W, f)) for f in fs]
h, w = im[0].shape[:2]
rows = -(-len(im) // cols)
o = np.zeros((rows * h, cols * w, 4), np.float32); o[..., 3] = 1
for i, m in enumerate(im):
    r, c = rows - 1 - i // cols, i % cols
    o[r * h:(r + 1) * h, c * w:(c + 1) * w] = m[:h, :w]
mb.write_img(os.path.join(W, out), o)
print('montage', o.shape)
