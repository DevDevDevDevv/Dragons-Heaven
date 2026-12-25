import wave,struct,json,os,shutil,array
N='ArtCollection/FX/Sounds/SW_DH_%s.wav'; O='Saved/Team/agent5/sound/old/SW_DH_%s.wav'; D='Saved/Team/agent5/sound/page/'; M='Saved/Team/agent5/sound/mix/SW_DH_%s.wav'
P=lambda n: M%n if os.path.exists(M%n) else N%n
def rd(p):
    w=wave.open(p); a=array.array('h',w.readframes(w.getnframes())); c=w.getnchannels(); return [sum(a[i:i+c])/c for i in range(0,len(a),c)],w.getframerate()
def mix(name,parts,t0=0,secs=0):
    L=[(rd(p),v) for p,v in parts]; r=L[0][0][1]; n=max(len(x[0][0]) for x in L); y=[0.]*n
    for (a,q),v in L:
        assert q==r
        for i,x in enumerate(a): y[i]+=x*v
    if secs: y=y[int(t0*r):int((t0+secs)*r)]
    k=.95*32767/max(max(map(abs,y)),1); os.makedirs('Saved/Team/agent5/sound/mix',exist_ok=True)
    w=wave.open(M%name,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(r); w.writeframes(array.array('h',[int(max(-1,min(1,x*k/32767))*32767) for x in y]).tobytes()); w.close()
BL=[('Fist on cloth','Fist','Cloth',0),('Fist on a helmet','Fist','Helmet',0),('Palm on skin','Palm','Skin',0),('Elbow on leather','Elbow','Leather',1),('Knee on cloth','Knee','Cloth',1),('Kick on plate','Foot','Plate',1),('Staff on plate','Shaft','Plate',1),('Shoulder into somebody','Shoulder','Leather',1)]
for nm,t,o,h in BL:
    for i in range(2):
        e='_2' if i else ''; mix('Mix%s%s%s'%(t,o,e),[(N%('Blow'+t+e),1.),(N%('On'+o+e),1.)]+([(N%('BlowHeavy'+e),.85)] if h else []))
HEARD='Saved/BouncedWavFiles/sound/%s.wav'
for nm,src,t0,n in [('HeardFire','fire',1.,11),('HeardPistol','gun_pistol',0,3.1),('HeardRepeater','gun_repeater',0,3.1),('HeardDust','gun_dust',0,3.1),('HeardMech','mech_guns',0,4.9),('HeardJets','mech_jets',0,5.9),('HeardRide','ride_go',2.,5.8),('HeardLift','lift_0',5.,4.5)]: mix(nm,[(HEARD%src,1.)],t0,n)
G=[('Recorded while playing',[(a,'',b,1) for a,b in [('Eight soldiers shoot at you','HeardFire'),('Your signal pistol','HeardPistol'),('Your repeater','HeardRepeater'),('Your dust gun','HeardDust'),('Your mech shoots','HeardMech'),('Your mech jumps and boosts','HeardJets'),('Your speeder, then the boost','HeardRide'),('Aboard when the airship lifts off','HeardLift')]]),
('Guns in the hand',[('Signal pistol','FootPistol','FootPistol',3),('Dust gun','FootGun','FootGun',3),('Repeater, a burst','FootRepeater','FootRepeater',5)]),
('Guns of the machines',[('Autocannon, a burst','GunAuto','GunAuto',4),('Shell gun','GunShell','GunShell',3),('Siege gun','GunSiege','GunSiege',2),('Missile','MissileOut','MissileOut',3),('Beam','Beam','Beam',2)]),
('Where shots land',[('On steel','', 'ShotSteel',4),('In sand','','ShotSand',4),('On stone','','ShotStone',3),('In somebody','','ShotBody',4),('Past your head','','ShotPast',4),('Shell blast','BlastShell','BlastShell',3)]),
('Takeoff',[('Airship, from outside','ShipLift','ShipLift',1),('Airship, from inside','ShipLift','ShipLiftIn',1),('Airship lands','ShipLand','ShipLand',1),('Your machine jumps','Jump','Jump',2),('Your machine boosts','BoostStart','BoostStart',2),('It lands','LandHeavy','LandHeavy',2)]),
('Speeder',[('Start','PowerUp','SkimStart',1),('Riding, slow','LoopSkim','LoopSkim',1),('Riding, full load','LoopSkim','LoopSkimHigh',1),('Boost','BoostStart','SkimBurst',2),('Wind in your ears','','LoopRush',1)]),
('Takedowns',[('Grab','','TakeGrab',3),('Blow','HitHeavy1','TakeBlow',4),('Joint','','TakeBone',3),('Hold','','TakeChoke',2),('He drops','BodyFall','TakeDrop',3)]),
('Blows, by what strikes and what it hits',[(nm,'HitHeavy1' if h else 'HitLight1','Mix'+t+o,2) for nm,t,o,h in BL]+[('Into a wall','','OnWall',3)])]
def env(p,span,n=150):
    w=wave.open(p); a=array.array('h',w.readframes(w.getnframes())); r=w.getframerate(); k=int(span*r/n)
    return [round(max((abs(v) for v in a[i*k:(i+1)*k]),default=0)/32768,2) for i in range(n)]
def long(p):
    w=wave.open(p); return w.getnframes()/w.getframerate()
out=[]
for title,rows in G:
    R=[]
    for name,o,n,t in rows:
        files=[n+('_%d'%(i+1) if i else '') for i in range(t)]
        for f in files: shutil.copyfile(P(f),D+f+'.wav')
        if o: shutil.copyfile(O%o,D+'old_'+o+'.wav')
        span=max(long(P(n)),long(O%o) if o else 0)
        R.append(dict(name=name,old='old_'+o if o else '',new=files,eo=env(O%o,span) if o else [],en=env(P(n),span),burst=(9 if n=='FootRepeater' else 8 if n=='GunAuto' else 1),gap=.11 if n=='FootRepeater' else .13))
    out.append(dict(title=title,rows=R))
json.dump(out,open(D+'sounds.json','w'))
print(sum(os.path.getsize(D+f) for f in os.listdir(D))/1e6,'MB',len(os.listdir(D)))
# one file for each section: [section, start, length] in seconds. The old ones are 44.1 kHz: brought to 48 by straight lines
for gi,g in enumerate(out):
    big=array.array('h'); at={}
    for r in g['rows']:
        for f in ([r['old']] if r['old'] else [])+r['new']:
            if f in at: continue
            w=wave.open(D+f+'.wav'); a=array.array('h',w.readframes(w.getnframes())); q=w.getframerate()
            if q!=48000:
                n=int(len(a)*48000/q); a=array.array('h',[int(a[int(i*q/48000)]*(1-(i*q/48000)%1)+a[min(int(i*q/48000)+1,len(a)-1)]*((i*q/48000)%1)) for i in range(n)])
            at[f]=[gi,len(big),len(a)]; big.extend(a)
    w=wave.open(D+'s%d.wav'%gi,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(big.tobytes()); w.close()
    g['at']=at
json.dump(out,open(D+'sounds.json','w'))
for f in os.listdir(D):
    if f.endswith('.wav') and not (f[0]=='s' and f[1:-4].isdigit()): os.remove(D+f)
print([(f,round(os.path.getsize(D+f)/1e6,1)) for f in os.listdir(D)])
