"""Bakes per-texel geometry maps from the master: position, normal, occlusion, convexity, cavity and ids."""
import bpy, os, sys, time
import numpy as np


def _join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def prepare(split=True):
    import bmesh
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in obs:
        o.modifiers.clear()
        o.vertex_groups.clear()
        o.parent = None
        o.data.materials.clear()
    o = _join(obs, 'Bake')
    me = o.data
    n = len(me.polygons)
    at, un, vi = (np.empty(n, np.int32) for _ in range(3))
    me.attributes['atlas'].data.foreach_get('value', at)
    me.attributes['uniq'].data.foreach_get('value', un)
    me.attributes['vis'].data.foreach_get('value', vi)
    mats = []
    for k in 'AB':
        mt = bpy.data.materials.new('bake' + k)
        mt.use_nodes = True
        me.materials.append(mt)
        mats.append(mt)
    me.polygons.foreach_set('material_index', at)
    # faces that do not own texture space only cast occlusion
    sel = un == 1
    o2 = o.copy()
    o2.data = me.copy()
    bpy.context.scene.collection.objects.link(o2)
    o2.name = 'Occluder'
    for ob, kill in ((o, ~sel), (o2, sel)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        dead = [bm.faces[i] for i in np.nonzero(kill)[0]]
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        bm.to_mesh(ob.data)
        bm.free()
    print('bake target', len(o.data.polygons), 'faces, occluder', len(o2.data.polygons))
    return o, o2, mats


def graph(mat, build, img):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(em.outputs[0], out.inputs[0])
    build(nt, em.inputs['Color'])
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    nt.nodes.active = t
    t.select = True


def g_position(nt, sock):
    g = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(g.outputs['Position'], sock)


def g_normal(nt, sock):
    g = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(g.outputs['Normal'], sock)


def g_ids(nt, sock):
    c = nt.nodes.new('ShaderNodeCombineXYZ')
    for i, n in enumerate(('paint', 'piece', 'shared')):
        a = nt.nodes.new('ShaderNodeAttribute')
        a.attribute_name = n
        nt.links.new(a.outputs['Fac'], c.inputs[i])
    nt.links.new(c.outputs[0], sock)


def g_occl(samples):
    def f(nt, sock):
        c = nt.nodes.new('ShaderNodeCombineXYZ')
        for i, (dist, inside) in enumerate(((.75, False), (.032, True), (.060, False))):
            a = nt.nodes.new('ShaderNodeAmbientOcclusion')
            a.samples = samples
            a.inside = inside
            a.only_local = False
            a.inputs['Distance'].default_value = dist
            nt.links.new(a.outputs['AO'], c.inputs[i])
        nt.links.new(c.outputs[0], sock)
    return f


def run(out, size=4096, passes=('pos', 'nrm', 'ids', 'occ'), ao=8, spp=4):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = 'Raw'
    o, o2, mats = prepare()
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    G = dict(pos=(g_position, 1), nrm=(g_normal, 1), ids=(g_ids, 1), occ=(g_occl(ao), spp))
    for p in passes:
        t = time.time()
        fn, s = G[p]
        sc.cycles.samples = s
        imgs = []
        for k, m in zip('AB', mats):
            im = bpy.data.images.new(f'{p}_{k}', size, size, alpha=False, float_buffer=True, is_data=True)
            im.generated_color = (-9, -9, -9, 1) if p in ('pos', 'ids') else (0, 0, 0, 1)
            graph(m, fn, im)
            imgs.append(im)
        bpy.ops.object.bake(type='EMIT', margin=0, use_clear=False)
        for k, im in zip('AB', imgs):
            a = np.empty(size * size * 4, np.float32)
            im.pixels.foreach_get(a)
            a = a.reshape(size, size, 4)[..., :3]
            np.save(os.path.join(out, f'bk_{p}_{k}.npy'), a.astype(np.float32 if p in ('pos', 'ids') else np.float16))
            bpy.data.images.remove(im)
        print(f'BAKE {p} {size}px {time.time() - t:.0f}s', flush=True)


if __name__ == '__main__':
    W = os.path.dirname(os.path.abspath(__file__))
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    size = int(a[0]) if a else 4096
    ps = a[1].split(',') if len(a) > 1 else ('pos', 'nrm', 'ids', 'occ')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(W, 'tk_bake.blend'))
    run(W, size, ps)
