"""pair_bake.py -- [Toss,Fling]
Bakes the pairs of av_grab.py onto the game skeleton, two FBX for each (Characters/Exports/A_Avocet_Pair_<Name>, she; A_Avocet_Paired_<Name>, he),
both in place over their own feet, and writes Content/DragonsHeaven/Data/pairs.json: where the two stand at each sixtieth of a second, in the
frame of whoever it is done to (ahead of him, to his right, cm; degrees), and what happens when. Read by DHPair.cpp."""
import sys, os, json, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy
from mathutils import Matrix
import mkblend as mb
import av_build as AB, av_anim as A, av_grab as G
a = sys.argv[sys.argv.index('--') + 1:]
FPS = 60
ROOT = os.path.join(os.path.dirname(W), 'Characters')
OUT = os.path.join(os.path.dirname(os.path.dirname(W)), 'Content', 'DragonsHeaven', 'Data', 'pairs.json')
mb.reset()
sc = bpy.context.scene
sc.render.fps = FPS
sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
RM = Matrix.Rotation(math.radians(90), 3, 'Z')
arm = AB.armature('Armature', RM, 100.)
arm.animation_data_create()
book = {b['Name']: b for b in json.load(open(OUT))} if os.path.exists(OUT) else {}
for n in a[0].split(',') if a else list(G.DRAWN):
    N = int(round(G.CUT[n] * FPS))
    for i, kind in enumerate(('Pair', 'Paired')):
        name = 'A_Avocet_%s_%s' % (kind, n)
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        last = {}
        for f in range(N + 1):
            A.apply(arm, G.pose(n, i, f / FPS), RM, 100., f, last)
        if hasattr(arm.animation_data, 'action_slot') and act.slots:
            arm.animation_data.action_slot = act.slots[0]
        sc.frame_start, sc.frame_end = 0, N
        for o in bpy.context.selected_objects:
            o.select_set(False)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.fbx(filepath=os.path.join(ROOT, 'Exports', name + '.fbx'), use_selection=True, add_leaf_bones=False, use_armature_deform_only=False, path_mode='STRIP',
                                 apply_unit_scale=True, global_scale=1., object_types={'ARMATURE'}, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                                 bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.)
    r = lambda q: [round(float(v), 2) for v in q]
    hers = [G.root(n, 0, f / FPS) for f in range(N + 1)]
    his = [G.root(n, 1, f / FPS) for f in range(N + 1)]
    marks = {}
    for t, cue in G.CUES[n]:
        k = sum(m.startswith(cue) for m in marks)
        marks[cue + (str(k + 1) if k else '')] = t
    b = dict(Name=n, Length=round(N / FPS, 4), Rate=FPS, Track=[r((100 * (G.GAP[n] + y), 100 * x, 180 - q)) for x, y, q in hers], Marks=marks,
             Let=G.LET[n] if n in G.FALLS else 0, LetSpeed=list(G.SPEED.get(n, (0, 0, 0))), Feet=n not in G.FALLS, After='', Room=G.ROOM[n])
    if any(abs(v) > 1e-4 for q in his for v in q):
        b['His'] = [r((-100 * y, -100 * x, -q)) for x, y, q in his]
    book[n] = b
    print(n, N / FPS, marks, 'she ends', b['Track'][-1], 'he', b.get('His', ['stays'])[-1])
json.dump(list(book.values()), open(OUT, 'w'), separators=(',', ':'))
