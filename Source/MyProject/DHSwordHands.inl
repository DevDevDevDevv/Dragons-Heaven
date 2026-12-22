// Written by ArtCollection/Tools/cf_moves.py export: how the Castellan holds things, left hand and right hand, in the mesh at rest.

// the sword as it lies in the rack: middle of the right fist, the way the blade points, the way its edge looks
static const FVector DHSwordFist = FVector(125.f, -184.f, 650.f), DHSwordWay = FVector(-0.7998f, -0.02f, -0.5999f), DHSwordEdge = FVector(0.5997f, 0.01499f, -0.8001f);
static const float DHSwordLeft = -80.f;
// the hands at rest, left and right: along the fist towards the thumb, from wrist to knuckles, the middle of the grip, what fingers and thumb turn about, how far each of their joints closes
static const FVector DHHandAlong[2] = {FVector(0.9648f, 0.f, 0.2631f), FVector(0.9648f, 0.f, 0.2631f)};
static const FVector DHHandDown[2] = {FVector(0.2629f, -0.04381f, -0.9638f), FVector(0.2629f, 0.04381f, -0.9638f)};
static const FVector DHHandGrip[2] = {FVector(56.01f, -242.1f, 447.3f), FVector(56.01f, 242.1f, 447.3f)};
static const FVector DHHandCurl[2] = {FVector(-0.9648f, 0.f, -0.2631f), FVector(0.9648f, 0.f, 0.2631f)};
static const float DHFingerCurl[5][3] = {{-11.f, -23.5f, -13.f}, {-13.5f, -26.5f, -18.5f}, {-12.f, -24.5f, -15.f}, {-6.5f, -17.5f, -2.5f}, {0.f, -9.5f, 34.f}};
static const float DHReelTurn = 85.06f;
static const FVector DHCableRun = FVector(-35.48f, 0.f, 45.51f);
static const FVector DHArmGunWay = FVector(0.391f, 0.08937f, -0.916f);
