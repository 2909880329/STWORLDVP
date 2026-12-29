#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TaoistWorldYard.generated.h"

class UDirectionalLightComponent;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;
class ATaoistWorldInteractableActor;

/**
 * M1 greybox courtyard: a walled stone-paved forecourt and an empty hall shell
 * whose open doorway is the destination. All geometry is generated at runtime
 * from engine primitive cubes, so M1 adds no authored map or art asset.
 *
 * The hall is deliberately an unfurnished shell: M2 owns interior dressing,
 * introductions and incense interaction. It is not MVP-03 acceptance.
 */
UCLASS()
class ATaoistWorldYard : public AActor
{
	GENERATED_BODY()

public:
	ATaoistWorldYard();

	static FVector PlayerStartLocation() { return FVector(-700.0f, 0.0f, 110.0f); }
	static FRotator PlayerStartRotation() { return FRotator(0.0f, 0.0f, 0.0f); }
	static FVector HallEntrance() { return FVector(1000.0f, 0.0f, 110.0f); }

	ATaoistWorldInteractableActor* GetGuideSign() const { return GuideSign; }
	int32 GetBlockCount() const { return Blocks.Num(); }
	FVector GetCourtyardMin() const { return FVector(-1000.0f, -750.0f, 0.0f); }
	FVector GetCourtyardMax() const { return FVector(1850.0f, 750.0f, 0.0f); }

protected:
	virtual void BeginPlay() override;

private:
	UStaticMeshComponent* AddBlock(const FVector& Center, const FVector& SizeCm, const FLinearColor& Color);

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UDirectionalLightComponent> SunLight;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UDirectionalLightComponent> FillLight;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> CubeMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> BaseMaterial;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Blocks;

	UPROPERTY(Transient)
	TObjectPtr<ATaoistWorldInteractableActor> GuideSign;
};
