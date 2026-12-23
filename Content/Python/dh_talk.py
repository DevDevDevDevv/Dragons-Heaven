"""What the people of the city say. Each line: topic, who may say it, text. Who: jobs C citizen, M merchant, W worker, G watch, P porter;
quarters core terrace gate bazaar south works garrison old; goods 0 jars 1 cloth 2 food 3 parts 4 fruit; old: elders only.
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

city | | Everything here leans towards the Great Tower. When the dust comes, you steer by its lights.
city | | The wall is older than any of us. We only keep patching it.
city | | Take the tram once round if you are new. By the time you are back you will know where you live.
city | | People say the desert surrounds the city. I think the city just interrupts it.
city | C | In the evening the lamps come on along Gate Avenue, one after another. I always stop for that.
city | C | You can walk from the gate to the tower without once leaving the shade, if you know where the awnings are.
city | C old | When I was small there was one well and forty tents inside this wall. Now they put up a tower and call it old.
city | C old | They painted this whole street after the great storm. The sand took it back in a year. It looks better now.
city | core | You are in the middle of it all. The Great Tower, the Water Guild, Assembly Square. Everything that is decided is decided here.
city | core | The Water Guild House keeps the ledger of every drop. Be polite to them.
city | core | Assembly Square fills up when there is news. If you see it full, do not ask, just listen.
city | terrace | The Terrace gets the first breeze and the last of the light. That is what we pay for.
city | terrace | The Terrace Hive holds more families than some towns. You learn everyone's cooking.
city | terrace | The Governor's Court is behind those walls. The garden inside is real. I have smelled it.
city | gate | Everyone who comes to the city comes past us. Caravans, pilots, trouble.
city | gate | The Caravan Yard never sleeps. If you need to leave quietly, do not leave from there.
city | gate | Try the Caravan Inn. The beds are hard, but nobody has ever been robbed there twice.
city | bazaar | This is the Lantern Bazaar. If it is not sold here, it has not been invented.
city | bazaar | Come after dusk, when they light the lanterns. The same goods look twice as dear.
city | bazaar | The Bazaar Kitchen feeds half the quarter. Follow your nose, then follow the queue.
city | south | We have the Cistern. As long as it is full, nobody in this city argues for long.
city | south | The Cistern Baths open to everyone on the last day of the week. Bring your own towel.
city | south | It is quiet down here. You can hear the water under the stones, if you stand still.
city | works | The Foundry has not gone cold in thirty years. You stop hearing it. Then you visit someone else and cannot sleep.
city | works | Everything in the city that turns, lifts or drips passed through this yard at some point.
city | works | Wagon Repair will fix anything with a wheel. Things with legs go to the hangar.
city | garrison | The Parade Ground is off limits when the horn sounds. You will know the horn.
city | garrison | From the East Watch you can see a dust trail half a day before it arrives.
city | old | This is where the city began, round the Old Well. The streets still go where the goats went.
city | old | Wheel Square has the Wheel Inn, and the Wheel Inn has the best tea. I do not make the rules.
city | old | The North Stairs count one hundred and twelve steps going down and about a thousand going up.

work | C | I mend nets for the dust screens. Every roof has one. Nobody ever looks up.
work | C | I teach the little ones their letters, mornings. Afternoons I recover.
work | C | I write letters for people who cannot. You would be surprised what I know.
work | C | Lamps. I light them, I clean them, I curse them.
work | C | I keep bees on a roof. Yes, here. No, I will not tell you which roof.
work | C | I play the strings at the Wheel Inn. If you heard something sad last night, that was the cheerful one.
work | C | I count tram passengers for the Assembly. You are my four hundredth stranger today.
work | C | At the moment? I stand here and enjoy that I am not working.
work | C | I am between caravans. That is what one says when the last caravan left without you.
work | C old | I drove a hauler for forty years. Now my knees tell me the weather.
work | C old | I raised five children and buried two walkers. Ask me which made more noise.
work | C core | I keep accounts at the Water Guild. It is exactly as dry as it sounds.
work | C terrace | I look after other people's gardens. Mine is a pot with a very brave weed.
work | M goods0 | Jars, bowls, water pots. Fired twice, so they survive a fall from the table. Not from a walker.
work | M goods0 | This glaze is ash from the Foundry. They throw it away, I sell it back to them as plates.
work | M goods1 | Cloth, scarves, sun veils. The red is madder root, the blue I do not talk about.
work | M goods1 | A good scarf has saved more pilots than a good engine. I tell every pilot that.
work | M goods2 | Flatbread, lentils, skewers. The skewers are goat. Mostly goat.
work | M goods2 | I start the dough before the lamps go out. By noon I am the most popular person on this street.
work | M goods3 | Bearings, valves, couplings. If it came out of a walker, I know which one, and what it did wrong.
work | M goods3 | That gear there has crossed the desert twice. It has seen more than you have.
work | M goods4 | Melons from the cistern gardens, dates from the caravans. The melons are cheaper than they were. The dates are not.
work | M goods4 | Dates keep for a year. I have proof. Try one of those.
work | W | Joints, seals, pumps. The desert breaks it, I unbreak it. We have an understanding.
work | W | I am waiting for a part that was promised yesterday. So today I am polishing the hole it goes in.
work | W | Sand gets into everything. My whole trade is asking it to leave.
work | W works | I pour at the Foundry. Two shifts of heat and then a cold bath at the Cistern. There is no better life.
work | W | They want the hauler by sundown. They wanted it by yesterday's sundown, too.
work | P | I carry things from people who have them to people who want them. Somebody else gets paid for the thinking.
work | P | Forty crates a day. I do not ask what is in them. This one ticks.
work | P | From the yard to the bazaar and back. I have worn my own path into the stone.
work | G | We walk the streets, we watch the wall, we ask people to move their carts. Mostly the carts.
work | G | Twelve hours on the wall, twelve off it. You learn to sleep standing up.
work | G | If you hear the long horn, get indoors. The short horn is only lunch.
work | G garrison | I keep the duty roll. It is all names and no sleep.

news | | Another caravan is late. They always blame the dunes.
news | | They say a storm is building out east. They say that every week, and once a month they are right.
news | | Somebody saw lights in the old wrecks again. Salvagers, most likely. I hope salvagers.
news | | The tram was late today. That has not happened since the storm.
news | C | My neighbour swears a walker went past at night with nobody inside. My neighbour also drinks.
news | C | They are repainting the signs on the avenue. Same colours. It took a committee.
news | C | There was a fight outside the inn. Two pilots, one bill.
news | C | The Water Guild raised the ledger again. A spoon a day, they say. Spoons add up.
news | C old | News? At my age it is all the same news with new names.
news | M | Prices are up, tempers are up, and it is not even noon.
news | M | A buyer came in from the far wells and took everything blue. Everything. I still wonder about it.
news | M goods3 | Someone out there is taking walkers apart. I see the pieces come in, and I do not ask, but I count.
news | M goods2 | Salt is short. If you find a caravan with salt, I never told you, but tell me first.
news | W | We had a machine in from the desert with claw marks on it. The foreman says rocks. I have seen rocks.
news | W | The big pump by the old well knocks again. Three knocks, a pause, three knocks. We call her Grandmother.
news | P | I hear things. People forget that a crate has somebody under it. But I do not repeat them.
news | G | Movement beyond the dunes, nothing near. If you ride out, ride out fuelled.
news | G | Raiders tried the south road. They met a flagship. It was a short meeting.
news | G gate | Three strangers through the gate today, counting you. The other two bought hats.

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
farewell | W | Right. Back to it.
farewell | W | Good luck. And check your seals.
farewell | P | Finally. My arms thank you.
farewell | G | Move along safely.
farewell | G | Good day, pilot. Stay on this side of the wall after dark.
'''


def lines():
    import unreal
    T = unreal.DHTalkTopic
    J = unreal.DHCivilJob
    Q = unreal.DHQuarter
    topics = dict(greeting=T.GREETING, city=T.CITY, work=T.WORK, news=T.NEWS, farewell=T.FAREWELL)
    jobs = dict(C=J.CITIZEN, M=J.MERCHANT, W=J.WORKER, G=J.GUARD, P=J.PORTER)
    quarters = dict(core=Q.CORE, terrace=Q.TERRACE, gate=Q.GATE, bazaar=Q.BAZAAR, south=Q.SOUTH, works=Q.WORKS, garrison=Q.GARRISON)
    quarters['old-town'] = Q.OLD
    out = []
    for l in LINES.strip().splitlines():
        if not l.strip():
            continue
        t, who, text = [x.strip() for x in l.split('|', 2)]
        e = unreal.DHTalkLine()
        e.set_editor_property('topic', topics[t])
        js, qs = [], []
        for w in who.split():
            if w in jobs:
                js.append(jobs[w])
            elif w == 'old':
                if t == 'city' and who == 'old':
                    qs.append(Q.OLD)
                else:
                    e.set_editor_property('old_only', True)
            elif w[:5] == 'goods':
                e.set_editor_property('goods', int(w[5:]))
            else:
                qs.append(quarters[w])
        e.set_editor_property('jobs', js)
        e.set_editor_property('quarters', qs)
        e.set_editor_property('text', text)
        out.append(e)
    return out
