import numpy as np, math
from tk_lower import HIP, KNE, ANK, TH, SH, SF, TF, HAM0, HAM1
from tk_common import STROKE
def rx(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
print('TH', np.round(TH,2), 'SH', np.round(SH,2), 'thigh', round(np.linalg.norm(KNE-HIP),2), 'shin', round(np.linalg.norm(ANK-KNE),2), 'L', round(np.linalg.norm(HAM1-HAM0),3))
def ratios(h0, h1, sign):
    L = np.linalg.norm(h1-h0)
    return L, [round(np.linalg.norm(KNE + rx(sign*a) @ (h1-KNE) - h0)/L, 3) for a in (-6, 0, 30, 60, 75, 86, 92)]
for sg in (1, -1):
    print('sign', sg, ratios(HAM0, HAM1, sg))
sg = 1 if ratios(HAM0, HAM1, 1)[1][-1] < 1 else -1
r, a0k, erk = .082, .95*.75, .85
def fits(L, k0, k1):
    a0 = r*.95*.75; er1 = r*.85
    need = a0 + r*.3 + (1-k0)*L + (k1-1)*L + r*.75
    top = k0*L - er1*1.15 - r*.25
    return round(top-need, 3)
for name, h0, h1 in (('now', HAM0, HAM1), ('A', HAM0, KNE + SH*.26 - SF*.30), ('B', HAM0, KNE + SH*.20 - SF*.28), ('C', HIP + TH*.30 - TF*.34, KNE + SH*.24 - SF*.30), ('D', HIP + TH*.24 - TF*.34, KNE + SH*.20 - SF*.30), ('E', HIP + TH*.20 - TF*.36, KNE + SH*.16 - SF*.32)):
    L, R = ratios(h0, h1, sg)
    print(name, 'L', round(L,3), R, 'spare', fits(L, min(R)-.01, max(R)+.01), 'h1', np.round(h1,3))
