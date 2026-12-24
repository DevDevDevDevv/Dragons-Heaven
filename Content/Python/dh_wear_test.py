"""The clothes, tried in the game (UDHWardrobe).

    import dh_wear_test as t
    t.sheet(t.OUTFITS, t.MOVES)       a picture of every outfit in every pose, from the side the light is on
    t.tints()                         every garment in every colour
    t.quick()                         after a build: the rules, and three outfits in four poses; 25 seconds
    t.rules()                         owning, wearing, colours, outfits, trying on: one line each that says ok or WRONG

Pictures go to Saved/Pics/wear_<outfit>_<pose>.png; Saved/Pics is not in the repository. Nothing is written to her saved game."""
import json
import math
import unreal
import dh_play as p
import dh_fight_test as f

ANIM = '/Game/DragonsHeaven/Characters/Avocet/'
OUTFITS = {'first': '',
           'city': 'LinenShirt+StraightTrousers+LowShoes', 'market': 'RolledShirt:1+MidiSkirt+AnkleBoots:2+LeatherBelt+Satchel+ShortScarf', 'evening': 'WrapBlouse+LongSkirt+Sandals+Sash+Necklace',
           'nomad': 'LinenShirt+WideTrousers:2+Sandals+DesertPoncho+HeadWrap+HandWraps', 'rider': 'ServiceShirt+StraightTrousers:1+AnkleBoots+DusterCoat+WideHat+DustMask',
           'guard': 'HighNeck:2+CargoTrousers+FieldBoots+FieldCoat+FieldCap', 'garage': 'HighNeck:1+StraightTrousers+FieldBoots+LeatherJacket+LeatherBelt',
           'works': 'WorkTop+WorkTrousers+WorkBoots+WorkVest+ToolBelt+WorkGloves+WorkVisor+Headset', 'mixed': 'FlightJacket+LongSkirt+RunnerBoots+Pack+RoundGlasses'}
#        name: (animation, share of its length, which way the camera stands in degrees: 0 in front of her, 90 to her left)
STAND = {'front': ('Idle', 0, 25), 'back': ('Idle', 0, 205)}
MOVES = {'walk': ('Walk', .25, 50), 'run': ('Run', .30, 60), 'run2': ('Run', .75, -40), 'sprint': ('Sprint', .2, 70), 'jump': ('Jump', .5, 40), 'land': ('Land', .35, 40), 'sit': ('Rest_Sit_A', .3, 45), 'saddle': ('Sit', 0, 60)}
FIGHT = {'guard': ('Fight_Guard', .2, 30), 'jab': ('Fight_Light_1', .4, 70), 'hook': ('Fight_Light_3', .45, -60), 'heavy': ('Fight_Heavy', .45, 60), 'kick': ('Fight_Heavy_Fwd', .45, 80), 'block': ('Fight_Block', .5, 20), 'down': ('Fight_Knockdown', .8, 90), 'pistol': ('Fight_Pistol_Aim', .5, 50)}
COVER = {'low': ('Cover_Low_L', .3, 40), 'lowpeek': ('Cover_LowPeek_R', .5, 50), 'high': ('Cover_High_L', .3, 30), 'highpeek': ('Cover_HighPeek_R', .5, 40), 'gun': ('Cover_Gun', .3, 40), 'rail': ('Rest_Rail_A', .3, 150), 'wall': ('Rest_Wall_A', .3, 30)}


def her():
    return p.me().mesh


def wear(o):
    """off with everything but her first clothes, then the outfit"""
    def g():
        q = [x for x in OUTFITS.get(o, o).split('+') if x]
        w, own = ward(), [x['id'] for x in book() if x.get('bStart')]
        for x in w.worn_all():
            w.take_off(x)
        for x in own:
            if not q or x in ('FlightJacket', 'RunnerTrousers', 'RunnerBoots'):
                w.wear(x, 0)
        for x in q:
            p.cmd('dh.Wear ' + x.replace(':', ' '))
    return g


def pose(name, share):
    def g():
        a = unreal.load_asset(ANIM + ('' if name.startswith('Fight') else 'Animations/') + ('Fight/' if name.startswith('Fight') else '') + 'A_Avocet_' + name)
        m = her()
        m.play_animation(a, False)
        m.set_position(share * a.get_play_length(), False)
        m.set_play_rate(0.0)
    return g


def eye(turn, dist=600., up=2., fov=38., high=30.):
    def g():
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        o = p.me().get_actor_location()
        d = math.radians(p.me().get_actor_rotation().yaw + turn)
        at = o + unreal.Vector(math.cos(d) * dist, math.sin(d) * dist, high)
        c.set_actor_location_and_rotation(at, unreal.MathLibrary.find_look_at_rotation(at, o + unreal.Vector(0, 0, up)), False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', fov)
        p.pc().set_view_target_with_blend(c)
    return g


def stage(yaw=200.):
    def g():
        p.on_foot()
        p.me().set_actor_hidden_in_game(False)
        p.bench().remove_all()
        f.put(p.me(), 0, 0, yaw)
        p.cmd('dh.HUD 0')
    return g


def go(steps):
    p.R['follow'] = None                                          # a camera that another test left behind
    f._go([(3.0, stage()), (4.0, stage())] + steps + [(steps[-1][0] + 1.0, lambda: p.throttle(True)), (steps[-1][0] + 1.2, lambda: print('WEAR DONE', p.LOG, 'TEST OVER')), (steps[-1][0] + 1.4, p.end)], game=False)


def sheet(outfits, poses, dt=.45, w=420, h=600, **cam):
    s, t = [], 5.0
    for o in outfits:
        s.append((t, wear(o)))
        t += 1.2
        for n, (a, share, turn) in poses.items():
            s += [(t, pose(a, share)), (t, eye(turn, **cam)), (t + dt * .7, p.pic('wear_%s_%s' % (o.split('+')[0], n), w, h))]
            t += dt
    go(s)
    return t


def book():
    return json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + 'DragonsHeaven/Data/clothing.json', encoding='utf8'))['garments']


def tints(slots=('Upper', 'Lower', 'Outer'), only=None):
    """one picture a colour, front only"""
    s, t = [], 5.0
    for g in book():
        if g['slot'] not in slots or only and g['id'] not in only:
            continue
        for i in range(len(g['tints'])):
            s += [(t, wear('%s:%d' % (g['id'], i))), (t, pose('Idle', 0)), (t, eye(25)), (t + .6, p.pic('tint_%s_%d' % (g['id'], i), 300, 430))]
            t += .75
    go(s)
    return t


def ward():
    for o in unreal.ObjectIterator(unreal.DHWardrobe):
        if o.get_world() == p.world():
            return o


def rules(alone=True):
    def g():
        w, A, S, N = ward(), [], unreal.DHWearSlot, None

        def ok(what, x):
            A.append(('ok     ' if x is True else 'WRONG  ') + what + ('' if x is True else '   got %s' % x))
        report = lambda: w.report(her())
        ok('she begins in her own clothes', all(w.is_worn(x) for x in ('FlightJacket', 'RunnerTrousers', 'RunnerBoots')))
        ok('does not own the duster', not w.owns('DusterCoat'))
        ok('cannot wear what she does not own', not w.wear('DusterCoat', -1))
        w.try_('DusterCoat', 1) if hasattr(w, 'try_') else getattr(w, 'try')('DusterCoat', 1)
        ok('but can try it on', 'DusterCoat' in report())
        w.end_try()
        ok('and it is gone afterwards', 'DusterCoat' not in report())
        ok('given once', w.give('DusterCoat'))
        ok('and only once', not w.give('DusterCoat'))
        ok('worn', w.wear('DusterCoat', 2) and w.is_worn('DusterCoat') and w.tint_of('DusterCoat') == 2)
        ok('in place of the mantle', not w.is_worn('RunnerMantle'))
        ok('dyed', w.dye('DusterCoat', 0) and w.tint_of('DusterCoat') == 0)
        ok('no such colour', not w.dye('DusterCoat', 99))
        w.save_outfit(0)
        ok('outfit kept', w.has_outfit(0))
        ok('coat off', w.take_off('DusterCoat') and not w.is_worn('DusterCoat'))
        ok('trousers stay on', not w.take_off('RunnerTrousers') and str(w.why_not_take_off('RunnerTrousers')) != '')
        ok('outfit back on', w.wear_outfit(0) and w.is_worn('DusterCoat'))
        w.clear_outfit(0)
        ok('outfit forgotten', not w.has_outfit(0))
        print('RULES')
        for x in A:
            print(x)
    if alone:
        go([(5.0, g)])
    return g


def ride(outfits=('first', 'evening', 'rider', 'nomad')):
    """on the speeder, which is sent for and comes by itself"""
    import dh_watch_test as w
    K, s, t = {}, [], 25.0

    def call():
        m = w.books()[1]
        if not m.owns('Whimbrel'):
            m.acquire('Whimbrel')
        p.LOG.append(str(p.sub(unreal.DHDeliverySubsystem).call('Whimbrel')))

    def find():
        a = [x for x in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHSpeeder)]
        K['v'] = min(a, key=lambda x: x.get_distance_to(p.me())) if a else None
        p.LOG.append('speeders %d, nearest %s' % (len(a), K['v'] and round(K['v'].get_distance_to(p.me()))))
    s += [(5.0, call), (24.0, find)]
    for o in outfits:
        s += [(t, wear(o)), (t + .5, lambda: K['v'].board(p.pc())), (t + 2.6, p.view(yaw=125, dist=620, high=120, fov=42, up=40)), (t + 3.2, p.pic('wear_%s_ride' % o, 640, 460)),
              (t + 3.6, p.view(yaw=-60, dist=620, high=160, fov=42, up=40)), (t + 4.2, p.pic('wear_%s_ride2' % o, 640, 460)), (t + 4.6, p.on_foot)]
        t += 6.4
    go(s)


def cost():
    """frames a second in her first clothes and in the fullest outfit, near and far"""
    s, t = [], 6.0
    for o, d in (('first', 600.), ('rider', 600.), ('first', 600.), ('rider', 600.), ('first', 2600.), ('rider', 2600.)):
        n = {}
        s += [(t, wear(o)), (t, eye(25, dist=d)), (t + 2, lambda n=n: n.update(a=p.R['frames'], t=p.R['t'])),
              (t + 6, lambda n=n, o=o, d=d: p.LOG.append('%s at %d cm: %.1f fps' % (o, d, (p.R['frames'] - n['a']) / (p.R['t'] - n['t'])))), (t + 6.1, p.pic('wear_%s_at%d' % (o, d), 640, 460))]
        t += 7
    go(s)


def portraits(outfits=OUTFITS, w=620, h=900):
    """one good picture of each outfit; then her left wrist, and the two coarser meshes of three outfits"""
    s, t = [], 5.0

    def wrist():
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        at = her().get_socket_location('hand_l')
        d = p.me().get_actor_forward_vector() * 45 - p.me().get_actor_right_vector() * 60 + unreal.Vector(0, 0, 25)
        c.set_actor_location_and_rotation(at + d, unreal.MathLibrary.find_look_at_rotation(at + d, at), False, True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', 32)
        p.pc().set_view_target_with_blend(c)
    for o in outfits:
        s += [(t, wear(o)), (t + .1, pose('Idle', .3)), (t + 1.0, eye(25, dist=500)), (t + 1.25, p.pic("wear_%s_port" % o, w, h))]
        t += 1.6
    for o in ('first', 'city', 'evening', 'works'):
        s += [(t, wear(o)), (t + .1, pose('Idle', 0)), (t + 1.0, wrist), (t + 1.2, p.pic('wear_%s_wrist' % o, 420, 420))]
        t += 1.6
    for o in ('first', 'rider', 'works'):
        s += [(t, wear(o)), (t + .1, pose('Run', .3))]
        for i in (1, 2):
            s += [(t + i * .8 - .5, lambda i=i: p.cmd('r.SkeletalMeshLODBias %d' % i)), (t + i * .8, eye(40)), (t + i * .8 + .2, p.pic('wear_%s_lod%d' % (o, i), 420, 600))]
        t += 2.2
    s += [(t, lambda: p.cmd('r.SkeletalMeshLODBias 0'))]
    go(s)


def quick():
    """after a build, about 25 seconds: every rule, then three outfits standing, running, in a kick and in low cover. The log says RULES and WEAR DONE; WRONG in it is a failure"""
    s, t = [(5.0, rules(False))], 6.5
    P = {'front': STAND['front'], 'run': MOVES['run'], 'kick': FIGHT['kick'], 'low': COVER['low']}
    for o in ('first', 'market', 'rider'):
        s.append((t, wear(o)))
        t += 1.2
        for n, (a, share, turn) in P.items():
            s += [(t, pose(a, share)), (t, eye(turn)), (t + .35, p.pic('wear_%s_%s' % (o, n), 420, 600))]
            t += .5
    go(s)


FACES = {'bare': 'LinenShirt+StraightTrousers+LowShoes', 'visor': OUTFITS['works'], 'round': OUTFITS['mixed'], 'mask': OUTFITS['rider']}


def faces(tag='', outfits=FACES, hours=(12, 22), turns=(8, 40)):
    """her face as it is met in play: close by, and from the player's own distance at the size of the player's window, at noon and at night"""
    s, t = [(4.2, lambda: p.cmd('dh.DaySpeed 0'))], 5.0
    for h in hours:
        s.append((t, lambda h=h: p.cmd('dh.Hour %s' % h)))
        t += 1.2
        for o, q in outfits.items():
            s += [(t, wear(q)), (t + .6, pose('Idle', .3))]
            t += 1.0
            for n, cam, w, k in (('near', dict(dist=95, up=70, high=74, fov=32), 700, 700), ('play', dict(dist=430, up=20, high=70, fov=80), 2740, 1264)):
                for a in turns:
                    s += [(t, pose('Idle', .3)), (t, eye(a, **cam)), (t + .35, p.pic('face%s_%s_%s_%s_%d' % (tag, o, h, n, a), w, k))]
                    t += .5
    s.append((t, lambda: p.cmd('dh.DaySpeed 1')))
    go(s)
    return t


def people(n=8, hour=12):
    """the faces of the people nearest to her, close by: none may be black or grey"""
    K = []

    def find():
        a = [x for x in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHCivilian) if not x.get_editor_property('hidden')]
        K.extend(sorted(a, key=lambda x: x.get_distance_to(p.me()))[:n])
        p.LOG.append('people %d, nearest %s' % (len(a), [round(x.get_distance_to(p.me())) for x in K]))

    def look(i):
        def g():
            if i >= len(K):
                return
            c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
            c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            m = [x for x in K[i].get_components_by_class(unreal.SkeletalMeshComponent) if x.does_socket_exist('head')]
            at = m[0].get_socket_location('head') + unreal.Vector(0, 0, 8) if m else K[i].get_actor_location() + unreal.Vector(0, 0, 70)
            f_ = K[i].get_actor_forward_vector()
            d = f_ * 110 + unreal.Vector(-f_.y, f_.x, 0) * 35
            c.set_actor_location_and_rotation(at + d, unreal.MathLibrary.find_look_at_rotation(at + d, at), False, True)
            c.camera_component.set_editor_property('constrain_aspect_ratio', False)
            c.camera_component.set_editor_property('field_of_view', 34)
            p.pc().set_view_target_with_blend(c)
        return g
    s, t = [(4.2, lambda: p.cmd('dh.DaySpeed 0')), (4.3, lambda: p.cmd('dh.Hour %s' % hour)), (7.0, find)], 7.5
    for i in range(n):
        s += [(t, look(i)), (t + .25, look(i)), (t + .5, look(i)), (t + .55, p.pic('people_%d_%d' % (hour, i), 420, 420))]
        t += .9
    s.append((t, lambda: p.cmd('dh.DaySpeed 1')))
    go(s)
