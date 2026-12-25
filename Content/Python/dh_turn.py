"""The combined test run after a build: the tests of every thread in one turn of the editor, one after another.

Each thread keeps a file Saved/Team/turn/<thread>.py that names its tests, and may change it at any time without the editor:
    import dh_cover_test as c
    TESTS = [c.low, lambda: c.survey(16)]                        each one a test that begins play by itself and ends it (dh_watch_test.go)
Whoever builds runs them all:   import dh_turn; dh_turn.go()     (or go('cover', 'store') for some)
What each printed is then in Saved/Team/turn/<thread>.txt, a line for each thread is in COORDINATION.md, and the lock of the editor is
deleted. The files stay, so that the same tests run again after the next build; a test that takes longer than LONG is ended, unless it says
how long it may take: my_test.long = 400 (seconds, on the function that stands in TESTS)."""
import glob
import importlib
import os
import time
import unreal
import dh_chain
import dh_play as p

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
HERE, LOG, LOCK, BOOK = ROOT + 'Saved/Team/turn/', ROOT + 'Saved/Logs/MyProject.log', ROOT + 'Saved/Locks/editor.txt', ROOT + 'COORDINATION.md'
LONG = 200.0
T = globals().get('T') or {'h': None, 'since': None, 'long': LONG}      # kept when somebody reloads this while a turn is running: its end was lost otherwise
BAD = ('WRONG', 'failed', 'Traceback', 'Error:', 'TOO LONG')


def _over():
    """a test whose steps are through but which does not end its play (everything begun with dh_fight_test._go) used to wait for its limit and lose what it wrote"""
    if not T['since'] or not p.world():
        T.update(ran=False)
    elif not p.done():
        T.update(ran=True, idle=time.time())
    elif T.get('ran') and time.time() - T['idle'] > 8:
        T.update(ran=False, since=None)
        for l in p.LOG:
            print(l)
        print('TEST OVER')
        p.LOG.clear()
        p.throttle(True)
        p.end()


def _watch(dt):
    _over()
    if T['since'] and time.time() - T['since'] > T['long']:
        T['since'] = None
        print('TOO LONG, ended after %.0f s' % T['long'])
        p.throttle(True)
        p.end()


def _hand_out(names, unread):
    """cuts the log at the marks and gives every thread its own part"""
    unreal.unregister_slate_post_tick_callback(T['h'])
    T.update(h=None, since=None)
    with open(LOG, encoding='utf-8', errors='replace') as f:
        lines = f.read().split('TURN BEGINS')[-1].split('\n')
    who, parts = None, {n: [] for n in names}
    for l in lines:
        if 'TURN OF ' in l:
            who = l.split('TURN OF ')[1].strip()
        elif who in parts and ('LogPython' in l or 'Error:' in l):
            parts[who].append(l.split('LogPython: ')[-1])
    told = ['', '### Combined test run, %s' % time.strftime('%d %B, %H:%M')]
    for n, q in parts.items():
        with open(HERE + n + '.txt', 'w', encoding='utf-8') as f:
            f.write('\n'.join(q))
        bad = [l for l in q if any(b in l for b in BAD)]
        told.append('- %s: %d tests ran, %d checks ok, %d lines to look at (Saved/Team/turn/%s.txt)%s' % (n, sum('TEST OVER' in l for l in q), sum(' ok ' in ' ' + l for l in q), len(bad), n, ''.join('\n    ' + l.strip()[:200] for l in bad[:6])))
    told += ['- %s: NOT RUN, its file cannot be read: %s' % u for u in unread]
    with open(BOOK, 'a', encoding='utf-8', newline='') as f:
        f.write('\n'.join(told) + '\n')
    if os.path.exists(LOCK):
        os.remove(LOCK)
    print('TURN OVER')


def _read(n):
    with open(HERE + n + '.py', encoding='utf-8') as f:
        code = compile(f.read(), n + '.py', 'exec')
    space = {}
    exec(code, space)
    for m in {id(v): v for v in space.values() if getattr(v, '__spec__', None) and v.__name__.startswith('dh_') and v.__name__ not in ('dh_turn', 'dh_chain', 'dh_play')}.values():
        importlib.reload(m)                                      # what was written since the last turn counts
    space = {}
    exec(code, space)
    return list(space['TESTS'])


def go(*only):
    if p.world() or (dh_chain.Q['h'] and dh_chain.Q['left']):      # with nothing left, the chain only counts its last seconds: a new one may take its place
        # a second start would throw away what is left of the first one's list (happened twice on 24 December)
        print('TURN REFUSED: another turn or a play is running, nothing was started. Wait for its TURN OVER.')
        return []
    names = list(only) or sorted(os.path.basename(f)[:-3] for f in glob.glob(HERE + '*.py'))      # in the order asked for
    todo, ready, unread = [], [], []
    print('TURN BEGINS')
    for n in names:
        if only and n not in only:
            continue
        try:
            tests = _read(n)
        except Exception as e:
            unread.append((n, e))
            print('TURN: %s cannot be read: %s' % (n, e))
            continue
        ready.append(n)
        for i, t in enumerate(tests):
            def one(t=t, n=n, first=i == 0):
                if first:
                    print('TURN OF ' + n)
                T['since'], T['long'] = time.time(), getattr(t, 'long', LONG)
                t()
            todo.append(one)
    if todo:
        def last():
            T['since'] = None
            _hand_out(ready, unread)
        T['h'] = T['h'] or unreal.register_slate_post_tick_callback(_watch)
        dh_chain.go(todo + [last])
    return ready
