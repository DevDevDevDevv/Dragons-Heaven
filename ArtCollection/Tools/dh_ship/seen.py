"""seen.py: the ship as put together in the game, seen from any place, without the game. Faces from behind are missing, as in the game.
   seen.py -- <tag> x,y,z:x,y,z[:room+room] [...]     from where to where (ship's metres), and which rooms; without rooms, all within 22 m
Pictures: Saved/Shots/seen_<tag>_<n>.png. What is not there shows magenta: a hole."""
import json
import math
import os
import sys
import bpy
from mathutils import Matrix, Vector
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
EXP = os.path.join(H, 'ArtCollection', 'Environment', 'Ship')
D = os.path.join(H, 'Content', 'DragonsHeaven', 'Data')
A = json.load(open(os.path.join(D, 'airship.json'), encoding='utf-8'))
B = json.load(open(os.path.join(D, 'ship_inside.json'), encoding='utf-8'))
ROOMS = {r['id']: r for r in A['rooms']}
have = {}


def bring(n, at=(0, 0, 0), yaw=0.):
    key = (n, tuple(at), yaw)
    if key in have:
        return
    f = next((q for q in [os.path.join(EXP, q, n + '.fbx') for q in ('Inside', 'Exports', 'Station')] if os.path.exists(q)), None)
    if not f:
        print('NO FILE', n, flush=True)
        return
    old = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f)
    have[key] = 1
    M = Matrix.Translation((at[0], -at[1], at[2])) @ Matrix.Rotation(-math.radians(yaw), 4, 'Z')
    for o in set(bpy.data.objects) - old:
        o.matrix_world = M @ o.matrix_world


def near(b, z0, z1, p, far):
    return b[0] - far < p[0] < b[2] + far and b[1] - far < p[1] < b[3] + far and z0 - 4 < p[2] < z1 + 4


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'BLENDER_WORKBENCH'
    q = s.display.shading
    q.light, q.color_type, q.show_cavity, q.show_backface_culling = 'STUDIO', 'VERTEX', True, True
    q.background_type, q.background_color = 'VIEWPORT', (1, 0, 1)
    s.view_settings.view_transform = 'Standard'
    s.render.film_transparent = False
    w = bpy.data.worlds.new('w'); s.world = w; w.color = (1, 0, 1)
    s.render.resolution_x, s.render.resolution_y = 1180, 500
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = 18, .05, 900
    for n in ('port', 'starboard', 'aft', 'fore'):
        if 'nohull' not in a:
            bring('SM_DH_S_' + n)
    for i, v in enumerate([v for v in a[1:] if v not in ('nohull', 'shut')]):
        v = v.split(':')
        p, t = [[float(e) for e in q.split(',')] for q in v[:2]]
        ids = v[2].split('+') if len(v) > 2 else [r['id'] for r in A['rooms'] if near(r['box'], r['z'], r['z'] + r['h'], p, 14)]
        for n in ids:
            bring('SM_DH_S_' + n)
        for d in B['doors']:
            c = [d['at'][e] / 100 for e in 'xyz']
            if d['passage'] and (d['a'] in ids or d['b'] in ids):
                bring(d['passage'], c, d['yaw'])
                if d['w'] > 350:
                    bring(d['leaf'], c, d['yaw'])                             # the gates are shut until somebody comes
        for e in B['stairs'] + B['ladders'] + B['vents']:
            if set(e['rooms']) & set(ids):
                bring(e['mesh'])
        for l, q in zip(B['lifts'], A['lifts']):
            if set(l['rooms']) & set(ids):
                bring(l['cage']), bring(l['car'], (*q['at'], q['floors'][0]))
                for z in q['floors'][1:]:
                    bring(l['gate'], (q['at'][0], q['at'][1] - q['w'] / 2 - .08, z + .6))
        for w in B['doors']:
            if w['b'] == 'out' and w['a'] in ids and 'shut' in a:
                bring(w['leaf'], [w['at'][e] / 100 for e in 'xyz'], w['yaw'])
        if 'cargo' in ids:
            bring('SM_DH_T_gangway_bridge', (30, -100, 0), 90.)
        p, t = Vector((p[0], -p[1], p[2])), Vector((t[0], -t[1], t[2]))
        cam.location, cam.rotation_euler = p, (t - p).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = os.path.join(H, 'Saved', 'Shots', 'seen_%s_%d.png' % (a[0], i))
        bpy.ops.render.render(write_still=True)
        print('seen', i, len(have), 'pieces', flush=True)
