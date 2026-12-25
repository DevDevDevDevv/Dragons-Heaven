import sys, shutil
C='Saved/Team/agent5/chk/'; S='Source/MyProject/'
def edit(f,pairs):
    s=open(S+f,encoding='utf-8-sig',newline='').read(); n='\r\n' if '\r\n' in s else '\n'
    for a,b in pairs:
        a=a.replace('\n',n); b=b.replace('\n',n); assert s.count(a)==1,(f,s.count(a),a[:90]); s=s.replace(a,b)
    open(C+f,'w',encoding='utf-8',newline='').write(s)
edit('DHImpact.h',[('''	/** The silence before a precise shot''','''	/** The trail of a shot, drawn like a stroke of the brush: thin behind, full in front, in the gun's own colour, and never wide in the picture
	 *  however close it goes by. */
	static void Streak(const UObject* Context, const FVector& From, const FVector& To, float Long, const FLinearColor& Colour, float Width, float Seconds);
	/** The silence before a precise shot''')])
edit('DHImpact.cpp',[('''void FDHImpact::Move(FName Cue,''','''void FDHImpact::Streak(const UObject* Context, const FVector& From, const FVector& To, float Long, const FLinearColor& Colour, float Width, float Seconds)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	ULineBatchComponent* L = W && Width > 0.f ? W->GetLineBatcher(UWorld::ELineBatcherType::World) : nullptr;
	if (!L)
	{
		return;
	}
	const APlayerController* P = W->GetFirstPlayerController();
	const bool bEyes = P && P->PlayerCameraManager;
	const FVector Eye = bEyes ? P->PlayerCameraManager->GetCameraLocation() : From;
	const float Lens = bEyes ? FMath::Tan(FMath::DegreesToRadians(P->PlayerCameraManager->GetFOVAngle() * 0.5f)) : 1.f;
	const FVector Tail = To - (To - From).GetClampedToMaxSize(Long);
	constexpr int32 Parts = 5;
	for (int32 I = 0; I < Parts; ++I)
	{
		const float T = float(I + 1) / Parts;
		const FVector A = FMath::Lerp(Tail, To, double(I) / Parts), B = FMath::Lerp(Tail, To, double(T));
		const float Away = bEyes ? float(FMath::PointDistToSegment(Eye, A, B)) : 1000.f;
		if (bEyes && Away < 90.f)
		{
			continue;	// through the camera: it would be a bar across the whole picture
		}
		// between a hair and a thin stroke: a part of the width of the picture at that distance
		const float Across = 2.f * Away * Lens, Thick = FMath::Clamp(Width, Across * 0.0008f, Across * 0.0028f) * FMath::Lerp(0.25f, 1.f, T);
		L->DrawLine(A, B, FMath::Lerp(Colour * 0.8f, Colour * 1.7f + FLinearColor(0.25f, 0.22f, 0.16f), T * T), SDPG_World, Thick, Seconds);
	}
}

void FDHImpact::Move(FName Cue,'''),('#include "Components/CapsuleComponent.h"\n','#include "Components/CapsuleComponent.h"\n#include "Components/LineBatchComponent.h"\n')])
edit('DHGunComponent.cpp',[('''		if (Gun->TracerWidth > 0.f)
		{
			if (ULineBatchComponent* L = GetWorld()->GetLineBatcher(UWorld::ELineBatcherType::World))
			{
				L->DrawLine(To - (To - From).GetClampedToMaxSize(700.f), To, Gun->TracerColour * 5.f, SDPG_World, Gun->TracerWidth, DeltaTime * (S.Carry.IsNearlyZero(100.) ? 1.5f : 0.7f));
			}
		}
''','''		FDHImpact::Streak(this, From, To, 700.f, Gun->TracerColour, Gun->TracerWidth, DeltaTime * (S.Carry.IsNearlyZero(100.) ? 1.5f : 0.7f));
''')])
edit('DHWeaponComponent.cpp',[('''		ULineBatchComponent* L = TracerWidth > 0.f ? GetWorld()->GetLineBatcher(UWorld::ELineBatcherType::World) : nullptr;
		if (L)
		{
			const FVector To = bHit ? FVector(H.ImpactPoint) : S.P;
			L->DrawLine(To - (To - From).GetClampedToMaxSize(900.f), To, TracerColour * 4.f, SDPG_World, TracerWidth, DeltaTime * 1.5f);
		}
''','''		FDHImpact::Streak(this, From, bHit ? FVector(H.ImpactPoint) : S.P, 900.f, TracerColour, TracerWidth, DeltaTime * 1.5f);
''')])
if 'put' in sys.argv:
    for f in ('DHImpact.h','DHImpact.cpp','DHGunComponent.cpp','DHWeaponComponent.cpp'): shutil.copyfile(C+f,S+f); print('put',f)
