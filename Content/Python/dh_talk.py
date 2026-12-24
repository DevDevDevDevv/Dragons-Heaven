"""What the people of the city say. Each line: topic, who may say it, text. Who: jobs C citizen, M merchant, W worker, G watch, P porter;
quarters core terrace gate bazaar south works garrison old; goods 0 jars 1 cloth 2 food 3 parts 4 fruit 5 drawings (the head engineer); old: elders only.
A line that fits its speaker closely is preferred, so the general ones fill the gaps."""

WOMEN = 'Adela Amira Anwen Basma Calla Celeste Dalia Delphi Edda Elspeth Farah Fenna Hedy Ilse Imani Iona Jasna Kaya Leona Lucia Maren Marisol Mina Naima Nerys Odile Oona Petra Rasha Renske Rosalind Sabine Samira Sanna Selma Sevda Tamsin Tilda Vesna Yara Yusra Zelie Zora'.split()
MEN = 'Abram Adil Anselm Bastian Bram Casimir Corin Dario Demir Edwin Elias Emre Farid Gideon Hakim Halvar Idris Ivo Jarek Joss Kamal Karim Lorenz Luca Malik Marek Matthis Milos Nadir Niels Omar Orhan Oswin Pavel Radek Rafiq Roan Samir Stellan Tariq Tobias Ulrich Viggo Yannis Zahir'.split()
FAMILY = 'Abendroth Alcott Arslan Barrow Belmar Brandt Cask Coriander Crane Dray Dunmore Fairweather Fennel Furnace Garrick Hallam Harrow Hollis Kestrel Kiln Lamplight Larkin Lindqvist Madder Marl Merrow Mirza Nightingale Oduya Ostler Pell Quill Reyes Rook Saltmarsh Sandoval Sayer Sirocco Stillwater Tanner Tarn Thresh Vantongeren Wainwright Weir Wells Yilmaz'.split()

LINES = '''
greeting | | Oh, hello there. Can I help you?
greeting | | Good day to you. The wind is kind this morning.
greeting | | Hello. You have sand on your shoulder. Everyone does.
greeting | C | Hm? Sorry, I was somewhere else entirely. Hello.
greeting | C | You're the pilot, aren't you? I saw a walker's shadow come through the gate.
greeting | C | Good day. If you are lost, just look for the Great Tower and start again.
greeting | C | Well met. You walk like someone with nowhere to be. I envy that.
greeting | C | Hello! Mind the tram, it never minds you.
greeting | C old | Come closer, my eyes are not what they were. Ah. A kind face.
greeting | C old | Sit, stand, as you like. I have all the time in the world and very little of it left.
greeting | C terrace | Good day. You have climbed all the way up here? Then you have earned the view.
greeting | C old-town | Welcome to the old quarter. Nothing here is straight, and we like it that way.
greeting | M | Welcome, welcome! Looking costs nothing.
greeting | M | Ah, a customer! Or a listener. I take both.
greeting | M | Good day! Touch anything you like. Put it back where it was.
greeting | M | Come into the shade, friend. What are you after?
greeting | M goods2 | Hungry? You look hungry. Everyone who comes through that gate is hungry.
greeting | M goods4 | Fresh this morning! Well, fresh for the desert.
greeting | M goods3 | Need a part? Tell me what broke and how loudly.
greeting | M goods1 | Feel that weave. Go on. That one keeps the sun off till evening.
greeting | M goods0 | Careful with the tall ones, they lean. So do I, by evening.
greeting | M goods5 | There you are. Did you bring notes, or only sand?
greeting | M goods5 | Mind the models. The small one took two winters.
greeting | W | Can't stop long, but go on.
greeting | W | Watch your sleeve, that's wet oil. What do you need?
greeting | W | Hello! Speak up, my ears still have the hammer in them.
greeting | W works | You're in the Works, so keep your hands to yourself and we'll all go home with ten fingers.
greeting | P | Quick, please. This gets heavier when I stand still.
greeting | P | Hello. No, don't help. If you help I lose the rhythm.
greeting | G | Good day. Keep the way clear, please.
greeting | G | Pilot. Your walker is on our list, so you may pass.
greeting | G | Hello. All quiet, and I would like it to stay so.
greeting | G gate | Welcome through the gate. Weapons low, voices low, prices high.
greeting | G garrison | This is the garrison. You may look, you may not wander.
greeting | C rider | Room for one more. Hold on to something, it leans in the bends.
greeting | C rider | Hello! Going round, or going somewhere?
greeting | C seated | Pull up a stool, if you find one with four legs.
greeting | C again | Ah, you again. Good. I was hoping for company that walks.
greeting | C again | Back so soon? Then I must have said something clever.
greeting | M again | There you are! I told everyone you would come back.
greeting | M again | My favourite customer. Do not tell the others, I say it to them too.
greeting | W again | You again. Hand me that. No, the other one. Thank you.
greeting | G again | Pilot. Still in one piece, I see.
greeting | P again | Oh, good, it is you. You do not ask me to put it down.

farewell | | Go well. Keep your water close.
farewell | | Safe roads, and soft sand.
farewell | | Until next time, then.
farewell | C | Goodbye! And do drink something.
farewell | C | Take care. Come and find me if you hear something interesting.
farewell | C | Well, I should be moving too. Goodbye.
farewell | C old | Go on, then. Do not run on the stairs.
farewell | M | Come back when your purse is heavier!
farewell | M | Tell your friends. Tell your enemies too, they also need things.
farewell | M goods2 | Eat something before you go out there. Anything.
farewell | M goods3 | If it rattles, come back. If it stops rattling, come back faster.
farewell | M goods5 | Bring me numbers next time. I like numbers.
farewell | W | Right. Back to it.
farewell | W | Good luck. And check your seals.
farewell | P | Finally. My arms thank you.
farewell | G | Move along safely.
farewell | G | Good day, pilot. Stay on this side of the wall after dark.
'''


# What the player can say, and to whom. "@ name < after | who | words": after names a question that has to be answered first. The lines under it,
# "- who | text", are the answers; the closest fit is given. More who words: rider on the tram or waiting for it, seated at a table or on a
# bench, again someone spoken to before. In an answer {stop} is the nearest tram stop, {way} where it lies, {due} when the next tram comes.
ASKS = '''
@ quarter | C | What is this part of the city like?
- core | You are in the middle of it all. The Great Tower, the Water Guild, Assembly Square. Everything that is decided is decided here.
- core | It is loud by day and echoes by night. I would not live anywhere else.
- terrace | The Terrace gets the first breeze and the last of the light. That is what we pay for.
- terrace | The Terrace Hive holds more families than some towns. You learn everyone's cooking.
- gate | Everyone who comes to the city comes past us. Caravans, pilots, trouble.
- gate | Try the Caravan Inn. The beds are hard, but nobody has ever been robbed there twice.
- bazaar | This is the Lantern Bazaar. If it is not sold here, it has not been invented.
- bazaar | Come after dusk, when they light the lanterns. The same goods look twice as dear.
- south | It is quiet down here. You can hear the water under the stones, if you stand still.
- south | The Cistern Baths open to everyone on the last day of the week. Bring your own towel.
- works | The Foundry has not gone cold in thirty years. You stop hearing it. Then you visit someone else and cannot sleep.
- garrison | The Parade Ground is off limits when the horn sounds. You will know the horn.
- old-town | This is where the city began, round the Old Well. The streets still go where the goats went.
- | Everything here leans towards the Great Tower. When the dust comes, you steer by its lights.

@ living | C | What do you do for a living?
- | I mend nets for the dust screens. Every roof has one. Nobody ever looks up.
- | I teach the little ones their letters, mornings. Afternoons I recover.
- | I write letters for people who cannot. You would be surprised what I know.
- | Lamps. I light them, I clean them, I curse them.
- | I keep bees on a roof. Yes, here. No, I will not tell you which roof.
- | I play the strings at the Wheel Inn. If you heard something sad last night, that was the cheerful one.
- | I count tram passengers for the Assembly. You are my four hundredth stranger today.
- | I am between caravans. That is what one says when the last caravan left without you.
- core | I keep accounts at the Water Guild. It is exactly as dry as it sounds.
- terrace | I look after other people's gardens. Mine is a pot with a very brave weed.
- old | I drove a hauler for forty years. Now my knees tell me the weather.
- old | I raised five children and buried two walkers. Ask me which made more noise.

@ like < living | C | Do you like it?
- | On good days. On the others I like complaining about it, which is nearly the same.
- | I like that I know everyone I meet on the way there. Not everybody can say that.
- | It feeds me, it tires me, and it is never the same twice. Yes. I suppose I do.
- old | I liked it enough to forget to stop. That is the trick, I think.

@ gossip | C | What are people talking about?
- | My neighbour swears a walker went past at night with nobody inside. My neighbour also drinks.
- | They are repainting the signs on the avenue. Same colours. It took a committee.
- | There was a fight outside the inn. Two pilots, one bill.
- | The Water Guild raised the ledger again. A spoon a day, they say. Spoons add up.
- | Another caravan is late. They always blame the dunes.
- old | News? At my age it is all the same news with new names.

@ believe < gossip | C | Do you believe that?
- | I believe whoever told me believed it. That is usually as far as I go.
- | Before breakfast, no. After dark, ask me again.
- | It does not have to be true to be worth passing on.

@ see | C | What should I see while I'm here?
- | Go up the North Stairs at sunset, look back once, and then try to tell me you want to leave.
- | The Sunwheel over the water, when the light comes through it. Stand on the south side.
- | Ride the tram all the way round. It takes a few minutes and you will have seen everything twice.
- bazaar | You are looking at it. But keep walking until the street gets narrow, that is where the good things are.
- gate | Walk up Gate Avenue under the banners, slowly. Everyone does it quickly the first time and regrets it.

@ pilots | C | How do people feel about pilots?
- | Grateful, when the horn sounds. The rest of the time we wish you would park further away.
- | The children draw you on the walls. The walls are not always theirs.
- | My cups dance on the shelf when one of you walks by. I moved the good ones down.
- | You bring the caravans home. Nobody forgets that, even if nobody says it.

@ sitting | C seated | May I ask what you're having?
- | Mint tea, with too much of everything in it. Order it that way.
- | Lentils, flatbread, and a view of other people working. The third part is what I come for.
- | Something the cook calls the usual. I have never dared to ask the usual what.

@ oldcity | C old | What was the city like when you were young?
- | When I was small there was one well and forty tents inside this wall. Now they put up a tower and call it old.
- | Darker. We had one lamp to a street, and we knew every star by name because of it.
- | They painted this whole street after the great storm. The sand took it back in a year. It looks better now.

@ storm < oldcity | C old | You saw the great storm?
- | Three days. You could not see your own hand, and you could hear the wall singing. I do not hum that note, ever.
- | I held a door shut for a day and a night with a man I had never met. We married our children to each other afterwards.

@ advice | C old | Any advice for a young pilot?
- | Drink before you are thirsty, turn back before you are tired, and never trust a dune that was not there yesterday.
- | Learn to be bored. Everyone I knew who could not be bored is buried out there.

@ ride | C rider | Do you take the tram often?
- | Every day. The left side has the view, the right side has the shade. Choose who you are.
- | Since they closed the ring, yes. Before that you had to get off and walk the last bit, like an animal.
- | Only when my feet vote for it. Today it was unanimous.

@ getoff | C rider | Where are you getting off?
- | Wherever it smells best. That is usually the Bazaar.
- | When I have finished thinking. Some days I go round three times.
- | Two more stops, if nobody holds the doors.

@ again | C again | How have you been since we last spoke?
- | Older by exactly that much. And you, still in one piece? Good.
- | The same, but with more sand in it. It is kind of you to ask.
- | I told my sister I had talked to a pilot. She wants to know if you are taller than the last one.

@ wares | M | What are you selling?
- goods0 | Jars, bowls, water pots. Fired twice, so they survive a fall from the table. Not from a walker.
- goods1 | Cloth, scarves, sun veils. The red is madder root, the blue I do not talk about.
- goods2 | Flatbread, lentils, skewers. The skewers are goat. Mostly goat.
- goods3 | Bearings, valves, couplings. If it came out of a walker, I know which one, and what it did wrong.
- goods4 | Melons from the cistern gardens, dates from the caravans. The melons are cheaper than they were. The dates are not.

@ haggle < wares | M | Is that your best price?
- | That is my best price, my mother's price and my last price. Ask me again at sundown.
- | For you? No. For you with a smile? Also no. But I enjoyed it.
- goods0 | Pick one with a crack and we can talk. All of them have character. The cracks are free.
- goods1 | Measure it yourself, then we argue about your arms instead of my price.
- goods2 | You are haggling over a flatbread. Eat it first, then tell me what it was worth.
- goods3 | The price is fixed by how badly you need it. You came in limping, so.
- goods4 | It ripens while we talk. In an hour it will be cheaper, and in two it will be jam.

@ glaze | M goods0 | How do you get that colour in the glaze?
- | Ash from the Foundry. They throw it away, and I sell it back to them as plates.
- | Copper, a hot fire, and no visitors during the firing. The last one is the secret.

@ potbest < glaze | M goods0 | Which piece are you proudest of?
- | The tall one at the back. It leans, it is not for sale, and it has outlived two shelves.

@ weave | M goods1 | Who weaves all of this?
- | My aunt, her sisters, and a loom that is older than the tram. I only talk. We all do what we are good at.
- | Women up on the Terrace, mostly. You can tell whose hands by the edges. This one hums, see how even it is?

@ scarf < weave | M goods1 | What would you give a pilot?
- | A good scarf. It has saved more pilots than a good engine. Grey-green, so the dust does not show.
- | Something red. If you have to walk home, I want them to find you.

@ hungry | M goods2 | What's good today?
- | The lentils. The lentils are good every day. Today I am only a little ashamed of the skewers.
- | Whatever is still steaming. That is the whole art of eating in a street.

@ kitchen < hungry | M goods2 | Who taught you to cook?
- | A caravan cook with one eye and no patience. I still flinch when I salt too early.
- | Hunger, first. Then my grandmother, who was worse.

@ partsfrom | M goods3 | Where do these parts come from?
- | Wrecks, mostly. The desert takes a machine in a night and gives it back in ten years, a gear at a time.
- | Salvagers bring them by weight. I sell them by name. That is the whole business.

@ claw < partsfrom | M goods3 | Seen anything strange lately?
- | A plate as thick as my hand, bitten through. Bitten. I have it under the counter, and I do not sell that one.
- | Someone out there is taking walkers apart. I see the pieces come in, and I do not ask, but I count.

@ repair | M goods3 | Can you fix a walker's knee?
- | I can sell you what fixes it. For the fixing, ask in the Works, and bring something cold to drink.

@ need | M goods5 | What do you need from me?
- | Marks for the workshop and field notes for us. The notes are worth more. Marks only tell me what something cost.
- | Field notes. You find them on wrecks, and on people who should have stayed at home. Every page saves us a mistake.

@ drawing < need | M goods5 | What are you drawing now?
- | Legs, mostly. Everyone asks for guns, and then they walk into a ditch.
- | Something that fits your walker. The old frames carry more than the books say.

@ frame | M goods5 | What do you think of my walker?
- | Older than this house, and built by people who expected it to come home. That is rare.
- | A good frame with tired joints. I could say the same of myself.

@ ripe | M goods4 | How do you grow fruit in a desert?
- | Under the city, by the cistern. Old glass, old water and a great deal of shouting at beetles.
- | You do not. You persuade it. The melons are easy, the figs hold grudges.

@ dates < ripe | M goods4 | And how long do the dates keep?
- | A year. I have proof. Try one of those.
- | Longer than most marriages, and they get sweeter.

@ trade | M | How is business?
- | Prices are up, tempers are up, and it is not even noon.
- | A buyer came in from the far wells and took everything blue. Everything. I still wonder about it.
- goods2 | Salt is short. If you find a caravan with salt, I never told you, but tell me first.
- bazaar | In the Bazaar you do not ask that before the lamps are lit. After, you can see it on our faces.

@ rivals < trade | M | And your neighbours?
- | Thieves, all of them. I am eating with them tonight, so do not repeat that.
- | The best people I know. Do not buy anything from them.

@ regular | M again | I'm back.
- | I see that! And with the same purse. Well, sit down, looking still costs nothing.
- | I kept your place in the shade. Now, this time you touch something, you buy it.

@ watch | G | How is the watch going?
- | Movement beyond the dunes, nothing near. If you ride out, ride out fuelled.
- | Quiet. I do not like to say it out loud, so forget that I did.
- gate | Three strangers through the gate today, counting you. The other two bought hats.
- garrison | Drill in the morning, wall in the evening. In between we polish things that were clean.

@ raiders < watch | G | Any raiders?
- | They tried the south road. They met a flagship. It was a short meeting.
- | Tracks, two nights ago, east of the old wrecks. Light machines, four of them. They looked and went home.

@ helpwatch < raiders | G | Can I help?
- | Keep your machine fuelled and your ears open. If the long horn goes, you will know where we want you.
- | Tell us what you see out there. One pilot who talks is worth ten who boast.

@ rules | G | What are the rules here?
- | Weapons down, engines slow, and give way to water carriers. The rest you would do anyway.
- | No fighting inside the wall. If you must, the Parade Ground opens at dawn, and the sergeant keeps score.
- gate | Walkers keep to Gate Avenue. The side streets were built for goats, and the goats complain.

@ trouble < rules | G | And if someone breaks them?
- | First we ask. Then we ask louder. I have never needed the third one.
- | They sweep the avenue for a week. In a city like this, that is a life sentence.

@ tramguard | G | Where do I catch the tram?
- | {stop}, that is your nearest stop, {way}. The next one is due {due}. Up the stairs, and stand clear until the doors open.
- | Look for the platform at {stop}, {way}. Next tram {due}. Mind the gap, it is a long way down.

@ horn | G | What do the horns mean?
- | If you hear the long horn, get indoors. The short horn is only lunch.
- | One long, everybody inside. Two long, every pilot to their machine. I have heard two long exactly once.

@ wall | G | What do you see from up on the wall?
- | Sand, and then more of it. But some mornings there is a caravan on the edge of it, and then you forget the rest.
- garrison | From the East Watch you can see a dust trail half a day before it arrives. We take bets on what it is.

@ longday < wall | G | Long shifts?
- | Twelve hours on the wall, twelve off it. You learn to sleep standing up.
- | Long enough to name every crow. The fat one is the captain.

@ guardagain | G again | Still on duty?
- | Still. If I ever leave this spot, they will have to repaint the paving.
- | You again. Good. Familiar faces are half of my work.

@ mending | W | What are you working on?
- | Joints, seals, pumps. The desert breaks it, I unbreak it. We have an understanding.
- | I am waiting for a part that was promised yesterday. So today I am polishing the hole it goes in.
- | They want the hauler by sundown. They wanted it by yesterday's sundown, too.
- works | I pour at the Foundry. Two shifts of heat and then a cold bath at the Cistern. There is no better life.

@ worst < mending | W | What's the worst thing you've had to fix?
- | A walker that had been driven home on one leg. The pilot said it pulled a little to the left.
- | The tram's bell. Four men, two days, and it was a bird's nest.
- | Anything somebody has already tried to fix.

@ mysand | W | Got a tip for keeping sand out of a machine?
- | Sand gets into everything. My whole trade is asking it to leave. Grease the seals at night, when the metal shrinks.
- | Wrap your joints, blow out the filters, and do not park facing the wind. Nobody does the third one.

@ clawmarks | W | Seen any odd damage lately?
- | We had a machine in from the desert with claw marks on it. The foreman says rocks. I have seen rocks.
- | A blade cut, clean through a shoulder joint, no burr at all. Whoever held that knew exactly what they were doing.

@ who < clawmarks | W | What do you think did it?
- | I think I sleep better not thinking. But I would bring something heavier than a rifle.

@ pump | W | What is that knocking under the street?
- | The big pump by the old well. Three knocks, a pause, three knocks. We call her Grandmother.
- | Pipes. Or Grandmother, the big pump. If she ever stops, run for a bucket.

@ apprentice | W | How does one learn this trade?
- | You hold the lamp for three years. Then one day someone hands you the spanner and holds the lamp.
- works | Come at the first bell and do not touch anything red. That is the first lesson. Most people fail it.

@ workagain | W again | Did you get it running?
- | It runs. I do not know why, and I am not going to look.
- | It ran, it stopped, we had words. Tomorrow it runs.

@ load | P | What are you carrying?
- | Forty crates a day. I do not ask what is in them. This one ticks.
- | Lamp oil, or soup. They stack the same, so I am gentle with everything.
- bazaar | Something for a stall that swore it closed last week. I only follow the label.

@ heavy < load | P | Isn't that heavy?
- | Only when I stop to talk about it.
- | The trick is not the back, it is the breathing. And not having friends on the top floor.

@ route | P | How do you find your way so fast?
- | From the yard to the bazaar and back. I have worn my own path into the stone.
- | Never the avenue. Under the arches, behind the baths, and ask the cats.

@ hear | P | You must hear a lot.
- | I hear things. People forget that a crate has somebody under it. But I do not repeat them.
- | I heard that the tall pilot owes the inn for a table. Is that you? I did not ask.

@ paid < hear | P | Do they pay you well for it?
- | By the crate, not by the secret. A pity, some days.

@ tram | C M W P | Where is the nearest tram stop?
- | {stop}, {way}. The next one comes {due}.
- | You want {stop}. It lies {way}. If you hurry, the next one is {due}.
- C old | {stop}, {way}. Take the stairs slowly, it waits longer than people think.
- W | {stop}, {way}. Next tram {due}. We greased the doors this morning, so they shut like they mean it.
- P | {stop}, {way}. I never take it. They charge for the crates.

@ news | | Any news?
- | They say a storm is building out east. They say that every week, and once a month they are right.
- | Somebody saw lights in the old wrecks again. Salvagers, most likely. I hope salvagers.
- | They have closed the tram line into a full ring at last. My cousin rode it four times, just to be sure.
- W | The Foundry is casting something large. Nobody says what. It has fingers.
- G | A new face in the garrison, and a new machine under a sheet. That is all I am allowed to have noticed.
- P | Three houses on the Terrace are sending for more jars than they have shelves. I say nothing.
- M | The caravans are paying in salt again. That never means anything good, and it always means money.
'''


def _who(e, who, topic=''):
    import unreal
    J, Q = unreal.DHCivilJob, unreal.DHQuarter
    jobs = dict(C=J.CITIZEN, M=J.MERCHANT, W=J.WORKER, G=J.GUARD, P=J.PORTER)
    quarters = dict(core=Q.CORE, terrace=Q.TERRACE, gate=Q.GATE, bazaar=Q.BAZAAR, south=Q.SOUTH, works=Q.WORKS, garrison=Q.GARRISON)
    quarters['old-town'] = Q.OLD
    js, qs = [], []
    for w in who.split():
        if w in jobs:
            js.append(jobs[w])
        elif w in ('old', 'rider', 'seated', 'again'):
            e.set_editor_property(dict(old='old_only', rider='riding', seated='seated', again='again')[w], True)
        elif w[:5] == 'goods':
            e.set_editor_property('goods', int(w[5:]))
        else:
            qs.append(quarters[w])
    e.set_editor_property('jobs', js)
    e.set_editor_property('quarters', qs)
    return e


def lines():
    """greetings and farewells, and the answers to every question"""
    import unreal
    T = unreal.DHTalkTopic
    out = []

    def add(topic, who, text, ask=''):
        e = _who(unreal.DHTalkLine(), who)
        e.set_editor_property('topic', topic)
        e.set_editor_property('text', text)
        if ask:
            e.set_editor_property('ask', ask)
        out.append(e)
    for l in LINES.strip().splitlines():
        if l.strip():
            t, who, text = [x.strip() for x in l.split('|', 2)]
            add(dict(greeting=T.GREETING, farewell=T.FAREWELL)[t], who, text)
    for name, after, who, text, ans in questions():
        for w, a in ans:
            add(T.ANSWER, w, a, name)
    return out


def questions():
    """(name, after, who, words, [(who, answer)])"""
    out = []
    for l in ASKS.strip().splitlines():
        if l[:1] == '@':
            n, who, text = [x.strip() for x in l[1:].split('|', 2)]
            n, _, after = [x.strip() for x in n.partition('<')]
            out.append((n, after, who, text, []))
        elif l[:1] == '-':
            who, text = [x.strip() for x in l[1:].split('|', 1)]
            out[-1][4].append((who, text))
    names = [o[0] for o in out]
    assert len(set(names)) == len(names), 'a question twice'
    assert all(o[1] in names for o in out if o[1]) and all(o[4] for o in out), 'a question without its answer'
    return out


def asks():
    import unreal
    out = []
    for name, after, who, text, _ in questions():
        e = _who(unreal.DHTalkAsk(), who)
        e.set_editor_property('name', name)
        if after:
            e.set_editor_property('after', after)
        e.set_editor_property('text', text)
        out.append(e)
    return out
