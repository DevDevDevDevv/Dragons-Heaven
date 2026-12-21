"""Frame-time A/B tests during play: run([(name, [cvars on], [cvars to restore]), ...]) then report()."""
import unreal
import dh_scene as ds

B = {'h': None, 'q': [], 'i': 0, 'n': 0, 'dt': [], 'out': []}
SETTLE, TAKE = 25, 45


def cmd(c):
    w = ds.pie_world()
    unreal.SystemLibrary.execute_console_command(w, c, unreal.GameplayStatics.get_player_controller(w, 0))


def _tick(dt):
    if not ds.pie_world() or B['i'] >= len(B['q']):
        return stop()
    name, on, off = B['q'][B['i']]
    if B['n'] == 0:
        for c in on:
            cmd(c)
        B['dt'] = []
    B['n'] += 1
    if B['n'] > SETTLE:
        B['dt'].append(dt)
    if B['n'] >= SETTLE + TAKE:
        d = sorted(B['dt'])
        B['out'].append((name, d[len(d) // 2] * 1000))
        for c in off:
            cmd(c)
        B['i'] += 1
        B['n'] = 0


def run(q):
    stop()
    B.update(q=q, i=0, n=0, out=[])
    B['h'] = unreal.register_slate_post_tick_callback(_tick)


def stop():
    if B['h']:
        unreal.unregister_slate_post_tick_callback(B['h'])
        B['h'] = None


def report():
    for n, ms in B['out']:
        print('%6.1f ms  %5.1f fps  %s' % (ms, 1000 / ms, n))
    print('done' if B['i'] >= len(B['q']) else 'running %d/%d' % (B['i'], len(B['q'])))
