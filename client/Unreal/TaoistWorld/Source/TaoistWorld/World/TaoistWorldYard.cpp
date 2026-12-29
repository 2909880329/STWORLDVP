#include "World/TaoistWorldYard.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "World/TaoistWorldInteractable.h"

ATaoistWorldYard::ATaoistWorldYard()
{
	PrimaryActorTick.bCanEverTick = false;

	USceneComponent* SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = SceneRoot;

	SunLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("SunLight"));
	SunLight->SetupAttachment(SceneRoot);
	SunLight->SetMobility(EComponentMobility::Movable);
	SunLight->SetRelativeRotation(FRotator(-48.0f, -32.0f, 0.0f));
	SunLight->SetIntensity(7.0f);
	SunLight->SetLightColor(FLinearColor(1.0f, 0.91f, 0.78f));

	// M1 uses a simple two-light greybox rig, no sky/atmosphere capture system.
	FillLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("FillLight"));
	FillLight->SetupAttachment(SceneRoot);
	FillLight->SetMobility(EComponentMobility::Movable);
	// Unshadowed forward fill keeps the entrance porch and empty hall readable
	// without an expensive sky-atmosphere/real-time-capture dependency in M1.
	FillLight->SetRelativeRotation(FRotator(-20.0f, -20.0f, 0.0f));
	FillLight->SetIntensity(2.0f);
	FillLight->SetLightColor(FLinearColor(0.76f, 0.82f, 1.0f));
	FillLight->SetCastShadows(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MaterialFinder(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	CubeMesh = CubeFinder.Object;
	BaseMaterial = MaterialFinder.Object;
}

UStaticMeshComponent* ATaoistWorldYard::AddBlock(const FVector& Center, const FVector& SizeCm, const FLinearColor& Color)
{
	UStaticMeshComponent* Block = NewObject<UStaticMeshComponent>(this);
	Block->SetMobility(EComponentMobility::Static);
	Block->SetStaticMesh(CubeMesh);
	Block->SetCollisionProfileName(TEXT("BlockAll"));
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

void ATaoistWorldYard::BeginPlay()
{
	Super::BeginPlay();

	const FLinearColor Ground(0.16f, 0.19f, 0.16f);
	const FLinearColor Stone(0.55f, 0.49f, 0.40f);
	const FLinearColor Wall(0.49f, 0.46f, 0.40f);
	const FLinearColor WallShade(0.32f, 0.29f, 0.26f);
	const FLinearColor Roof(0.17f, 0.10f, 0.08f);
	const FLinearColor Wood(0.24f, 0.12f, 0.07f);

	// Courtyard and empty hall shell floor (top at Z=0).
	AddBlock(FVector(25.0f, 0.0f, -25.0f), FVector(2050.0f, 1500.0f, 50.0f), Ground);
	AddBlock(FVector(1450.0f, 0.0f, -25.0f), FVector(800.0f, 1300.0f, 50.0f), Stone * 0.72f);

	// Courtyard boundary: enclosing walls block all four sides.
	AddBlock(FVector(-1025.0f, 0.0f, 150.0f), FVector(50.0f, 1500.0f, 300.0f), WallShade);
	AddBlock(FVector(25.0f, -775.0f, 150.0f), FVector(2050.0f, 50.0f, 300.0f), Wall);
	AddBlock(FVector(25.0f, 775.0f, 150.0f), FVector(2050.0f, 50.0f, 300.0f), Wall);
	AddBlock(FVector(1025.0f, -687.5f, 150.0f), FVector(50.0f, 125.0f, 300.0f), Wall);
	AddBlock(FVector(1025.0f, 687.5f, 150.0f), FVector(50.0f, 125.0f, 300.0f), Wall);

	// Stone-slab path from the player start to the hall doorway.
	for (int32 Index = 0; Index < 12; ++Index)
	{
		const float X = -800.0f + Index * 160.0f;
		AddBlock(FVector(X, 0.0f, 3.0f), FVector(138.0f, 220.0f, 6.0f), Stone);
	}

	// Empty hall shell with a 220 cm wide, 360 cm high open doorway.
	AddBlock(FVector(1050.0f, 0.0f, 620.0f), FVector(40.0f, 1300.0f, 40.0f), Roof);
	AddBlock(FVector(1050.0f, -380.0f, 300.0f), FVector(40.0f, 540.0f, 600.0f), Wall);
	AddBlock(FVector(1050.0f, 380.0f, 300.0f), FVector(40.0f, 540.0f, 600.0f), Wall);
	AddBlock(FVector(1050.0f, 0.0f, 480.0f), FVector(40.0f, 220.0f, 240.0f), Wall);
	AddBlock(FVector(1450.0f, -625.0f, 300.0f), FVector(800.0f, 40.0f, 600.0f), Wall);
	AddBlock(FVector(1450.0f, 625.0f, 300.0f), FVector(800.0f, 40.0f, 600.0f), Wall);
	AddBlock(FVector(1850.0f, 0.0f, 300.0f), FVector(40.0f, 1250.0f, 600.0f), WallShade);
	AddBlock(FVector(1450.0f, 0.0f, 640.0f), FVector(840.0f, 1330.0f, 40.0f), Roof);

	// Porch posts and lintel plaque make the doorway readable as the destination.
	AddBlock(FVector(1000.0f, -185.0f, 170.0f), FVector(38.0f, 38.0f, 340.0f), Wood);
	AddBlock(FVector(1000.0f, 185.0f, 170.0f), FVector(38.0f, 38.0f, 340.0f), Wood);
	AddBlock(FVector(1020.0f, 0.0f, 418.0f), FVector(16.0f, 250.0f, 64.0f), FLinearColor(0.46f, 0.31f, 0.11f));

	// Two simple lantern-column landmarks flank the path.
	for (const float Side : {-1.0f, 1.0f})
	{
		AddBlock(FVector(-240.0f, Side * 280.0f, 85.0f), FVector(44.0f, 44.0f, 170.0f), WallShade);
		AddBlock(FVector(-240.0f, Side * 280.0f, 205.0f), FVector(76.0f, 76.0f, 76.0f), FLinearColor(0.58f, 0.40f, 0.16f));
	}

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
			FText::FromString(TEXT("M1 交互通道正常：沿石板路前行可到达三清殿入口（灰盒）。")),
			FVector(12.0f, 165.0f, 90.0f),
			FLinearColor(0.46f, 0.30f, 0.13f)
		);
	}
}
