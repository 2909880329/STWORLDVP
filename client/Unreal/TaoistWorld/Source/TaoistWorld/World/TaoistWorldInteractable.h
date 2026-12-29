#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TaoistWorldInteractable.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class ATaoistWorldPlayerController;

/**
 * M1 generic interactable base: a focusable greybox board with a prompt and a
 * transient response. M2 will subclass it for hall introductions/incense.
 */
UCLASS()
class ATaoistWorldInteractableActor : public AActor
{
	GENERATED_BODY()

public:
	ATaoistWorldInteractableActor();

	void Configure(
		FName InInteractionId,
		const FText& InPrompt,
		const FText& InResponse,
		const FVector& BoardSizeCm,
		const FLinearColor& InColor
	);
	virtual void Interact(ATaoistWorldPlayerController* Controller);

	const FText& GetInteractionPrompt() const { return PromptText; }
	const FText& GetInteractionResponse() const { return ResponseText; }
	FName GetInteractionId() const { return InteractionId; }

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> BoardMesh;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> PostMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BoardMaterial;

	FName InteractionId = TEXT("M1_GuideSign");
	FText PromptText;
	FText ResponseText;
	FLinearColor BoardColor = FLinearColor(0.48f, 0.30f, 0.14f);
};
