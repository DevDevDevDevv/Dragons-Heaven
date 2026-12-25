"""Into the hangar through the glass of the watch, and back: pictures along the way, how long a frame takes, and whether the filmed picture and the real view look alike.

    import dh_glass_test as t;  t.glass()"""
import unreal
import dh_play as p
from dh_watch_test import say, press, go
from dh_interact_test import check

bay = lambda: p.sub(unreal.DHHangarSubsystem)
G = {}


def watch(dt):
    b = bay() if p.world() else None
    if not b:
        return
    w, lent = b.get_way(), b.is_open()
    if G.get('w') != w or G.get('lent') != lent:
        G.setdefault('ms', []).append((G.get('leg', ''), round(w, 2), round(dt * 1000)))
    todo = G.get('at') or []
    if todo and (w >= todo[0] if G['up'] else w <= todo[0]):
        p.shot('glass_%s_%02d_' % (G['leg'], round(todo.pop(0) * 100)))()
    if lent and not G.get('lent') and G.get('up'):
        G['n'] = 0
    if lent and 'n' in G:
        G['n'] += 1
        if G['n'] in (2, 60):
            p.shot('glass_%s_%s_' % (G['leg'], 'covered' if G['n'] == 2 else 'real'))()
    G['w'], G['lent'] = w, lent


def leg(name, up, at):
    return lambda: (G.update(leg=name, up=up, at=list(at)), G.pop('n', None))


def glass():
    G.clear()

    def told():
        for k in ('in', 'back', 'out'):
            t = [m for l, w, m in G['ms'] if l == k]
            say('%s: %d frames, middle %d ms, longest %s' % (k, len(t), sorted(t)[len(t) // 2] if t else 0, sorted(t)[-5:]))
    at = lambda: p.pc().get_view_target() == p.me()
    go([(2.5, lambda: G.update(hook=unreal.register_slate_post_tick_callback(watch))), (3.0, press('I')), (5.0, press('Q')), (6.5, p.shot('glass_page')), (7.4, leg('in', True, (.08, .3, .55, .8))), (7.5, press('E')),
        (13.0, lambda: check(bay().is_open(), 'the view is lent to the bay')), (14.0, leg('back', False, (.9, .6, .3))), (14.1, press('Q')), (19.0, lambda: check(not bay().is_open() and bay().get_way() == 0, 'the page before has the view again')), (19.1, p.shot('glass_page2')),
        (20.0, leg('again', True, ())), (20.1, press('E')), (24.0, leg('out', False, (.6,))), (24.1, press('I')), (27.0, lambda: check(at() and bay().get_way() == 0, 'closed: she has her own eyes')), (27.1, p.shot('glass_out')),
        (28.0, leg('quick', True, ())), (28.1, press('I')), (28.9, press('Q')), (29.2, press('E')), (29.5, press('Q')), (29.8, press('E')), (32.5, lambda: check(bay().is_open(), 'back and forth in haste: it is there')), (33.0, press('I')), (35.0, lambda: check(at(), 'and closed again')),
        (35.2, lambda: unreal.unregister_slate_post_tick_callback(G.pop('hook'))), (35.4, told)])


glass.long = 140
TESTS = [glass]


def colours():
    """the filmed picture coloured in each way, and the real one: which of them cannot be told apart?"""
    G.clear()
    s = [(2.5, lambda: G.update(hook=unreal.register_slate_post_tick_callback(watch)))]
    for k, mode in enumerate((0, 1, 2, 3)):
        t = 3 + 7 * k
        s += [(t, leg('mode%d' % mode, True, ())), (t + .1, lambda m=mode: p.cmd('dh.HangarGlass %d' % m)), (t + .2, press('I')), (t + 5.2, press('I'))]
    go(s + [(32, lambda: unreal.unregister_slate_post_tick_callback(G.pop('hook'))), (32.1, lambda: p.cmd('dh.HangarGlass 2'))])


colours.long = 100
