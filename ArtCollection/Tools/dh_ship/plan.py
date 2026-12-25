"""The plan of the Imperial airship and of its station: rooms, doors, ways up and down, locks, vents, places of work, posts, loot.
Plain Python, no Blender. Writes Content/DragonsHeaven/Data/airship.json and, for looking at, one picture for each deck.

    python plan.py            checks everything and writes the file
    python plan.py draw DIR   also draws the decks and the station into DIR

Metres. The ship: X ahead (the nose), Y to starboard, Z up, 0,0,0 the middle of the keel on the ground (see DHAirship.h for the outside).
The station: the same axes as the world, X east, Y south, 0,0 the middle of the station.
Rooms are the clear space inside their walls. Between two rooms lie 2 m of ship: walls, pipes, and the shafts of the vents.
"""
import json
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data', 'airship.json')

rooms, doors, stairs, lifts, ladders, vents, chests, props, places, crew, lamps = {}, [], [], [], [], [], [], [], {}, [], []
wrong = []


def bad(s):
    wrong.append(s)


def r2(v):
    return [round(float(a), 2) for a in v]


# ---------------------------------------------------------------------------------------------- the pieces
def room(id, name, zone, x0, x1, y0, y1, z, h, light, use, look, windows=()):
    rooms[id] = dict(id=id, name=name, zone=zone, box=[x0, y0, x1, y1], z=z, h=h, light=light, use=use, look=look,
                     windows=[dict(at=r2(w[0]), w=w[1], h=w[2], face=w[3]) for w in windows])


def inside(r, x, y, slack=0.0):
    b = rooms[r]['box']
    return b[0] - slack <= x <= b[2] + slack and b[1] - slack <= y <= b[3] + slack


def at_height(r, z):
    """The box of a room at a height: up there it may be only a part of it."""
    q = rooms[r]
    return next((u[:4] for u in q.get('up', ()) if z >= q['z'] + q['h']), q['box'])


def door(a, b, x, y, w=1.8, h=2.6, kind='slide', lock=None, id=None, only=None, z=None):
    """A way through the 2 m between two rooms. x, y: on the wall of a, in its middle; the other end is found."""
    A, B = (at_height(r, rooms[a]['z'] if z is None else z) for r in (a, b))
    if A[2] <= B[0]:
        p, q, along = (A[2], y), (B[0], y), 'x'
    elif B[2] <= A[0]:
        p, q, along = (A[0], y), (B[2], y), 'x'
    elif A[3] <= B[1]:
        p, q, along = (x, A[3]), (x, B[1]), 'y'
    elif B[3] <= A[1]:
        p, q, along = (x, A[1]), (x, B[3]), 'y'
    else:
        return bad('door %s-%s: the rooms lie in each other' % (a, b))
    for c, r, e in ((A, a, p), (B, b, q)):
        lo, hi, v = (c[1], c[3], e[1]) if along == 'x' else (c[0], c[2], e[0])
        if v - w / 2 < lo or v + w / 2 > hi:
            bad('door %s-%s does not lie in the wall of %s' % (a, b, r))
    fz = rooms[a]['z'] if z is None else z
    for r in (a, b):
        if abs(rooms[r]['z'] - fz) > 0.01 and not any(abs(k['z'] - fz) < .01 for k in rooms[r].get('levels', ())):
            bad('door %s-%s: %s has no floor at %.1f' % (a, b, r, fz))
    doors.append(dict(id=id or '%s-%s%s' % (a, b, '' if z is None else '.%d' % z), a=a, b=b, **{'from': r2((p[0], p[1], fz)), 'to': r2((q[0], q[1], fz))}, along=along, w=w, h=h, kind=kind, lock=lock, only=only))


def stair(id, x0, y0, floors, ways, flip=False, l=9.0, w=6.0, among=()):
    """A stair house, l by w, two flights side by side along X. All its doors are at one end: X0, or X1 with flip.
    floors: the heights it stops at. ways: for each floor (room, side, lock) with the side of the house the door is on: x, y-, y+."""
    box = [x0, y0, x0 + l, y0 + w]
    end = box[2] if flip else box[0]
    out = 1 if flip else -1
    d = []
    for z, (r, side, lock) in zip(floors, ways):
        c = rooms[r]
        if abs(c['z'] - z) > 0.01 and not any(abs(k['z'] - z) < .01 for k in c.get('levels', ())):
            bad('stair %s: %s is not at %.1f' % (id, r, z))
        b = c['box']
        if side == 'x':
            p = (end, y0 + w / 2)
            q = (p[0] + out * 0.3, p[1]) if inside(r, p[0] + out * 0.5, p[1]) else ((b[0] if out > 0 else b[2]), p[1])
        else:
            sy = -1 if side == 'y-' else 1
            p = (end - out * 1.0, y0 if sy < 0 else y0 + w)
            q = (p[0], p[1] + sy * 0.3) if inside(r, p[0], p[1] + sy * 0.5) else (p[0], (b[3] if sy < 0 else b[1]))
        if not inside(r, q[0], q[1], 0.35):
            bad('stair %s: its door does not reach %s' % (id, r))
        if math.dist(p, q) > 9:
            bad('stair %s: %s is %.1f m away' % (id, r, math.dist(p, q)))
        d.append(dict(id='%s.%d' % (id, len(d) + 1), room=r, **{'from': r2((p[0], p[1], z)), 'to': r2((q[0], q[1], z))}, along='x' if side == 'x' else 'y', w=1.6, h=2.6, lock=lock))
    flights = []            # its own, not the open ones of the rooms
    for a, b in zip(floors, floors[1:]):
        n = 2 * max(1, math.ceil((b - a) / 6.01))
        for i in range(n):
            flights.append(r2((a + (b - a) * i / n, a + (b - a) * (i + 1) / n)))
    stairs.append(dict(id=id, box=r2(box), flip=flip, floors=floors, doors=d, flights=flights, top=floors[-1] + 3.4, among=list(among)))


def ladder(id, x, y, a, b, yaw, z=None, stops=(), lock=None):
    """z: the two heights where they are not the floors of the rooms. stops: levels between, on which one can step off. lock: for one that must first be let down."""
    z0, z1 = z or (rooms[a]['z'], rooms[b]['z'])
    for r in (a, b):
        if not inside(r, x, y):
            bad('ladder %s is not in %s' % (id, r))
    ladders.append(dict(id=id, at=[x, y], z=[z0, z1], a=a, b=b, yaw=yaw, stops=list(stops), lock=lock))


def lift(id, name, x, y, l, w, stops, speed):
    for r in stops:
        if not (inside(r, x - l / 2, y - w / 2) and inside(r, x + l / 2, y + w / 2)):
            bad('lift %s does not stand in %s' % (id, r))
    lifts.append(dict(id=id, name=name, at=[x, y], l=l, w=w, floors=[rooms[r]['z'] for r in stops], rooms=list(stops), speed=speed))


def vent(id, points, openings, look=''):
    """points: the middle line of the shaft, one after the other or as [a, b] pairs in lines; openings: (point, room, bolted)."""
    pts = [list(map(float, p)) for p in points]
    ops = []
    for i, r, bolted in openings:
        b, p = rooms[r]['box'], pts[i]
        c = [(abs(p[0] - b[0]), (1, 0), (b[0], p[1])), (abs(p[0] - b[2]), (-1, 0), (b[2], p[1])), (abs(p[1] - b[1]), (0, 1), (p[0], b[1])), (abs(p[1] - b[3]), (0, -1), (p[0], b[3]))]
        c = [q for q in c if b[0] - .01 <= q[2][0] <= b[2] + .01 and b[1] - .01 <= q[2][1] <= b[3] + .01]
        if not c:
            bad('vent %s has no way into %s' % (id, r))
            continue
        d, way, wall = min(c, key=lambda q: q[0])
        if d > 3.2:
            bad('vent %s: %.1f m from the wall of %s' % (id, d, r))
        ops.append(dict(point=i, room=r, out=list(way), wall=r2((wall[0], wall[1], rooms[r]['z'])), floor=r2((wall[0] + way[0] * 0.9, wall[1] + way[1] * 0.9, rooms[r]['z'])), bolted=bolted))
    n = len(set(o['room'] for o in ops))
    if not 2 <= n <= 4:
        bad('vent %s joins %d rooms' % (id, n))
    vents.append(dict(id=id, points=[r2(p) for p in pts], lines=[[i, i + 1] for i in range(len(pts) - 1)], openings=ops, look=look))


def prop(kind, r, x, y, yaw=0, l=1.0, w=1.0, h=1.0, z=0.0):
    if not inside(r, x, y):
        bad('%s at %.1f, %.1f is not in %s' % (kind, x, y, r))
    props.append([kind, r, round(x, 2), round(y, 2), round(rooms[r]['z'] + z, 2), yaw % 360, l, w, h])


def place(id, r, x, y, yaw, duty, z=None):
    if id in places:
        bad('two places are called ' + id)
    if not inside(r, x, y):
        bad('place %s is not in %s' % (id, r))
    places[id] = dict(id=id, room=r, at=r2((x, y, rooms[r]['z'] if z is None else z)), yaw=yaw % 360, duty=duty)
    return id


def ahead(x, y, yaw, d, s=0.0):
    a = math.radians(yaw)
    return x + math.cos(a) * d - math.sin(a) * s, y + math.sin(a) * d + math.cos(a) * s


def console(r, n, x, y, yaw, l=2.4):
    """A console, with somebody standing before it and looking at it. yaw: the way he looks."""
    px, py = ahead(x, y, yaw, 1.0)
    prop('console', r, px, py, yaw, 0.8, l, 1.25)
    return place('%s.%s' % (r, n), r, x, y, yaw, 'Work')


def desk(r, n, x, y, yaw):
    px, py = ahead(x, y, yaw, 0.75)
    prop('desk', r, px, py, yaw, 0.8, 1.7, 0.78)
    prop('chair', r, x, y, yaw, 0.5, 0.5, 0.46)
    return place('%s.%s' % (r, n), r, x, y, yaw, 'Write')


def table(r, n, x, y, l=3.0, seats=2, yaw=0):
    """A long table along its yaw with benches on both sides; places n1.. on them."""
    prop('table', r, x, y, yaw, l, 0.9, 0.78)
    out = []
    for s in (-1, 1):
        bx, by = ahead(x, y, yaw, 0, s * 0.85)
        prop('bench', r, bx, by, yaw, l, 0.36, 0.46)
        for i in range(seats):
            q = ahead(x, y, yaw, (i + 0.5) * l / seats - l / 2, s * 0.85)
            out.append(place('%s.%s%d' % (r, n, len(out) + 1), r, q[0], q[1], yaw - s * 90, 'Eat'))
    return out


def bunks(r, n, x, y, count, step, yaw):
    """Two-storey bunks in a row along X, the foot pointing along yaw. The lower ones can be slept in."""
    out = []
    for i in range(count):
        bx = x + i * step
        prop('bunk', r, bx, y, yaw, 2.05, 1.0, 1.9)
        prop('locker', r, *ahead(bx, y, yaw, -0.7, 1.0), yaw, 0.55, 0.5, 1.9)
        out.append(place('%s.%s%d' % (r, n, i + 1), r, bx, y, yaw, 'Sleep'))
    return out


def shelves(r, xs, ys, yaw, l=3.6, kind='shelf', h=2.2, w=0.7):
    for x in xs:
        for y in ys:
            prop(kind, r, x, y, yaw, l, w, h)


def chest(r, table_, x, y, yaw, kind='chest', z=None):
    n = sum(c['room'] == r for c in chests) + 1
    if not inside(r, x, y):
        bad('chest %d is not in %s' % (n, r))
    fz = rooms[r]['z'] if z is None else z
    prop(kind, r, x, y, yaw, 0.6, 1.0, 0.7, fz - rooms[r]['z'])
    q = ahead(x, y, yaw, 0.95)
    chests.append(dict(id='ship.%s.%d' % (r, n), table=table_, room=r, at=r2((q[0], q[1], fz)), yaw=(yaw + 180) % 360))


def lamp(r, x, y, z=None, power=1.0, colour='warm'):
    lamps.append(dict(room=r, at=r2((x, y, rooms[r]['z'] + (rooms[r]['h'] - 0.4 if z is None else z))), power=power, colour=colour))


def man(id, unit, zone, tour, with_=None, side=None, once=False):
    """One of the crew. tour: his places in order, each (place, duty or None for that of the place, seconds from, seconds to)."""
    crew.append(dict(id=id, unit=unit, zone=zone, tour=[dict(place=t[0], duty=t[1] or places[t[0]]['duty'], secs=[t[2], t[3]]) for t in tour], **({'with': with_, 'side': side or [-0.9, 0.9]} if with_ else {}), **({'once': True} if once else {})))


exec(open(os.path.join(HERE, 'plan_form.py'), encoding='utf-8').read())

# ---------------------------------------------------------------------------------------------- the decks
D1, D2, D3, D4, D5, D6, DO, ROOF = 5, 20, 26, 32, 38, 46, 66, 72
DECKS = [D1, D2, D3, D4, D5, D6, DO, ROOF]
ZONES = [
    ('Hold', 'Hold deck', ['Engines', 'Service']), ('Engines', 'Engine rooms', ['Hold', 'Service']), ('Service', 'Service deck', ['Hold', 'Engines', 'Crew']),
    ('Crew', 'Crew deck', ['Service', 'Works']), ('Works', 'Works deck', ['Crew', 'Officers']), ('Officers', 'Officers\' deck', ['Works', 'Research', 'Command']),
    ('Research', 'Research deck', ['Officers']), ('Command', 'Command deck', ['Officers', 'Roof']), ('Roof', 'Roof', ['Command']),
]

# deck 1
room('hold', 'Tank hold', 'Hold', 62, 108, -28, 28, D1, 12, 0.35, 'deploy',
     'Where the hover tanks stand on their cradles before they are let down. Great ribbed arches, a gallery along both sides, the mouth of the ship in front, thick round panes beside it and three in the floor.',
     [((108, -21, D1 + 3.5), 7, 3.2, 'x+'), ((108, 21, D1 + 3.5), 7, 3.2, 'x+'), ((97, 9, D1), 4, 4, 'z-'), ((97, -9, D1), 4, 4, 'z-')])
room('cargo', 'Cargo deck', 'Hold', 14, 60, -28, 28, D1, 12, 0.3, 'cargo', 'Crates in high rows, a crane on rails under the ceiling, a loading door to port.')
room('supply', 'Military stores', 'Hold', -6, 12, 6, 28, D1, 5, 0.4, 'store', 'Shelves to the ceiling, a counter with a grille.')
room('ammo', 'Ammunition store', 'Hold', -30, -8, 6, 28, D1, 5, 0.3, 'ammo', 'Shells in racks along padded walls, red lamps behind wire.')
room('vehicles', 'Vehicle store', 'Hold', -30, 12, -28, 4, D1, 9, 0.35, 'vehicles', 'Speeders hung in cradles, two trucks, oil on the floor.')
room('engine', 'Engine room', 'Engines', -104, -32, -26, 26, D1, 12, 0.45, 'engines', 'Three engines as large as houses, pipes thicker than a person, gangways between them, a warm light that beats.')
# deck 2
room('checkpoint', 'Lower checkpoint', 'Service', 62, 80, -10, 12, D2, 5, 0.8, 'security', 'A barrier, a desk, a window with bars: who comes up from the hold shows his papers here.')
room('gangway', 'Lower gangway', 'Service', 20, 60, -3, 3, D2, 5, 0.65, 'corridor', 'Ribs like those of an animal every four metres, pipes and dials between them.')
room('workshop', 'Maintenance workshop', 'Service', 20, 60, 5, 28, D2, 5, 0.7, 'workshop', 'Benches, a lathe, an engine in pieces on a stand, the platform of the lift from the cargo deck.')
room('armoury', 'Weapon store', 'Service', -4, 18, 5, 28, D2, 5, 0.4, 'armoury', 'Guns in rows behind bars, a table for cleaning them.')
room('laundry', 'Laundry', 'Service', -30, -6, 5, 28, D2, 5, 0.6, 'laundry', 'Copper drums, steam, uniforms on lines.')
room('mess', 'Mess hall', 'Service', -30, 18, -28, 3, D2, 5, 0.75, 'mess', 'Long tables, the flag of the Empire over the end wall, tin plates.')
room('galley', 'Galley', 'Service', 20, 44, -28, -5, D2, 5, 0.8, 'kitchen', 'Stoves in the middle, pots, steam, a hatch to the mess.')
room('cold', 'Cold store', 'Service', 46, 60, -28, -5, D2, 5, 0.3, 'cold', 'Frost on the walls, sides of meat, sacks.')
room('enginecontrol', 'Engine control', 'Engines', -60, -32, -16, 16, D2, 5, 0.6, 'control', 'Half a circle of dials before a slanting pane, the engines below it.')
# deck 3
room('kit', 'Kit room', 'Crew', -22, 20, -28, -14, D3, 5, 0.6, 'lockers', 'Lockers, helmets in rows, packs ready for a landing.')
room('crewhall', 'Crew hall', 'Crew', -22, 20, -12, 28, D3, 5, 0.7, 'hall', 'Where nobody is on duty: cards, a stove, letters on a board, somebody with a guitar.')
room('drying', 'Boiler room', 'Crew', -60, -24, -12, 14, D3, 5, 0.35, 'boiler', 'Boilers for the warm water, uniforms drying above them.')
room('washS', 'Wash room', 'Crew', -10, 34, 36, 58, D3, 5, 0.7, 'wash', 'Basins in rows, mirrors gone blind.')
room('barracksS', 'Barracks, first company', 'Crew', -10, 34, 60, 88, D3, 5, 0.3, 'barracks', 'Bunks, two high, a lamp over each; windows along the outer wall.',
     [((x, 88, D3 + 1.5), 2.6, 1.5, 'y+') for x in (-4, 4, 12, 20, 28)])
room('drillP', 'Drill room', 'Crew', -10, 34, -58, -36, D3, 5, 0.7, 'drill', 'Mats, a rack of staffs, targets.')
room('barracksP', 'Barracks, second company', 'Crew', -10, 34, -88, -60, D3, 5, 0.3, 'barracks', 'As on the other side, but tidier.',
     [((x, -88, D3 + 1.5), 2.6, 1.5, 'y-') for x in (-4, 4, 12, 20, 28)])
room('gangcrew', 'Crew gangway', 'Crew', 22, 84, -3, 3, D3, 5, 0.65, 'corridor', 'The same ribs, notices, a bend with a bell.')
room('surgery', 'Surgery', 'Crew', 22, 42, 5, 28, D3, 5, 0.85, 'surgery', 'A round table under a lamp with many arms, glass cupboards.')
room('sickbay', 'Sick bay', 'Crew', 44, 84, 5, 28, D3, 5, 0.75, 'medical', 'Beds with curtains, a nurse\'s desk, a smell of iodine that one can see.')
room('quarter', 'Quartermaster', 'Crew', 22, 42, -28, -5, D3, 5, 0.55, 'store', 'Blankets, boots, a counter, a ledger as thick as a brick.')
room('training', 'Lecture room', 'Crew', 44, 84, -28, -5, D3, 5, 0.6, 'lecture', 'Benches before a board with the outline of a machine on it.')
# deck 4
room('gangworks', 'Upper gangway', 'Works', 22, 84, -3, 3, D4, 5, 0.65, 'corridor', 'Narrower, cleaner, carpet in the middle.')
room('post4', 'Guard room', 'Works', -22, 20, -3, 3, D4, 5, 0.8, 'security', 'A gate of bars across the way, a table with a bell, a rack.')
room('comms', 'Communications room', 'Works', 44, 84, 5, 28, D4, 5, 0.5, 'radio', 'Valves that glow, tapes, people with headphones, a clock for every town.')
room('records', 'Record office', 'Works', 44, 84, -28, -5, D4, 5, 0.6, 'records', 'Files to the ceiling, ladders on rails, green lamps.')
room('laboratory', 'Technical laboratory', 'Works', 0, 42, 5, 28, D4, 5, 0.75, 'laboratory', 'Glass, coils, a machine arm on a stand, drawings on every wall.')
room('testroom', 'Test room', 'Works', -22, -2, 5, 28, D4, 5, 0.5, 'test', 'A gun in a frame, sandbags, a pane a hand thick.')
room('drawing', 'Drawing office', 'Works', 0, 42, -28, -5, D4, 5, 0.8, 'drawing', 'Slanting tables in rows, rolls of paper, a model of the ship under the ceiling.')
room('machines', 'Lift machinery', 'Works', -22, -2, -28, -5, D4, 5, 0.35, 'machinery', 'Drums of cable, cog wheels, grease.')
room('pump', 'Pump room', 'Works', -60, -24, -20, 20, D4, 5, 0.35, 'pumps', 'Tanks, wheels to turn, water under the gratings.')
room('spares', 'Spare parts', 'Works', -10, 34, 36, 58, D4, 5, 0.35, 'store', 'Arms, rotors, a head of a Tollkeeper on a shelf.')
# deck 5
room('inner', 'Inner checkpoint', 'Officers', 62, 84, -12, 12, D5, 6, 0.8, 'security', 'Marble, of all things, and two lions of brass. From here on one takes off the cap.')
room('gangofficers', 'Officers\' gangway', 'Officers', 22, 60, -3, 3, D5, 6, 0.7, 'corridor', 'Wood, carpet, portraits of emperors.')
room('wardroom', 'Officers\' mess', 'Officers', 22, 60, 5, 28, D5, 6, 0.7, 'wardroom', 'White cloths, a bar, a gramophone.')
room('intel', 'Intelligence office', 'Officers', 22, 60, -28, -5, D5, 6, 0.55, 'intelligence', 'Maps with threads between the pins, a safe, photographs of the city.')
room('cabins', 'Officers\' quarters', 'Officers', -10, 34, 36, 58, D5, 6, 0.5, 'cabins', 'Cabins behind curtains, boots before them.')
room('promenade', 'Promenade', 'Officers', 36, 74, 36, 88, D5, 6, 0.75, 'promenade', 'Palms in tubs, deck chairs, a wall of glass with the sky behind it.',
     [((x, 88, D5 + 2.2), 5, 3.4, 'y+') for x in (41, 48, 55, 62, 69)])
room('research', 'Research room', 'Research', -8, 20, -28, 28, D5, 6, 0.65, 'research', 'A barrel as long as a bus on trestles, cut open; lenses, burnt plates on the wall.')
room('anteroom', 'Archive anteroom', 'Research', -20, -10, -10, 10, D5, 6, 0.75, 'security', 'Bare, bright, a floor that sounds. One door, and it is a safe\'s.')
room('archive', 'Archive', 'Research', -42, -22, -14, 14, D5, 7, 0.4, 'archive',
     'Round shelves around a well of light, plan chests, and in the middle under glass the drawing of Dragon Fire, on red.')
room('bindery', 'Bindery', 'Research', -42, -22, 17, 28, D5, 5, 0.35, 'store', 'Where the files are bound: presses, glue, paper.')
room('pantry', 'Steward\'s pantry', 'Research', -60, -44, -6, 20, D5, 5, 0.5, 'pantry', 'Silver, tea, a door nobody thinks of.')
# deck 6
room('command', 'Command centre', 'Command', 62, 108, -20, 20, D6, 6, 0.6, 'command', 'Three steps up to a chair that looks out over everything; wheels, tubes, a map that is lit from below.',
     [((108, y, D6 + 2.4), 6.5, 3.4, 'x+') for y in (-15, -7.5, 0, 7.5, 15)])
room('chart', 'Chart room', 'Command', 40, 60, -20, 20, D6, 6, 0.6, 'charts', 'A table with the coast on it, drawers for a thousand maps.')
room('gangcommand', 'Command gangway', 'Command', 14, 38, -3, 3, D6, 6, 0.7, 'corridor', 'Short, guarded, a bust in a niche.')
room('cabin', 'Commander\'s cabin', 'Command', 14, 38, 5, 20, D6, 6, 0.6, 'cabin', 'A bed nobody slept in, a globe, a sword.')
room('cipher', 'Cipher room', 'Command', 14, 38, -20, -5, D6, 6, 0.5, 'cipher', 'Machines with many wheels, a stove for burning paper.')
room('gallery', 'Long gallery', 'Command', -30, 12, -10, 10, D6, 6, 0.55, 'gallery', 'Banners of regiments, a machine of the first war standing in the middle.')
room('towerfoot', 'Foot of the tower', 'Command', -60, -32, -10, 18, D6, 6, 0.45, 'store', 'Signal flags, ropes, storm lamps, the stair up to the roof.')
# above
room('dome', 'Observation deck', 'Roof', 50, 74, 50, 74, DO, 6, 0.8, 'observation', 'Under the great dome: telescopes, a bench all round, nothing but sky.',
     [((62, 74, DO + 2), 10, 3, 'y+'), ((74, 62, DO + 2), 10, 3, 'x+'), ((62, 50, DO + 2), 10, 3, 'y-'), ((50, 62, DO + 2), 10, 3, 'x-')])
room('roof', 'Roof platform', 'Roof', -75, -35, -16, 16, ROOF, 9, 1.0, 'open', 'Open to the sky: a ring painted on the plates, railings, masts, lamps at the corners.')

exec(open(os.path.join(HERE, 'plan_port.py'), encoding='utf-8').read())
rooms_port()

# ---------------------------------------------------------------------------------------------- the doors
forms_first()
door('hold', 'cargo', 62, -16, 9, 6.5, 'gate')
door('hold', 'cargo', 62, 22, 1.8, id='hold-cargo.side')
door('cargo', 'vehicles', 14, -13, 8, 6, 'gate')
door('cargo', 'supply', 14, 15)
door('supply', 'vehicles', 3, 6)
door('supply', 'ammo', -6, 17, 2.2, 2.8, 'vault', dict(id='ship.ammo', pins=4, key='stores'), 'supply-ammo')
door('vehicles', 'engine', -30, -13, 3.2, 3.4)
door('checkpoint', 'gangway', 62, 0, 2.4)
door('gangway', 'workshop', 40, 3)
door('gangway', 'galley', 30, -3)
door('gangway', 'cold', 53, -3, 1.6)
door('gangway', 'mess', 20, 0, 2.4)
door('galley', 'cold', 44, -22, 1.6)
door('galley', 'mess', 20, -18, 2.4)
door('mess', 'armoury', 8, 3, 2.2, 2.8, 'vault', dict(id='ship.armoury', pins=5, key='stores'), 'mess-armoury')
door('mess', 'laundry', -18, 3)
door('mess', 'enginecontrol', -30, -8)
door('kit', 'crewhall', 0, -14, 2.4)
door('crewhall', 'drying', -22, 2)
door('crewhall', 'gangcrew', 20, 0, 2.4)
door('crewhall', 'washS', 4, 28, 2.4)
door('washS', 'barracksS', 12, 58, 2.4)
door('kit', 'drillP', 4, -28, 2.4)
door('drillP', 'barracksP', 12, -58, 2.4)
door('gangcrew', 'surgery', 32, 3)
door('gangcrew', 'quarter', 32, -3)
door('gangcrew', 'sickbay', 62, 3, 2.4)
door('gangcrew', 'training', 62, -3, 2.4)
door('surgery', 'sickbay', 42, 18, 2.0)
door('quarter', 'training', 42, -18)
door('gangworks', 'comms', 60, 3)
door('gangworks', 'records', 70, -3)
door('gangworks', 'post4', 22, 0, 2.4)
door('gangworks', 'laboratory', 34, 3)
door('gangworks', 'drawing', 34, -3)
door('post4', 'testroom', -12, 3)
door('post4', 'machines', -12, -3)
door('post4', 'pump', -22, 0)
door('laboratory', 'testroom', 0, 20)
door('laboratory', 'spares', 8, 28)
door('laboratory', 'comms', 42, 24, 1.6)
door('drawing', 'records', 42, -18)
door('inner', 'gangofficers', 62, 0, 2.8, 3.0)
door('gangofficers', 'wardroom', 40, 3, 2.4)
door('gangofficers', 'intel', 34, -3, 1.8, 2.6, 'slide', dict(id='ship.intel', pins=4, key='staff'), 'gangofficers-intel')
door('gangofficers', 'research', 22, 0, 2.4)
door('wardroom', 'cabins', 28, 28)
door('wardroom', 'promenade', 48, 28, 2.8, 3.0)
door('cabins', 'promenade', 34, 50, 2.0)
door('research', 'anteroom', -8, 0, 2.4)
door('anteroom', 'archive', -20, 0, 2.0, 3.0, 'safe', dict(id='ship.archive', pins=6), 'anteroom-archive')
door('research', 'bindery', -8, 22.5, 1.6, 2.4)
door('bindery', 'pantry', -42, 18.5, 1.5, 2.4)
door('command', 'chart', 62, 0, 2.8, 3.0)
door('chart', 'gangcommand', 40, 0, 2.4)
door('gangcommand', 'cabin', 26, 3, 1.8, 2.6, 'slide', dict(id='ship.cabin', pins=5, key='staff'), 'gangcommand-cabin')
door('gangcommand', 'cipher', 20, -3)
door('gangcommand', 'gallery', 14, 0, 2.4)
door('gallery', 'towerfoot', -30, 0, 2.4)

# ---------------------------------------------------------------------------------------------- up and down
stair('fore1', 63, 14, [D1, D2], [('hold', 'y-', None), ('checkpoint', 'y-', None)])
stair('aft1', -46, 18, [D1, D2], [('engine', 'y-', None), ('enginecontrol', 'y-', None)], flip=True)
stair('mess', -14, -27, [D2, D3], [('mess', 'x', None), ('kit', 'x', None)])
stair('fore2', 70, -9.5, [D2, D3], [('checkpoint', 'x', None), ('training', 'y-', None)])
stair('fore3', 86, -3, [D3, D4, D5], [('gangcrew', 'x', None), ('gangworks', 'x', None), ('inner', 'x', dict(id='ship.inner', pins=5, bolt='inner'))], among=['hold'])
stair('starboard', 22, 38, [D2, D3, D4, D5], [('tanks', 'x', None), ('washS', 'x', None), ('spares', 'x', None), ('cabins', 'x', None)])
stair('grand', 72, 4, [D5, D6], [('inner', 'x', None), ('command', 'x', None)])
stair('tower', -45, -8, [D6, ROOF], [('towerfoot', 'x', None), ('roof', 'x', None)])
stair('dome', 56, 62, [D5, DO], [('promenade', 'x', None), ('dome', 'x', None)])
ways_port()
lift('cargo', 'Cargo lift', 33, 13, 6, 6, ['cargo', 'workshop'], 1.6)
lift('surgeon', 'Service lift', 52, 11, 3.4, 3.4, ['sickbay', 'comms', 'wardroom'], 1.8)
ladder('stores', 49, -26, 'cargo', 'cold', -90)
ladder('boilers', -57, 11, 'enginecontrol', 'drying', 180)
ladder('water', -57, -9, 'drying', 'pump', 180)
ladder('steward', -57, 16, 'pump', 'pantry', 180)
ladder('courier', 25, -18, 'intel', 'cipher', -90)

# ways in while she lies at the station: from the ground or a gantry (ship space) to a room
WAYS = [
    dict(id='ramp', name='The mouth of the ship', room='hold', kind='ramp', at=[108, 0, D1], out=[134, 0, 0], w=12, h=7),
    dict(id='bridge', name='Loading bridge', room='cargo', kind='bridge', at=[30, -28, D1], out=[30, -100, 0], w=3.4, h=3.2, lip=6.9),      # lip: so far out the collar of the hull reaches, there the bridge ends
    dict(id='stern', name='Stern hatch', room='engine', kind='gantry', at=[-104, 8, D1], out=[-146, 8, 0], w=1.8, h=2.4),
    dict(id='hatch', name='Hatch in the belly', room='hold', kind='ladder', at=[86, 18, D1], out=[86, 18, 0], w=1.4, h=1.4),
]

# ---------------------------------------------------------------------------------------------- vents: small nets that never touch each other
V = 0.65
vent('v.hold', [(74, 29.5, D1 + V), (40, 29.5, D1 + V), (4, 29.5, D1 + V)], [(0, 'hold', False), (1, 'cargo', False), (2, 'supply', False)], 'from behind the tanks past the crane to the stores')
vent('v.vehicles', [(-14, -29.5, D1 + V), (-34, -29.5, D1 + V), (-34, -27.5, D1 + V)], [(0, 'vehicles', False), (2, 'engine', False)])
vent('v.galley', [(52, -29.5, D2 + V), (30, -29.5, D2 + V), (4, -29.5, D2 + V)], [(0, 'cold', False), (1, 'galley', False), (2, 'mess', False)])
vent('v.workshop', [(54, 29.5, D2 + V), (8, 29.5, D2 + V), (-18, 29.5, D2 + V)], [(0, 'workshop', False), (1, 'armoury', False), (2, 'laundry', False)], 'the only way into the weapon store without its key')
vent('v.sickbay', [(72, 29.5, D3 + V), (30, 29.5, D3 + V), (14, 29.5, D3 + V)], [(0, 'sickbay', False), (1, 'surgery', False), (2, 'crewhall', False)])
vent('v.quarter', [(60, -29.5, D3 + V), (30, -29.5, D3 + V), (14, -29.5, D3 + V)], [(0, 'training', False), (1, 'quarter', False), (2, 'kit', False)])
vent('v.comms', [(68, 29.5, D4 + V), (24, 29.5, D4 + V)], [(0, 'comms', False), (1, 'laboratory', False)])
vent('v.records', [(64, -29.5, D4 + V), (28, -29.5, D4 + V)], [(0, 'records', False), (1, 'drawing', False)])
vents_port()
vent('v.archive', [(-28, 15.5, D5 + V), (-36, 15.5, D5 + V), (-43, 15.5, D5 + V)], [(0, 'bindery', True), (1, 'archive', False), (2, 'pantry', True)],
     'where she hides from the officers. The covers to bindery and pantry open only from inside, so nobody comes into the archive this way')
vent('v.intel', [(44, -29.5, D5 + V), (10, -29.5, D5 + V)], [(0, 'intel', False), (1, 'research', False)])
vent('v.chart', [(50, -21.5, D6 + V), (32, -21.5, D6 + V), (8, -21.5, D6 + V), (8, -11.5, D6 + V)], [(0, 'chart', False), (1, 'cipher', False), (3, 'gallery', False)])

exec(open(os.path.join(HERE, 'plan_rooms.py'), encoding='utf-8').read())
things_port()
finish_form()
if os.path.exists(os.path.join(HERE, 'plan_more.py')):
    exec(open(os.path.join(HERE, 'plan_more.py'), encoding='utf-8').read())
exec(open(os.path.join(HERE, 'plan_tale.py'), encoding='utf-8').read())
exec(open(os.path.join(HERE, 'plan_station.py'), encoding='utf-8').read())
if os.path.exists(os.path.join(HERE, 'plan_yard.py')):                    # Agent 1's furniture in the station's buildings: only sprop()
    exec(open(os.path.join(HERE, 'plan_yard.py'), encoding='utf-8').read())
stand_up(S['places'].values(), S['crew'], S['props'])
heard()
search_yard()
for _d in {d['id'] for d in doors if sum(e['id'] == d['id'] for e in doors) > 1}:
    bad('door %s: the name is given twice, the game would keep only the last of them' % _d)
exec(open(os.path.join(HERE, 'plan_check.py'), encoding='utf-8').read())
