"""map_edge.py: gives the finished city map its faded edge, without drawing it again"""
import ast, os, sys, struct, zlib
import numpy as np
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import plan_map as M
import math
keep = [n for n in ast.parse(open(os.path.join(W, 'plan.py')).read()).body if isinstance(n, ast.FunctionDef) and n.name == 'inside' or isinstance(n, ast.Assign) and (31 < n.lineno < 36 or 'RW' in ast.unparse(n.targets[0]).strip('()').split(', '))]
exec(compile(ast.Module(keep, []), 'plan', 'exec'))
f = os.path.join(os.path.dirname(os.path.dirname(W)), 'Environment', 'City', 'Textures', 'T_DH_MapCity.png')
d = open(f, 'rb').read()
w, h, b, c = struct.unpack('>IIBB', d[16:26])
i, z = 8, b''
while i < len(d):
    n = struct.unpack('>I', d[i:i + 4])[0]
    z += d[i + 8:i + 8 + n] if d[i + 4:i + 8] == b'IDAT' else b''
    i += n + 12
ch = 3 if c == 2 else 4
A = np.frombuffer(zlib.decompress(z), np.uint8).reshape(h, 1 + w * ch)
assert not A[:, 0].any()
A = A[:, 1:].reshape(h, w, ch)[..., :3]
x = (np.arange(w) + .5) / w * 1120 - 560
X, Y = np.meshgrid(x, x)
M.png(f, np.dstack([A, M.faded(inside(X, Y))]))
print('EDGE', w, h, ch)
