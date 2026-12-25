import sys, shutil, re
C='Saved/Team/agent5/chk/'; S='Source/MyProject/'
s=open(S+'DHFightComponent.cpp',encoding='utf-8-sig',newline='').read(); crlf='\r\n' in s; s=s.replace('\r\n','\n')
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:80]); s=s.replace(a,b)
r('''		// both hang still for a moment: that pause is most of what makes a blow feel heavy
		const float Hang = Move.HitStop * (bBlocked ? 0.6f : 1.f);
		Freeze(Hang);
''','''		// heard, felt and seen (DHImpact); a blow with weight holds both still for a moment
		H.bBlocked = bBlocked;
		const float Hang = FDHImpact::Blow(H, Body, Other, Move.HitStop, Move.Shake);
		Freeze(Hang);
''')
i=s.index('void UDHFightComponent::Land('); j=s.index('\n}\n',i)
body=s[i:j]
a=body.index('	const bool bHeavy = Move.Kind'); b=body.index('	UDHCrowdSubsystem::Noise(')
keep=[l for l in body[a:b].split('\n') if 'Momentum' in l]
print('Momentum lines inside the cut:',keep)
assert len(keep)==1
mom=body[body.index('	if (!bBlocked)\n'):]; mom=mom[:mom.index('\n	}\n')+4]
s=s[:i]+body[:a]+mom+body[b:]+s[j:]
r('						Slay(M, V);','						Slay(M, V);') 
r('#include "DHMomentum.h"\n','#include "DHImpact.h"\n#include "DHMomentum.h"\n')
r('FDHStock::Play(this, TEXT("SW_DH_SwingLight"), Body->GetActorLocation(), 0.35f, 0.7f, 1200.f);','FDHImpact::Move(TEXT("Cloth"), Body, Body->GetActorLocation(), 0.6f);')
m=re.search(r'FDHStock::Play\(this, bBig \? TEXT\("SW_DH_SwingHeavy"\) : TEXT\("SW_DH_SwingLight"\), (Body->GetActorLocation\(\) \+ Body->GetActorForwardVector\(\) \* 40\.f \+ FVector\(0, 0, 40\)), [^;]*;',s)
s=s.replace(m.group(0),'FDHImpact::Move(bBig ? TEXT("AirHeavy") : TEXT("Air"), Body, %s, bBig ? 0.5f : 0.25f);'%m.group(1))
open(C+'DHFightComponent.cpp','w',encoding='utf-8',newline='').write(s.replace('\n','\r\n') if crlf else s)
if 'put' in sys.argv:
    for f in ('DHImpact.h','DHImpact.cpp','DHFightComponent.cpp'): shutil.copyfile(C+f,S+f); print('put',f)
