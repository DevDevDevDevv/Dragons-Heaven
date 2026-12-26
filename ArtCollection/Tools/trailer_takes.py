"""trailer_takes.py: every film in Saved/Films/roll that is not in takes.json yet is written there. python trailer_takes.py <build>"""
import json, os, sys, time
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Saved', 'Films', 'roll')) + os.sep
SIZE = dict(wide='2560x1440', hd='1920x1080', up='1080x1920')
# scene: (shot of Video 1 or '', what, place, hour)
WHAT = {
    's01': ('1', 'the needle before the rising sun', 'east rim of the canyon', '6:41'), 's02': ('2', 'speeder from above', 'dunes between canyon and needle', '6:54'),
    's03': ('3', 'speeder comes at the camera', 'sand west of the canyon', '6:45'), 's04': ('4', 'the walled city far off', 'desert west of the gate', '7:15'),
    's05': ('5', 'she looks at the needle and gets on', 'crest west of the canyon', '7:45'), 's06': ('6', 'the foot of the Castellan', 'dune crest', '8:30'),
    's07': ('7', 'banded cliffs and the arched wall', 'canyon', '9:00'), 's08': ('8', 'Tollkeeper from hand to head', 'open sand', '9:20'), 's09': ('9', 'drawn dust', 'dunes', '9:40'),
    's10': ('10', 'ride towards the needle', 'dunes', '10:00'), 's11': ('11', 'the buried hull', 'dune sea', '10:45'), 's12': ('12', 'from the dunes into the canyon', 'canyon', '12:30'),
    's13': ('13', 'she on the rim, a mech far below', 'rim above the arched wall', '14:00'), 's14a': ('14A', 'she walks to the needle', '400 m from the needle', '15:30'),
    's14b': ('14B', 'look up at its foot', 'foot of the needle', '15:40'), 's15': ('15', 'water', 'Whale Pool', '16:06'), 's16': ('16', 'raiders on the horizon', 'edge of Whale Pool', '16:20'),
    's17': ('17', 'the storm comes', 'open desert', '16:45'), 's17b': ('17', 'the Castellan walks into the storm', 'open desert', '16:45'), 's18': ('18', 'inside the storm', 'open desert', '16:45'),
    's19': ('19', 'through the gate', 'west gate', '17:20'), 's20a': ('20A', 'the market', 'market street', '17:40'), 's20b': ('20B', 'the roofs', 'city', '17:50'), 's20bn': ('20B', 'the roofs with lit windows', 'city', '19:30'),
    's21': ('21', 'nightfall over the city', 'desert outside the wall', '17:50 to 19:10'), 's22': ('22', 'the city as one small light', 'canyon rim', '20:30'), 's23': ('23', 'the ride away', 'dune sea', '21:30'),
    'v11_tram2': ('', 'the train leaves its stop', 'city', 'night'), 't_canyon': ('', 'beside the speeder', 'canyon', 'midday'), 't_past': ('', 'speeder past the camera', 'canyon', 'midday'),
    't_brink': ('', 'she runs to the rim', 'plateau rim', 'day'), 't_market': ('', 'she walks through the market', 'city', '18:27'), 't_foot2': ('', 'the mech comes, she waits', 'red spires', '17:24'),
    't_parts': ('', 'leg, engines, head', 'red spires', 'sunset'), 't_boost': ('', 'the engines light up', 'red spires', 'nightfall'), 't_end2': ('', 'she and the Castellan before the sun', 'red spires', '17:27'),
    't_rush': ('', 'two mechs clash', 'canyon', 'midday'), 't_blows': ('', 'exchange of blows', 'canyon', 'midday'), 't_finish': ('', 'the last blow', 'canyon', 'midday'),
    't_hunt': ('', 'chase from the front (speeders run into each other)', 'western desert', 'sunset'), 't_huntside': ('', 'chase from the side', 'western desert', 'sunset'),
    'v14_turn': ('V14', 'empty site of the settlement, from the turn', 'dry valley', '16:12'), 'v14_road': ('V14', 'empty site, from the resting place', 'dry valley', '9:12'),
    'v14_down': ('V14', 'empty site, from the upper gate', 'dry valley', '17:30'), 'v14_air': ('V14', 'empty site, from the air', 'dry valley', '16:12'), 'v14_day': ('V14', 'one day over the empty slope', 'dry valley', '6:12 to 20:24'),
}
J = json.load(open(R + 'takes.json', encoding='utf-8'))
build = sys.argv[1] if len(sys.argv) > 1 else '?'
for f in sorted(os.listdir(R)):
    k = f[:-4]
    if not f.endswith('.mp4') or k in J or '_' not in k:
        continue
    parts = k.split('_')
    n = 1
    if parts[-1][:1] == 'n' and parts[-1][1:].isdigit():                                 # <scene>_<size>_n2 is the second take
        n = int(parts.pop()[1:])
    size, name = parts[-1], '_'.join(parts[:-1])
    if size not in SIZE or name not in WHAT:
        print('left out', k)
        continue
    shot, what, place, hour = WHAT[name]
    J[k] = dict(file=f, shot=shot, take=n, what=what, place=place, hour=hour, date=time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(R + f))), build=build, size=SIZE[size], fps=30,
                kind='staged', state='not reviewed', sound='game sounds listed in %s.sounds.json' % k if os.path.exists(R + k + '.sounds.json') else 'none')
    print('new', k)
json.dump(J, open(R + 'takes.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
