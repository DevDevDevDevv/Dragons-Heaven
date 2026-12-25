"""wp_build.py : a weapon through the character's assembly line (av_build.py): the same kit, the same painter, no skeleton.
  -- [kit] look <workdir> <out.png> <w> <h> <spp> "az,el,x,y,z,scale[;...]"    textured studio pictures
  -- [kit] pack <workdir> <texture size>                                      game files: textures, .blend, an FBX for each piece
kit: hook (the default), pistol or watch. Paint first with: av_tex.py -- <workdir> <size> wp_build       (the hook)
                                                     av_tex.py -- <workdir> <size> wp_kit_pistol  (the pistol)
In its FBX a weapon lies as the hand holds it: the right hand's grip at the origin, the grip along +Z, what it strikes or shoots with
towards +X. A weapon with a part that moves comes as several pieces, each about its own origin (see the weapon's module)."""
import sys, os, pickle, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import av_build as AB

KITS = dict(hook=dict(name='Weapon01_SalvageHook', short='SalvageHook', mod='wp_hook', slots=dict(Head='A', Shaft='B')),
            pistol=dict(name='Weapon02_SignalPistol', short='SignalPistol', mod='wp_pistol', slots=dict(Metal='A', Stock='B')),
            scatter=dict(name='Weapon05_DustGun', short='DustGun', mod='wp_scatter', slots=dict(Metal='A', Stock='B')),
            repeater=dict(name='Weapon06_Repeater', short='Repeater', mod='wp_repeater', slots=dict(Metal='A', Stock='B')),
            reaver=dict(name='Weapon07_Reaver', short='Reaver', mod='wp_reaver', slots=dict(Head='A', Shaft='B')),
            staff=dict(name='Weapon08_WardStaff', short='WardStaff', mod='wp_staff', slots=dict(Head='A', Shaft='B')),
            courier=dict(name='Weapon09_Courier', short='Courier', mod='wp_courier', slots=dict(Metal='A', Stock='B')),
            marshal=dict(name='Weapon10_Marshal', short='Marshal', mod='wp_marshal', slots=dict(Metal='A', Stock='B')),
            dromedary=dict(name='Weapon11_Dromedary', short='Dromedary', mod='wp_dromedary', slots=dict(Metal='A', Stock='B')),
            sweeper=dict(name='Weapon12_Sweeper', short='Sweeper', mod='wp_sweeper', slots=dict(Metal='A', Stock='B')),
            longreach=dict(name='Weapon13_Longreach', short='Longreach', mod='wp_longreach', slots=dict(Metal='A', Stock='B')),
            levy=dict(name='Weapon14_Levy', short='Levy', mod='wp_levy', slots=dict(Metal='A', Stock='B')),
            handbomb=dict(name='Weapon15_HandBomb', short='HandBomb', mod='wp_handbomb', slots=dict(Metal='A', Stock='B')),
            ramcharge=dict(name='Weapon16_RamCharge', short='RamCharge', mod='wp_ramcharge', slots=dict(Metal='A', Stock='B')),
            watch=dict(name='Gear01_Watch', short='Watch', mod='wp_watch', slots=dict(Metal='A', Strap='B')))
KIT = None


def use(kit):
    global KIT
    KIT = KITS[kit]
    AB.NAME, AB.SHORT = KIT['name'], KIT['short']
    AB.SLOTS = list(KIT['slots'])
    AB.ATLAS = dict(KIT['slots'])
    AB.MODS = (KIT['mod'],)
    by = {a: s for s, a in KIT['slots'].items()}
    AB.slot = lambda p: by[p.atlas]
    AB.CLIPS = False
    AB.PAINT = 'wp_paint.py'
    AB.MORPHS = []


use('hook')


def pieces():
    """name of each mesh: (which parts, its origin, its axes), in the space the parts are built in"""
    import numpy as np
    M = importlib.import_module(KIT['mod'])
    if hasattr(M, 'PIECES'):
        return {'SM_' + AB.SHORT + ('' if k == 'frame' else '_' + k.capitalize()): (k, o, A) for k, (o, A) in M.PIECES.items()}
    return {'SM_' + AB.SHORT: (None, np.array((0, 0, getattr(M, 'GRIP', 0.))), np.eye(3))}


def pack(wd, size):
    import bpy, numpy as np
    import mkblend as mb, mkgame as mg, tk_look as tl
    UV = pickle.load(open(os.path.join(wd, 'uv.pkl'), 'rb'))
    TD = os.path.join(wd, 'tex')
    ROOT = os.path.join(os.path.dirname(W), 'Weapons')
    for d in ('Textures', 'Blender', 'Exports', 'Renders'):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    T = {k: {q: os.path.join(ROOT, 'Textures', f'{AB.NAME}_{k}_{q}.png') for q in ('BaseColor', 'ORM', 'Normal')} for k in 'AB'}
    for k in 'AB':
        for q, s in (('BaseColor', 'base'), ('ORM', 'orm'), ('Normal', 'normal')):
            mg.reduce(f'{TD}/{k}_{s}.png', T[k][q], size, q == 'BaseColor')
    mb.reset()
    P = AB.parts()
    ms = AB.materials(T)
    PC = pieces()
    first = list(PC.values())[0]

    def make(name, k, which=None):
        """the whole weapon as it is held, or one piece of it about its own origin"""
        key, o, A = PC[which] if which else (None, first[1], np.eye(3))
        Q = [p for p in P if key is None or getattr(p, 'piece', None) == key]
        keep = [p.V for p in Q]
        for p in Q:
            p.V = (p.V - o) @ A
        ob = AB.mesh(Q, UV, name, None, k)
        for p, v in zip(Q, keep):
            p.V = v
        ob.shape_key_clear()
        ob.vertex_groups.clear()
        for m in ms:
            ob.data.materials.append(m)
        return ob
    ob = make('SM_' + AB.SHORT, 1.)
    AB.say('tris', len(ob.data.polygons))
    tl.studio('hero')
    tl.camera(-28, 5, (0, 0, .5), 2.1)
    path = os.path.join(ROOT, 'Blender', AB.NAME + '.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    if os.path.exists(path + '1'):
        os.remove(path + '1')
    AB.say('saved', path)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
    ob.hide_render = True
    for name in PC:
        x = make(name + '_x', 100., name)
        for o in bpy.context.selected_objects:
            o.select_set(False)
        x.select_set(True)
        bpy.context.view_layer.objects.active = x
        f = os.path.join(ROOT, 'Exports', name + '.fbx')
        bpy.ops.export_scene.fbx(filepath=f, use_selection=True, path_mode='STRIP', apply_unit_scale=True, global_scale=1., object_types={'MESH'}, bake_anim=False,
                                 mesh_smooth_type='FACE', use_tspace=False)
        AB.say('FBX', os.path.basename(f), len(x.data.polygons), 'tris', round(os.path.getsize(f) / 1e3), 'kB')
    M = importlib.import_module(KIT['mod'])
    if hasattr(M, 'seat'):                                     # something she wears: where it is on her, for the game
        import json
        CG, FL = np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1.]]), np.diag([1., -1, 1])
        A, o, bone = M.seat()
        Q = CG @ A @ FL
        json.dump(dict(bone=bone, at=[round(float(v) * 100, 3) for v in CG @ o], **{k: [round(float(v), 5) for v in Q[:, i]] for i, k in enumerate('xyz')}),
                  open(os.path.join(ROOT, 'Exports', 'SM_' + AB.SHORT + '.json'), 'w'), indent=1)


def seats():
    """where it sits in the hand and on the body: like the weapon whose moves it takes, whose numbers fight_bake.py wrote; the pieces of a gun are its own"""
    import json, numpy as np
    E = os.path.join(os.path.dirname(W), 'Weapons', 'Exports')
    M = importlib.import_module(KIT['mod'])
    gun = hasattr(M, 'MUZZLE')
    J = json.load(open(os.path.join(E, 'SM_SignalPistol.json' if gun else 'SM_SalvageHook.json')))
    if gun:
        def put(at, A):
            # metres and y to the left here, centimetres and y to the right there; each axis turned over the same way
            q = {k: [round(float(v) * f * g, 5) for v, f in zip(np.asarray(A)[:, i], (1, -1, 1))] for i, (k, g) in enumerate((('x', 1), ('y', -1), ('z', 1)))}
            return dict(at=[round(float(v) * f, 3) for v, f in zip(at, (100, -100, 100))], **q)
        J['muzzle'] = put(M.MUZZLE, M.RT.T)
        if hasattr(M, 'MAG'):
            J['chamber'] = put(*M.MAG)
            J.pop('barrel'), J.pop('open')
        else:
            J['barrel'] = put(M.PIECES['barrel'][0], M.RT.T)
            J['chamber'] = put(M.CHAMBER, np.eye(3))
    if AB.SHORT == 'WardStaff':
        J['prefix'] = 'Spear_'                                           # blows of its own: av_spear.py
    if hasattr(M, 'KIT'):
        more(J, M, put if gun else None)
    json.dump(J, open(os.path.join(E, 'SM_' + AB.SHORT + '.json'), 'w'), indent=1)


def more(J, M, put):
    """what the gunsmith's own (wp_more.py) have besides: pieces that move, a place on the back for the long ones and one for the left hand"""
    import numpy as np
    k = M.KIT
    import json
    import av_guns

    def worn(seat, bone):
        """a seat of the clips (axes, grip in the figure's space) as the game reads it, like fight_bake.seat"""
        R = np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1.]]) @ seat[0] @ np.diag([1., -1, 1])
        at = np.array([[0, -1, 0], [-1, 0, 0], [0, 0, 1.]]) @ np.asarray(seat[1], float)
        return dict(bone=bone, at=[round(float(v) * 100, 3) for v in at], **{n: [round(float(v), 5) for v in R[:, i]] for i, n in enumerate('xyz')})
    P = json.load(open(os.path.join(os.path.dirname(W), 'Weapons', 'Exports', 'SM_SignalPistol.json')))
    J['hand'], J['shell_hand'] = P['hand'], P['shell_hand']
    if put:
        J['pieces'], J['shell_on'] = [], k.on
        for m in k.moves:
            on = m.get('on', -1)
            if on < 0:
                q = put(M.PIECES[m['name']][0], M.RT.T)
            else:                                                            # in the axes of the piece it sits on, which are the gun's as well
                q = put(np.subtract(m['at'], k.moves[on]['at']), np.eye(3))
            J['pieces'].append(dict(name=m['name'], by=m['by'], on=on, at=q, move=list(m.get('move', (0, 0, 0))), turn=list(m.get('turn', (0, 0, 0))), after=m.get('after', 0.), takes=m.get('takes', .12)))
        if k.on >= 0:
            J['chamber'] = put((0, 0, 0), np.eye(3))                         # a drum's rounds: about its own middle
    if k.long:
        J['prefix'], J['two'] = 'Long_', True
        J['left'] = put(M.wp_more.hand(k.left), M.RT.T)
        J['back'] = worn(av_guns.LSEAT, 'spine_03')                          # across her back, where the clips for drawing it reach
    if not put:                                                             # thrown: on the belt behind her left hip, upright
        for n in ('chamber', 'barrel', 'open', 'muzzle'):
            J.pop(n, None)
        J['prefix'] = 'Bomb_'
        J['back'] = worn(av_guns.BSEAT, 'pelvis')


if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] in KITS:
        use(a.pop(0))
    if a[0] == 'pack':
        pack(a[1], int(a[2]))
        if AB.SHORT not in ('SalvageHook', 'SignalPistol', 'Watch'):
            seats()
    elif a[0] == 'seats':
        seats()
    else:
        # the studio's floor is at z = 0 and a pistol's grip hangs below the hand: stand it clear for its picture
        made = AB.parts

        def lifted(res=1.):
            P = made(res)
            low = min(float(p.V[:, 2].min()) for p in P)
            for p in P:
                p.V = p.V - (0, 0, min(low, 0.) - .004)
            return P
        AB.parts = lifted
        AB.main(a)
