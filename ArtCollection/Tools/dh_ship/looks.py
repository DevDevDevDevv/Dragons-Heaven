"""writes where to stand and where to look in every room and in the station: Saved/Team/ship_looks.json, read by Content/Python/dh_inside_test.py"""
import json
import os
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import inside
import station
P = {r['id']: [[list(map(float, a)), list(map(float, b))] for a, b in inside.stands(r)] for r in inside.P['rooms']}
S = {k: [list(map(float, v[0])), list(map(float, v[1]))] for k, v in station.VIEWS.items()}
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Saved', 'Team', 'ship_looks.json')
json.dump(dict(ship=P, station=S), open(f, 'w'), indent=0)
print('looks:', sum(map(len, P.values())), 'in the ship,', len(S), 'in the station')
