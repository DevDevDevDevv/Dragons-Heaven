"""mkanim - small motion toolkit: channels sampled per frame, machine-like easing, settling and pendulums.

A clip is a dictionary of numpy arrays (one value per frame). Nothing here knows about a particular machine.
"""
import math
import numpy as np
from math import pi


def pchip(x, y, q, loop=False):
    """monotone cubic through (x,y): moves never overshoot unless a settle is added on purpose"""
    x, y, q = (np.asarray(a, float) for a in (x, y, q))
    if len(x) == 1:
        return np.full(q.shape, y[0])
    if loop:
        P = x[-1] - x[0]
        x = np.concatenate([x[-3:-1] - P, x, x[1:3] + P]) if len(x) > 3 else np.concatenate([x[:-1] - P, x, x[1:] + P])
        y = np.concatenate([y[-3:-1], y, y[1:3]]) if len(y) > 3 else np.concatenate([y[:-1], y, y[1:]])
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    q = np.clip(q, x[0], x[-1])
    i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(x) - 2)
    t = (q - x[i]) / h[i]
    a = (1 + 2 * t) * (1 - t) ** 2
    b = t * (1 - t) ** 2
    c = t * t * (3 - 2 * t)
    e = t * t * (t - 1)
    return a * y[i] + b * h[i] * m[i] + c * y[i + 1] + e * h[i] * m[i + 1]


class Clip:
    """n frames at fps; arrays hold n+1 samples so a loop ends on its first pose"""

    def __init__(self, name, n, loop=False, fps=30, **meta):
        self.name, self.n, self.loop, self.fps = name, n, loop, fps
        self.f = np.arange(n + 1, dtype=float)
        self.c = {}
        self.meta = dict(meta)

    def __getitem__(self, k):
        return self.c.get(k, np.zeros(self.n + 1))

    def __setitem__(self, k, v):
        self.c[k] = np.broadcast_to(np.asarray(v, float), (self.n + 1,)).copy()

    def key(self, ch, *keys, lag=0.):
        """keys (frame, value); loops wrap automatically. Adds to whatever the channel holds"""
        x = [k[0] for k in keys]
        y = [k[1] for k in keys]
        q = self.f - lag
        if self.loop:
            if x[-1] != x[0] + self.n:
                x, y = x + [x[0] + self.n], y + [y[0]]
            q = (q - x[0]) % self.n + x[0]
            v = pchip(x, y, q, True)
        else:
            v = pchip(x, y, np.clip(q, x[0], x[-1]))
        for c in ([ch] if isinstance(ch, str) else ch):
            self[c] = self[c] + v
        return v

    def ramp(self, ch, t0, t1, delta, a=2., b=2.):
        """adds delta between t0 and t1. a: how slowly it starts, b: how softly it stops (b=0 ends at full speed)"""
        t = np.clip((self.f - t0) / max(t1 - t0, 1e-6), 0, 1)
        if b <= 0:
            s = t ** a
        elif a <= 0:
            s = 1 - (1 - t) ** b
        else:
            p, q = t ** a, (1 - t) ** b
            s = p / np.maximum(p + q, 1e-12)
        for c in ([ch] if isinstance(ch, str) else ch):
            self[c] = self[c] + delta * s

    def sin(self, ch, amp, cycles=1, phase=0., off=0.):
        for q in ([ch] if isinstance(ch, str) else ch):
            self[q] = self[q] + off + amp * np.sin(2 * pi * (cycles * self.f / self.n + phase))

    def settle(self, ch, t0, amp, hz=1.6, damp=3.2, tail=True):
        """damped ring after an impact at frame t0: hydraulics taking up a load. Decays to nothing"""
        t = (self.f - t0) / self.fps
        v = np.where(t > 0, amp * np.exp(-damp * np.maximum(t, 0)) * np.sin(2 * pi * hz * np.maximum(t, 0)), 0)
        if self.loop:
            for k in range(1, 4):
                t = (self.f - t0 + k * self.n) / self.fps
                v = v + amp * np.exp(-damp * t) * np.sin(2 * pi * hz * t) * (t > 0)
        elif tail:
            e = np.clip((self.n - self.f) / min(8., max(self.n - t0, 1)), 0, 1)
            v = v * e * e * (3 - 2 * e)
        for c in ([ch] if isinstance(ch, str) else ch):
            self[c] = self[c] + v

    def jolt(self, ch, t0, amp, rise=1.5, fall=9.):
        """one-sided kick: quick attack, exponential release"""
        t = self.f - t0
        v = np.where(t > 0, amp * (1 - np.exp(-np.maximum(t, 0) / rise)) * np.exp(-np.maximum(t, 0) / fall) * 1.35, 0)
        if self.loop:
            for k in range(1, 3):
                q = t + k * self.n
                v = v + np.where(q > 0, amp * (1 - np.exp(-q / rise)) * np.exp(-q / fall) * 1.35, 0) * (t <= 0)
        for c in ([ch] if isinstance(ch, str) else ch):
            self[c] = self[c] + v


# ------------------------------------------------------------------ rotations, vectorised
def rx(a):
    a = np.radians(np.asarray(a, float))
    o, z, c, s = np.ones_like(a), np.zeros_like(a), np.cos(a), np.sin(a)
    return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)


def ry(a):
    a = np.radians(np.asarray(a, float))
    o, z, c, s = np.ones_like(a), np.zeros_like(a), np.cos(a), np.sin(a)
    return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)


def rz(a):
    a = np.radians(np.asarray(a, float))
    o, z, c, s = np.ones_like(a), np.zeros_like(a), np.cos(a), np.sin(a)
    return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)


def raxis(ax, a):
    """rotation about a fixed axis by a[n] degrees"""
    a = np.radians(np.asarray(a, float))
    x, y, z = np.asarray(ax, float) / np.linalg.norm(ax)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a)[..., None, None] * K + (1 - np.cos(a))[..., None, None] * (K @ K)


def quat(M):
    """(n,3,3) -> (n,4) wxyz, sign-continuous along n"""
    M = np.asarray(M, float)
    t = M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2]
    q = np.stack([1 + t, 1 + M[..., 0, 0] - M[..., 1, 1] - M[..., 2, 2], 1 - M[..., 0, 0] + M[..., 1, 1] - M[..., 2, 2], 1 - M[..., 0, 0] - M[..., 1, 1] + M[..., 2, 2]], -1)
    k = np.argmax(q, -1)
    a, b, c = M[..., 2, 1] - M[..., 1, 2], M[..., 0, 2] - M[..., 2, 0], M[..., 1, 0] - M[..., 0, 1]
    d, e, f = M[..., 1, 0] + M[..., 0, 1], M[..., 0, 2] + M[..., 2, 0], M[..., 2, 1] + M[..., 1, 2]
    Q = np.stack([np.stack([q[..., 0], a, b, c], -1), np.stack([a, q[..., 1], d, e], -1), np.stack([b, d, q[..., 2], f], -1), np.stack([c, e, f, q[..., 3]], -1)], -2)
    r = np.take_along_axis(Q, k[..., None, None].repeat(4, -1), -2)[..., 0, :]
    r = r / np.linalg.norm(r, axis=-1, keepdims=True)
    if r.ndim == 2 and len(r) > 1:
        s = np.sign(np.sum(r[1:] * r[:-1], 1))
        s[s == 0] = 1
        r[1:] *= np.cumprod(s)[:, None]
        if r[0, 0] < 0:
            r = -r
    return r


def pendulum(acc, fps, hz, damp, gain=1., loop=False, lim=None):
    """angle (deg) of a hanging or sprung part whose root is accelerated: 2nd order response, settled for loops"""
    w = 2 * pi * hz
    dt = 1 / fps / 4
    a = np.asarray(acc, float)
    n = len(a) - 1
    x = v = 0.
    out = np.zeros(n + 1)
    for rep in range(6 if loop else 1):
        for i in range(n):
            out[i] = x
            for k in range(4):
                u = a[i] + (a[i + 1] - a[i]) * k / 4
                f = -w * w * x - 2 * damp * w * v - u * gain
                v += f * dt
                x += v * dt
                if lim and abs(x) > lim:
                    x = math.copysign(lim, x)
                    v *= -.25
        out[n] = x
    if loop:
        out[n] = out[0]
    return out


def accel(P, fps, loop=False):
    """second derivative of positions (n+1,3), lightly smoothed"""
    P = np.asarray(P, float)
    if loop:
        Q = np.concatenate([P[-4:-1] - (P[-1] - P[0]), P, P[1:4] + (P[-1] - P[0])])
    else:
        Q = np.concatenate([P[:1]] * 3 + [P] + [P[-1:]] * 3)
    k = np.array([1, 2, 1.]) / 4
    S = np.stack([np.convolve(Q[:, i], k, 'same') for i in range(Q.shape[1])], 1)
    A = (S[2:] - 2 * S[1:-1] + S[:-2]) * fps * fps
    return A[2:-2]
