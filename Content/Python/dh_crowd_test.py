"""What a crowd of enemies costs, and what it looks like: 0, 8, 12 and 16 troopers who fight her, on the main avenue.

    import dh_crowd_test as c
    c.cost()                 # a csv of 4 s for each number (Saved/Team/agent6/costs.py 4), a recording of the largest crowd, a picture of each
"""
import unreal
import dh_play as p
import dh_fight_test as f

COUNTS = (0, 8, 12, 16)


def cmd(c):
    return lambda: unreal.SystemLibrary.execute_console_command(p.world(), c)


def cost(counts=COUNTS, trace=True):
    out = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Team/agent6/crowd_%d.utrace'
    seq = [f.IN.LIGHT, f.IN.LIGHT, f.IN.LIGHT, f.IN.HEAVY]
    st, t = [(0, cmd('dh.DaySpeed 0')), (.1, cmd('dh.Hour 11')), (.3, lambda: f.put(p.me(), 0, 0, 0)), (.4, lambda: p.bench().set_invulnerable(True))], 9.

    def lay(n):
        def go():
            b = p.bench()
            b.remove_all()
            b.set_enemy_health(5000)                         # none of them falls: the number stays what it is said to be
            f.put(p.me(), 0, 0, 0)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=0))
            while n and len(f.foes()) < n and b.spawn(0, min(n - len(f.foes()), 8)):
                f.put(p.me(), 0, 0, 0)
            f.place(420, 300. / max(n, 1))()
            b.set_ai(True)
        return go
    for n in counts:
        st += [(t, lay(n)), (t + 4.9, (lambda k: lambda: print('CROWD %d, there are %d' % (k, len(f.foes()))))(n)), (t + 5, cmd('csvprofile start')), (t + 9, cmd('csvprofile stop')), (t + 9.4, p.pic('crowd_%d' % n, 1720, 720))]
        for i in range(24):
            st.append((t + 1 + i * .33, (lambda k: lambda: f.fighter().press(k))(seq[i % 4])))
        t += 11
        if trace and n == max(counts):
            st += [(t, cmd('stat namedevents')), (t + .3, cmd('Trace.File "%s" cpu,frame' % (out % n))), (t + 3.3, cmd('Trace.Stop')), (t + 3.6, cmd('stat namedevents'))]
            t += 4
    f._go(st + [(t, lambda: p.bench().remove_all()), (t + .2, lambda: p.bench().set_invulnerable(False)), (t + .5, f.say)], game=False)


cost.long = 120
