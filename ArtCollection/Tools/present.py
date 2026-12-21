"""present.py <config module> [only keys, comma] : renders an asset's presentation shots from its finished Blender file.
The config lists the shots; every shot stores where its named points fall in the picture, so sheets can draw leaders to them."""
import sys, os, json, time, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import mkblend as mb, tk_look as tl


def clear_studio():
    for o in list(bpy.data.objects):
        if o.name.split('.')[0] in ('key', 'fill', 'rim', 'Backdrop', 'StudioPivot'):
            bpy.data.objects.remove(o)


def pose(rig, an, f):
    a = bpy.data.actions[an]
    rig.animation_data.use_nla = False
    rig.animation_data.action = a
    rig.animation_data.action_slot = a.slots[0]
    bpy.context.scene.frame_set(f)
    bpy.context.view_layer.update()


def hide_material(mt):
    """see through one material for a shot; returns the undo"""
    nt = mt.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    src = out.inputs[0].links[0].from_socket
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    nt.links.new(tr.outputs[0], out.inputs[0])

    def undo():
        nt.links.new(src, out.inputs[0])
        nt.nodes.remove(tr)
    return undo


def black():
    m = bpy.data.materials.get('Silhouette')
    if m is None:
        m = bpy.data.materials.new('Silhouette')
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, em = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value = (.022, .020, .017, 1)
        nt.links.new(em.outputs[0], out.inputs[0])
    return m


def run(cfg, only=None):
    bpy.ops.wm.open_mainfile(filepath=cfg.BLEND)
    sc = bpy.context.scene
    rig = bpy.data.objects[cfg.RIG]
    meshes = [o for o in sc.objects if o.type == 'MESH' and o.parent == rig and not o.hide_render and o.visible_get()]
    os.makedirs(cfg.WORK, exist_ok=True)
    jp = os.path.join(cfg.WORK, 'shots.json')
    info = json.load(open(jp)) if os.path.exists(jp) else {}
    state = None
    for s in cfg.SHOTS:
        k = s['key']
        if only and k not in only:
            continue
        t = time.time()
        film = s.get('film', False)
        st = (s.get('light', 'hero'), film)
        if st != state:
            clear_studio()
            tl.studio(st[0], ground=not film)
            state = st
        mode = s.get('mode')
        tl.cycles(1 if mode == 'silhouette' else s.get('spp', cfg.SPP))
        sc.render.film_transparent = film
        sc.render.image_settings.color_mode = 'RGBA' if film else 'RGB'
        if 'exposure' in s:
            sc.view_settings.exposure = s['exposure']
        pose(rig, s.get('act', cfg.REST[0]), s.get('frame', cfg.REST[1]))
        cp = dict(s['cam'])
        if 'aim' in s:                                   # look at a bone wherever this pose has put it
            cp['target'] = tuple(rig.matrix_world @ rig.pose.bones[s['aim'][0]].head + Vector(s['aim'][1]))
        cam = tl.camera(**cp)
        w, h = s.get('size', (1500, 1900))
        sc.render.resolution_x, sc.render.resolution_y = w, h
        undo = []
        bpy.context.view_layer.material_override = black() if mode == 'silhouette' else None
        for nm in s.get('hide', ()):
            undo.append(hide_material(bpy.data.materials[nm]))
        tl.shot(os.path.join(cfg.WORK, k + '.png'), w, h)
        for u in undo:
            u()
        bpy.context.view_layer.material_override = None
        # where things are in the picture
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        A = {}
        for name, bone, off in s.get('anchors', cfg.ANCHORS if s.get('all_anchors') else ()):
            pb = rig.pose.bones[bone]
            p = rig.matrix_world @ pb.head + Vector(off)
            v = world_to_camera_view(sc, cam, p)
            A[name] = (round(v.x, 4), round(1 - v.y, 4))
        g0, g1 = world_to_camera_view(sc, cam, Vector((0, 0, 0))), world_to_camera_view(sc, cam, Vector((0, 0, 1)))
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for o in meshes:
            e = o.evaluated_get(dg)
            for c in e.bound_box:
                p = np.array(e.matrix_world @ Vector(c))
                lo, hi = np.minimum(lo, p), np.maximum(hi, p)
        info[k] = dict(size=(w, h), anchors=A, ground=(round(g0.x, 4), round(1 - g0.y, 4)), px_per_m=round(abs(g1.y - g0.y) * h, 2), lo=[round(float(q), 3) for q in lo], hi=[round(float(q), 3) for q in hi])
        json.dump(info, open(jp, 'w'), indent=1)
        print(f'SHOT {k} {w}x{h} {time.time() - t:.0f}s', flush=True)


def montage(paths, out, cols=2, gap=12, back=(.11, .105, .10)):
    ims = [mb.read_img(p)[..., :3] for p in paths]
    h, w = ims[0].shape[:2]
    rows = (len(ims) + cols - 1) // cols
    M = np.empty((rows * h + (rows - 1) * gap, cols * w + (cols - 1) * gap, 3), np.float32)
    M[:] = back
    for i, im in enumerate(ims):
        r, c = rows - 1 - i // cols, i % cols                    # image rows run bottom up
        M[r * (h + gap):r * (h + gap) + h, c * (w + gap):c * (w + gap) + w] = im
    mb.write_img(out, M)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    cfg = importlib.import_module(a[0])
    stage = a[1] if len(a) > 1 else 'all'
    only = set(a[2].split(',')) if len(a) > 2 else None
    if stage in ('all', 'shots'):
        run(cfg, only)
    if stage in ('all', 'finals') or (stage == 'shots' and not only):
        cfg.finals()
    if stage in ('all', 'sheet'):
        cfg.sheet()
