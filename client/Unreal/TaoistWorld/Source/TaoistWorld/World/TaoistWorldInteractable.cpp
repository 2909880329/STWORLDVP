#include "World/TaoistWorldInteractable.h"

#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "M1/TaoistWorldPlayerController.h"
#include "UObject/ConstructorHelpers.h"

ATaoistWorldInteractableActor::ATaoistWorldInteractableActor()
{
	PrimaryActorTick.bCanEverTick = false;

	USceneComponent* SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = SceneRoot;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeFinder(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterial> MaterialFinder(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

	BoardMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BoardMesh"));
	BoardMesh->SetupAttachment(SceneRoot);
	BoardMesh->SetStaticMesh(CubeFinder.Object);
	BoardMesh->SetMaterial(0, MaterialFinder.Object);
	BoardMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 160.0f));
	BoardMesh->SetRelativeScale3D(FVector(0.08f, 1.65f, 0.9f));
	BoardMesh->SetCollisionProfileName(TEXT("BlockAll"));

	PostMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PostMesh"));
	PostMesh->SetupAttachment(SceneRoot);
	PostMesh->SetStaticMesh(CubeFinder.Object);
	PostMesh->SetMaterial(0, MaterialFinder.Object);
	PostMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 55.0f));
	PostMesh->SetRelativeScale3D(FVector(0.16f, 0.16f, 1.1f));
	PostMesh->SetCollisionProfileName(TEXT("BlockAll"));
}

void ATaoistWorldInteractableActor::Configure(
	FName InInteractionId,
	const FText& InPrompt,
	const FText& InResponse,
	const FVector& BoardSizeCm,
	const FLinearColor& InColor
)
{
	InteractionId = InInteractionId;
	PromptText = InPrompt;
	ResponseText = InResponse;
	BoardColor = InColor;
	BoardMesh->SetRelativeScale3D(BoardSizeCm / 100.0);
}

void ATaoistWorldInteractableActor::BeginPlay()
{
	Super::BeginPlay();

	if (UMaterialInterface* BaseMaterial = BoardMesh->GetMaterial(0))
	{
		BoardMaterial = UMaterialInstanceDynamic::Create(BaseMaterial, this);
		BoardMaterial->SetVectorParameterValue(TEXT("Color"), BoardColor);
		BoardMesh->SetMaterial(0, BoardMaterial);
	}
	if (UMaterialInterface* BaseMaterial = PostMesh->GetMaterial(0))
	{
		UMaterialInstanceDynamic* PostMaterial = UMaterialInstanceDynamic::Create(BaseMaterial, this);
		PostMaterial->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.12f, 0.09f, 0.06f));
		PostMesh->SetMaterial(0, PostMaterial);
	}
}

void ATaoistWorldInteractableActor::Interact(ATaoistWorldPlayerController* Controller)
{
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_INTERACT id=%s"), *InteractionId.ToString());
	if (Controller != nullptr)
	{
		Controller->ShowToast(ResponseText, 4.0f);
	}
}
