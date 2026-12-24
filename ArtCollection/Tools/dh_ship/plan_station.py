# The station: 320 by 440 m of flat desert, X east, Y south, 0,0 its middle, where the ship stands with its nose to the north. Run by plan.py.
# A point x, y of the ship lies at (y, -x) here before the flight, and at (-y, x) after it.
S = dict(at=[232, -1340, 3.2], half=[158, 218], wall=6.0, buildings=[], doors=[], props=[], places={}, crew=[], searchlights=[], cameras=[], gates=[], routes=[], lights=[], vehicles=[])


def in_station(x, y):
    return round(y, 2), round(-x, 2)


def building(id, name, x0, x1, y0, y1, h, look, light=0.5):
    S['buildings'].append(dict(id=id, name=name, box=[x0, y0, x1, y1], h=h, look=look, light=light))


def sdoor(id, b, x, y, w=1.8, h=2.6, lock=None):
    """A door in the wall of a building."""
    B = next(q for q in S['buildings'] if q['id'] == b)['box']
    along = 'x' if min(abs(x - B[0]), abs(x - B[2])) < 0.01 else 'y' if min(abs(y - B[1]), abs(y - B[3])) < 0.01 else None
    if not along:
        bad('door %s is not in a wall of %s' % (id, b))
    S['doors'].append(dict(id=id, building=b, at=[x, y], along=along, w=w, h=h, lock=lock))


def sprop(kind, x, y, yaw=0, l=1.0, w=1.0, h=1.0, z=0.0):
    S['props'].append([kind, None, x, y, z, yaw % 360, l, w, h])


def splace(id, x, y, yaw, duty, z=0.0):
    if id in S['places']:
        bad('two places of the station are called ' + id)
    S['places'][id] = dict(id=id, at=r2((x, y, z)), yaw=yaw % 360, duty=duty)


def sman(id, unit, zone, tour, with_=None):
    S['crew'].append(dict(id=id, unit=unit, zone=zone, tour=[dict(place=t[0], duty=t[1] or S['places'][t[0]]['duty'], secs=[t[2], t[3]]) for t in tour], **({'with': with_, 'side': [-1.0, 1.1]} if with_ else {})))


def sbeat(id, unit, zone, stops, partner=None):
    sman(id, unit, zone, [(s, 'Look', *((0, 3) if i % 2 else (3, 9))) for i, s in enumerate(stops)])
    if partner:
        sman(id + 'b', partner, zone, [(stops[0], 'Look', 0, 1)], id)


# zones: the alarm goes from one to its neighbours
S['zones'] = [('Gate', 'Gate and yard', ['Yard', 'Cargo', 'Fuel']), ('Yard', 'Maintenance yard', ['Gate']), ('Cargo', 'Cargo side', ['Gate', 'Apron']), ('Fuel', 'Fuel store', ['Gate', 'Apron']), ('Apron', 'Apron', ['Cargo', 'Fuel'])]
S['areas'] = dict(Gate=[[-158, 150, -34, 218], [40, 150, 158, 218]], Yard=[[-34, 100, 40, 218]], Cargo=[[-158, -130, -34, 150]], Fuel=[[34, -130, 158, 150]], Apron=[[-158, -218, 158, -130], [-34, -130, 34, 100]])

building('gatehouse', 'Gatehouse', -24, -12, 200, 212, 5, 'Thick walls, a slit, a barrier in the colours of the Empire.', 0.8)
building('barracks', 'Garrison barracks', -152, -112, 158, 206, 8, 'Long, whitewashed, bunks behind small windows, washing on a line.', 0.5)
building('post', 'Station command', 62, 98, 168, 204, 10, 'Two floors with the mast of the radio on it, a balcony that sees the whole yard.', 0.7)
building('works', 'Maintenance house', -30, 12, 166, 196, 7, 'Roller doors, chains, a rotor on trestles; at the back a small door nobody guards.', 0.45)
building('store', 'Warehouse', -152, -112, -78, 6, 11, 'Rows of crates up to the roof, a crane, the smell of oil and coffee.', 0.3)
building('pumps', 'Pump house', 118, 144, 112, 140, 6, 'Water for the ship. The pipe that feeds it comes in from the desert, as high as a person who stoops.', 0.3)
sdoor('gatehouse.door', 'gatehouse', -12, 206)
sdoor('barracks.door1', 'barracks', -112, 170, 2.4)
sdoor('barracks.door2', 'barracks', -112, 196, 2.4)
sdoor('post.door', 'post', 62, 186, 2.0)
sdoor('post.back', 'post', 98, 176, 1.6, 2.4, dict(id='station.post', pins=4))
sdoor('works.gate', 'works', -14, 166, 8, 5.5)
sdoor('works.south', 'works', 4, 196, 1.6, 2.4)
sdoor('works.side', 'works', 12, 174, 1.6, 2.4, dict(id='station.works', pins=3))
sdoor('store.west', 'store', -152, -40, 6, 5)
sdoor('store.east', 'store', -112, -30, 7, 6)
sdoor('store.small', 'store', -112, -70, 1.6, 2.4, dict(id='station.store', pins=3))
sdoor('store.south', 'store', -140, 6, 1.8)
sdoor('pumps.door', 'pumps', 118, 126, 1.8)
# openings in the outer wall: the gate, the cargo gate, a gap behind the tanks, the pipe
S['gates'] = [dict(id='main', at=[0, 218], w=14, kind='gate'), dict(id='cargo', at=[-158, -40], w=8, kind='gate'), dict(id='gap', at=[158, -96], w=1.6, kind='gap'),
              dict(id='pipe', at=[158, 132], w=1.8, h=1.5, kind='pipe', to=[142.5, 132], out=[176, 132])]

# things that stand about. On the open ground nobody can hide: so the crates, the tanks and the walls are the ways through
for y in (-28, 2, 32, 62):
    sprop('fuel_tank', 128, y, 0, 21, 21, 12)
sprop('fuel_wall', 111.5, 17, 90, 118, 0.5, 1.2)
for i, (x, y, l, w, h) in enumerate(((104, -60, 8, 3, 2.8), (112, -72, 8, 3, 2.8), (140, -80, 8, 3, 5.6), (124, -92, 6, 3, 2.8), (106, -96, 8, 3, 2.8), (88, -84, 6, 3, 1.4), (76, -98, 6, 3, 2.8), (58, -90, 5, 3, 1.4), (44, -100, 4, 3, 1.4),
                                     (-104, -52, 8, 3, 2.8), (-106, -12, 8, 3, 2.8), (-99, 10, 6, 3, 5.6), (-90, -62, 6, 3, 1.4), (-104, 34, 8, 3, 2.8), (-122, 28, 8, 3, 5.6), (-140, 40, 8, 3, 2.8), (-118, 60, 8, 3, 2.8), (-100, 88, 6, 3, 1.4), (-134, 92, 8, 3, 2.8), (-112, 118, 8, 3, 2.8),
                                     (-60, 156, 6, 3, 2.8), (-52, 172, 6, 3, 1.4), (-70, 190, 8, 3, 2.8), (-44, 204, 4, 2, 1.4), (30, 160, 6, 3, 1.4), (36, 178, 6, 3, 2.8), (28, 202, 6, 3, 1.4), (112, 160, 8, 3, 2.8), (126, 176, 8, 3, 2.8), (140, 200, 8, 3, 2.8), (110, 208, 8, 3, 1.4),
                                     (-60, -168, 8, 3, 2.8), (-40, -190, 6, 3, 1.4), (52, -176, 8, 3, 2.8), (76, -196, 8, 3, 2.8), (-92, -150, 8, 3, 2.8), (100, -150, 6, 3, 1.4), (-120, -110, 8, 3, 2.8), (-136, -196, 8, 3, 5.6), (134, -190, 8, 3, 5.6))):
    sprop('container' if h > 2 else 'crates', x, y, (0, 90)[i % 2], l, w, h)
for x, y in ((-150, -210), (150, -210), (-150, 210), (150, 150), (-150, 104), (-62, -210)):
    sprop('watch_tower', x, y, 0, 5, 5, 9)
for x in (-40, -20, 20, 40):
    sprop('barrier_block', x, -142, 90, 3, 1, 1.1)
sprop('gantry', 8, 128, 90, 40, 3.2, 5)
sprop('flag', -30, 212, 0, .6, .6, 16)

splace('gate.left', -8.6, 214, 90, 'Guard')
splace('gate.right', 8.6, 214, 90, 'Guard')
splace('gate.barrier', -3, 204, 90, 'Order')
splace('gate.desk', -16, 205, 0, 'Look')
splace('yard.1', 40, 212, 90, 'Look')
splace('yard.2', 48, 158, -90, 'Look')
splace('yard.3', -40, 158, -90, 'Look')
splace('yard.4', -44, 212, 90, 'Look')
splace('post.balcony', 58.5, 192, 180, 'Order')
splace('post.talk1', 56.2, 189, 50, 'Talk')            # their backs to the way that comes from the pipe
splace('post.talk2', 57.8, 189, 130, 'Talk')
splace('post.radio', 90, 198, 0, 'Work')
splace('post.map', 78, 186, 0, 'Write')
splace('barracks.talk1', -108, 183, 90, 'Talk')
splace('barracks.talk2', -108, 184.6, -90, 'Talk')
splace('barracks.door', -108, 172, 0, 'Look')
splace('barracks.in', -130, 184, 0, 'Look')
splace('works.bench', -26, 180, 180, 'Work')
splace('works.rotor', -8, 184, 90, 'Work')
splace('works.gate', -14, 161, -90, 'Look')
splace('gantry.foot', 4.6, 150, 90, 'Guard')
splace('gantry.pipe', -20, 140, -90, 'Work')
splace('gantry.walk', 24, 140, 0, 'Look')
splace('store.tally', -116, -22, 90, 'Write')
splace('store.stack1', -146, -10, 180, 'Carry')
splace('store.stack2', -118, -46, 0, 'Carry')
splace('store.mid', -133, -34, 90, 'Look')
splace('bridge.foot', -103, -34, 180, 'Guard')
splace('bridge.set', -101, -25, 0, 'Carry')
splace('cargo.gate', -154, -34, 180, 'Guard')
splace('cargo.corner', -155, 3, 90, 'Look')
splace('cargo.1', -106, 76, 90, 'Look')
splace('cargo.2', -146, 76, 180, 'Look')
splace('cargo.3', -146, 14, -90, 'Look')
splace('cargo.4', -99, -100, -90, 'Look')
splace('cargo.under', -60, 20, 0, 'Look')
splace('fuel.1', 106, -44, 0, 'Look')
splace('fuel.2', 106, 80, 90, 'Look')
splace('fuel.3', 148, 90, 0, 'Look')
splace('fuel.4', 148, -50, -90, 'Look')
splace('fuel.valve', 116.4, 48, 0, 'Crank')
splace('fuel.under', 60, 30, 180, 'Look')
splace('pumps.wheel', 133, 116.5, -90, 'Crank')
splace('hatch.foot', 23, -80, 60, 'Look')
splace('hatch.legs', 12, -100, 180, 'Work')
splace('ramp.left', -9, -138, -90, 'Guard')
splace('ramp.right', 9, -138, -90, 'Guard')
splace('ramp.sergeant', -4, -146, -90, 'Order')
splace('ramp.tech', 14, -146, 180, 'Write')
splace('apron.1', -100, -170, 180, 'Look')
splace('apron.2', 20, -206, -90, 'Look')
splace('apron.3', 104, -168, 0, 'Look')
splace('apron.4', 30, -152, 90, 'Look')
splace('apron.row1', -24, -158, 90, 'Drill')
splace('apron.row2', -21, -158, 90, 'Drill')
splace('apron.row3', -18, -158, 90, 'Drill')
splace('apron.row4', -21, -154, -90, 'Order')
for i, (x, y, a) in enumerate(((-150, -210, -90), (150, -210, -90), (-150, 210, 90), (150, 150, 0), (-150, 104, 180), (-62, -210, -90))):
    splace('tower.%d' % (i + 1), x, y, a, 'Guard', 9.0)

sman('gate.guard1', 'Trooper', 'Gate', [('gate.left', None, *G)])
sman('gate.guard2', 'Trooper', 'Gate', [('gate.right', None, *G)])
sman('gate.sergeant', 'Sergeant', 'Gate', [('gate.barrier', None, 40, 80), ('gate.desk', None, 20, 40)])
sbeat('yard.round', 'Trooper', 'Gate', ['yard.1', 'yard.2', 'yard.3', 'yard.4'], 'Trooper')
sman('post.officer', 'Officer', 'Gate', [('post.balcony', None, 40, 80), ('post.map', None, 40, 80)])
sman('post.radio', 'Technician', 'Gate', [('post.radio', None, 60, 120)])
sman('post.talk1', 'Officer', 'Gate', [('post.talk1', None, 60, 120)])
sman('post.talk2', 'Sergeant', 'Gate', [('post.talk2', None, 60, 120)])
sman('barracks.one', 'Trooper', 'Gate', [('barracks.talk1', None, 60, 120)])
sman('barracks.two', 'Trooper', 'Gate', [('barracks.talk2', None, 40, 80), ('barracks.in', None, 20, 40)])
sman('works.one', 'Technician', 'Yard', [('works.bench', None, 30, 60), ('works.rotor', None, 30, 60), ('works.gate', None, 8, 16)])
sman('works.two', 'Technician', 'Yard', [('gantry.pipe', None, 30, 60), ('works.rotor', None, 20, 40)])
sman('gantry.guard', 'Trooper', 'Yard', [('gantry.foot', None, 25, 45), ('gantry.walk', None, 24, 40)])
sman('store.keeper', 'Sergeant', 'Cargo', [('store.tally', None, 40, 70), ('store.mid', None, 10, 20)])
sman('docker.one', 'Technician', 'Cargo', [('store.stack1', None, 5, 9), ('bridge.set', None, 5, 9)])
sman('docker.two', 'Technician', 'Cargo', [('store.stack2', None, 5, 9), ('bridge.set', None, 5, 9)])
sman('bridge.guard', 'Trooper', 'Cargo', [('bridge.foot', None, 30, 60), ('store.mid', None, 20, 35)])
# both leave the goods gate together every minute or so, to look round the corner: that is when one gets in
sman('cargo.guard1', 'Trooper', 'Cargo', [('cargo.gate', None, 40, 70), ('cargo.corner', None, 12, 20)])
sman('cargo.guard2', 'Trooper', 'Cargo', [('cargo.gate', None, 0, 1)], 'cargo.guard1')
sbeat('cargo.round', 'Trooper', 'Cargo', ['cargo.4', 'cargo.1', 'cargo.2', 'cargo.3'], 'Trooper')
sman('under.west', 'Trooper', 'Cargo', [('cargo.under', None, 12, 25), ('cargo.1', None, 8, 15)])
sbeat('fuel.round', 'Trooper', 'Fuel', ['fuel.1', 'fuel.2', 'fuel.3', 'fuel.4'], 'Trooper')
sman('fuel.tech', 'Technician', 'Fuel', [('fuel.valve', None, 20, 40), ('pumps.wheel', None, 20, 40)])
sman('under.east', 'Trooper', 'Fuel', [('fuel.under', None, 12, 25), ('hatch.foot', None, 10, 18)])
sman('hatch.tech', 'Technician', 'Apron', [('hatch.legs', None, 30, 60), ('ramp.tech', None, 30, 60)])
sman('ramp.guard1', 'Trooper', 'Apron', [('ramp.left', None, *G)])
sman('ramp.guard2', 'Trooper', 'Apron', [('ramp.right', None, *G)])
sman('ramp.sergeant', 'Sergeant', 'Apron', [('ramp.sergeant', None, *G)])
sbeat('apron.round', 'Trooper', 'Apron', ['apron.1', 'apron.2', 'apron.3', 'apron.4'], 'TrooperShot')
for i in (1, 2, 3):
    sman('drill.%d' % i, 'Trooper', 'Apron', [('apron.row%d' % i, None, 200, 400)])
sman('drill.sergeant', 'Sergeant', 'Apron', [('apron.row4', None, 200, 400)])
for i, z in enumerate(('Apron', 'Apron', 'Gate', 'Fuel', 'Cargo', 'Apron')):
    sman('tower.%d' % (i + 1), 'TrooperShot', z, [('tower.%d' % (i + 1), None, 400, 800)])

# light cones that wander over the ground, from the towers; and eyes on the houses
S['searchlights'] = [
    dict(id='s1', at=[-147, -207, 11], zone='Apron', path=[[-120, -165], [-60, -150], [-30, -185], [-90, -200]], secs=26, r=6),
    dict(id='s2', at=[147, -207, 11], zone='Apron', path=[[120, -165], [60, -150], [30, -185], [100, -200]], secs=26, r=6),
    dict(id='s3', at=[-147, 207, 11], zone='Gate', path=[[-90, 160], [-60, 205], [-30, 160], [-80, 180]], secs=24, r=6),
    dict(id='s4', at=[147, 153, 11], zone='Fuel', path=[[105, 100], [150, 60], [104, 20], [150, 110]], secs=30, r=5.5),
    dict(id='s5', at=[-147, 107, 11], zone='Cargo', path=[[-105, 120], [-110, 50], [-145, 30], [-140, 80]], secs=28, r=5.5),
]
S['cameras'] = [
    dict(id='c1', at=[-12, 211, 4.4], zone='Gate', yaw=60, arc=70, secs=11, range=26),
    dict(id='c2', at=[-111.7, -36, 6.8], zone='Cargo', yaw=20, arc=80, secs=12, range=24),
    dict(id='c3', at=[12.3, 168, 4.6], zone='Yard', yaw=-40, arc=80, secs=13, range=22),
    dict(id='c4', at=[62, 169, 7], zone='Gate', yaw=200, arc=80, secs=12, range=28),
    dict(id='c5', at=[117.7, 114, 4.6], zone='Fuel', yaw=200, arc=90, secs=12, range=24),
]
# two switches that change the way in for whoever finds them: one blinds the eyes on the houses, one puts the light cones out
S['switches'] = [
    dict(id='cameras', name='Switch the cameras off', at=[94.0, 199.5, 0], yaw=0, look='A panel beside the radio, five lamps on it'),
    dict(id='lamps', name='Cut the power of the searchlights', at=[-25.0, 190.0, 0], yaw=180, look='An iron box on the back wall of the maintenance house, a lever'),
]
# corners nobody looks into: for her, and for whoever must not be found. x, y, metres
S['hides'] = [[-148.5, -58.5, 1.3], [-116.5, -73.5, 1.4], [138, 135, 1.4], [150, -100, 1.6], [106, -102, 1.6], [-150, 200, 1.4], [8, 190, 1.3], [-60, -96, 1.6]]
S['lights'] = [[x, y, 7.5] for x, y in ((0, 196), (-110, 150), (54, 160), (-100, -26), (110, 100), (110, -60), (-20, -150), (20, -150), (14, 156))]
S['vehicles'] = [dict(id='outer1', group='Riders', at=[-190, 0], route=[[-190, -240], [190, -240], [190, 250], [-190, 250]]),
                 dict(id='outer2', group='Riders', at=[190, 100], route=[[190, 250], [-190, 250], [-190, -240], [190, -240]])]
# where machines on guard may stand: flat and free, 9 m round. Agent 2 chooses among them
S['yards'] = [[-120, -140, 180], [120, -130, 0], [0, -196, -90], [-80, 200, 90], [106, 130, 0], [-128, 132, 180]]
# the ways in that are meant, as a chain of points from the desert to the hull; the check walks them
S['routes'] = [
    dict(id='cargo', name='Through the warehouse with the crates', points=[[-176, -60], [-158, -40], [-149, -58], [-133, -70], [-114, -70], [-100, -30]], way='bridge'),
    dict(id='pipe', name='Through the water pipe and along the works', points=[[176, 132], [131, 132], [116, 126], [100, 152], [30, 170], [8, 150]], way='stern'),
    dict(id='gap', name='Through the gap and behind the tanks, under the belly', points=[[176, -96], [158, -96], [150, -100], [106, -102], [60, -96], [18, -86]], way='hatch'),
    dict(id='gate', name='Through the gate, along the wall, by the back of the works', points=[[0, 232], [0, 217], [20, 208], [6, 199], [4, 190], [-14, 164], [8, 150]], way='stern'),
    dict(id='front', name='Up the ramp, past everybody', points=[[176, -96], [158, -96], [110, -160], [0, -150], [0, -134]], way='ramp'),
]
