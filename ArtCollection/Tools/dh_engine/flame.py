"""flame.py -- : the tongue the exhaust is painted on (a tube with many rings, so that it can swell and pinch) and the ball the painted light is drawn with (it is seen from inside)."""
import bpy, bmesh, math, os
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'FX', 'Exports')
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def write(name, bm, uv, turn=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if turn:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    k = bm.loops.layers.uv.new('UV0')
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            l[k].uv = uv(l.vert.co)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(name, me)
    me.materials.append(bpy.data.materials.get('Engine') or bpy.data.materials.new('Engine'))
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
    print(name, len(me.polygons), 'tris')


bm = bmesh.new()
N, K = 20, 22
xs = [(i / K) ** 1.25 for i in range(K + 1)]
rings = [[bm.verts.new((x, .5 * math.cos(i * math.tau / N), .5 * math.sin(i * math.tau / N))) for i in range(N)] for x in xs]
for a, b in zip(rings, rings[1:]):
    for i in range(N):
        bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
write('SM_DH_EngineFlame', bm, lambda c: (c.x, math.atan2(c.z, c.y) / math.tau + .5))
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.06)
write('SM_DH_EngineWash', bm, lambda c: (0, 0), True)
