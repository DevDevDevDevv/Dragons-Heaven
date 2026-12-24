"""views.py: what one sees through the windows of the ship, without the game: the finished hull and the finished rooms, backs of faces left out as the game does.
    sh ArtCollection/Tools/dh_wear/run.sh ../dh_ship/views.py "<folder> [room ...]"          a picture for the middle window of each room (every room that has windows)
    ... eye=<x,y,z>:<x,y,z>                                                                        and from anywhere to anywhere, metres of the ship
Forms and vertex colours only, no paint."""
import bpy, json, math, mathutils, os, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
P = json.load(open(ROOT + '/Content/DragonsHeaven/Data/airship.json', encoding='utf-8'))
I = json.load(open(ROOT + '/Content/DragonsHeaven/Data/ship_inside.json', encoding='utf-8'))
a = ' '.join(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]).split()
OUT, ONLY = a[0], [x for x in a[1:] if '=' not in x and ',' not in x]
EYES = [[tuple(float(n) for n in p.split(',')) for p in x[4:].split(':')] for x in a[1:] if x.startswith('eye=')]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
V = lambda x, y, z: mathutils.Vector((x, -y, z))


def fetch(path):
    old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=ROOT + '/ArtCollection/Environment/Ship/' + path)
    new = [o for o in bpy.data.objects if o not in old]
    print('FETCHED', path, [(o.name, tuple(round(v, 1) for v in o.dimensions)) for o in new][:2])
    return new


for n in ('fore', 'aft', 'port', 'starboard'):
    fetch('Exports/SM_DH_S_%s.fbx' % n)
rooms = [r for r in P['rooms'] if r.get('windows') and (not ONLY or r['id'] in ONLY)]
for r in rooms:
    for q in I['rooms']:
        if q['id'] == r['id']: fetch('Inside/%s.fbx' % q['mesh'])
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling, sh.show_object_outline, sh.show_cavity = 'STUDIO', 'VERTEX', True, True, False
sc.world = bpy.data.worlds.new('w'); sc.world.color = (.35, .6, .75)
sh.background_type = 'WORLD'
sc.render.resolution_x, sc.render.resolution_y = 960, 640
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.angle, cam.data.clip_start, cam.data.clip_end = math.radians(75), .1, 5000
for r in rooms:
    w = r['windows'][len(r['windows']) // 2]
    x, y, z = w['at']; f = w['face']
    d = {'x+': (1, 0, 0), 'x-': (-1, 0, 0), 'y+': (0, 1, 0), 'y-': (0, -1, 0), 'z-': (0, 0, -1)}[f]
    for name, off, down in (('near', 1.2, 0.35), ('far', 6.0, 0.05)):
        ez = max(r['z'] + 1.7, min(z + w['h'] * .5, r['z'] + 1.7))
        e = V(x - d[0] * off, y - d[1] * off, (z + off + .5) if d[2] else ez)
        t = V(x + d[0] * 20, y + d[1] * 20, (z - 20) if d[2] else ez - down * 20)
        cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, 'view_%s_%s.png' % (r['id'], name)); bpy.ops.render.render(write_still=True)
for i, (e, t) in enumerate(EYES):
    e, t = V(*e), V(*t); cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, 'view_eye%d.png' % i); bpy.ops.render.render(write_still=True)
print('VIEWS', len(rooms), len(EYES))
