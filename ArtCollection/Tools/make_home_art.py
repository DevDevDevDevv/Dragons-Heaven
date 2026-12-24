"""make_home_art.py -- <all|missing|id,id,...>     the pictures of furniture and homes for the Joiner's House, the watch and the furnishing menu, cut out
on nothing with an ink line round them, into ArtCollection/UI/Watch/T_DH_Item_<Id>.png (256 px). It reads furniture.json and homes.json and the
meshes that belong to them (Environment/City/Exports) and changes none of it."""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np
import make_watch_art as wa
from make_part_art import outline
DATA = os.path.join(HERE, '..', '..', 'Content', 'DragonsHeaven', 'Data')
EXP = os.path.join(wa.ART, 'Environment', 'City', 'Exports')
read = lambda n: json.load(open(os.path.join(DATA, n), encoding='utf8'))
FUR = {p['id']: p for p in read('furniture.json')['pieces']}
HOMES = {h['id']: h for h in read('homes.json')['homes']}
out = lambda n: os.path.join(wa.OUT, 'T_DH_Item_%s.png' % n)

a = sys.argv[sys.argv.index('--') + 1:]
ids = list(FUR) + list(HOMES)
ids = ids if a[0] == 'all' else [n for n in ids if not os.path.exists(out(n))] if a[0] == 'missing' else a[0].split(',')
for n in ids:
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    d = FUR.get(n)
    mesh = d['mesh'].split('.')[-1] if d else 'SM_DH_C_' + HOMES[n]['shell']
    bpy.ops.import_scene.fbx(filepath=os.path.join(EXP, mesh + '.fbx'))
    got = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('UCX')]
    for o in list(sc.objects):
        if o not in got:
            bpy.data.objects.remove(o)
    m = bpy.data.materials.new('paint')
    nt = m.node_tree
    b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    c = nt.nodes.new('ShaderNodeVertexColor')
    c.layer_name = got[0].data.color_attributes[0].name
    nt.links.new(c.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .9
    for o in got:
        for i in range(len(o.data.materials)):
            o.data.materials[i] = m
    # in the file the front looks to +y
    on = d.get('surface', 'Floor') if d else 'Home'
    az, el = dict(Rug=(-24, 38), Wall=(-20, 6), Ceiling=(-28, -6), Top=(-30, 16), Home=(-32, 24)).get(on, (-32, 15))
    sc.render.threads_mode, sc.render.threads = 'FIXED', 4                 # others work beside this
    wa.shot(got, out(n), 256, az + 180, el, spp=40, margin=1.08, exposure=.55, look='AgX - Medium High Contrast')
    outline(out(n), 1)
    print('HOME ART', n, '%.1f s' % (time.time() - t), flush=True)
