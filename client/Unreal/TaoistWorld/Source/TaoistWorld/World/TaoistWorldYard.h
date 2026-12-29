#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TaoistWorldYard.generated.h"

class UDirectionalLightComponent;
class UMaterialInterface;
class UPointLightComponent;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
class ATaoistWorldInteractableActor;

/**
 * M1.1 greybox courtyard: a walled stone-paved forecourt and an empty hall shell
 * whose open doorway is the destination. All geometry is generated at runtime
 * from engine primitive cubes, so M1.1 still adds no authored map or art asset.
 *
 * M1.1 lighting uses a physically-directional sun, SkyAtmosphere, real-time
 * SkyLight, bounded auto exposure, an interior fill and two warm lantern lights.
 * Geometry detail is limited to architectural surfaces (paving, base courses,
 * eaves, beams, door frame, lantern carpentry) and remains a greybox shell.
 *
 * M2 owns interior dressing, introductions and incense interaction. This is not
 * MVP-03 acceptance and it is not a formal-art pass.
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
	int32 GetPointLightCount() const { return PointLights.Num(); }
	FVector GetCourtyardMin() const { return FVector(-1000.0f, -750.0f, 0.0f); }
	FVector GetCourtyardMax() const { return FVector(1850.0f, 750.0f, 0.0f); }

protected:
	virtual void BeginPlay() override;

private:
	UStaticMeshComponent* AddBlock(
		const FVector& Center,
		const FVector& SizeCm,
		const FLinearColor& Color,
		bool bCollision = true
	);
	UPointLightComponent* AddPointLight(
		const FVector& Location,
		const FLinearColor& Color,
		float IntensityCandelas,
		float AttenuationRadiusCm,
		float SourceRadiusCm
	);
	void BuildLantern(const FVector& Base);

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UDirectionalLightComponent> SunLight;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USkyAtmosphereComponent> SkyAtmosphere;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USkyLightComponent> SkyLight;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UPostProcessComponent> ExposurePostProcess;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UPointLightComponent>> PointLights;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMesh> CubeMesh;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> BaseMaterial;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Blocks;

	UPROPERTY(Transient)
	TObjectPtr<ATaoistWorldInteractableActor> GuideSign;
};
