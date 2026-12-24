"""how long a room takes to build, and where the time goes: run.ps1 'dh_ship\\time_room.py' "mess" """
import cProfile
import os
import pstats
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import inside
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
for n in a:
    if n in inside.ROOMS:
        p = cProfile.Profile()
        p.runcall(inside.room, inside.ROOMS[n], False)
        print(n)
        pstats.Stats(p, stream=sys.stdout).sort_stats('tottime').print_stats(14)
