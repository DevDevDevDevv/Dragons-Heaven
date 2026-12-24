"""av_moves_table.py : prints the paths of av_moves.py for DHClimbComponent.cpp, cm ahead and up of the edge at every thirtieth of a second"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import av_moves as M
for n, K in M.EDGES.items():
    N = int(round(K['T'] * 30))
    P = [M.path(n, K['T'] * i / N) * 100 for i in range(N + 1)]
    print('TABLE', n, K['T'], N + 1, ', '.join('{%.1ff, %.1ff}' % (a, b) for a, b in P))
