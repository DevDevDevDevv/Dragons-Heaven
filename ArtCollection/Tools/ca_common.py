"""Castellan (Mech 07): the flagship. Joint layout, cylinders, shared surfaces.

A man-shaped command machine, eleven metres to the crown. The helmet is a steel cap with a folded visor and a slit under it, and behind the
slit sit five unequal lenses; the chest is a prow that opens in two: the upper leaf swings up as an awning with a cable winch in it, the lower
one falls forward as a landing. Two cannons stand on slewing rings at the shoulders of the backpack, each with its own shell drum, and lie
down along either side of the helmet to fire. The left shoulder is square and layered with a standing fin, the right one a round dome with
smoke mortars; the left forearm carries a shield, the right one a pair of automatic guns.
1 unit = 1 m, Z up, faces -Y, the machine's left is +X.
"""
from kit import *
from mechkit import Surf, shell as shell_

# ------------------------------------------------------------------ joints (left side)
J = dict(
    pelvis=(0, .15, 5.55), waist=(0, .22, 5.98), chest=(0, .24, 6.52), chest_end=(0, .24, 9.1), neck=(0, -.02, 9.20), head=(0, -.10, 9.62), head_end=(0, -.10, 10.7),
    hip=(.84, .12, 5.38), kne=(1.12, -.20, 3.24), ank=(1.32, .16, 1.00), toe=(1.52, -.80, .30), toe_end=(1.66, -1.50, .20),
    sho=(1.90, .14, 8.50), elb=(2.44, .30, 6.70), wri=(2.60, -.40, 5.06), knu=(2.62, -.52, 4.62),
)
J = {k: v3(*v) for k, v in J.items()}
HIP, KNE, ANK, TOE = J['hip'], J['kne'], J['ank'], J['toe']
SHO, ELB, WRI, KNU = J['sho'], J['elb'], J['wri'], J['knu']
YAW = 10.                                                         # the feet turn out
RY = R('Z', YAW)[:3, :3]
KAX = RY @ X                                                      # knee and ankle axis, outboard
FWD = RY @ -Y                                                     # the way the left foot points


def cl(z):
    """middle line of the left leg at a height"""
    q = [ANK * [1, 1, 0], ANK, KNE, HIP]
    zz = [p[2] for p in q]
    return v3(np.interp(z, zz, [p[0] for p in q]), np.interp(z, zz, [p[1] for p in q]), z)


def lg(x, y, z):
    """a point of the left leg: outboard, aft (- is ahead), height"""
    return cl(z) + RY @ v3(x, y, 0)


# the arm: local frames along each bone. x outboard, y aft
def limb(a, b, x=X):
    d = unit(b - a)
    x_ = unit(np.asarray(x, float) - d * np.dot(x, d))
    y_ = np.cross(d, x_)                                          # d points down, so this looks aft
    if y_[1] < 0:
        y_ = -y_
    return lambda s, x=0., y=0.: a + d * s + x_ * x + y_ * y, d, x_, y_


UA, UD, UX, UYa = limb(SHO, ELB)                                  # UA(distance down, outboard, aft)
FA, FD, FX, FYa = limb(ELB, WRI)
LU, LF = float(np.linalg.norm(ELB - SHO)), float(np.linalg.norm(WRI - ELB))


# ------------------------------------------------------------------ angular plate: a net of points, folded along its lines
class Net(Surf):
    """points [i][j]; between them straight (kind 'l') or smooth ('s') in each direction. i runs along u, j along v"""

    def __init__(self, P, out, ku='l', kv='l'):
        self.G = np.asarray(P, float)
        n, m = self.G.shape[:2]
        w = lambda d: np.concatenate([[0], np.cumsum(np.maximum(d, 1e-4))]) / np.maximum(d, 1e-4).sum()
        self.ku, self.kv = w(np.linalg.norm(np.diff(self.G, axis=0), axis=2).mean(1)), w(np.linalg.norm(np.diff(self.G, axis=1), axis=2).mean(0))
        self.bu = self._basis(self.ku, ku)
        self.bv = self._basis(self.kv, kv)
        self.kinds = ku, kv
        self.sgn = 1.0
        a = np.array([.5])
        if np.dot(self.N(np.array([.5]) + .013, a + .013)[0], np.asarray(out, float)) < 0:
            self.sgn = -1.0

    @staticmethod
    def _basis(t, kind):
        n = len(t)
        if kind == 's' and n > 2:
            return Crv(np.eye(n), t)
        return lambda q, t=t, n=n: np.stack([np.interp(q, t, np.eye(n)[i]) for i in range(n)], -1)

    def P(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        s = u.shape
        return np.einsum('ni,nj,ijk->nk', self.bu(np.clip(u.ravel(), 0, 1)), self.bv(np.clip(v.ravel(), 0, 1)), self.G).reshape(s + (3,))

    def folds(self, w):
        a = [(float(q), w, 0.) for q in self.ku[1:-1]] if self.kinds[0] == 'l' else []
        b = [(float(q), w, 0.) for q in self.kv[1:-1]] if self.kinds[1] == 'l' else []
        return a, b


def plate(P, out, t=.055, mat='ivory', kinds='ll', feats=(), label='', res=.15, fold=.055, su=(), sv=(), bead=None, corner=0., bolts=None, br=.022, **k):
    """folded armour plate from a net of points. Folds are softly broken; only real seams are told to the painter. Returns (geo, surface)"""
    s = P if isinstance(P, Surf) else Net(P, out, *kinds)
    b = s
    while not isinstance(b, Net) and hasattr(b, 'b') and not isinstance(b, Sub):
        b = b.b
    a_, b_ = b.folds(fold) if isinstance(b, Net) else ([], [])
    g = shell_(s, t, res, corner, su=list(su) + a_, sv=list(sv) + b_, feats=list(feats), bead=bead, mat=mat, label=label, **k)
    for q in g.tags:
        q['su'], q['sv'] = list(su), list(sv)
    for u, v in (bolts or ()):
        g.add(bolt(s.frame(u, v, .002), br))
    return g, s


def sym(rows):
    """a row given from the middle outwards becomes a full one, right side first"""
    out = []
    for r in rows:
        r = [np.asarray(p, float) for p in r]
        left = [p * [-1, 1, 1] for p in r[::-1]]
        if abs(r[0][0]) < 1e-6:
            left = left[:-1]
        out.append(left + r)
    return out


CORN = ((.08, .08), (.08, .92), (.92, .08), (.92, .92))


def stay(a, b, w=.05, t=.03, x=X, mat='steel'):
    """bracket between a frame and the plate it carries"""
    return beam(a, b, (w, t), x=x, nu=2, nv=8, cap=.006, mat=mat)


def nearest(S_, p):
    """(u, v) of the point of a surface nearest to p"""
    q = np.linspace(.03, .97, 33)
    U, V = [a.ravel() for a in np.meshgrid(q, q, indexing='ij')]
    k = int(np.argmin(np.linalg.norm(S_.P(U, V) - np.asarray(p, float), axis=1)))
    return float(U[k]), float(V[k])


def stayto(S_, a, b, w=.05, t=.03, x=X, mat='steel', deep=-.052):
    """bracket from a to the inner face of a plate, at the point nearest to b"""
    return stay(a, S_.at(*nearest(S_, b), deep - max(w - .07, 0) * .55), w, t, x, mat)


# ------------------------------------------------------------------ cockpit and its two-leaved door
SEAT = v3(0, -.06, 7.62)                                          # the pilot's hip point
FLOOR = 7.10                                                      # top of the treads
HU = v3(0, -.80, 9.10)                                            # hinge of the upper leaf, under the collar
TIP = v3(0, -1.72, 7.92)                                          # the prow: where the two leaves meet
HL = v3(0, -1.22, 6.98)                                           # hinge of the lower leaf
OPEN_U, OPEN_L = -57., 62.                                        # how far they turn
DW = .50                                                          # half width of the way in
UPD = unit(TIP - HU)                                              # down the upper leaf
UPN = unit(np.cross(X, UPD))                                      # out of it
if UPN[1] > 0:
    UPN = -UPN
LUP = float(np.linalg.norm(TIP - HU))
LOD = unit(TIP - HL)
LON = unit(np.cross(X, LOD))
if LON[1] > 0:
    LON = -LON
LLO = float(np.linalg.norm(TIP - HL))
up_ = lambda s, n=0., x=0.: HU + UPD * s + UPN * n + X * x        # on the upper leaf: down from the hinge, outwards, across
lo_ = lambda s, n=0., x=0.: HL + LOD * s + LON * n + X * x        # on the lower leaf: up from the hinge
LEND = LLO - .16                                                  # the lower leaf stops short of the prow: the stirrup passes there
REEL = up_(LUP + .14, -.08)                                       # where the cable leaves the awning, under its beak
STD = -UPD                                                        # the stirrup lies along the inside of the upper leaf
N_CAB, L_CAB = 13, .62                                            # the cable: so many lengths, each so long
BAR = 1.36                                                        # length of the stirrup bar

# ------------------------------------------------------------------ the cannons
TRUN = v3(1.27, .74, 10.02)                                       # trunnion, left
RING = v3(1.27, .92, 9.30)                                        # slewing ring under it
FOOT = 1.14                                                       # length and breadth of the feet
ELEV = 30.                                                        # carried at this elevation
GA = v3(0, -cos(radians(ELEV)), sin(radians(ELEV)))
GU = v3(0, sin(radians(ELEV)), cos(radians(ELEV)))
gp = lambda z, y=0., x=0.: TRUN + GA * z + GU * y + X * x         # along the bore, up, outboard
GF = lambda z, y=0., x=0.: fr(gp(z, y, x), GU, GA)
MUZ = 4.05
RECOIL = .55

# ------------------------------------------------------------------ hydraulic cylinders
CYL = {}
_c = lambda *a, **k: cyl_def(CYL, *a, **k)
_c('kne', 'thigh_{S}', tuple(lg(0, .36, 4.45)), 'shin_{S}', tuple(lg(0, .44, 2.72)), .105, (.72, 1.20), pin=tuple(KAX), pair=True, port=(1, 0, 0))
_c('ank', 'shin_{S}', tuple(lg(.24, -.24, 2.02)), 'foot_{S}', tuple(lg(.24, -.46, .80)), .070, (.72, 1.26), pin=tuple(KAX), pair=True, port=(1, 0, 0), ribs=2)
_c('anki', 'shin_{S}', tuple(lg(-.24, -.24, 2.02)), 'foot_{S}', tuple(lg(-.24, -.46, .80)), .070, (.72, 1.26), pin=tuple(KAX), pair=True, port=(-1, 0, 0), ribs=2)
_c('ach', 'shin_{S}', tuple(lg(0, .34, 1.98)), 'foot_{S}', tuple(lg(0, .62, .66)), .085, (.78, 1.24), pin=tuple(KAX), pair=True, port=(1, 0, 0), ribs=2)
_c('wst', 'pelvis', (.60, -.06, 5.66), 'chest', (.80, -.26, 6.74), .080, (.80, 1.22), pair=True, port=(1, 0, 0), ribs=2)
_c('bak', 'pelvis', (.46, .62, 5.62), 'chest', (.62, .70, 6.78), .085, (.80, 1.22), pair=True, port=(1, 0, 0), ribs=2)
_c('elb', 'upperarm_{S}', tuple(UA(.72, 0, -.26)), 'forearm_{S}', tuple(FA(.30, 0, -.24)), .070, (.62, 1.08), pin=tuple(UX), pair=True, port=(1, 0, 0), ribs=2)
_c('gun', 'gun_yaw_{S}', (1.27, .46, 9.36), 'gun_{S}', tuple(gp(.62, -.22)), .070, (.69, 1.135), pair=True, port=(1, 0, 0), ribs=2)
_c('upl', 'chest', (.615, -.45, 7.95), 'hatch_up', tuple(up_(.42, -.10, .615)), .038, (.98, 1.47), pair=True, port=(0, 1, 0), ribs=2)
_c('lol', 'chest', (.615, -.40, 7.50), 'hatch_lo', tuple(lo_(.45, -.08, .615)), .036, (.98, 1.42), pair=True, port=(0, 0, -1), ribs=2)

VIEWS = {
    'all': dict(views=[(0, 4), (38, 10), (90, 4), (180, 4), (215, 14), (-38, 10), (-90, 4), (20, 55)], size=(620, 800), target=(0, -.2, 5.9), scale=13.4, cols=4),
    'big': dict(views=[(-32, 6), (148, 10)], size=(1100, 1400), target=(0, -.2, 5.9), scale=13.2, cols=2),
    'hero': dict(views=[(-32, 4)], size=(1400, 1800), target=(0, -.3, 5.9), scale=13.0, cols=1),
    'sil': dict(views=[(0, 3), (-35, 6), (90, 3), (145, 8)], size=(560, 720), target=(0, -.2, 5.9), scale=13.4, cols=4),
    'legs': dict(views=[(0, 4), (40, 10), (90, 4), (180, 4), (-90, 4), (210, 15)], size=(860, 900), target=(0, .0, 2.9), scale=6.6, cols=3),
    'leg': dict(views=[(20, 8), (100, 6), (190, 10), (-40, 10)], size=(860, 900), target=(1.3, .0, 2.2), scale=5.0, cols=2),
    'body': dict(views=[(0, 4), (40, 12), (90, 4), (180, 8), (215, 20), (-50, 12)], size=(860, 860), target=(0, -.1, 7.6), scale=5.4, cols=3),
    'head': dict(views=[(0, 0), (40, 6), (-40, 6), (90, 2), (180, 8), (20, 40)], size=(760, 760), target=(0, -.2, 10.2), scale=2.9, cols=3),
    'armL': dict(views=[(0, 4), (60, 8), (130, 8), (-60, 6)], size=(700, 1000), target=(2.5, 0, 6.9), scale=6.4, cols=4),
    'armR': dict(views=[(0, 4), (-60, 8), (-130, 8), (60, 6)], size=(700, 1000), target=(-2.5, 0, 6.9), scale=6.4, cols=4),
    'hand': dict(views=[(20, 5), (110, 8), (200, 5), (-70, 5)], size=(700, 700), target=(2.6, -.5, 4.7), scale=2.0, cols=4),
    'back': dict(views=[(180, 6), (140, 16), (215, 16), (90, 5)], size=(860, 900), target=(0, 1.3, 8.2), scale=6.8, cols=2),
    'gun': dict(views=[(40, 6), (90, 2), (140, 12), (0, 4)], size=(1000, 760), target=(1.2, -.6, 10.4), scale=5.6, cols=2),
    'skirt': dict(views=[(0, 4), (60, 10), (-60, 10), (180, 6)], size=(860, 800), target=(0, 0, 5.1), scale=3.6, cols=2),
    'cock': dict(views=[(0, 10), (35, 16), (90, 4), (-35, -10)], size=(900, 900), target=(0, -1.2, 8.0), scale=3.8, cols=2),
}
