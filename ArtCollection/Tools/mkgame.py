"""mkgame.py : turning a built model into a game asset. Triangulated detail levels that keep their shading normals,
tangent-space normal maps baked for each level from the master's object-space map, reduced texture sets, glTF-ready materials."""
import bpy, bmesh, os, time
import numpy as np
import mkblend as mb

KEEP = 'nrm_keep'


def stash_normals(me):
    """remember every corner's shading normal in a plain attribute that survives any change of topology"""
    n = len(me.loops)
    cn = np.empty(n * 3, np.float32)
    me.corner_normals.foreach_get('vector', cn)
    a = me.attributes.get(KEEP) or me.attributes.new(KEEP, 'FLOAT_VECTOR', 'CORNER')
    a.data.foreach_set('vector', cn)


def apply_normals(me):
    a = me.attributes.get(KEEP)
    if a is None:
        return
    cn = np.empty(len(me.loops) * 3, np.float32)
    a.data.foreach_get('vector', cn)
    cn = cn.reshape(-1, 3)
    l = np.linalg.norm(cn, axis=1, keepdims=True)
    me.normals_split_custom_set((cn / np.maximum(l, 1e-9)).tolist())


def face_attr(me, name):
    v = np.empty(len(me.polygons), np.int32)
    me.attributes[name].data.foreach_get('value', v)
    return v


def edit(ob, fn):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    fn(bm)
    bm.to_mesh(ob.data)
    bm.free()
    apply_normals(ob.data)


def triangulate(ob):
    stash_normals(ob.data)
    edit(ob, lambda bm: bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='BEAUTY'))


def delete_faces(ob, kill):
    kill = np.nonzero(kill)[0]
    if not len(kill):
        return

    def f(bm):
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES')
    edit(ob, f)


def join(obs, name):
    bpy.context.view_layer.update()
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs):
        bpy.ops.object.join()
    o = obs[0]
    o.name = o.data.name = name
    apply_normals(o.data)
    return o


def bake_normals(objs, src, out, size, spp=4):
    """tangent-space normal maps for these meshes from object-space maps src={'A': path, 'B': path} -> out={'A': path, 'B': path}.
    Only the faces that own their texture space are baked; every copy that shares it reads the same texels through its own tangents."""
    t0 = time.time()
    sc = bpy.context.scene
    dup = []
    for o in objs:
        d = o.copy()
        d.data = o.data.copy()
        sc.collection.objects.link(d)
        d.modifiers.clear()
        d.parent = None
        dup.append(d)
    b = join(dup, 'NormalBake') if len(dup) > 1 else dup[0]
    delete_faces(b, face_attr(b.data, 'uniq') != 1)
    me = b.data
    at = face_attr(me, 'atlas')
    me.materials.clear()
    imgs = {}
    for k in 'AB':
        mt = bpy.data.materials.new('nbake' + k)
        mt.use_nodes = True
        nt = mt.node_tree
        bs = nt.nodes['Principled BSDF']
        if k in src:
            t = nt.nodes.new('ShaderNodeTexImage')
            t.image = bpy.data.images.load(src[k], check_existing=True)
            t.image.colorspace_settings.name = 'Non-Color'
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nm.space = 'OBJECT'
            nt.links.new(t.outputs[0], nm.inputs['Color'])
            nt.links.new(nm.outputs[0], bs.inputs['Normal'])
        im = bpy.data.images.new(f'nbake_{k}_{size}', size, size, alpha=False, float_buffer=False, is_data=True)
        tg = nt.nodes.new('ShaderNodeTexImage')
        tg.image = im
        for n in nt.nodes:
            n.select = False
        tg.select = True
        nt.nodes.active = tg
        me.materials.append(mt)
        imgs[k] = (im, mt)
    me.polygons.foreach_set('material_index', at)
    me.update()
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = spp
    sc.cycles.use_denoising = False
    hidden = [(o, o.hide_render) for o in sc.objects if o != b]
    for o in sc.objects:
        o.select_set(o == b)
    bpy.context.view_layer.objects.active = b
    bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=max(3, size // 256), use_clear=True)
    for k, (im, mt) in imgs.items():
        im.filepath_raw = out[k]
        im.file_format = 'PNG'
        im.save()
        bpy.data.images.remove(im)
        bpy.data.materials.remove(mt)
    bpy.data.objects.remove(b)
    print(f'NORMALS {size}px for {len(objs)} objects, {time.time() - t0:.0f}s', flush=True)


def _enc(lin):
    return np.where(lin <= .0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - .055)


def reduce(src, dst, size, colour):
    """box-filtered copy at a smaller size; colour maps are averaged in linear light"""
    a = mb.read_img(src)[..., :3]
    f = a.shape[0] // size
    if f <= 1:
        import shutil
        shutil.copyfile(src, dst)
        return
    if colour:
        a = mb.srgb2lin(a)
    a = a.reshape(size, f, size, f, 3).mean((1, 3))
    mb.write_img(dst, (_enc(a) if colour else a).astype(np.float32))


def emissive(base, mask, dst):
    b, e = mb.read_img(base), mb.read_img(mask)
    mb.write_img(dst, _enc(mb.srgb2lin(b[..., :3]) * e[..., :3]).astype(np.float32))


def ao_group():
    g = bpy.data.node_groups.get('glTF Material Output')
    if g is None:
        g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat').default_value = 1.
        g.nodes.new('NodeGroupInput')
    return g


def game_material(name, T, glow=2.2):
    """T: {'BaseColor': path, 'ORM': path, 'Normal': path, 'Emissive': path}; ORM = occlusion, roughness, metal as glTF packs them"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']

    def img(key, data):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(T[key], check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        return t
    c = img('BaseColor', False)
    nt.links.new(c.outputs[0], b.inputs['Base Color'])
    o = img('ORM', True)
    s = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(o.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs['Roughness'])
    nt.links.new(s.outputs[2], b.inputs['Metallic'])
    g = nt.nodes.new('ShaderNodeGroup')
    g.node_tree = ao_group()
    nt.links.new(s.outputs[0], g.inputs['Occlusion'])
    if 'Normal' in T:
        n = img('Normal', True)
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(n.outputs[0], nm.inputs['Color'])
        nt.links.new(nm.outputs[0], b.inputs['Normal'])
    if 'Emissive' in T:
        e = img('Emissive', False)
        nt.links.new(e.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = glow
    b.inputs['Specular IOR Level'].default_value = .35
    m.use_backface_culling = True
    nt.nodes.active = c
    return m


def assign(ob, mats, drop=('paint', 'atlas', 'uniq', 'shared', 'piece', 'vis', 'hidden')):
    me = ob.data
    at = face_attr(me, 'atlas')
    me.materials.clear()
    for mt in mats:
        me.materials.append(mt)
    me.polygons.foreach_set('material_index', at)
    for q in drop:
        if q in me.attributes:
            me.attributes.remove(me.attributes[q])
    me.update()
    apply_normals(me)


def finish_normals(ob):
    """last step before saving: the stash is no longer needed"""
    me = ob.data
    apply_normals(me)
    if KEEP in me.attributes:
        me.attributes.remove(me.attributes[KEEP])
