"""rd_build.py : raiders and gangs through Avocet's assembly line (av_build.py), as tp_build.py does it for the trooper. Which figure is named first.
  -- <kind> look <workdir> <out.png> <w> <h> <spp> "az,el,x,y,z,scale[;...]" [pose]
  -- <kind> pack <workdir> <texture size>
  -- <kind> grey <out.png> "az,el,x,y,z,scale[;...]"                           shape only, before anything is painted
Paint first with: av_tex.py -- <workdir> <size> rd_kit_<kind>"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import av_build as AB, rd_body
KINDS = dict(raider=('Character03_Raider', 'Raider'), chief=('Character04_RaiderChief', 'RaiderChief'), tough=('Character05_GangTough', 'GangTough'), mask=('Character06_GangMask', 'GangMask'))


def use(kind):
    rd_body.KIND = kind
    AB.NAME, AB.SHORT = KINDS[kind]
    AB.SLOTS = ['Cloth', 'Gear']
    AB.ATLAS = dict(Cloth='B', Gear='A')
    AB.MODS = ('rd_body', 'rd_gear')
    AB.slot = lambda p: p.group
    AB.CLIPS = False
    AB.PAINT = 'rd_paint.py'


GREY = dict(hair='#2A2420', main='#A89468', wrap='#8A3B2C', head='#C8B68C', strip='#9A8A66', legs='#5A5648', sleeve='#A89468', long='#54443A', vest='#6A4A38', skin='#B98A66', glove='#3A2C22', leather='#3A2A20', scarf='#8A3B2C', straw='#BFA060',
            under='#6A5838', lining='#55281F', trim='#3A2A20', scrap='#4F7A78', scrap2='#8A4A2C', scrap3='#B08A3A', lacquer='#E8E0CC', lacquer2='#7A2420', steel='#8C877C', bronze='#9A7A42', dark='#2B2C29', lens='#E8A040', shade='#1A1C1E',
            strap='#3A2618', belt='#4A2F20', liner='#3F3328', canvas='#8E8460', cord='#7A2420', rubber='#2A2725')


def grey(out, views, w=560, h=880):
    import bpy, numpy as np, mkblend as mb, tk_look as tl, ck
    mb.reset()
    P = AB.parts()
    say = AB.say
    say('tris', sum(len(ck.tris(p.F)[0]) for p in P))
    mats, me_, V, F, S, off = {}, [], [], [], [], 0
    for p in P:
        f, c = ck.tris(p.F)
        F.append(p.F[f[:, None], c] + off)
        for m in np.asarray(p.M)[f]:
            S.append(mats.setdefault(str(m), len(mats)))
        V.append(p.V)
        off += len(p.V)
        assert p.W, p.name
        t = sum(p.W.values())
        if t.min() < .2:
            print('WEAK', p.name, t.min())
    me = bpy.data.meshes.new('g')
    me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(F).tolist())
    me.polygons.foreach_set('material_index', S)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new('g', me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        x = bpy.data.materials.new(m)
        x.use_backface_culling = True
        b = next(n for n in x.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        hx = GREY.get(m, '#FF00FF')
        if m not in GREY:
            print('NOCOLOUR', m)
        b.inputs['Base Color'].default_value = [(int(hx[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]
        b.inputs['Roughness'].default_value = .7
        me.materials.append(x)
    tl.studio('hero')
    for l in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        l.location *= .24
        l.data.energy *= .24 ** 2
        l.data.size *= .24
        l.location.z += .6
    tl.cycles(10)
    ims = []
    for v in views.split(';'):
        az, el, x, y, z, s = map(float, v.split(','))
        tl.camera(az, el, (x, y, z), s)
        tl.shot(out + '.t.png', w, h)
        ims.append(mb.read_img(out + '.t.png'))
    os.remove(out + '.t.png')
    mb.write_img(out, np.concatenate(ims, 1))
    say('picture', out)


if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    use(a[0])
    grey(a[2], a[3]) if a[1] == 'grey' else AB.main(a[1:])
