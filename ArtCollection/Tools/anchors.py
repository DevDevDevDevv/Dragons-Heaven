"""anchors.py : try other mounting points for a cylinder against the recorded motion of its two parent bones"""
import pickle, sys, numpy as np
K = pickle.load(open('bonemotion.pkl', 'rb'))
def rng(pa, a, pb, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    lo, hi = 9, 0
    for nm, D in K.items():
        (Ra, ta), (Rb, tb) = D[pa], D[pb]
        v = np.linalg.norm((Rb @ b + tb) - (Ra @ a + ta), axis=1) / L
        lo, hi = min(lo, v.min()), max(hi, v.max())
    return L, lo, hi
def spare(L, lo, hi, r, e0=1., e1=1.):
    a0 = r * .95 * e0 * .75; er1 = r * .85 * e1
    need = a0 + r * .3 + (1 - lo) * L + (hi - 1) * L + r * .75
    top = lo * L - er1 * 1.15 - r * .25
    return top - need
if __name__ == '__main__':
    r = .088
    for s, S in ((1, 'L'), (-1, 'R')):
        print(S)
        for name, a, b in (('now', (.47, -.24, 4.70), (.385, -.56, 5.74)), ('low', (.47, -.24, 4.50), (.385, -.56, 5.74)), ('low2', (.50, -.20, 4.40), (.385, -.56, 5.74)), ('high', (.47, -.24, 4.70), (.40, -.62, 6.00)),
                           ('both', (.50, -.22, 4.50), (.40, -.62, 5.95)), ('in', (.30, -.26, 4.60), (.26, -.56, 5.74)), ('in2', (.22, -.28, 4.55), (.20, -.58, 5.80)), ('in3', (.30, -.26, 4.50), (.26, -.60, 5.92))):
            a, b = np.array(a) * (s, 1, 1), np.array(b) * (s, 1, 1)
            L, lo, hi = rng('pelvis', a, 'chest', b)
            print(f'  {name:5s} L {L:.2f} range {lo:.3f}-{hi:.3f} stroke {L * (hi - lo):.2f} m spare at r=.088 {spare(L, lo - .01, hi + .01, .088):+.3f}  r=.075 {spare(L, lo - .01, hi + .01, .075):+.3f}')
