"""crop.py "<in> <out> x0 y0 x1 y1 [scale]" : cut a region out of a picture (pixels from the top left) and optionally shrink it"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import numpy as np, mkblend as mb
a = sys.argv[sys.argv.index('--') + 1:]
if len(a) == 1:
    a = a[0].split('|') if '|' in a[0] else a[0].split()
im = mb.read_img(a[0])
x0, y0, x1, y1 = (int(v) for v in a[2:6])
c = im[::-1][y0:y1, x0:x1][::-1]
k = float(a[6]) if len(a) > 6 else 1.
if k < 1:
    n = int(round(1 / k))
    h, w = (c.shape[0] // n) * n, (c.shape[1] // n) * n
    c = c[:h, :w].reshape(h // n, n, w // n, n, -1).mean((1, 3))
mb.write_img(a[1], c)
print('CROP', a[1], c.shape)
