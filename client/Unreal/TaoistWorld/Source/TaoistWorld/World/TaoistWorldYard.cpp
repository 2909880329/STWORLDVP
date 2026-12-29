#include "World/TaoistWorldYard.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "World/TaoistWorldInteractable.h"

ATaoistWorldYard::ATaoistWorldYard()
{
	PrimaryActorTick.bCanEverTick = false;

	USceneComponent* SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = SceneRoot;

	// Rebuilt M1.1 outdoor lighting: a movable sun feeds both shadows and the sky.
	SunLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("SunLight"));
	SunLight->SetupAttachment(SceneRoot);
	SunLight->SetMobility(EComponentMobility::Movable);
	SunLight->SetRelativeRotation(FRotator(-34.0f, -18.0f, 0.0f));
	SunLight->SetIntensity(4.0f);
	SunLight->SetLightColor(FLinearColor(1.0f, 0.92f, 0.80f));
	SunLight->bAtmosphereSunLight = true;

	SkyAtmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("SkyAtmosphere"));
	SkyAtmosphere->SetupAttachment(SceneRoot);
	SkyAtmosphere->SetMobility(EComponentMobility::Movable);

	// Real-time capture gives sky fill from the same atmosphere the player sees.
	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(SceneRoot);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->bRealTimeCapture = true;
	SkyLight->bLowerHemisphereIsBlack = false;
	SkyLight->SetIntensity(1.15f);
	SkyLight->SetLightColor(FLinearColor(0.88f, 0.93f, 1.0f));

	// Bound auto exposure so the scene neither crushes shadows nor blooms out.
	ExposurePostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("ExposurePostProcess"));
	ExposurePostProcess->SetupAttachment(SceneRoot);
	ExposurePostProcess->bUnbound = true;
	ExposurePostProcess->Priority = 1.0f;
	ExposurePostProcess->BlendWeight = 1.0f;
	FPostProcessSettings& PP = ExposurePostProcess->Settings;
	PP.bOverride_AutoExposureMethod = true;
	PP.AutoExposureMethod = AEM_Histogram;
	PP.bOverride_AutoExposureMinBrightness = true;
	// ExtendDefaultLuminanceRange is off in this project, so these are white-point
	// luminance bounds (not EV): keep the engine-default dark floor and cap the
	// brightest adaptation below the stock default of 8 to avoid washed-out views.
	PP.AutoExposureMinBrightness = 0.03f;
	PP.bOverride_AutoExposureMaxBrightness = true;
	PP.AutoExposureMaxBrightness = 4.5f;
	PP.bOverride_AutoExposureBias = true;
	PP.AutoExposureBias = 0.0f;
	PP.bOverride_AutoExposureSpeedUp = true;
	PP.AutoExposureSpeedUp = 3.0f;
	PP.bOverride_AutoExposureSpeedDown = true;
	PP.AutoExposureSpeedDown = 2.0f;
	PP.bOverride_BloomIntensity = true;
	PP.BloomIntensity = 0.25f;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MaterialFinder(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	CubeMesh = CubeFinder.Object;
	BaseMaterial = MaterialFinder.Object;
}

UStaticMeshComponent* ATaoistWorldYard::AddBlock(
	const FVector& Center,
	const FVector& SizeCm,
	const FLinearColor& Color,
	bool bCollision
)
{
	UStaticMeshComponent* Block = NewObject<UStaticMeshComponent>(this);
	Block->SetMobility(EComponentMobility::Static);
	Block->SetStaticMesh(CubeMesh);
	Block->SetCollisionProfileName(bCollision ? FName(TEXT("BlockAll")) : FName(TEXT("NoCollision")));
	Block->SetWorldLocationAndRotation(Center, FRotator::ZeroRotator);
	Block->SetWorldScale3D(SizeCm / 100.0);
	Block->SetMaterial(0, BaseMaterial);
	AddInstanceComponent(Block);
	Block->RegisterComponent();

	if (UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(BaseMaterial, this))
	{
		Material->SetVectorParameterValue(TEXT("Color"), Color);
		Block->SetMaterial(0, Material);
	}
	Blocks.Add(Block);
	return Block;
}

UPointLightComponent* ATaoistWorldYard::AddPointLight(
	const FVector& Location,
	const FLinearColor& Color,
	float IntensityCandelas,
	float AttenuationRadiusCm,
	float SourceRadiusCm
)
{
	UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetupAttachment(RootComponent);
	AddInstanceComponent(Light);
	Light->RegisterComponent();
	Light->SetWorldLocation(Location);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(IntensityCandelas);
	Light->SetAttenuationRadius(AttenuationRadiusCm);
	Light->SetSourceRadius(SourceRadiusCm);
	Light->SetLightColor(Color);
	Light->SetCastShadows(false);
	PointLights.Add(Light);
	return Light;
}

void ATaoistWorldYard::BuildLantern(const FVector& Base)
{
	// M1.1 exterior lantern: greybox silhouettes with clear base/shaft/lamp/cap
	// tiers, plus a warm point light. This is a lighting landmark, not a formal
	// prop or M2 interior furnishing.
	const FLinearColor StoneBase(0.25f, 0.23f, 0.20f);
	const FLinearColor Shaft(0.21f, 0.085f, 0.045f);
	const FLinearColor Collar(0.085f, 0.055f, 0.035f);
	const FLinearColor Glow(0.95f, 0.47f, 0.13f);
	const FLinearColor Cap(0.11f, 0.075f, 0.055f);
	const FLinearColor Finial(0.54f, 0.34f, 0.12f);

	AddBlock(Base + FVector(0.0f, 0.0f, 12.0f), FVector(88.0f, 88.0f, 24.0f), StoneBase);
	AddBlock(Base + FVector(0.0f, 0.0f, 32.0f), FVector(64.0f, 64.0f, 16.0f), StoneBase * 0.84f);
	AddBlock(Base + FVector(0.0f, 0.0f, 108.0f), FVector(30.0f, 30.0f, 136.0f), Shaft);
	AddBlock(Base + FVector(0.0f, 0.0f, 181.0f), FVector(78.0f, 78.0f, 14.0f), Collar);
	AddBlock(Base + FVector(0.0f, 0.0f, 227.0f), FVector(72.0f, 72.0f, 78.0f), Glow);
	AddBlock(Base + FVector(0.0f, 0.0f, 274.0f), FVector(86.0f, 86.0f, 14.0f), Collar);
	AddBlock(Base + FVector(0.0f, 0.0f, 290.0f), FVector(112.0f, 112.0f, 14.0f), Cap);
	AddBlock(Base + FVector(0.0f, 0.0f, 303.0f), FVector(76.0f, 76.0f, 12.0f), Cap * 0.78f);
	AddBlock(Base + FVector(0.0f, 0.0f, 319.0f), FVector(18.0f, 18.0f, 20.0f), Finial);

	AddPointLight(Base + FVector(0.0f, 0.0f, 228.0f), FLinearColor(1.0f, 0.52f, 0.20f), 9.0f, 720.0f, 24.0f);
}

void ATaoistWorldYard::BeginPlay()
{
	Super::BeginPlay();

	// M1.1 palette: muted, distinct material families instead of one grey box color.
	const FLinearColor GroundBase(0.075f, 0.100f, 0.085f);
	const FLinearColor PaverA(0.125f, 0.155f, 0.130f);
	const FLinearColor PaverB(0.165f, 0.185f, 0.155f);
	const FLinearColor Stone(0.42f, 0.36f, 0.26f);
	const FLinearColor StoneAlt(0.34f, 0.30f, 0.225f);
	const FLinearColor StoneEdge(0.19f, 0.17f, 0.14f);
	const FLinearColor WallPlaster(0.40f, 0.35f, 0.26f);
	const FLinearColor WallShade(0.235f, 0.215f, 0.185f);
	const FLinearColor WallBase(0.155f, 0.150f, 0.135f);
	const FLinearColor TrimStone(0.32f, 0.285f, 0.23f);
	const FLinearColor WoodDark(0.115f, 0.065f, 0.035f);
	const FLinearColor WoodRed(0.265f, 0.085f, 0.045f);
	const FLinearColor WoodWarm(0.33f, 0.185f, 0.08f);
	const FLinearColor RoofDark(0.065f, 0.050f, 0.048f);
	const FLinearColor RoofTrim(0.185f, 0.11f, 0.065f);
	const FLinearColor PlaqueGold(0.62f, 0.375f, 0.105f);
	const FLinearColor HallBase(0.15f, 0.135f, 0.115f);
	const FLinearColor HallTileA(0.205f, 0.185f, 0.155f);
	const FLinearColor HallTileB(0.26f, 0.23f, 0.185f);
	const FLinearColor HallWainscot(0.25f, 0.205f, 0.15f);
	const FLinearColor PanelAccent(0.215f, 0.235f, 0.19f);

	// --- Courtyard base and empty hall shell floor (top at Z=0). ---
	AddBlock(FVector(25.0f, 0.0f, -25.0f), FVector(2050.0f, 1500.0f, 50.0f), GroundBase);
	AddBlock(FVector(1450.0f, 0.0f, -25.0f), FVector(800.0f, 1300.0f, 50.0f), HallBase);

	// --- Visual layers: 24 flush courtyard pavers, no collision, under the path. ---
	for (int32 IX = 0; IX < 6; ++IX)
	{
		for (int32 IY = 0; IY < 4; ++IY)
		{
			const float X = -805.0f + IX * 320.0f;
			const float Y = -555.0f + IY * 370.0f;
			AddBlock(FVector(X, Y, 0.45f), FVector(300.0f, 350.0f, 0.9f), ((IX + IY) % 2 == 0) ? PaverA : PaverB, false);
		}
	}

	// --- Courtyard boundary walls (same dimensions/collision as M1). ---
	AddBlock(FVector(-1025.0f, 0.0f, 150.0f), FVector(50.0f, 1500.0f, 300.0f), WallShade);
	AddBlock(FVector(25.0f, -775.0f, 150.0f), FVector(2050.0f, 50.0f, 300.0f), WallPlaster);
	AddBlock(FVector(25.0f, 775.0f, 150.0f), FVector(2050.0f, 50.0f, 300.0f), WallPlaster);
	AddBlock(FVector(1025.0f, -687.5f, 150.0f), FVector(50.0f, 125.0f, 300.0f), WallPlaster);
	AddBlock(FVector(1025.0f, 687.5f, 150.0f), FVector(50.0f, 125.0f, 300.0f), WallPlaster);

	// Stone caps silhouette the walls against the sky; dark base course and a
	// pale waist rail give exterior walls scale and break up large flat faces.
	AddBlock(FVector(-1025.0f, 0.0f, 306.0f), FVector(72.0f, 1520.0f, 12.0f), TrimStone);
	AddBlock(FVector(25.0f, -775.0f, 306.0f), FVector(2050.0f, 72.0f, 12.0f), TrimStone);
	AddBlock(FVector(25.0f, 775.0f, 306.0f), FVector(2050.0f, 72.0f, 12.0f), TrimStone);
	AddBlock(FVector(1025.0f, -687.5f, 306.0f), FVector(72.0f, 135.0f, 12.0f), TrimStone);
	AddBlock(FVector(1025.0f, 687.5f, 306.0f), FVector(72.0f, 135.0f, 12.0f), TrimStone);

	AddBlock(FVector(-992.5f, 0.0f, 82.0f), FVector(15.0f, 1460.0f, 164.0f), WallBase, false);
	AddBlock(FVector(-993.0f, 0.0f, 169.0f), FVector(23.0f, 1460.0f, 12.0f), TrimStone, false);
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(25.0f, Side * 743.0f, 82.0f), FVector(1980.0f, 15.0f, 164.0f), WallBase, false);
		AddBlock(FVector(25.0f, Side * 742.0f, 169.0f), FVector(1980.0f, 23.0f, 12.0f), TrimStone, false);
	}

	// --- Stone-slab path from the player start to the hall doorway. ---
	for (int32 Index = 0; Index < 12; ++Index)
	{
		const float X = -800.0f + Index * 160.0f;
		AddBlock(FVector(X, 0.0f, 3.0f), FVector(138.0f, 220.0f, 6.0f), (Index % 2 == 0) ? Stone : StoneAlt);
	}
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(80.0f, Side * 122.0f, 2.4f), FVector(1898.0f, 10.0f, 4.8f), StoneEdge, false);
	}

	// --- Hall shell: unchanged door clearance (220 wide x 360 high), richer trim. ---
	AddBlock(FVector(1050.0f, 0.0f, 620.0f), FVector(40.0f, 1300.0f, 40.0f), RoofDark);
	AddBlock(FVector(1050.0f, -380.0f, 300.0f), FVector(40.0f, 540.0f, 600.0f), WallPlaster);
	AddBlock(FVector(1050.0f, 380.0f, 300.0f), FVector(40.0f, 540.0f, 600.0f), WallPlaster);
	AddBlock(FVector(1050.0f, 0.0f, 480.0f), FVector(40.0f, 220.0f, 240.0f), WallPlaster);
	AddBlock(FVector(1450.0f, -625.0f, 300.0f), FVector(800.0f, 40.0f, 600.0f), WallPlaster);
	AddBlock(FVector(1450.0f, 625.0f, 300.0f), FVector(800.0f, 40.0f, 600.0f), WallPlaster);
	AddBlock(FVector(1850.0f, 0.0f, 300.0f), FVector(40.0f, 1250.0f, 600.0f), WallShade);
	AddBlock(FVector(1450.0f, 0.0f, 640.0f), FVector(840.0f, 1330.0f, 40.0f), RoofDark);

	// 12 inlaid hall floor tiles make the interior read as a room, not a black box.
	for (int32 IX = 0; IX < 4; ++IX)
	{
		for (int32 IY = -1; IY <= 1; ++IY)
		{
			AddBlock(
				FVector(1200.0f + IX * 170.0f, IY * 300.0f, 0.65f),
				FVector(156.0f, 270.0f, 1.3f),
				((IX + IY + 3) % 2 == 0) ? HallTileA : HallTileB,
				false
			);
		}
	}

	// Exterior front-wall wainscot and wooden facade posts.
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(1020.0f, Side * 380.0f, 88.0f), FVector(18.0f, 440.0f, 176.0f), WallBase, false);
		AddBlock(FVector(1020.0f, Side * 380.0f, 179.0f), FVector(23.0f, 460.0f, 12.0f), WoodWarm, false);
		AddBlock(FVector(1019.0f, Side * 612.0f, 300.0f), FVector(26.0f, 46.0f, 590.0f), WoodDark, false);
	}

	// Door surround: two jambs, header and sill do not add collision and stay
	// outside the 220 cm physical opening so the existing capsule/path is intact.
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(1019.0f, Side * 119.0f, 176.0f), FVector(22.0f, 20.0f, 352.0f), WoodWarm, false);
	}
	AddBlock(FVector(1019.0f, 0.0f, 371.0f), FVector(22.0f, 258.0f, 22.0f), PlaqueGold, false);
	AddBlock(FVector(1020.0f, 0.0f, 1.8f), FVector(30.0f, 236.0f, 3.6f), WoodWarm, false);

	// Porch posts with plinths/capitals, plus a framed plaque facing the courtyard.
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(1000.0f, Side * 185.0f, 170.0f), FVector(38.0f, 38.0f, 340.0f), WoodRed);
		AddBlock(FVector(1000.0f, Side * 185.0f, 11.0f), FVector(54.0f, 54.0f, 22.0f), TrimStone);
		AddBlock(FVector(1000.0f, Side * 185.0f, 343.0f), FVector(54.0f, 54.0f, 12.0f), PlaqueGold, false);
	}
	AddBlock(FVector(1019.0f, 0.0f, 418.0f), FVector(22.0f, 274.0f, 86.0f), WoodDark, false);
	AddBlock(FVector(1006.5f, 0.0f, 418.0f), FVector(5.0f, 244.0f, 60.0f), PlaqueGold, false);

	// Roof trim, ridge and interior rafters articulate the dark roof plane.
	AddBlock(FVector(1026.0f, 0.0f, 628.0f), FVector(18.0f, 1340.0f, 24.0f), RoofTrim, false);
	AddBlock(FVector(1874.0f, 0.0f, 632.0f), FVector(18.0f, 1340.0f, 24.0f), RoofTrim, false);
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(1450.0f, Side * 667.0f, 630.0f), FVector(840.0f, 16.0f, 28.0f), RoofTrim, false);
	}
	AddBlock(FVector(1450.0f, 0.0f, 667.0f), FVector(850.0f, 44.0f, 22.0f), RoofTrim, false);
	for (const float X : {1140.0f, 1270.0f, 1400.0f, 1530.0f, 1660.0f, 1790.0f})
	{
		AddBlock(FVector(X, 0.0f, 604.0f), FVector(28.0f, 1220.0f, 28.0f), WoodDark, false);
	}
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(1450.0f, Side * 300.0f, 602.0f), FVector(780.0f, 26.0f, 30.0f), WoodRed, false);
	}

	// Interior wainscot and a framed, deliberately EMPTY back-wall panel. There
	// is no statue, altar, incense burner, shelf or other M2 furnishing here.
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(1450.0f, Side * 596.0f, 82.0f), FVector(740.0f, 16.0f, 164.0f), HallWainscot, false);
		AddBlock(FVector(1450.0f, Side * 595.0f, 169.0f), FVector(740.0f, 24.0f, 12.0f), WoodWarm, false);
		AddBlock(FVector(1078.5f, Side * 380.0f, 82.0f), FVector(16.0f, 440.0f, 164.0f), HallWainscot, false);
		AddBlock(FVector(1078.5f, Side * 380.0f, 169.0f), FVector(24.0f, 460.0f, 12.0f), WoodWarm, false);
	}
	AddBlock(FVector(1818.5f, 0.0f, 82.0f), FVector(16.0f, 1200.0f, 164.0f), HallWainscot, false);
	AddBlock(FVector(1819.0f, 0.0f, 169.0f), FVector(24.0f, 1200.0f, 12.0f), WoodWarm, false);
	AddBlock(FVector(1816.0f, 0.0f, 345.0f), FVector(12.0f, 760.0f, 338.0f), PanelAccent, false);
	AddBlock(FVector(1808.5f, 0.0f, 345.0f), FVector(16.0f, 18.0f, 350.0f), WoodWarm, false);
	AddBlock(FVector(1808.5f, -385.0f, 345.0f), FVector(16.0f, 18.0f, 350.0f), WoodWarm, false);
	AddBlock(FVector(1808.5f, 385.0f, 345.0f), FVector(16.0f, 18.0f, 350.0f), WoodWarm, false);
	AddBlock(FVector(1808.5f, 0.0f, 520.0f), FVector(16.0f, 788.0f, 18.0f), WoodWarm, false);
	AddBlock(FVector(1808.5f, 0.0f, 172.0f), FVector(16.0f, 788.0f, 18.0f), WoodWarm, false);

	// --- M1.1 lighting fills. All are movable point lights without shadows; the
	// sun + sky light provide the exterior key, these provide readable interiors. ---
	// (The empty hall is an interior as a lighting problem even though it has no
	// M2 furnishings: the fill is the only M1.1 addition inside.)
	AddPointLight(FVector(1350.0f, 0.0f, 408.0f), FLinearColor(1.0f, 0.82f, 0.63f), 34.0f, 1500.0f, 90.0f);
	AddPointLight(FVector(1680.0f, 0.0f, 430.0f), FLinearColor(1.0f, 0.84f, 0.68f), 20.0f, 1200.0f, 80.0f);

	// --- Two detailed exterior lantern-column landmarks flank the path. ---
	BuildLantern(FVector(-240.0f, -280.0f, 0.0f));
	BuildLantern(FVector(-240.0f, 280.0f, 0.0f));

	// The M1.1 interior fill fixtures are intentionally plain/invisible (lights only).
	SkyLight->SetIntensity(1.15f);

	// M1-04 generic interaction demonstration: a guide sign near the start.
	FActorSpawnParameters SpawnParameters;
	SpawnParameters.Owner = this;
	GuideSign = GetWorld()->SpawnActor<ATaoistWorldInteractableActor>(
		FVector(-430.0f, 235.0f, 0.0f),
		FRotator::ZeroRotator,
		SpawnParameters
	);
	if (GuideSign)
	{
		GuideSign->Configure(
			TEXT("M1_GuideSign"),
			FText::FromString(TEXT("按 E 查看庭院导览牌")),
			FText::FromString(TEXT("M1.1 交互通道正常：沿石板路前行可到达三清殿入口（灰盒）。")),
			FVector(12.0f, 165.0f, 90.0f),
			FLinearColor(0.46f, 0.30f, 0.13f)
		);
	}

	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_1_LIGHTING blocks=%d point_lights=%d exposure_min=%.1f exposure_max=%.1f exposure_bias=%.1f"),
		Blocks.Num(),
		PointLights.Num(),
		ExposurePostProcess->Settings.AutoExposureMinBrightness,
		ExposurePostProcess->Settings.AutoExposureMaxBrightness,
		ExposurePostProcess->Settings.AutoExposureBias);
	const IConsoleVariable* AutoExposureCVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DefaultFeature.AutoExposure"));
	const IConsoleVariable* ExtendLuminanceCVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange"));
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_EXPOSURE_CVARS auto_exposure=%d extend_luminance_range=%d method=Histogram speed_up=%.1f speed_down=%.1f bloom=%.2f"),
		AutoExposureCVar ? AutoExposureCVar->GetInt() : -1,
		ExtendLuminanceCVar ? ExtendLuminanceCVar->GetInt() : -1,
		ExposurePostProcess->Settings.AutoExposureSpeedUp,
		ExposurePostProcess->Settings.AutoExposureSpeedDown,
		ExposurePostProcess->Settings.BloomIntensity);
}
