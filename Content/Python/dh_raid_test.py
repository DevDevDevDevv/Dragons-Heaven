"""How often bands are met: import dh_raid_test as r; r.count(120)
Lets the desert run by faster and writes down, for so many seconds, how many bands ride about and what the next ones are waiting for. Run it with dh_chain."""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_sky_test as t
import dh_convoy_test as c
import dh_stage4_test as f


def count(seconds=60, spot='desert', fast=8):
    S = dict(street=set(), wild=set(), most=0)

    def look():
        r = f.wild().report()
        s = r[r.rfind('street '):].replace(',', '').split()                 # street <force> in <s> wild <force> in <s>
        for k, v in (('street', s[1]), ('wild', s[5])):
            if v != '0':
                S[k].add(v)
        S['last'] = ' '.join(s)
        S['most'] = max(S['most'], c.bands().report().count('Raiders'))

    q = [(.4, lambda: p.cmd('dh.DaySpeed 0')), (.5, lambda: p.cmd('dh.Hour 11')), (1, t.stand(spot)), (2.5, t.stand(spot)), (2.8, look), (2.9, lambda: w.say('at first: ' + S['last'])), (3, lambda: p.cmd('slomo %s' % fast))]
    # the clock of this list is real time or game time, so every row is also marked with the time in the world
    q += [(3.2 + i, look) for i in range(seconds)]
    end = 3.5 + seconds
    q += [(end, lambda: w.say('world %.0f s: in the streets %d, in the desert %d, raider bands at once %d; %s' % (unreal.GameplayStatics.get_time_seconds(p.world()), len(S['street']), len(S['wild']), S['most'], S['last']))),
          (end + .1, lambda: w.say(c.bands().report())), (end + .2, lambda: p.cmd('slomo 1')), (end + .4, lambda: p.cmd('dh.DaySpeed 1')), (end + .6, lambda: w.say('over'))]
    w.go(q)
