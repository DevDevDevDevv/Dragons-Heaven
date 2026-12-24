# What one knows a room by, what it tells, what is worth going there for, and the ways through the ship. Run by plan.py after everything stands.
D = lambda r, what: landmark.setdefault(r, dict(what=what))
D('cargo', 'The crane with its claw over the lanes of crates')
D('vehicles', 'Speeders hung from the ceiling like coats')
D('supply', 'A counter behind a grille, and a hand bell')
D('ammo', 'Red lamps behind wire, shells in rows as tall as children')
D('checkpoint', 'A window with bars and the only clean floor of the deck')
D('gangway', 'Ribs every four metres; a painted yellow line one must not cross')
D('workshop', 'An engine opened like a fish on a stand')
D('armoury', 'Guns behind bars, one hook empty')
D('laundry', 'Three copper drums and a fog of steam')
D('galley', 'One long stove with fire on both sides')
D('cold', 'Sides of meat between which one can stand unseen')
D('enginecontrol', 'Half a circle of dials before a slanting pane over the engines')
D('smithy', 'The open hearth')
D('cable', 'Drums of cable taller than a person')
D('tanks', 'Six sweating tanks with tin cups under them')
D('kit', 'Eighty helmets that all look the same way')
D('crewhall', 'The great opening in the floor with the iron Emperor\'s head in it')
D('drying', 'Three boilers with doors that glow')
D('washS', 'A wall of mirrors gone blind')
D('barracksS', 'A row of windows with the sky behind the bunks')
D('barracksP', 'Boots set out in a line as if with a ruler')
D('drillP', 'A round of worn mats under one lamp')
D('gangcrew', 'A bell that is rung for the dead')
D('surgery', 'A lamp with seven arms over a round table')
D('sickbay', 'White curtains that move although no window is open')
D('quarter', 'A ledger as thick as a brick, chained to the counter')
D('training', 'The model of a machine, cut in half')
D('gangworks', 'A red carpet, and glass panes to the laboratory')
D('post4', 'A gate of bars across the way')
D('comms', 'A wall of clocks, one for every town; the one for our city stands still')
D('records', 'Ladders on rails before files up to the ceiling')
D('laboratory', 'The arm of a machine that closes its hand by itself')
D('testroom', 'A pane of glass a hand thick with one shot in it')
D('drawing', 'The ship itself, as a model of four metres, under the ceiling')
D('machines', 'Two drums on which the lifts of the ship hang')
D('pump', 'A water wheel under gratings')
D('spares', 'The head of a Tollkeeper on a shelf')
D('listening', 'Four horns taller than a person, turned to the outer wall')
D('ribwalk', 'The ribs of the ship itself, and the wind behind its skin')
D('inner', 'Marble and two brass lions')
D('gangofficers', 'Dark wood, and a clock that is never late')
D('wardroom', 'White tablecloths and a gramophone that nobody turns off')
D('intel', 'A wall map of our city with red threads; one of them ends at your house')
D('cabins', 'Curtains instead of doors, boots before them')
D('promenade', 'A wall of glass with palms before it')
D('research', 'A gun barrel as long as a bus, cut open')
D('anteroom', 'Nothing at all but the door of a safe, three metres high')
D('archive', 'The drawing of Dragon Fire under glass, in a well of light')
D('bindery', 'A press with a wheel, and paper like snow')
D('pantry', 'The silver of a house that no longer stands')
D('chart', 'A table on which the coast is built in relief')
D('gangcommand', 'A bust in a niche, its nose worn from being touched for luck')
D('cabin', 'A bed nobody has slept in and a sword over it')
D('cipher', 'Machines with a hundred wheels, and a stove for burning paper')
D('gallery', 'A machine of the first war, standing, among the banners of dead regiments')
D('adjutant', 'Twelve trays with the names of generals, one turned face down')
D('towerfoot', 'A stair that goes up twenty-six metres through the ribs of the back')
D('dome', 'Nothing but sky, on all sides')
D('roof', 'A ring painted on the plates, large enough for a machine to stand in')

# what a room tells without a word being said: for furniture, papers and talk
story.update(
    hold='The third tank from the left has kill marks for eleven machines; one has been painted over again.',
    cargo='Crates with the stamp of the city\'s own water works: they have bought from us.',
    mess='One place is laid and nobody sits at it; there is a cap on the plate.',
    galley='A list on the wall: what the officers get, what the men get. The second list is shorter.',
    laundry='Among the uniforms hangs a child\'s dress, washed and never fetched.',
    smithy='The smith is making a toy machine under the bench.',
    kit='Three lockers are sealed with black ribbon.',
    crewhall='Letters on the board, most of them not opened: the names are of men who are no longer aboard.',
    chapel='Names scratched into the wall, newest at the bottom, still bright.',
    barracksP='Under a pillow a photograph of the city, taken from our side of the wall.',
    sickbay='Burns, all of the same kind. The nurse writes "accident" every time.',
    surgery='The instruments are laid out for somebody very large.',
    quarter='The ledger says two hundred blankets; there are forty on the shelves.',
    training='On the board stands how to bring down YOUR machine. The weak place is marked, and it is wrong.',
    testroom='The outline of a person on the wall where the ray went past.',
    drawing='The same gun on every table, each time larger.',
    comms='A tape still running: the same six words from a post that no longer answers.',
    listening='They can hear the tram of our city from here.',
    trophy='Among the trophies a sign from our bazaar, with a price on it.',
    library='A book on the floor, thrown: "The Just War".',
    guests='In the bolted cabin scratches on the inside of the door.',
    portraits='The tenth frame is empty and has been dusted.',
    intel='One thread leads to the guild hall and one to your house.',
    wardroom='They toast the landing; one of them does not lift his glass.',
    research='The burnt plates are numbered. Number seven has the paint of the caravans.',
    archive='The log of loans: the plans were asked for twice this week, by the same hand, under two names.',
    cabin='A letter of resignation in the drawer, dated, never sent.',
    adjutant='An order with tomorrow\'s date: the harbour quarter.',
    garden='The gardener has written the names of the fallen on the labels of the trees.',
    gallery='The old machine still has its pilot\'s gloves on the seat.',
    dome='Somebody has scratched the outline of our mountains into the glass.')

# rooms nobody has to enter, and why one does
optional.update(
    supply='bandages and tools', ammo='shells and grenades, behind a lock', armoury='a better gun, behind a lock or through a vent', cold='food; the bolted back way behind the kitchen',
    smithy='parts for the workshop', cable='opens the back way behind the kitchen', tanks='the quiet way up to starboard', laundry='food and cloth; the quiet way round the mess hall',
    vehicles='parts for the speeder', enginecontrol='the engineers\' way up; the ship\'s engine paper', drying='the engineers\' way', washS='the quiet way up to starboard', barracksS='small money while they sleep',
    barracksP='small money while they sleep', drillP='ammunition', chapel='the way round the crew gangway; a story', surgery='medicine', sickbay='medicine', quarter='the key to both weapon stores',
    training='ammunition; how they mean to fight your machine', testroom='a weapon part', laboratory='research papers', machines='tools', pump='opens the short way down to the engines', spares='mech parts',
    ribwalk='opens the short way into communications', records='two chests of papers', listening='a research paper', comms='orders of the day', guests='two chests; who is held there', cabins='officers\' money', promenade='a chest on the balcony; the way to the dome', dome='the view, and a chest',
    intel='papers and orders, behind a lock', wardroom='the lift for the sick', cabin='the key to the hatch over the archive', cipher='orders; the ladder from the intelligence office', adjutant='the staff key', garden='opens the short way down the port stairs',
    pantry='the engineers\' way ends here', bindery='papers; the vent the officers do not think of', chart='orders; where the ship flies')

checkpoints += [dict(room='checkpoint', name='Lower checkpoint', why='papers, on the way up from the bay'), dict(room='post4', name='Guard room', why='a gate of bars before the pumps and the test room'),
                dict(room='trophy', name='Desk at the great stair', why='two guards and a sergeant between the works and the officers'), dict(room='inner', name='Inner checkpoint', why='marble and four guards before the officers\' deck'),
                dict(room='anteroom', name='Before the archive', why='two guards and the door of a safe'), dict(room='command', name='Doors of the command centre', why='two guards')]

keys += [dict(id='stores', name='Key of the stores', room='quarter', at=r2((34.6, -8.2, D3)), opens=['ship.ammo', 'ship.armoury'], where='on a nail behind the counter of the quartermaster'),
         dict(id='staff', name='Staff key', room='adjutant', at=r2((-6.6, -14.2, D6)), opens=['ship.intel', 'ship.cabin', 'ship.research'], where='in the tray of the general whose name is turned down'),
         dict(id='tower', name='Key with a red ribbon', room='cabin', at=r2((31.4, 14.4, D6)), opens=['ship.hatch'], where='in the desk of the commander')]

route_defs += [
    ('main', 'Main way to the plans', 'infiltrate', ['hold.start', 'checkpoint.mid', 'gangway.mid', 'mess.speak2', 'crewhall.mid', 'gangcrew.mid', 'gangworks.mid', 'drawing.round', 'trophy.up2', 'library.aft', 'smoking.cue', 'portraits.mid', 'inner.mid', 'gangofficers.mid', 'research.chief', 'anteroom.right', 'archive.plans']),
    ('engineers', 'The engineers\' way', 'infiltrate', ['hold.start', 'vehicles.mid', 'engine.fore', 'engine.cat1', 'engine.cat3', 'engine.cat4', 'pump.aft', 'pantry.counter', 'research.star', 'anteroom.right', 'archive.plans']),
    ('starboard', 'Through steam and water', 'infiltrate', ['hold.start', 'cargo.star', 'workshop.lift', 'laundry.table', 'tanks.fore', 'washS.basin2', 'cabins.fore', 'wardroom.guest', 'gangofficers.aft', 'research.chief', 'anteroom.right', 'archive.plans']),
    ('above', 'From above, with the commander\'s key', 'infiltrate', ['inner.mid', 'command.door1', 'gangcommand.aft', 'adjutant.mid', 'gangcommand.guard', 'towerfoot.door', 'archive.ring', 'archive.plans']),
    ('escape', 'Way out: past the inner checkpoint', 'escape', ['pantry.counter', 'research.chief', 'gangofficers.mid', 'inner.mid', 'command.door1', 'gangcommand.aft', 'gallery.aft', 'towerfoot.door', 'roof.middle']),
    ('escapeport', 'Way out: great hall and winter garden, once its bolt is drawn', 'escape', ['pantry.counter', 'research.chief', 'trophy.up2', 'trophy.aft', 'garden.aft', 'adjutant.mid', 'gallery.aft', 'towerfoot.door', 'roof.middle']),
    ('escapeladder', 'Way out: ladder of the intelligence office, once its lock is open', 'escape', ['pantry.counter', 'research.chief', 'gangofficers.aft', 'intel.map1', 'cipher.machine2', 'gangcommand.aft', 'gallery.aft', 'towerfoot.door', 'roof.middle'])]
for r in optional:
    if r not in rooms:
        bad('no room ' + r)
for r in rooms:
    if r not in landmark:
        bad('%s has nothing one knows it by' % r)
for r in rooms.values():
    r['landmark'] = landmark[r['id']]
    if r['id'] in story:
        r['story'] = story[r['id']]
    if r['id'] in optional:
        r['optional'] = optional[r['id']]

# ---- two men at the great wheels of the command centre. Here and not in plan_rooms.py: the wheels come from plan_more.py and keep clear of places
if sum(p[0] == 'helm' for p in props) == 2:
    for n_, y_, who_ in (('P', -5.2, 'Officer'), ('S', 5.2, 'Trooper')):
        place('command.helm' + n_, 'command', 100.35, y_, 0, 'Steer')
        man('command.steers' + n_, who_, 'Command', [('command.helm' + n_, None, 300, 500)])
else:
    bad('the two wheels of the command centre are missing')

# ---- Write, Eat, Sit and Sleep are done in a seat. Who has none stands: at the table where there is one, otherwise with a list on his arm
SEATS_ = ('chair', 'bench', 'sofa', 'armchair', 'bunk', 'bed', 'stool', 'deck_chair')
TABLES_ = ('drawing_table', 'lab_table', 'map_table', 'table', 'desk', 'counter')


def seated(q, things):
    a = math.radians(q['yaw'])
    for u in (0., -.1, -.2, -.3, -.4, -.5, -.6):
        x, y = q['at'][0] + u * math.cos(a), q['at'][1] + u * math.sin(a)
        for k, _, px, py, pz, yaw, l, w, h in things:
            b = math.radians(yaw)
            if k in SEATS_ and abs(pz - q['at'][2]) < 1.2 and abs((x - px) * math.cos(b) + (y - py) * math.sin(b)) <= l / 2 and abs(-(x - px) * math.sin(b) + (y - py) * math.cos(b)) <= w / 2:
                return True
    return False


def stand_up(all_, people, things):
    out = []
    for q in all_:
        if q['duty'] not in ('Write', 'Eat', 'Sit', 'Sleep') or seated(q, things):
            continue
        if q['duty'] != 'Write':
            bad('nothing to sit or lie on at ' + q['id'])
            continue
        at_table = any(t[0] in TABLES_ and abs(t[4] - q['at'][2]) < 1.2 and math.dist(ahead(*q['at'][:2], q['yaw'], .9), t[2:4]) < max(t[6], t[7]) / 2 + .3 for t in things)
        q['duty'] = 'Work' if at_table else 'Tally'
        for m in people:
            for t in m['tour']:
                if t['place'] == q['id'] and t['duty'] == 'Write':
                    t['duty'] = q['duty']
        out.append(q['id'] + ' ' + q['duty'])
    print('stand at their writing:', ', '.join(out))


stand_up(places.values(), crew, props)

# ladders where nothing but a rail or a wall is ahead: there one steps off behind oneself, and the rail is open on that side
for l in ladders:
    l['back'] = {'bay': [26], 'colonel': [41.4]}.get(l['id'], [])

# ---- what is heard where: (room or house of the station, loop, how loud, pitch, metres it carries, the piece of furniture it comes from or None for the middle)
HEARD = [('engine', 'LoopEngine', 1.0, 1.0, 46, None), ('enginecontrol', 'LoopEngine', .42, .92, 20, None), ('drying', 'LoopSteam', .55, .85, 20, 'boiler'), ('pump', 'LoopEngine', .40, 1.25, 24, 'pump_block'),
         ('workshop', 'LoopWorks', .45, 1.1, 24, 'lathe'), ('smithy', 'LoopWorks', .75, 1.0, 26, 'hearth'), ('machines', 'LoopWorks', .32, 1.3, 16, 'generator'), ('hold', 'LoopWorks', .22, .85, 34, None),
         ('laundry', 'LoopSteam', .70, 1.0, 18, 'drum'), ('galley', 'LoopSteam', .55, 1.15, 18, 'stove'), ('washS', 'LoopWater', .35, 1.1, 14, 'basins'), ('tanks', 'LoopWater', .40, .8, 22, 'water_tank'), ('garden', 'LoopWater', .38, 1.2, 16, 'landmark'),
         ('mess', 'LoopMess', .75, 1.0, 28, 'table'), ('crewhall', 'LoopMess', .40, .94, 24, 'stove'), ('gallery', 'LoopClock', .30, .9, 16, None),
         ('comms', 'LoopWires', .75, 1.0, 20, 'radio_mast'), ('listening', 'LoopWires', .40, .92, 24, 'switchboard'), ('cipher', 'LoopWires', .60, 1.08, 14, 'console'), ('adjutant', 'LoopWires', .55, 1.0, 16, 'desk'), ('command', 'LoopWires', .28, .9, 24, None),
         ('laboratory', 'LoopLab', .75, 1.0, 20, 'lab_table'), ('research', 'LoopLab', .55, .9, 26, 'lab_table'), ('surgery', 'LoopLab', .30, 1.1, 12, 'lab_table'),
         ('library', 'LoopClock', .65, 1.0, 16, 'landmark'), ('records', 'LoopClock', .40, 1.04, 18, None), ('chart', 'LoopClock', .55, .96, 16, None), ('cabin', 'LoopClock', .60, 1.0, 12, None), ('archive', 'LoopClock', .35, .8, 12, None), ('chapel', 'LoopClock', .30, .85, 14, None),
         ('wardroom', 'LoopGramophone', .60, 1.0, 26, 'gramophone')]
HEARD_THERE = [('works', 'LoopWorks', .6, 1.0, 38, 3.), ('pumps', 'LoopEngine', .4, 1.2, 30, 2.), ('barracks', 'LoopMess', .35, .95, 24, 2.), ('post', 'LoopWires', .5, 1.0, 20, 1.5)]


def heard():
    rows = []
    for r, loop, loud, pitch, far, from_ in HEARD:
        b, p = rooms[r]['box'], next((p for p in props if p[1] == r and p[0].split(':')[0] == from_), None)
        if from_ and not p:
            bad('nothing called %s in %s to be heard' % (from_, r))
        x, y, z = (p[2], p[3], p[4] + min(p[8], 3.) / 2) if p else ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, rooms[r]['z'] + 2.)
        rows.append(dict(on='ship', room=r, loop=loop, at=r2((x, y, z)), power=loud, pitch=pitch, far=far))
    for h, loop, loud, pitch, far, z in HEARD_THERE:
        b = next(q for q in S['buildings'] if q['id'] == h)['box']
        rows.append(dict(on='station', room=h, loop=loop, at=r2(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, z)), power=loud, pitch=pitch, far=far))
    with open(os.path.join(os.path.dirname(OUT), 'ship_sounds.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n "note": "Written by plan.py (plan_tale.py, HEARD): what is heard in which room; at in metres, far in metres, loop is SW_DH_<loop>",\n "sounds": [\n  %s\n ]\n}\n' % ',\n  '.join(json.dumps(q) for q in rows))

# ---- what lies in the first chest of a room to be read (the words stand in loot.json)
PAPERS = {'cargo': 'ShipLoading', 'galley': 'ShipKitchen', 'surgery': 'ShipSurgeon', 'enginecontrol': 'ShipEngine', 'crewhall': 'ShipLetter', 'checkpoint': 'ShipPatrol', 'testroom': 'ShipTest', 'gallery': 'ShipOldGun', 'chart': 'ShipRoute',
          'chapel': 'ShipChapel', 'listening': 'ShipListening', 'trophy': 'ShipTrophy', 'guests': 'ShipGuests', 'towerfoot': 'ShipHatch', 'wardroom': 'ShipKeys', 'supply': 'ShipStores', 'pantry': 'ShipTrays', 'garden': 'ShipGarden', 'cabins': 'ShipColonel'}
for c in chests:
    if c['room'] in PAPERS and c['id'].endswith('.1'):
        c['paper'] = PAPERS[c['room']]
for r in PAPERS:
    if not any(c.get('paper') == PAPERS[r] for c in chests):
        bad('no chest in %s for the paper %s' % (r, PAPERS[r]))


def search_yard():
    """what can be searched at the station: (house, table, x, y where she stands, yaw towards the piece of furniture, paper)"""
    S['chests'] = []
    for house, table, x, y, yaw, paper in (
            ('gatehouse', 'Crew', -22.4, 207.5, 180, 'StationGap'), ('barracks', 'Crew', -113.6, 164.5, 0, None), ('barracks', 'Galley', -132, 204.1, 90, None), ('barracks', 'Armoury', -127, 159.8, 270, None),
            ('post', 'Command', 96.0, 180.5, 0, 'StationWatch'), ('post', 'Officer', 89.6, 176, 180, None), ('works', 'Workshop', -27.7, 178.6, 180, 'StationLamps'), ('works', 'Workshop', -4.5, 167.8, 270, None),
            ('store', 'Cargo', -129.9, -70.8, 270, 'StationCrates'), ('store', 'Cargo', -124.6, -18.2, 270, None), ('pumps', 'Workshop', 139, 114.1, 270, None), ('pumps', 'Crew', 133, 138.4, 90, None)):
        n = sum(c['room'] == house for c in S['chests']) + 1
        S['chests'].append(dict(id='ship.%s.%d' % (house, n), table=table, room=house, at=r2((x, y, 0)), yaw=yaw, **({'paper': paper} if paper else {})))
