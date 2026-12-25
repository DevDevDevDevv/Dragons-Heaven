"""Her own songs (DHMusic). First with tones of ours from Saved/Team/agent5/tones, then with what really lies in the folder Music.

    import dh_music_test as t
    t.places()   # the city, one song after the other, a fight and back again
    t.desert()   # the desert with the real folder"""
import re
import unreal
import dh_play as p
import dh_fight_test as f
import dh_many_test as m
from dh_watch_test import say, go
from dh_interact_test import check
from dh_sound_test import tape

G = {}
report = lambda: str(p.sub(unreal.DHMusicSubsystem).report())
second = lambda: float((re.search(r'at (-?[\d.]+) of', report()) or [0, -1])[1])
title = lambda: (re.search(r': (.+?), (?:plays|opens)', report()) or [0, ''])[1]


def plays(key, note):
    def do():
        r = report()
        check(r.startswith(key + ': ') and ', plays at' in r, '%s: %s' % (note, r))
        G[note] = (title(), second())
    return do


def places():
    G.clear()
    go([(2.4, lambda: p.cmd('dh.MusicFolder Saved/Team/agent5/tones')), (2.5, lambda: f.put(p.me(), 0, 0, 0)), (2.6, lambda: m.strong(True)), (8, plays('City', 'first')), (22, plays('City', 'second')),
        (22.1, lambda: check(G['first'][0] != G['second'][0], 'another song after the first: %s, %s' % (G['first'][0], G['second'][0]))),
        (23, m.lay('blades', 3)), (30, plays('Fight', 'fight')), (31, m.gone), (31.1, lambda: say(report())), (52, lambda: say(report())), (54, plays('City', 'after')), (55, lambda: m.strong(False))])


def desert():
    G.clear()

    def out():
        X, Y = 1060., -900.
        p.me().set_actor_location(unreal.Vector(X * 100, Y * 100, f.ground(X, Y) + 120), False, True)
    go(sorted([(2.5, out)] + tape('music', 12, 1)(9) + [(8, plays('Desert', 'early')), (20, plays('Desert', 'late')), (20.1, lambda: check(10 < G['late'][1] - G['early'][1] < 14, 'it runs on at its own speed: %.1f s in 12' % (G['late'][1] - G['early'][1]))),
        (21, p.shot('music_desert')), (22, lambda: say(report()))], key=lambda q: q[0]))


places.long, desert.long = 150, 90
TESTS = [places, desert]
