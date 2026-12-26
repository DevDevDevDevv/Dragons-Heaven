"""see.py -- <out folder> <machine|all> <bare|old|new> [views]: the game mesh of a machine with its engine parts hung on, looked at from behind.
bare: without the parts. lod1: the far versions. old: the FBX files as they lie in FX/Exports. new: straight from parts.py, nothing is written.
run.ps1 dh_engine/see.py "C:/out Castellan new far,near"   A picture for the desk only: light and glow in the game are Agent 6's."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); sys.path[:0] = [W, HERE]
import bpy, numpy as np
from mathutils import Matrix, Vector
import place
ART = os.path.dirname(W)
a = sys.argv[sys.argv.index('--') + 1:]
OUT, WHO, HOWS = a[0], a[1], a[2].split(',')
VIEWS = a[3].split(',') if len(a) > 3 else None


def small(f):
    """a texture for the desk: a copy of 1024 points, made once, kept in the temp folder"""
    d = os.path.join(os.environ.get('TEMP', '.'), 'dh_engine_tex')
    os.makedirs(d, exist_ok=True)
    s = os.path.join(d, os.path.basename(f))
    if not os.path.exists(s) or os.path.getmtime(s) < os.path.getmtime(f):
        i = bpy.data.images.load(f)
        i.scale(1024, 1024)
        i.filepath_raw, i.file_format = s, 'PNG'
        i.save()
        bpy.data.images.remove(i)
    return s


def textured(mat, base):
    mat.use_nodes = True
    for n in [n for n in mat.node_tree.nodes if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]:
        mat.node_tree.nodes.remove(n)
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Emission Strength'].default_value = 0.                      # the vehicles' lamps have a map of their own; without it all would be white
    for kind, slot in (('BaseColor', 'Base Color'), ('ORM', None)):
        f = f'{base}_{kind}.png'
        if not os.path.exists(f):
            continue
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(small(f), check_existing=True)
        if slot:
            nt.links.new(t.outputs['Color'], b.inputs[slot])
        else:
            t.image.colorspace_settings.name = 'Non-Color'
            s = nt.nodes.new('ShaderNodeSeparateColor')
            nt.links.new(t.outputs['Color'], s.inputs[0])
            nt.links.new(s.outputs[1], b.inputs['Roughness'])
            nt.links.new(s.outputs[2], b.inputs['Metallic'])


def engine_material():
    """rgb = paint, alpha = what it is"""
    m = bpy.data.materials.get('Engine') or bpy.data.materials.new('Engine')
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    c = nt.nodes.new('ShaderNodeVertexColor'); c.layer_name = 'Col'
    nt.links.new(c.outputs['Color'], b.inputs['Base Color'])

    def band(lo, hi):
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = lo
        l = nt.nodes.new('ShaderNodeMath'); l.operation = 'LESS_THAN'; l.inputs[1].default_value = hi
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'
        nt.links.new(c.outputs['Alpha'], g.inputs[0]); nt.links.new(c.outputs['Alpha'], l.inputs[0])
        nt.links.new(g.outputs[0], k.inputs[0]); nt.links.new(l.outputs[0], k.inputs[1])
        return k.outputs[0]
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    last = b.outputs[0]
    for lo, hi, col, st in ((.05, .15, (1., .55, .18), 5.), (.15, .25, (1., .40, .10), 3.), (.25, .35, (1., .22, .04), 1.6)):
        e = nt.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value, e.inputs[1].default_value = (*col, 1), st
        x = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(band(lo, hi), x.inputs[0]); nt.links.new(last, x.inputs[1]); nt.links.new(e.outputs[0], x.inputs[2])
        last = x.outputs[0]
    nt.links.new(last, out.inputs[0])
    nt.links.new(band(.75, .85), b.inputs['Metallic'])
    b.inputs['Roughness'].default_value = .5
    return m


def load(fbx, colours='SRGB'):
    n = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, colors_type=colours)
    return [o for o in bpy.data.objects if o not in n]


def look(cam, at, frm):
    cam.location = frm
    cam.rotation_euler = (Vector(at) - Vector(frm)).to_track_quat('-Z', 'Y').to_euler()


for who in (list(place.MACHINES) if WHO == 'all' else WHO.split(',')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    q = place.MACHINES[who]
    obs = load(os.path.join(ART, *q['fbx'].split('/')))
    for f in q.get('more', []):
        obs += load(os.path.join(ART, *f.split('/')))
    me = next(o for o in obs if o.type == 'MESH')
    P = np.array([me.matrix_world @ v.co for v in me.data.vertices])
    k = 1. if P[:, 2].max() - P[:, 2].min() < (150 if who == 'Airship' else 50) else .01          # everything in metres
    if k != 1.:
        for o in obs:
            if o.parent is None:
                o.scale *= k
        bpy.context.view_layer.update()
        P = P * k
    for s in me.material_slots:
        part = next((x for x in q['tex'] if s.name.split('.')[0].endswith(x)), None)
        if part:
            textured(s.material, os.path.join(ART, *q['tex'][part].split('/')))
    em = engine_material()
    spots = place.nozzles(who)
    hung = []
    for HOW in [h for h in HOWS if h != 'bare'][:1]:
        import parts
        made = {}
        for n in spots:
            if n['kind'] not in made:
                if HOW == 'new':
                    ob = parts.mesh('E_' + n['kind'], parts.ALL[n['kind']]())
                else:
                    ob = next(o for o in load(os.path.join(ART, 'FX', 'Exports', f"SM_DH_Engine_{n['kind']}{'_LOD1' if HOW == 'lod1' else ''}.fbx"), 'LINEAR') if o.type == 'MESH')
                ob.data.transform(ob.matrix_world); ob.matrix_world = Matrix(); ob.parent = None
                ob.data.materials.clear(); ob.data.materials.append(em); ob.hide_render = True
                made[n['kind']] = ob
            o = bpy.data.objects.new('N_' + n['bone'], made[n['kind']].data)
            sc.collection.objects.link(o); hung.append(o)
            o.matrix_world = Matrix(place.matrix(n).tolist())
            if n['kind'] in ('Bell', 'Pod', 'Lift', 'Hearth', 'Tank'):
                l = bpy.data.objects.new('L', bpy.data.lights.new('L', 'POINT'))
                l.data.energy, l.data.color, l.data.shadow_soft_size = 14 * n['scale'], (1., .55, .22), .12
                sc.collection.objects.link(l); hung.append(l)
                l.location = Vector(n['at']) + Vector(n['way']) * .35
    bpy.ops.mesh.primitive_plane_add(size=200)
    g = bpy.context.object
    gm = bpy.data.materials.new('Sand'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.52, .36, .22, 1)
    g.data.materials.append(gm)
    g.location.z = P[:, 2].min()
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.42, .52, .55, 1)
    sun = bpy.data.objects.new('S', bpy.data.lights.new('S', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy, sun.data.angle, sun.rotation_euler = 2.6, .02, (math.radians(48), 0, math.radians(-62))
    cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            sc.render.engine = e
            break
        except TypeError as x:
            print(x)
    sc.render.resolution_x, sc.render.resolution_y = 800, 800
    sc.view_settings.view_transform = 'AgX'
    for HOW in HOWS:
      for o in hung:
          o.hide_render = HOW == "bare"
      for v in VIEWS or list(q['views']):
          if v.startswith('spot'):                                       # spot0, spot1..: close behind that nozzle, a little aside and above
              n = spots[int(v[4:] or 0)]
              at, wy = Vector(n['at']), Vector(n['way'])
              d = 4.2 * n['scale'] * {'Pipe': .33, 'Mantle': .4, 'Basket': .45, 'Tusk': .5, 'Reed': .45, 'Twin': .6, 'Rudder': 1.2, 'Ship': 1.2}.get(n['kind'], .8)
              side = Vector((0, 1, 0)) if abs(wy.y) < .7 else Vector((1, 0, 0))
              frm, lens = tuple(at + wy * d + side * d * .45 + Vector((0, 0, d * .28))), 60
          else:
              at, frm, lens = q['views'][v]
          look(cam, at, frm)
          cam.data.lens = lens
          cam.data.clip_start, cam.data.clip_end = .02, 1000
          g.hide_render = frm[2] < 0 or who == 'Airship'
          sc.render.filepath = os.path.join(OUT, f'{who}_{v}_{HOW}.png')
          bpy.ops.render.render(write_still=True)
          print('wrote', sc.render.filepath)
