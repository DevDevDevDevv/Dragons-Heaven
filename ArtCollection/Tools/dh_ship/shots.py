"""shots.py : the scene in the archive with plain figures, to see what every shot of DHShipScene.cpp shows.   run.sh ../dh_ship/shots.py <picture.png>
With "real" before the picture: the finished room, the finished shaft and the two officers themselves (as they were exported, arms hanging)."""
import bpy, json, math, mathutils, os, sys, numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
P = json.load(open(ROOT + '/Content/DragonsHeaven/Data/airship.json', encoding='utf-8'))
out = sys.argv[-1].split()[-1]; REAL = 'real' in ' '.join(sys.argv[-2:]).split()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
V = lambda x, y, z: mathutils.Vector((x, -y, z))                              # the ship's y runs the other way


def mat(n, c):
    m = bpy.data.materials.new(n); m.diffuse_color = (*c, 1); return m


M = {k: mat(k, c) for k, c in dict(wall=(.33, .36, .30), floor=(.45, .28, .16), shelf=(.42, .26, .14), case=(.75, .12, .08), chest=(.5, .4, .25), colonel=(.75, .7, .55), captain=(.25, .4, .7), her=(.1, .45, .5), bar=(.2, .2, .22), ring=(.25, .27, .3), skin=(.8, .55, .4)).items()}


def box(x0, y0, z0, x1, y1, z1, m, yaw=0, o=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), scale=(x1 - x0, y1 - y0, z1 - z0), rotation=(0, 0, -math.radians(yaw)))
    b = bpy.context.object; b.data.materials.append(M[m]); return b


def fetch(path):
    old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=ROOT + '/ArtCollection/' + path); new = [o for o in bpy.data.objects if o not in old]
    for o in new:
        if o.type == 'MESH' and o.data.color_attributes: o.data.color_attributes.active_color_index = 0; o.data.color_attributes.render_color_index = 0
    print('FETCHED', path, [(o.name, o.type, tuple(round(v, 2) for v in o.dimensions), tuple(round(v, 2) for v in o.matrix_world.translation), [c.name for c in o.data.color_attributes] if o.type == 'MESH' else '') for o in new][:4])
    return new


room = next(r for r in P['rooms'] if r['id'] == 'archive')
if REAL:
    I = json.load(open(ROOT + '/Content/DragonsHeaven/Data/ship_inside.json', encoding='utf-8'))
    for m in [q['mesh'] for q in I['rooms'] if 'archive' in (q['id'],)] + [q['mesh'] for q in I['vents'] if q['id'] == 'v.archive']: fetch('Environment/Ship/Inside/' + m + '.fbx')
    box_ = box; box = lambda *a, **k: None
O = room['outline']
for (a, b), (c, d) in zip(O, O[1:] + O[:1]):
    n = max(1, int(math.dist((a, b), (c, d)) / .25))
    for i in range(n):
        x, y = a + (c - a) * (i + .5) / n, b + (d - b) * (i + .5) / n
        if x > -22.1 and abs(y) < 1: continue                                # the door
        if y > 13.9 and abs(x + 36) < .5:                                    # the opening of the shaft
            box(x - .13, y, 39.3, x + .13, y + .2, 45, 'wall'); continue
        L = math.dist((a, b), (c, d)) / n
        box(x - L / 2 - .01, y - .1, 38, x + L / 2 + .01, y + .1, 45, 'wall', math.degrees(math.atan2(d - b, c - a)))
box(-42, -14, 37.8, -14, 14, 38, 'floor')
box(-36.6, 14.1, 37.9, -35.4, 17, 38.2, 'bar'); box(-46, 16.3, 38, -26, 16.5, 39.3, 'bar'); box(-46, 14.15, 39.25, -26, 16.5, 39.3, 'bar'); box(-46, 14.2, 38.2, -26, 16.4, 38.25, 'bar')
for i in range(5): box(-36.45, 14.02, 38.3 + i * .19, -35.55, 14.05, 38.34 + i * .19, 'bar')
for q in room['levels'][0]['boxes']: box(q[0], q[1], 41.2, q[2], q[3], 41.4, 'ring')
for t, r, x, y, z, yaw, w, d, h in (p[:9] for p in P['props'] if p[1] == 'archive'):
    if t == 'plans_case':
        box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, 'case')
    else:
        b = box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, 'shelf' if 'shelf' in t or t == 'files' else 'chest', yaw)
        if b: b.data.materials[0] = M['shelf' if 'shelf' in t or t == 'files' else 'chest']


if REAL: box = box_


def man(m):
    e = bpy.data.objects.new(m, None); sc.collection.objects.link(e)
    if REAL:
        for o in fetch('Characters/Exports/SK_Imp%s_LOD1.fbx' % m.capitalize()):
            if not o.parent: o.parent = e
        return e
    for (x, y, z), s, k in (((0, 0, .45), (.24, .34, .9), m), ((0, 0, 1.15), (.28, .48, .62), m), ((0, 0, 1.62), (.2, .18, .25), 'skin'), ((.02, 0, 1.76), (.3, .26, .08), m), ((.13, 0, 1.6), (.06, .05, .06), 'skin')):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z), scale=s); b = bpy.context.object; b.data.materials.append(M[k]); b.parent = e
    return e


COL, CAP = man('colonel'), man('captain')
bpy.ops.mesh.primitive_uv_sphere_add(radius=.13, location=V(-36, 15.45, 38.78)); bpy.context.object.data.materials.append(M['skin'])
box(-37.6, 15.35, 38.3, -36.15, 15.75, 38.65, 'her')


def put(e, x, y, yaw): e.location = V(x, y, 38); e.rotation_euler = (0, 0, -math.radians(yaw))


MEN = {'Steps': [[-21, -0.4, 180], [-21, 0.6, 180]],
       'Enter': [[-26.5, -1.2, 180], [-26.6, 1.2, 180]],
       'Look': [[-30.2, -1.5, 165], [-30.5, 0.9, 180]],
       'Case': [[-30.2, -1.5, 165], [-30.75, 0.45, 190]],
       'Empty': [[-30.2, -1.5, 165], [-30.75, 0.45, 190]],
       'Captain': [[-30.2, -1.5, 165], [-30.75, 0.45, 214]],
       'Turn': [[-30.6, -1.7, 112], [-30.75, 0.45, 214]],
       'Eyes': [[-30.6, -1.7, 112], [-30.75, 0.45, 214]],
       'Wide': [[-30.6, -1.7, 112], [-30.75, 0.45, 262]],
       'Colonel': [[-30.6, -1.7, 78], [-30.75, 0.45, 262]],
       'Leave': [[-26, -0.6, 0], [-26, 0.9, 0]]}                                      # colonel, captain: x, y, yaw
D = json.load(open(ROOT + '/Content/DragonsHeaven/Data/ship_scene.json', encoding='utf-8'))['shots']
SHOTS = [(k, *MEN[k], q['from'][0], q['at'][0], q['from'][1], q['at'][1], q['fov']) for k, q in D.items()]
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.clip_start = .02
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'VERTEX' if REAL else 'MATERIAL'; sh.show_shadows = True; sh.show_cavity = True; sh.show_object_outline = True
sc.render.resolution_x, sc.render.resolution_y = 480, 270
rows = []
for n, p, q, a0, t0, a1, t1, fov in SHOTS:
    put(COL, *p); put(CAP, *q); two = []
    for o, t in ((a0, t0), (a1, t1)):
        co.location = V(*o); co.rotation_euler = (V(*t) - co.location).to_track_quat('-Z', 'Y').to_euler(); c.angle = math.radians(fov)
        sc.render.filepath = out + '.tmp.png'; bpy.ops.render.render(write_still=True)
        i = bpy.data.images.load(out + '.tmp.png'); z = np.empty(len(i.pixels), 'f'); i.pixels.foreach_get(z); two.append(z.reshape(270, 480, 4)); bpy.data.images.remove(i)
    rows.append(np.concatenate(two, 1))
if len(rows) % 2: rows.append(np.ones_like(rows[0]))
sheet = np.concatenate([np.concatenate(rows[i:i + 2], 1) for i in range(0, len(rows), 2)][::-1], 0)
i = bpy.data.images.new('s', sheet.shape[1], sheet.shape[0]); i.pixels.foreach_set(sheet.ravel()); i.filepath_raw = out; i.file_format = 'PNG'; i.save()
os.remove(out + '.tmp.png'); print('SHOTS', out)
