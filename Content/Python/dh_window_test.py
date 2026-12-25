"""The window while the game plays: made small and brought back, the whole screen and not, waiting for the screen and a limit, each with the pictures a
second after it. For r.D3D12.PresentOnSubmissionThread (Config/DefaultEngine.ini): nothing may hang, stay black or crash.
    import dh_window_test as t; t.window()      # 70 seconds"""
import ctypes
import os
import time
import unreal
import dh_play as p
from dh_watch_test import go, press

U = ctypes.windll.user32


def _mine():
    """the largest window of this very program"""
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def each(h, _):
        n = ctypes.c_ulong()
        U.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(n))
        if n.value == os.getpid() and U.IsWindowVisible(ctypes.c_void_p(h)):
            r = (ctypes.c_long * 4)()
            U.GetWindowRect(ctypes.c_void_p(h), r)
            found.append(((r[2] - r[0]) * (r[3] - r[1]), h))
        return True
    U.EnumWindows(each, None)
    return ctypes.c_void_p(max(found)[1])


def window():
    N, old = {}, {}
    C = lambda c: lambda: unreal.SystemLibrary.execute_console_command(p.world(), c)
    frames = lambda: unreal.SystemLibrary.get_frame_count()

    def count(name):
        def f():
            N[name] = (frames(), time.time())
        return f

    def told(name):
        def f():
            n, t = N[name]
            p.LOG.append('%-26s %5.1f pictures a second' % (name, (frames() - n) / max(time.time() - t, .1)))
        return f

    def keep():
        N['h'] = _mine()
        N['big'] = bool(U.IsZoomed(N['h']))
        for v in ('r.VSync', 't.MaxFPS'):
            old[v] = unreal.SystemLibrary.get_console_variable_float_value(v)
        p.LOG.append('present on its own thread: %d' % unreal.SystemLibrary.get_console_variable_int_value('r.D3D12.PresentOnSubmissionThread'))
    show = lambda how: lambda: U.ShowWindow(N['h'], how)
    back = lambda: U.ShowWindow(N['h'], 3 if N['big'] else 9)
    st, t = [(0, p.on_foot), (3, keep)], 4.
    todo = [('as it is', lambda: None, None)]
    for k in range(3):
        todo += [('small', show(6), 1.5), ('back again', back, None), ('F11', press('F11'), None), ('F11 again', press('F11'), None)]
    todo += [('waiting for the screen', C('r.VSync 1'), None), ('not waiting', C('r.VSync 0'), None), ('30 at most', C('t.MaxFPS 30'), None), ('no limit', C('t.MaxFPS 0'), None)]
    for i, (name, step, secs) in enumerate(todo):
        n, s = '%d %s' % (i, name), secs or 3.
        st += [(t, step), (t + s * .35, count(n)), (t + s * .95, told(n))]
        t += s

    def put_back():
        back()
        for v, x in old.items():
            C('%s %g' % (v, x))()
    st += [(t, put_back), (t + .5, p.pic('win_end', 1280, 536)), (t + 2, p.note('end'))]
    go(st)


window.long = 130
