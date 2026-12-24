# Pictures of the decks and of the station, plain PNG without any library. Run by plan_check.py.
def png(path, w, h, px):
    raw = b''.join(b'\0' + bytes(px[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(raw, 6)) + c(b'IEND', b''))


class Sheet:
    def __init__(self, x0, y0, nx, ny, k):
        self.x0, self.y0, self.w, self.h, self.k = x0, y0, nx * k, ny * k, k / CELL
        self.px = bytearray(b'\x28\x2c\x30' * (self.w * self.h))

    def dot(self, x, y, c, r=0.6):
        i, j, n = int((x - self.x0) * self.k), int((y - self.y0) * self.k), max(int(r * self.k), 0)
        for b in range(max(j - n, 0), min(j + n, self.h - 1) + 1):
            for a in range(max(i - n, 0), min(i + n, self.w - 1) + 1):
                self.px[(b * self.w + a) * 3:(b * self.w + a) * 3 + 3] = bytes(c)

    def line(self, p, q, c, r=0.0):
        n = max(int(math.dist(p[:2], q[:2]) * self.k), 1)
        for i in range(n + 1):
            self.dot(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, c, r)

    def ground(self, g, nx, ny, c):
        k = int(self.k * CELL)
        for j in range(ny):
            for i in range(nx):
                if g[j * nx + i]:
                    for b in range(k):
                        o = ((j * k + b) * self.w + i * k) * 3
                        self.px[o:o + k * 3] = bytes(c) * k


COL = dict(Guard=(230, 70, 60), Look=(240, 150, 60), Work=(90, 200, 230), Sleep=(120, 120, 230), Eat=(230, 220, 110), Sit=(230, 220, 110), Talk=(240, 240, 240), Order=(230, 90, 220))


def picture(folder):
    for n, z in enumerate(FLOORS):
        s = Sheet(X0, Y0, NX, NY, 2)
        s.ground(grid[z], NX, NY, (96, 104, 100))
        for p in props:
            if abs(p[4] - z) < 0.1:
                pass
        for m in crew:
            for a in m['tour']:
                w = [places[a['place']]['at']] + a.get('way', [])
                for p, q in zip(w, w[1:]):
                    if p[2] == z and q[2] == z:
                        s.line(p, q, (60, 140, 90))
        for v in vents:
            if abs(v['points'][0][2] - z - 0.65) < 0.1:
                for a, b in v['lines']:
                    s.line(v['points'][a], v['points'][b], (255, 210, 60), 0.4)
        for c in chests:
            if c['at'][2] == z:
                s.dot(c['at'][0], c['at'][1], (255, 200, 40), 0.7)
        for l in ladders:
            if z in l['z']:
                s.dot(l['at'][0], l['at'][1], (60, 255, 120), 0.8)
        for p in places.values():
            if p['at'][2] == z:
                s.dot(p['at'][0], p['at'][1], COL.get(p['duty'], (160, 230, 160)), 0.5)
        png(os.path.join(folder, 'deck_%d.png' % (n + 1)), s.w, s.h, s.px)
    s = Sheet(SX0, SY0, SNX, SNY, 1)
    s.ground(sgrid, SNX, SNY, (120, 108, 88))
    for a, b, c, d in ((-34, -130, 34, 120), (-95, -110, -29, 70), (29, -110, 95, 70)):
        for p, q in (((a, b), (c, b)), ((c, b), (c, d)), ((c, d), (a, d)), ((a, d), (a, b))):
            s.line(p, q, (70, 150, 170), 0.5)
    for m in S['crew']:
        for a in m['tour']:
            w = [S['places'][a['place']]['at']] + a.get('way', [])
            for p, q in zip(w, w[1:]):
                s.line(p, q, (60, 140, 90))
    for r in S['routes']:
        for p, q in zip(r['walk'], r['walk'][1:]):
            s.line(p, q, (255, 90, 200), 0.5)
    for p in S['places'].values():
        s.dot(p['at'][0], p['at'][1], COL.get(p['duty'], (160, 230, 160)), 1.0)
    for x, y, _ in S['yards']:
        s.dot(x, y, (200, 40, 40), 3)
    png(os.path.join(folder, 'station.png'), s.w, s.h, s.px)
