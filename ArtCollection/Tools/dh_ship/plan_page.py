"""The floor plan as a page to look at: python plan_page.py OUT.html   (reads Content/DragonsHeaven/Data/airship.json, form in plan_page.html)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, '..', '..', '..', 'Content', 'DragonsHeaven', 'Data', 'airship.json'), encoding='utf-8'))
at = {p['id']: p['at'] for p in P['places']}
desk = dict(checkpoint='checkpoint.gate', post4='post4.gate', trophy='trophy.guard1', inner='inner.gate1', anteroom='anteroom.right', command='command.door1')
take = lambda d, *k: {i: d[i] for i in k if i in d and d[i] not in (None, [], {})}
label = dict(trophy=[14, -46, 34, -38], cargo=[18, -20, 42, -6], hold=[63, -12, 85, 0], engine=[-60, -8, -38, 4], ribwalk=[40, 46, 76, 52], crewhall=[-20, 6, 18, 24], mess=[-29, -26, -15, -12], archive=[-39, -10, -25, -4],
             command=[84, -14, 104, 14], promenade=[42, 50, 73, 60], dome=[53, 53, 71, 61], checkpoint=[63, -3, 79, 4], workshop=[38, 18, 59, 27], sickbay=[56, 8, 83, 20], comms=[56, 8, 83, 20], wardroom=[24, 13, 48, 24],
             training=[45, -26, 68, -10], washS=[-9, 40, 20, 54], spares=[-9, 40, 20, 54], cabins=[-9, 40, 20, 54], towerfoot=[-59, 2, -33, 14], roof=[-73, -10, -47, 10], enginecontrol=[-58, -8, -34, 8], kit=[-3, -26, 19, -15], garden=[-6, -44, 30, -38], cable=[37, -52, 61, -44], smithy=[-9, -54, 20, -46], inner=[63, -9, 83, -4])
data = dict(decks=P['decks'], loops=P['loops'],
            rooms=[dict(take(r, 'id', 'name', 'zone', 'box', 'z', 'h', 'use', 'outline', 'up', 'levels', 'wells', 'landmark', 'story', 'optional'), label=label.get(r['id'], r['box'])) for r in P['rooms']],
            doors=[take(d, 'a', 'b', 'from', 'to', 'along', 'w', 'kind', 'lock') for d in P['doors']],
            stairs=[dict(take(s, 'id', 'box', 'floors', 'top'), doors=[take(d, 'room', 'from', 'to', 'along', 'w', 'lock') for d in s['doors']]) for s in P['stairs']],
            flights=P['flights'], lifts=P['lifts'], ladders=[dict(take(l, 'id', 'at', 'z', 'a', 'b', 'lock'), stops=l['stops']) for l in P['ladders']],
            keys=P['keys'], checkpoints=[dict(c, at=at[desk[c['room']]]) for c in P['checkpoints']], routes=[dict(r, points=[[round(v, 1) for v in p] for p in r['points']]) for r in P['routes']],
            vents=[take(v, 'id', 'points', 'openings') for v in P['vents']], ways=P['ways'], chests=[take(c, 'at', 'table') for c in P['chests']])
for r in data['rooms']:
    for k in r.get('levels', []):
        k.pop('rails', None)
page = open(os.path.join(HERE, 'plan_page.html'), encoding='utf-8').read().replace('/*DATA*/', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write(page)
print(len(page) // 1024, 'KB')
