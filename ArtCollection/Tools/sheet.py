"""sheet.py : a drawing board inside Blender. Panels, type, rules and swatches laid out in pixels (origin top left), rendered flat."""
import os, bpy, os, math
import numpy as np
from mkblend import hexlin

FONTS = {'head': r'C:\Windows\Fonts\ARIALNB.TTF', 'body': r'C:\Windows\Fonts\ARIALN.TTF', 'mono': r'C:\Windows\Fonts\consola.ttf', 'code': r'C:\Windows\Fonts\OCRAEXT.TTF'}
INK, PAPER, RED, FAINT = '#2B2823', '#E3DBC6', '#8A4033', '#A39A84'


class Sheet:
    def __init__(self, w, h, paper=PAPER):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.w, self.h = w, h
        self.sc = sc = bpy.context.scene
        self.mats, self.fonts, self.z = {}, {}, 0.
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam)
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = max(w, h)
        cam.location = (w / 2, -h / 2, 100)
        cam.data.clip_end = 1000
        sc.camera = cam
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.cycles.samples = 16
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.use_denoising = False
        sc.cycles.max_bounces = 0
        sc.cycles.transparent_max_bounces = 16
        sc.cycles.filter_width = 1.2
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.look = 'None'
        w_ = bpy.data.worlds.new('w')
        w_.use_nodes = True
        w_.node_tree.nodes['Background'].inputs[1].default_value = 0
        sc.world = w_
        self.rect(0, 0, w, h, fill=paper)

    # ---- materials
    def flat(self, color, alpha=1.):
        k = (color, alpha)
        if k not in self.mats:
            m = bpy.data.materials.new('flat')
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new('ShaderNodeOutputMaterial')
            em = nt.nodes.new('ShaderNodeEmission')
            em.inputs[0].default_value = (*hexlin(color), 1)
            if alpha < 1:
                mx, tr = nt.nodes.new('ShaderNodeMixShader'), nt.nodes.new('ShaderNodeBsdfTransparent')
                mx.inputs[0].default_value = alpha
                nt.links.new(tr.outputs[0], mx.inputs[1])
                nt.links.new(em.outputs[0], mx.inputs[2])
                nt.links.new(mx.outputs[0], out.inputs[0])
            else:
                nt.links.new(em.outputs[0], out.inputs[0])
            self.mats[k] = m
        return self.mats[k]

    def _up(self):
        self.z += .01
        return self.z

    def _mesh(self, P, F, mat, uv=None):
        me = bpy.data.meshes.new('m')
        z = self._up()
        me.from_pydata([(x, -y, z) for x, y in P], [], F)
        if uv is not None:
            l = me.uv_layers.new()
            l.data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
        me.materials.append(mat)
        o = bpy.data.objects.new('m', me)
        self.sc.collection.objects.link(o)
        return o

    # ---- elements
    def rect(self, x, y, w, h, fill=None, stroke=None, sw=2, alpha=1.):
        if fill:
            self._mesh([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], [(0, 3, 2, 1)], self.flat(fill, alpha))
        if stroke:
            self.line([(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)], sw, stroke)

    def line(self, pts, width=2, color=INK, dash=None):
        P, F = [], []
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            if L < 1e-6:
                continue
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            nx, ny = -uy * width / 2, ux * width / 2
            segs = [(0, L)] if not dash else [(a, min(a + dash[0], L)) for a in np.arange(0, L, dash[0] + dash[1])]
            for a, b in segs:
                a, b = a - (width / 2 if not dash else 0), b + (width / 2 if not dash else 0)
                i = len(P)
                P += [(x0 + ux * a + nx, y0 + uy * a + ny), (x0 + ux * b + nx, y0 + uy * b + ny), (x0 + ux * b - nx, y0 + uy * b - ny), (x0 + ux * a - nx, y0 + uy * a - ny)]
                F.append((i, i + 3, i + 2, i + 1))
        if P:
            self._mesh(P, F, self.flat(color))

    def dot(self, x, y, r=6, color=INK, ring=None):
        n = 20
        P = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        self._mesh(P, [tuple(range(n - 1, -1, -1))], self.flat(color))
        if ring:
            self.line([(x + ring * math.cos(a), y + ring * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)], 2, color)

    def poly(self, pts, color=INK):
        self._mesh(list(pts), [tuple(range(len(pts) - 1, -1, -1))], self.flat(color))

    def text(self, s, x, y, size=40, font='body', color=INK, align='LEFT', width=None, spacing=1.0, track=1.0):
        """x, y: baseline start of the first line (or the centre/right end for other alignments)"""
        if font not in self.fonts:
            self.fonts[font] = bpy.data.fonts.load(FONTS[font])
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body = s
        cu.font = self.fonts[font]
        cu.size = size
        cu.align_x = align
        cu.space_line = spacing
        cu.space_character = track
        cu.fill_mode = 'FRONT'
        cu.resolution_u = 4
        if width:
            cu.text_boxes[0].width = width
        o = bpy.data.objects.new('t', cu)
        o.location = (x, -y, self._up())
        cu.materials.append(self.flat(color))
        self.sc.collection.objects.link(o)
        return o

    def image(self, path, x, y, w=None, h=None, crop=None, fit=None):
        """places a picture with its alpha; give w or h (the other follows), or fit=(w, h) to fit inside a box centred. returns (x, y, w, h)"""
        im = bpy.data.images.load(path, check_existing=True)
        iw, ih = im.size
        u0, v0, u1, v1 = crop or (0, 0, 1, 1)                 # crop in image fractions, origin top left
        cw, ch = iw * (u1 - u0), ih * (v1 - v0)
        if fit:
            s = min(fit[0] / cw, fit[1] / ch)
            w, h = cw * s, ch * s
            x, y = x + (fit[0] - w) / 2, y + (fit[1] - h) / 2
        elif w is None:
            w = h * cw / ch
        elif h is None:
            h = w * ch / cw
        m = bpy.data.materials.new('img')
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, em, mx, tr, t = (nt.nodes.new(q) for q in ('ShaderNodeOutputMaterial', 'ShaderNodeEmission', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeTexImage'))
        t.image = im
        t.extension = 'CLIP'
        nt.links.new(t.outputs[0], em.inputs[0])
        nt.links.new(t.outputs[1], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        self._mesh([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], [(0, 3, 2, 1)], m, uv=[(u0, 1 - v0), (u0, 1 - v1), (u1, 1 - v1), (u1, 1 - v0)])
        return x, y, w, h

    def swatch(self, x, y, w, h, color, name, note='', size=30):
        self.rect(x, y, w, h, fill=color, stroke=INK, sw=2)
        self.text(name.upper(), x, y + h + size * 1.15, size, 'head')
        self.text(f'{color}  {note}', x, y + h + size * 2.2, size * .78, 'mono', FAINT if False else INK)

    def figure(self, x, y, px_per_m, color=INK, height=1.8):
        """a person standing at x, y (feet) for scale"""
        s = px_per_m * height / 1.8
        P = [(-.10, 0), (-.20, 0), (-.16, -.80), (-.23, -.86), (-.27, -1.42), (-.14, -1.52), (-.07, -1.55), (-.085, -1.62), (-.10, -1.70), (-.06, -1.79), (0, -1.80), (.06, -1.79), (.10, -1.70), (.085, -1.62),
             (.07, -1.55), (.14, -1.52), (.27, -1.42), (.23, -.86), (.16, -.80), (.20, 0), (.10, 0), (.02, -.78), (-.02, -.78)]
        self.poly([(x + px * s, y + py * s) for px, py in P], color)

    def callouts(self, box, anchors, labels, side_gap=40, size=34, color=INK, top=None, bottom=None, split=None, lx=None, note_w=None):
        """box=(x, y, w, h) of the placed picture; anchors {key: (u, v)} in picture fractions (v from the top); labels [(key, title, note)].
        Labels go to the side their point is nearer to and are spread evenly so leaders never cross.
        lx=(left, right): where the two label columns stand (default: side_gap outside the box); note_w: wrap notes to this width"""
        x, y, w, h = box
        pts = [(k, x + anchors[k][0] * w, y + anchors[k][1] * h, t, n) for k, t, n in labels if k in anchors]
        mid = split if split is not None else x + w / 2
        for left in (True, False):
            col = sorted([p for p in pts if (p[1] < mid) == left], key=lambda p: p[2])
            if not col:
                continue
            y0, y1 = (top if top is not None else y + 40), (bottom if bottom is not None else y + h - 40)
            ys = np.linspace(y0, y1, len(col)) if len(col) > 1 else [(y0 + y1) / 2]
            for (k, px, py, t, n), ly in zip(col, ys):
                cx = (lx[0] if left else lx[1]) if lx else (x - side_gap if left else x + w + side_gap)
                ex = cx + (60 if left else -60)
                self.dot(px, py, 7, color, ring=13)
                self.line([(px, py), (ex, ly), (cx, ly)], 2.5, color)
                tx = cx + (-14 if left else 14)
                self.text(t.upper(), tx, ly + size * .34 - (size * .55 if n else 0), size, 'head', color, 'RIGHT' if left else 'LEFT')
                if n:
                    ns = size * .72
                    if note_w and len(n) * ns * .46 > note_w:
                        # wrap by hand so that right-aligned notes stay right-aligned
                        words, lines, cur = n.split(), [], ''
                        for wd in words:
                            if cur and (len(cur) + 1 + len(wd)) * ns * .46 > note_w:
                                lines.append(cur); cur = wd
                            else:
                                cur = (cur + ' ' + wd).strip()
                        lines.append(cur)
                    else:
                        lines = [n]
                    for i, ln in enumerate(lines):
                        self.text(ln, tx, ly + size * .34 + size * .52 + i * ns * 1.15, ns, 'body', color, 'RIGHT' if left else 'LEFT')

    def render(self, path, spp=16):
        self.sc.cycles.samples = spp
        self.sc.render.image_settings.file_format = 'PNG'
        self.sc.render.image_settings.color_mode = 'RGB'
        self.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)


def standard(spec, I, pic, out, palette):
    """the collection's technical sheet. spec: title, sub, code, sil [(shot, caption)], marks [(height or None for the top, label)],
    rows [(label, text)], palette [(name, note)], paint_note, main (shot, labels), rear (shot, labels), breakdown (title, [(shot, caption)]),
    states (title, [(shot, caption)]), strip [(shot, caption)], strip_title. I: the shots' data; pic(key): a shot's file"""
    S = Sheet(5000, 3500)
    S.rect(50, 50, 4900, 3400, stroke=INK, sw=5)
    S.rect(68, 68, 4864, 3364, stroke=INK, sw=1.5)
    S.text(spec['title'], 120, 270, 210 if len(spec['title']) < 11 else 180, 'head', track=1.04)
    S.text(spec['sub'], 124, 352, 56, 'body')
    S.text(spec['code'], 124, 420, 36, 'code', RED)
    S.line([(120, 455), (1250, 455)], 4)
    # ---- silhouettes with a person and heights
    y0 = 520
    for i, (k, cap) in enumerate(spec['sil']):
        x = 110 + i * 590
        bx = S.image(pic(k), x, y0, w=560)
        q = I[k]
        ppm = q['px_per_m'] * bx[2] / q['size'][0]
        gy = bx[1] + q['ground'][1] * bx[3]
        S.line([(bx[0] + 10, gy), (bx[0] + bx[2] - 10, gy)], 2.5)
        if i == 0:
            S.figure(bx[0] + 62, gy, ppm)
            S.text('1.8 m', bx[0] + 30, gy + 38, 26, 'mono')
            for z, lab in spec['marks']:
                z = q['hi'][2] if z is None else z
                yy = gy - z * ppm
                S.line([(bx[0] + 4, yy), (bx[0] + bx[2] + 560, yy)], 1.5, RED, dash=(14, 10))
                S.text(f'{z:.1f} m  {lab}', bx[0] + 8, yy - 10, 26, 'mono', RED)
        S.text(cap, bx[0] + bx[2] / 2, gy + 44, 30, 'head', align='CENTER')
    S.line([(140, y0 + 760), (140 + ppm * 5, y0 + 760)], 6)
    for m in range(6):
        S.line([(140 + ppm * m, y0 + 748), (140 + ppm * m, y0 + 772)], 3)
    S.text('0', 132, y0 + 806, 26, 'mono')
    S.text('5 m', 140 + ppm * 5 - 20, y0 + 806, 26, 'mono')
    # ---- data block
    y = 1440
    S.text('DATA', 120, y, 44, 'head')
    S.line([(120, y + 16), (1250, y + 16)], 2.5)
    y += 70
    for k, v in spec['rows']:
        S.text(k, 120, y, 27, 'head', RED)
        S.text(v, 400, y, 27, 'body', width=850, spacing=1.05)
        y += 36 * (1 + len(v) // 118) + 18
    # ---- palette
    y = 2330
    S.text('PAINT', 120, y, 44, 'head')
    S.line([(120, y + 16), (1250, y + 16)], 2.5)
    for i, (n, note) in enumerate(spec['palette']):
        x, yy = 120 + (i % 4) * 285, y + 50 + (i // 4) * 250
        S.swatch(x, yy, 250, 120, palette[n][0], n, '', 30)
        S.text(note, x, yy + 120 + 96, 22, 'body')
    S.text(spec['paint_note'], 120, y + 590, 26, 'body', width=1130, spacing=1.05)
    # ---- animation set
    if spec.get('clips'):
        y = 3010
        S.text('ANIMATION SET', 120, y, 44, 'head')
        S.line([(120, y + 16), (1250, y + 16)], 2.5)
        L = spec['clips']
        per = (len(L) + 2) // 3
        for i, (nm, fr) in enumerate(L):
            S.text(f'{nm}', 120 + (i // per) * 385, y + 66 + (i % per) * 38, 24, 'mono')
            S.text(f'{fr / 30:.1f} s', 120 + (i // per) * 385 + 300, y + 66 + (i % per) * 38, 24, 'mono', RED, 'RIGHT')
    # ---- main figure with callouts: both label columns stand inside the picture's empty margins
    k, lab = spec['main']
    bx = S.image(pic(k), 1560, 420, h=2300)
    mg = spec.get('main_margin', (.20, .86))
    S.callouts(bx, I[k]['anchors'], lab, size=34, top=bx[1] + 110, bottom=bx[1] + bx[3] - 150, lx=(bx[0] + mg[0] * bx[2], bx[0] + mg[1] * bx[2]), note_w=spec.get('note_w', 360),
               split=bx[0] + spec.get('main_split', .5) * bx[2])
    S.text(spec.get('strip_title', 'GENERAL ARRANGEMENT'), 2435, 2990, 44, 'head', align='CENTER')
    # ---- rear figure
    k, lab = spec['rear']
    rx = S.image(pic(k), 3740, 130, h=1180)
    mg = spec.get('rear_margin', (.07, .80))
    S.callouts(rx, I[k]['anchors'], lab, size=27, top=rx[1] + 110, bottom=rx[1] + rx[3] - 90, lx=(rx[0] + mg[0] * rx[2], rx[0] + mg[1] * rx[2]), note_w=250,
               split=rx[0] + spec.get('rear_split', .5) * rx[2])
    S.text('REAR', rx[0] + rx[2] / 2, rx[1] + rx[3] + 34, 34, 'head', align='CENTER')
    # ---- breakdown
    y = 1500
    t, P = spec['breakdown']
    S.text(t, 3560, y, 44, 'head')
    S.line([(3560, y + 16), (4880, y + 16)], 2.5)
    for i, (k, cap) in enumerate(P):
        b = S.image(pic(k), 3580 + i * 660, y + 40, h=820)
        S.text(cap, b[0] + b[2] / 2, y + 900, 27, 'head', align='CENTER')
    # ---- weapon states
    y = 2470
    t, P = spec['states']
    S.text(t, 3560, y, 44, 'head')
    S.line([(3560, y + 16), (4880, y + 16)], 2.5)
    for i, (k, cap) in enumerate(P):
        b = S.image(pic(k), 3560 + i * 670, y + 30, h=640)
        S.text(cap, b[0] + b[2] / 2, y + 700, 25, 'body', align='CENTER')
    # ---- joints strip under the main figure
    y = 3060
    for i, (k, cap) in enumerate(spec['strip']):
        b = S.image(pic(k), 1400 + i * 345, y, w=320)
        S.rect(b[0], b[1], b[2], b[3], stroke=INK, sw=2)
        S.text(cap, b[0] + 4, y - 12, 24, 'head')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    S.render(out)
    print('SHEET', out)
