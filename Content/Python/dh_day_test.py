"""The shade by day and the light at night, always from the same places (dh_day.py, sky.json).
    import dh_day_test as t;  t.look('before'), t.look('after')      # Saved/Screenshots/WindowsEditor/dy_<name>_<place>.png"""
import unreal
import dh_play as p
import dh_trailer as c
import dh_duel_test as d
from dh_watch_test import go

V = unreal.Vector
# hour, she stands, the eye (x, y, above the ground), looks at (x, y, above the ground)
PLACES = [('arch', 9.5, (85000, 3400), (85800, 2700, 220), (88800, 3300, 650)), ('eaves', 11., (91500, 3200), (92700, 3600, 200), (93700, 4300, 420)), ('tower', 16.4, (131500, 3000), (130500, 3000, 330), (140000, 3000, 1500)), ('towerside', 14.5, (140000, -6200), (140000, -7000, 330), (140000, 3000, 1300)), ('street', 9.5, (90000, 2800), (89400, 2800, 260), (100000, 2900, 500)),
          ('front', 15.0, (133800, -500), (133500, -800, 220), (134100, -3200, 420)), ('desert', 9.5, (3500, -8000), (3000, -8400, 260), (9000, -4500, 150)), ('gold', 17.4, (90000, 2800), (89400, 2800, 260), (100000, 2900, 500)),
          ('nightstreet', 22.0, (90000, 2800), (89400, 2800, 260), (100000, 2900, 500)), ('nighttower', 22.0, (131500, 3000), (130500, 3000, 330), (140000, 3000, 1500)), ('nightdesert', 23.0, (3500, -8000), (3000, -8400, 260), (9000, -4500, 150))]


def look(name, only=None):
    """only: the names of some places"""
    def f():
        s = [(.2, lambda: p.cmd('DisableAllScreenMessages')), (.3, lambda: p.cmd('dh.Music 0')), (.4, lambda: p.cmd('dh.DaySpeed 0')), (.8, lambda: p.sub(unreal.DHConvoySubsystem).set_editor_property('bQuiet', True)),
             (.9, lambda: p.sub(unreal.DHEncounterSubsystem).set_editor_property('bQuiet', True)), (2., p.on_foot)]
        t = 2.6
        for k, hour, at, e, to in [q for q in PLACES if not only or q[0] in only]:
            def there(hour=hour, at=at):
                h = p.pc().get_hud()
                if h:
                    h.set_editor_property('show_hud', False)
                p.cmd('dh.Hour %s' % hour)
                c.stand(at[0], at[1], 0.)()

            def see(e=e, to=to):
                c.aim(V(e[0], e[1], d.ground(e[0], e[1]) + e[2]), V(to[0], to[1], d.ground(e[0], e[1]) + to[2]), 74.)
                p.pc().set_view_target_with_blend(c.eye())
            s += [(t, there), (t + 1.5, see), (t + 3.4, see), (t + 4.6, lambda k=k: p.cmd('shot filename=dy_%s_%s' % (name, k)))]
            t += 5.2
        go(s + [(t, lambda: p.cmd('EnableAllScreenMessages')), (t + .3, lambda: None)])
    f.long = 120
    return f
