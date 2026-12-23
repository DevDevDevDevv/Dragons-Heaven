#include "DHCivilKit.h"

#include "Animation/AnimSequence.h"

namespace DHWardrobe
{
	struct FPick
	{
		const TCHAR* Name;
		float Weight;
	};

	static int32 Choose(FRandomStream& R, TConstArrayView<FPick> L)
	{
		float Sum = 0;
		for (const FPick& P : L)
		{
			Sum += P.Weight;
		}
		float X = R.FRand() * Sum;
		for (int32 I = 0; I < L.Num(); ++I)
		{
			X -= L[I].Weight;
			if (X <= 0)
			{
				return I;
			}
		}
		return L.Num() - 1;
	}

	/** Eight bits each of red, green and blue in one float, which holds 24 bits without loss. */
	static float Pack(uint32 Hex) { return float(Hex & 0xFFFFFF); }

	/** A little lighter or darker, so that no two dyes from one vat are quite the same. */
	static uint32 Shift(uint32 Hex, float K)
	{
		const auto C = [&](int32 S) { return uint32(FMath::Clamp(FMath::RoundToInt32(((Hex >> S) & 255) * K), 0, 255)) << S; };
		return C(16) | C(8) | C(0);
	}

	static const float SkinWeight[] = {1.2f, 1.6f, 1.5f, 1.2f, .9f, .7f};
	static const uint32 Skin[] = {0xF0C7A4, 0xE6B48E, 0xD79F76, 0xC0845A, 0xAA7650, 0x8A5C40};
	static const uint32 HairDark[] = {0x2A2224, 0x3A2A26, 0x4A3228, 0x5E3E2A, 0x2B3038, 0x7A4A2C};
	static const uint32 HairBright[] = {0x9A4A2C, 0xB9864A, 0xD0AE72, 0x3E5A66, 0x8A5A6A, 0x6E7A4C};
	static const uint32 HairGrey[] = {0xCFC8BA, 0xA8A296, 0xE4DECE};
	static const uint32 Eyes[] = {0x4F7F86, 0x6A4A2E, 0x7A6A34, 0x4E6A8E, 0x5E7A4A, 0x8A4A3A, 0x6A5A86};
	/** The dyes of the city: what is worn on top, with the cloth that goes under it, a trim that stands out, and legs that stay behind. */
	struct FDyes
	{
		uint32 Main, Second, Trim, Bottom;
	};
	static const FDyes Dyes[] = {
		{0xB7573F, 0xEAD9B6, 0xD59B3A, 0x84705C}, {0x4F8F88, 0xEDE3C8, 0xB7573F, 0x756C66}, {0xD59B3A, 0xF1E6C8, 0x7A3E32, 0x8E7658}, {0x4A5A86, 0xE3D6B8, 0xD59B3A, 0x686474},
		{0xC98A78, 0xF1E6C8, 0x4F8F88, 0x8A7670}, {0x7C8A4C, 0xE8DCB8, 0xA94A38, 0x82704E}, {0xE9DDBE, 0xB7573F, 0x4A5A86, 0x967E62}, {0x8E6A8E, 0xE9DDC2, 0xD0A24A, 0x74657A},
		{0xA8794E, 0xEADBB4, 0x3F6F72, 0x6E6458}, {0x6F8FA8, 0xF0E4C6, 0xB7573F, 0x7E7264}, {0xD8B98A, 0x5E7A6E, 0x8A3F34, 0x746C5E}, {0x7A3E3A, 0xE2CFA4, 0xC9A24C, 0x6A5A50},
		{0x9FB09A, 0xF1E6C8, 0x9A5A3A, 0x8A7658}, {0xC2683A, 0xDCCB9E, 0x35525A, 0x7C6654}};
	static const FDyes WorkDyes[] = {
		{0x7A7058, 0xD6C8A2, 0xB7573F, 0x74685A}, {0x55696E, 0xDCCDA8, 0xD59B3A, 0x706452}, {0x9A6A42, 0xD9C79C, 0x3F6F72, 0x706C68}, {0x6E7450, 0xDDCFA6, 0xA94A38, 0x7E6C54}, {0xB08A58, 0xE6D8B2, 0x4A5A6A, 0x766650}};
	static const FDyes WatchDyes[] = {{0x5E6A44, 0xD9CBA0, 0xA94A38, 0x7A7458}, {0x646B4A, 0xD2C49A, 0xA94A38, 0x746E56}};
	static const uint32 Leather[] = {0x6B4430, 0x4A3228, 0x83583A, 0x5A4A3E};
	static const uint32 Extra[] = {0xB7573F, 0x4F8F88, 0xD59B3A, 0xE6D8B4, 0x4A5A86, 0x8A5A48, 0x7C8A4C};
}

int32 UDHCivilKit::Find(FName Name) const
{
	if (Index.Num() != Pieces.Num())
	{
		Index.Reset();
		for (int32 I = 0; I < Pieces.Num(); ++I)
		{
			Index.Add(Pieces[I].Name, I);
		}
	}
	const int32* I = Index.Find(Name);
	return I ? *I : INDEX_NONE;
}

float UDHCivilKit::Length(EDHCivilClip Clip) const
{
	const UAnimSequence* S = Clips.IsValidIndex(int32(Clip)) ? Clips[int32(Clip)].Get() : nullptr;
	return S ? FMath::Max(S->GetPlayLength(), 0.1f) : 1.f;
}

void UDHCivilKit::Dress(int32 Seed, EDHCivilJob Job, EDHQuarter Quarter, int32 Goods, FDHCivilLook& Out) const
{
	using namespace DHWardrobe;
	FRandomStream R(Seed * 7919 + 13);
	R.GetUnsignedInt();
	Out = FDHCivilLook();
	const bool bGuard = Job == EDHCivilJob::Guard, bWork = Job == EDHCivilJob::Worker || Job == EDHCivilJob::Porter, bSell = Job == EDHCivilJob::Merchant;
	const bool bRich = Quarter == EDHQuarter::Core || Quarter == EDHQuarter::Terrace;
	const bool F = R.FRand() < (bGuard ? 0.35f : bWork ? 0.35f : 0.54f);
	Out.bFemale = F;
	Out.bOld = !bGuard && Job != EDHCivilJob::Porter && R.FRand() < (bSell ? 0.24f : bWork ? 0.08f : 0.16f);

	const auto Add = [&](const FString& Name)
	{
		const int32 I = Find(FName(*Name));
		if (I != INDEX_NONE && Out.Num < FDHCivilLook::MaxPieces)
		{
			Out.Piece[Out.Num++] = I;
		}
		return I;
	};

	// ---- the head
	const TCHAR* const FacesF[] = {TEXT("f1"), TEXT("f2"), TEXT("f3"), TEXT("f5")};
	const TCHAR* const FacesM[] = {TEXT("m1"), TEXT("m2"), TEXT("m3"), TEXT("m5")};
	const FString Face = Out.bOld ? (F ? TEXT("f4") : TEXT("m4")) : F ? FacesF[R.RandHelper(4)] : FacesM[R.RandHelper(4)];
	Out.Face = uint8(Face[1] - '0') + (F ? 0 : 8);
	Add(TEXT("face_") + Face);

	// ---- clothes first: a long braid must not hang into a basket
	static const FPick TopsF[] = {{TEXT("shirt"), 1.3f}, {TEXT("tunic"), 1.5f}, {TEXT("robe"), .8f}, {TEXT("jacket"), .5f}, {TEXT("vest"), .7f}, {TEXT("coat"), .5f}, {TEXT("poncho"), .8f}, {TEXT("wrap"), 1.7f}};
	static const FPick TopsM[] = {{TEXT("shirt"), 1.3f}, {TEXT("tunic"), 1.6f}, {TEXT("robe"), 1.2f}, {TEXT("jacket"), .7f}, {TEXT("vest"), 1.4f}, {TEXT("coat"), .5f}, {TEXT("poncho"), .8f}};
	static const FPick TopsRich[] = {{TEXT("coat"), 1.8f}, {TEXT("robe"), 1.4f}, {TEXT("tunic"), 1.f}, {TEXT("vest"), .8f}, {TEXT("shirt"), .4f}, {TEXT("wrap"), 0.f}};
	static const FPick TopsRichF[] = {{TEXT("coat"), 1.4f}, {TEXT("robe"), 1.f}, {TEXT("tunic"), 1.f}, {TEXT("wrap"), 1.6f}, {TEXT("shirt"), .4f}};
	static const FPick TopsSell[] = {{TEXT("robe"), 1.6f}, {TEXT("vest"), 1.4f}, {TEXT("tunic"), 1.3f}, {TEXT("shirt"), .8f}};
	static const FPick TopsWork[] = {{TEXT("jacket"), 1.8f}, {TEXT("shirt"), 1.2f}, {TEXT("vest"), .8f}};
	const TConstArrayView<FPick> Tops = bSell ? MakeArrayView(TopsSell) : bWork ? MakeArrayView(TopsWork) : (bRich && R.FRand() < .6f) ? (F ? MakeArrayView(TopsRichF) : MakeArrayView(TopsRich)) : F ? MakeArrayView(TopsF) : MakeArrayView(TopsM);
	const FString Top = bGuard ? TEXT("guard") : Tops[Choose(R, Tops)].Name;
	const bool bStout = !F && !bGuard && R.FRand() < .22f && (Top == TEXT("shirt") || Top == TEXT("tunic") || Top == TEXT("robe") || Top == TEXT("vest"));
	Out.Top = uint8(GetTypeHash(Top) & 255);
	Add(TEXT("top_") + Top + (F ? TEXT("_f") : bStout ? TEXT("_s") : TEXT("_m")));

	FString Legs;
	const float L = R.FRand();
	if (bGuard) { Legs = TEXT("work"); }
	else if (Top == TEXT("robe")) { Legs = L < .55f ? TEXT("robe") : TEXT("sandals"); }
	else if (Top == TEXT("tunic")) { Legs = L < .40f ? TEXT("trousers") : L < .70f ? TEXT("slim") : TEXT("sarouel"); }
	else if (Top == TEXT("wrap")) { Legs = L < .50f ? TEXT("skirt") : L < .75f ? TEXT("midi") : TEXT("sarouel"); }
	else if (Top == TEXT("coat")) { Legs = L < .60f ? TEXT("slim") : TEXT("trousers"); }
	else if (bWork) { Legs = L < .70f ? TEXT("work") : L < .85f ? TEXT("trousers") : TEXT("sarouel"); }
	else if (F) { Legs = L < .25f ? TEXT("skirt") : L < .50f ? TEXT("midi") : L < .75f ? TEXT("slim") : TEXT("sarouel"); }
	else { Legs = L < .40f ? TEXT("trousers") : L < .65f ? TEXT("sarouel") : L < .85f ? TEXT("work") : TEXT("slim"); }
	Add(TEXT("legs_") + Legs);

	FString Gear;
	const float G = R.FRand();
	const bool bCape = Top == TEXT("poncho");
	if (bGuard) { Gear = G < .5f ? TEXT("pads") : TEXT(""); }
	else if (Job == EDHCivilJob::Porter) { Gear = TEXT("crate"); }
	else if (Job == EDHCivilJob::Worker) { Gear = G < .45f && !bStout ? TEXT("tools") : G < .70f && !bStout ? TEXT("apron") : TEXT(""); }
	else if (bSell) { Gear = (Goods == 2 || Goods == 4) && G < .75f && !bStout ? TEXT("apron") : G < .85f && Top != TEXT("robe") ? TEXT("") : G < .5f && F ? TEXT("necklace") : TEXT("shawl"); }
	else if (!bCape && !bStout)
	{
		if (G < .16f) { Gear = TEXT("satchel"); }
		else if (G < .28f && Top != TEXT("coat")) { Gear = TEXT("shawl"); }
		else if (G < .36f && !Out.bOld && Top != TEXT("coat") && Top != TEXT("robe")) { Gear = (Quarter == EDHQuarter::Bazaar || Quarter == EDHQuarter::South) ? TEXT("basket") : TEXT("pack"); }
		else if (G < .52f && F) { Gear = TEXT("necklace"); }
	}

	// ---- hair, or what covers it
	static const FPick HairF[] = {{TEXT("pixie"), .7f}, {TEXT("bob"), 1.3f}, {TEXT("long"), 1.2f}, {TEXT("wavy"), 1.2f}, {TEXT("ponytail"), 1.2f}, {TEXT("bun"), .9f}, {TEXT("braids"), 1.f}, {TEXT("ringlets"), .8f}, {TEXT("curls"), .6f}, {TEXT("headscarf"), 1.1f}, {TEXT("sunhat"), .8f}};
	static const FPick HairM[] = {{TEXT("crop"), 1.2f}, {TEXT("sidepart"), 1.f}, {TEXT("spiky"), .9f}, {TEXT("swept"), 1.f}, {TEXT("curls"), .8f}, {TEXT("ringlets"), .5f}, {TEXT("topknot"), .7f}, {TEXT("bald"), .5f}, {TEXT("turban"), 1.4f}, {TEXT("cap"), .5f}};
	static const FPick HairOldF[] = {{TEXT("bun"), 1.5f}, {TEXT("headscarf"), 1.2f}, {TEXT("bob"), .6f}, {TEXT("curls"), .6f}, {TEXT("sunhat"), .5f}};
	static const FPick HairOldM[] = {{TEXT("bald"), 1.3f}, {TEXT("swept"), .8f}, {TEXT("turban"), 1.4f}, {TEXT("crop"), .6f}, {TEXT("topknot"), .5f}, {TEXT("cap"), .5f}};
	static const FPick HairWork[] = {{TEXT("hauler"), 1.4f}, {TEXT("cap"), 1.3f}, {TEXT("crop"), .8f}, {TEXT("pixie"), .3f}, {TEXT("curls"), .5f}, {TEXT("swept"), .5f}};
	static const FPick HairGuard[] = {{TEXT("cap"), 2.2f}, {TEXT("crop"), .5f}, {TEXT("sidepart"), .4f}, {TEXT("swept"), .4f}};
	static const FPick HairGuardF[] = {{TEXT("cap"), 1.6f}, {TEXT("bun"), .6f}, {TEXT("pixie"), .6f}, {TEXT("bob"), .4f}};
	const TConstArrayView<FPick> Hairs = bGuard ? (F ? MakeArrayView(HairGuardF) : MakeArrayView(HairGuard)) : (bWork && R.FRand() < .7f) ? MakeArrayView(HairWork)
		: Out.bOld ? (F ? MakeArrayView(HairOldF) : MakeArrayView(HairOldM)) : F ? MakeArrayView(HairF) : MakeArrayView(HairM);
	FString Hair;
	for (int32 Try = 0; Try < 8; ++Try)
	{
		Hair = Hairs[Choose(R, Hairs)].Name;
		const bool bLong = Hair == TEXT("long") || Hair == TEXT("wavy") || Hair == TEXT("braids") || Hair == TEXT("ponytail");
		const bool bBack = Gear == TEXT("basket") || Gear == TEXT("pack");
		const bool bNeck = Gear == TEXT("shawl") || bCape || Top == TEXT("coat");
		if (!(bLong && bBack) && !(Hair == TEXT("headscarf") && (bNeck || Gear == TEXT("necklace"))) && !(Hair == TEXT("braids") && bNeck))
		{
			break;
		}
		Hair = F ? TEXT("bob") : TEXT("crop");
	}
	Out.Hair = uint8(GetTypeHash(Hair) & 255);
	Add(TEXT("hair_") + Hair);
	if (!Gear.IsEmpty())
	{
		Add(TEXT("gear_") + Gear);
	}
	if (!F && !bGuard && R.FRand() < (Out.bOld ? .75f : .26f))
	{
		Add((R.FRand() < .6f ? TEXT("beard_full_") : TEXT("beard_goat_")) + Face);
	}
	if (R.FRand() < (Out.bOld ? .30f : .09f)) { Add(TEXT("gear_glasses")); }
	else if (F && Hair != TEXT("headscarf") && R.FRand() < .35f) { Add(TEXT("gear_earrings")); }

	// ---- colours
	int32 Tone = 0;
	for (float X = R.FRand() * 7.1f; Tone < int32(UE_ARRAY_COUNT(Skin)) - 1 && X > SkinWeight[Tone]; ++Tone)
	{
		X -= SkinWeight[Tone];
	}
	uint32 HairColour = Out.bOld ? HairGrey[R.RandHelper(UE_ARRAY_COUNT(HairGrey))] : (Tone < 4 && R.FRand() < .30f) ? HairBright[R.RandHelper(UE_ARRAY_COUNT(HairBright))] : HairDark[R.RandHelper(UE_ARRAY_COUNT(HairDark))];
	const int32 Vat = bGuard ? R.RandHelper(UE_ARRAY_COUNT(WatchDyes)) : (bWork && R.FRand() < .8f) ? R.RandHelper(UE_ARRAY_COUNT(WorkDyes)) : R.RandHelper(UE_ARRAY_COUNT(Dyes));
	const bool bWorkVat = bWork && Vat < int32(UE_ARRAY_COUNT(WorkDyes));
	const FDyes& D = bGuard ? WatchDyes[Vat] : bWorkVat ? WorkDyes[Vat] : Dyes[Vat];
	Out.Dye = uint8(Vat + (bGuard ? 64 : bWorkVat ? 32 : 0));
	const auto Vary = [&](uint32 C, float K = .10f) { return Pack(Shift(C, 1.f + R.FRandRange(-K, K))); };
	Out.Data[0] = Vary(Skin[Tone], .03f);
	Out.Data[1] = Vary(HairColour, .08f);
	Out.Data[2] = Vary(D.Main);
	Out.Data[3] = Vary(D.Second, .05f);
	Out.Data[4] = Vary(D.Trim);
	Out.Data[5] = Vary(D.Bottom, .14f);
	Out.Data[6] = Vary(Leather[R.RandHelper(UE_ARRAY_COUNT(Leather))]);
	uint32 Acc = Extra[R.RandHelper(UE_ARRAY_COUNT(Extra))];
	if (Acc == D.Main)
	{
		Acc = D.Second;
	}
	Out.Data[7] = Vary(bGuard ? D.Trim : Acc);
	Out.Data[8] = Vary(Eyes[R.RandHelper(UE_ARRAY_COUNT(Eyes))], .06f);
	const int32 PatternTop = bGuard ? 0 : R.FRand() < (bWork ? .15f : bSell ? .60f : .42f) ? 1 + R.RandHelper(5) : 0;
	const int32 PatternLegs = !bGuard && PatternTop == 0 && !bWork && R.FRand() < .30f ? 1 + R.RandHelper(5) : 0;
	Out.Data[9] = float(PatternTop + 8 * PatternLegs);
	Out.Data[10] = float(Seed % 997);

	// ---- the figure
	const float Tall = (F ? R.FRandRange(.915f, 1.015f) : R.FRandRange(.965f, 1.075f)) * (Out.bOld ? .965f : 1.f);
	const float Wide = Tall * (1.f + R.FRandRange(-.045f, .055f) + (bWork && !F ? .025f : 0.f) + (bStout ? .03f : 0.f));
	Out.Scale = FVector(Wide, Wide, Tall);

	const TArray<FString>& First = F ? WomenNames : MenNames;
	Out.Name = (First.Num() ? First[R.RandHelper(First.Num())] : FString(TEXT("A stranger"))) + (FamilyNames.Num() ? TEXT(" ") + FamilyNames[R.RandHelper(FamilyNames.Num())] : FString());
}
