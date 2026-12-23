"""Play tests of gangs, raiders, armies, camps and the guild's work.
    import dh_stage4_test as t; t.sites()   t.fight('RaiderFew')   t.camp('Camp')   t.street('OldWell')   t.board()   t.work('ShortTempers')"""
import unreal
import dh_play as p
import dh_watch_test as w

say = w.say
P = lambda n: p.pic(n)
V = unreal.Vector
wild = lambda: p.sub(unreal.DHEncounterSubsystem)
force = lambda: p.sub(unreal.DHForceSubsystem)
work = lambda: p.sub(unreal.DHMissionSubsystem)
all_of = lambda c: list(unreal.GameplayStatics.get_all_actors_of_class(p.world(), c))
CITY = V(140000, 3000, 0)


def go_to(at, away=60., up=600., side=None):
    """puts her so many metres from a place, looking at it; on the side towards the city unless told otherwise"""
    def f():
        a = at() if callable(at) else at
        d = (CITY - a) if side is None else unreal.Rotator(roll=0, pitch=0, yaw=side).get_forward_vector()
        d.z = 0
        d = d.normal() if d.length() > 10 else V(1, 0, 0)
        q = a + d * away * 100
        p.me().set_actor_location(V(q.x, q.y, a.z + up), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=unreal.MathLibrary.find_look_at_rotation(q, a).yaw))
    return f


def tough(n=4000.):
    """she takes a great deal, so that a test comes to its end"""
    return lambda: p.me().vitals.set_max_health(n, True)


def rep():
    say(force().report()[:900])


def her():
    v = p.me().vitals if isinstance(p.me(), unreal.DHAvocet) else None
    say('she: %s, foes about %d' % ('%.0f of %.0f' % (v.health, v.max_health) if v else p.me().get_name(), len(all_of(unreal.DHFighter))))


def fell(n=99, big=True):
    """strikes down everybody near, through the same door as a bullet"""
    def f():
        k = 0
        for a in all_of(unreal.DHFighter) + (all_of(unreal.DHMech) + all_of(unreal.DHHoverVehicle) if big else []):
            if a != p.me() and k < n and (a.get_actor_location() - p.me().get_actor_location()).length() < 60000:
                unreal.GameplayStatics.apply_damage(a, 90000, p.pc(), p.me(), None)
                k += 1
        say('felled %d' % k)
    return f


def eye(at, yaw, dist, high, fov=60, up=100):
    """a camera beside a place, not hers"""
    class A:
        def get_actor_location(self): return at()
        def get_actor_rotation(self): return unreal.Rotator(roll=0, pitch=0, yaw=0)
    return p.view(around=lambda: A(), yaw=yaw, dist=dist, high=high, fov=fov, up=up)


def sites():
    w.go([(3, lambda: say(wild().report())), (4, lambda: say(work().report()))])


def first(kind):
    """the place of the first camp of a kind that is out there"""
    def f():
        r = [x.strip().split(' ')[0] for x in wild().report().split('|')]
        n = next((x for x in r if x.startswith(kind)), kind)
        return wild().where_is(n)
    return f


def fight(group, away=32., hunts=False, foot=True, secs=26):
    """a group set down before her on open sand; she stands still and is shot at, then hits back"""
    s = [(1.8, go_to(V(52000, 9000, 1500), 0.)), (3.8, tough()), (4.0, lambda: setattr(wild(), 'quiet', True) if hasattr(wild(), 'quiet') else None), (4.2, lambda: say(force().test(group, away, hunts))), (6, rep), (6.2, P('g_%s_0' % group))]
    for i in range(6):
        t = 8 + i * (secs - 10) / 6.
        s += [(t, rep), (t + .1, her), (t + .2, P('g_%s_%d' % (group, i + 1)))]
    s += [(secs, fell()), (secs + 1.5, rep), (secs + 1.6, P('g_%s_end' % group)), (secs + 2, lambda: say(w.books()[0].now if hasattr(w.books()[0], 'now') else w.books()[0].get_marks()))]
    w.go(s)


def camp(kind, pre=None):
    """goes to one, looks at it from four sides, then clears it"""
    pre = pre or 'c_' + kind
    at = first(kind)
    far = dict(Nest=30, Camp=46, Hold=70, Post=46, Depot=60).get(kind, 45)
    s = [(1.8, go_to(at, 330., 3000.)), (6, lambda: say(wild().report())), (9, lambda: say(wild().report())), (9.2, go_to(at, far + 60., 900.)), (15, rep), (15.1, P(pre + '_far'))]
    t = 16
    for i, y in enumerate((0, 90, 180, 270)):
        s += [(t, eye(at, y, far * 100, 1100)), (t + .8, P('%s_%d' % (pre, i)))]
        t += 1.6
    s += [(t, eye(at, 45, far * 40, 420)), (t + .8, P(pre + '_near')), (t + 1.4, p.view_off), (t + 1.5, tough()), (t + 2, go_to(at, far * .75, 500.)), (t + 5, rep), (t + 5.1, her), (t + 5.2, P(pre + '_her')), (t + 9, her), (t + 9.1, rep), (t + 9.2, P(pre + '_her2')),
          (t + 14, her), (t + 14.2, fell()), (t + 15.5, fell()), (t + 17, fell()), (t + 18, rep), (t + 18.2, P(pre + '_end')), (t + 18.5, lambda: say(wild().report())), (t + 18.6, lambda: say('marks %s' % w.books()[0].get_marks()))]
    w.go(s)


def street(hold):
    at = lambda: wild().where_is(hold)
    s = [(1.8, go_to(at, 24., 500.)), (6, rep), (6.2, P('s_%s_her' % hold)), (7, lambda: say(wild().report()[-900:]))]
    t = 8
    for i, y in enumerate((20, 110, 200, 290)):
        s += [(t, eye(at, y, 1500, 700, 70)), (t + .8, P('s_%s_%d' % (hold, i)))]
        t += 1.5
    s += [(t, p.view_off), (t + .1, tough()), (t + .2, go_to(at, 7., 300.)), (t + 3, rep), (t + 3.1, her), (t + 3.2, P('s_%s_f1' % hold)), (t + 7, rep), (t + 7.1, her), (t + 7.2, P('s_%s_f2' % hold)), (t + 8, fell()), (t + 9.5, fell()), (t + 11, rep), (t + 11.1, P('s_%s_end' % hold))]
    w.go(s)


def desk(name='guild_desk'):
    c = unreal.load_asset('/Game/DragonsHeaven/City/DA_DH_City')
    m = next((x for x in c.marks if str(x.name) == name), None) if c else None

    def f():
        if not m:
            return say('no mark %s' % name)
        p.me().set_actor_location(m.at + V(0, 0, 95), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=m.yaw))
    return f


def board():
    w.go([(1.8, desk()), (5, P('b_prompt')), (5.2, lambda: say(work().report())), (5.6, w.press('F')), (7, p.shot('b_0')), (7.6, w.press('Right')), (8.4, p.shot('b_1')), (9, w.press('Down')), (9.8, p.shot('b_2')), (10.4, w.press('Enter')), (11.5, p.shot('b_taken')),
          (11.7, lambda: say(work().report())), (12.4, w.press('F')), (13.6, p.shot('b_mine')), (14, w.press('R')), (14.6, p.shot('b_sure')), (15, w.press('R')), (16, p.shot('b_back')), (16.4, w.press('Escape')), (17.4, p.shot('b_after')), (17.6, lambda: say(work().report()))])


def research(hour=12):
    w.go([(.5, lambda: p.cmd('dh.DaySpeed 0')), (.6, lambda: p.cmd('dh.Hour %s' % hour)), (1.8, desk('research_desk')), (5, p.shot('r_prompt')), (5.6, w.press('F')), (7.4, p.shot('r_page')), (8, w.press('Escape')), (9, lambda: p.cmd('dh.DaySpeed 1'))])


def work_steps(name):
    here = lambda: work().where_now()
    s = [(2.5, lambda: say('take %s: %s' % (name, work().take(name)))), (3, lambda: say(work().report())), (3.2, P('m_%s_0' % name)), (3.6, go_to(here, 300., 3000.)), (7, lambda: say(work().report())), (9, go_to(here, 60., 900.)), (9.2, tough()), (13, lambda: say(work().report())), (13.2, P('m_%s_1' % name))]
    return s


def work_fell(name):
    """for those that end with somebody lying on the ground"""
    s = work_steps(name)
    for i in range(5):
        t = 16 + i * 4.
        s += [(t, fell()), (t + 1.6, lambda: say(work().report())), (t + 1.8, P('m_%s_%d' % (name, i + 2)))]
    w.go(s + [(37, lambda: say('marks %s' % w.books()[0].get_marks()))])


def work_search(name):
    s = work_steps(name)

    def thing(i):
        def f():
            import re
            q = re.findall(r'\((-?\d+) (-?\d+) (-?\d+)( done)?\)', work().report())
            if len(q) > i:
                go_to(V(*[float(x) for x in q[i][:3]]), 1.6, 100.)()
        return f
    for i in range(3):
        t = 15 + i * 4.
        s += [(t, thing(i)), (t + 1.6, P('m_%s_s%d' % (name, i))), (t + 1.9, w.press('F')), (t + 2.6, lambda: say(work().report()))]
    s += [(27.6, P('m_%s_end' % name)), (31, lambda: say(work().report())), (31.2, P('m_%s_end2' % name)), (32, fell()), (34, lambda: say(work().report())), (34.2, P('m_%s_end3' % name))]
    w.go(s)


def work_watch(name='CountTents', side=None):
    here = lambda: work().where_now()
    s = work_steps(name)[:5] + [(9, go_to(here, 170., 4500., side)), (12.5, p.look_at(here, 250)), (12.8, lambda: say(work().report())), (12.2, P('m_watch_1'))]
    s += [(13 + i * 2, p.look_at(here, 250)) for i in range(9)] + [(20, P("m_watch_2")), (20.2, lambda: say(work().report())), (31, lambda: say(work().report())), (31.2, go_to(here, 460., 5000.)), (34, lambda: say(work().report())), (34.2, P('m_watch_3'))]
    w.go(s)


def work_hold(name='HoldTheWell', quick=False):
    here = lambda: work().where_now()
    s = work_steps(name)[:5] + [(9, go_to(here, 9., 500.)), (9.2, tough(9000.))]
    for i in range(11):
        t = 13 + i * 6.
        s += [(t, lambda: say(work().report())), (t + .1, her), (t + .3, P('m_hold_%02d' % i))]
        if quick or i % 3 == 2:
            s += [(t + 1, fell())]
    w.go(s)


def riders(away=60., secs=30):
    """what each rider does, twice a second: how far off, how far its gun is from the mark, whether it shoots"""
    n = {'shots': 0, 'near': 0, 'all': 0}

    def st():
        me = p.me().get_actor_location()
        out = []
        for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHSpeeder):
            g = next(iter(a.get_components_by_class(unreal.DHWeaponComponent)), None)
            d = me + V(0, 0, 30) - g.get_world_location()
            u = d.normal()
            f = g.get_forward_vector()
            off = unreal.MathLibrary.deg_acos(max(-1, min(1, f.x * u.x + f.y * u.y + f.z * u.z)))
            t = g.get_editor_property('trigger') if False else g.get_editor_property('b_trigger') if False else g.trigger
            n['all'] += 1
            n['near'] += off < 6
            n['shots'] += bool(t)
            r = a.get_actor_rotation()
            out.append('%.0f m %.0f deg pitch %.0f/%.0f %s%.0f' % (d.length() / 100, off, r.pitch, unreal.MathLibrary.deg_asin(u.z), 'FIRES ' if t else '', a.get_velocity().length() / 100))
        say(' | '.join(out))
    s = [(1.8, go_to(V(52000, 9000, 1500), 0.)), (3.8, tough()), (4.2, lambda: say(force().test('RaiderRiders', away, False)))]
    s += [(6 + i * .5, st) for i in range(secs * 2)]
    s += [(6 + secs, her), (6.2 + secs, lambda: say('RIDERS %s' % n)), (7 + secs, fell())]
    w.go(s)


def work_take(name='PaperWork'):
    """takes the papers off the table and carries them out"""
    here = lambda: work().where_now()

    def table():
        import re
        q = re.findall(r'\((-?\d+) (-?\d+) (-?\d+)( done)?\)', work().report())
        go_to(V(*[float(x) for x in q[0][:3]]) if q else here(), 1.7, 100.)()
    s = work_steps(name) + [(15, table), (16.6, P('m_take_0')), (17, w.press('F')), (18, lambda: say(work().report())), (18.2, P('m_take_1')), (19, go_to(here, 460., 5000.)), (22, lambda: say(work().report())), (22.2, P('m_take_2')), (22.6, lambda: say('marks %s' % w.books()[0].get_marks()))]
    w.go(s)


def hints():
    """a new game: what is said on the screen in the first half minute, and the map"""
    w.go([(3, p.shot('n_0')), (6, p.shot('n_1')), (10, p.shot('n_2')), (15, p.shot('n_3')), (16, w.press('N')), (17.5, p.shot('n_map')), (18, w.press('N')), (19, p.shot('n_4'))])


def work_near(name='Loiterers', away=14.):
    """like work_fell, but steps right up to them, as one does in a street"""
    here = lambda: work().where_now()
    s = work_steps(name)[:3] + [(3.6, go_to(here, 60., 900.)), (5, tough()), (7, rep), (9, go_to(here, away, 400.)), (12, rep), (12.2, lambda: say(work().report())), (12.4, P('m_%s_near' % name)), (13, eye(here, 40, 1800, 900)), (13.6, P('m_%s_eye' % name)), (14, p.view_off)]
    for i in range(5):
        t = 16 + i * 4.
        s += [(t, rep), (t + .2, fell()), (t + 1.6, lambda: say(work().report())), (t + 1.8, P('m_%s_%d' % (name, i + 2)))]
    w.go(s + [(37, lambda: say('marks %s' % w.books()[0].get_marks()))])
