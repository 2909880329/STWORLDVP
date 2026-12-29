#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "TaoistWorldPlayerController.generated.h"

class ATaoistWorldFirstPersonCharacter;
class ATaoistWorldInteractableActor;
class ATaoistWorldYard;
class UInputAction;
class UInputMappingContext;
class UTaoistWorldHudWidget;
class UTaoistWorldMainMenuWidget;
struct FInputActionValue;

/**
 * M1 player flow: input routing, menu -> walkable courtyard handoff,
 * raycast interaction prompt, and opt-in automated smoke diagnostics.
 */
UCLASS(Config=Game)
class ATaoistWorldPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	static constexpr float MouseLookSensitivity = 0.45f;
	static constexpr float MaxLookPitchDegrees = 85.0f;

	/**
	 * Configurable vertical look inversion (DefaultGame.ini section:
	 * [/Script/TaoistWorld.TaoistWorldPlayerController] bInvertMouseY=False).
	 * false = normal FPS convention: mouse up -> look up.
	 * true  = inverted: mouse up -> look down. Horizontal look is unaffected.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Config, Category="Input|Mouse Look")
	bool bInvertMouseY = false;

	ATaoistWorldPlayerController();

	void InitializeM1(ATaoistWorldYard* InYard);
	void StartGameplayFromMenu();
	void TryInteract();
	void ShowToast(const FText& Text, float DurationSeconds = 3.0f);

	bool IsGameplayActive() const { return bGameplayActive; }
	FName GetFocusedInteractionId() const;
	FString GetFocusedPromptForTest() const;
	UTaoistWorldMainMenuWidget* GetMainMenuWidget() const { return MainMenuWidget; }
	UTaoistWorldHudWidget* GetHudWidget() const { return HudWidget; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void SetupInputComponent() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void EnsureInputAssets();
	void BindEnhancedInput();
	void AddMappingContext();
	ATaoistWorldFirstPersonCharacter* GetTaoistCharacter() const;
	void UpdateFocusedInteractable();
	void BeginSmokeIfRequested();
	void TickSmoke(float DeltaSeconds);
	void RequestSmokeScreenshot(const FString& FileName);
	void PrepareSmokeCollisionTest(float Now);
	void LogLookMappingAudit() const;

	void HandleForward(const FInputActionValue& Value);
	void HandleRight(const FInputActionValue& Value);
	void HandleLookYaw(const FInputActionValue& Value);
	void HandleLookPitch(const FInputActionValue& Value);
	void HandleJumpStarted(const FInputActionValue& Value);
	void HandleJumpCompleted(const FInputActionValue& Value);
	void HandleInteract(const FInputActionValue& Value);
	void ApplyLookDelta(float YawDeltaDegrees, float PitchDeltaDegrees);

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> MappingContext;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> ForwardAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> RightAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> LookYawAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> LookPitchAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> InteractAction;

	UPROPERTY(Transient)
	TObjectPtr<ATaoistWorldYard> Yard;

	UPROPERTY(Transient)
	TObjectPtr<UTaoistWorldMainMenuWidget> MainMenuWidget;

	UPROPERTY(Transient)
	TObjectPtr<UTaoistWorldHudWidget> HudWidget;

	TWeakObjectPtr<ATaoistWorldInteractableActor> FocusedInteractable;
	bool bGameplayActive = false;
	bool bInputAssetsBound = false;
	bool bMappingContextAdded = false;
	float ToastExpireTime = 0.0f;
	float InteractionDistance = 450.0f;

	bool bSmokeMode = false;
	FString SmokeScreenshotDir;
	bool bSmokeCourtyardShotRequested = false;
	int32 SmokeStage = 0;
	float SmokeStageStart = 0.0f;
	FVector SmokeStartPosition = FVector::ZeroVector;
	float SmokeForwardDistance = 0.0f;
	bool bSmokeMoveOk = false;
	bool bSmokeCollisionOk = false;
	bool bSmokeInteractionOk = false;
	bool bSmokeMouseXOk = false;
	bool bSmokeMouseXLeftOk = false;
	bool bSmokeMouseYOk = false;
	bool bSmokeMouseYDownOk = false;
	bool bSmokeMouseYInvertOk = false;
	bool bSmokePitchUpperClampOk = false;
	bool bSmokePitchClampOk = false;
	bool bSmokeJumpRose = false;
	bool bSmokeJumpOk = false;
	bool bSmokeEKeyOk = false;
	float SmokeJumpStartZ = 0.0f;
	bool bLookInputDiagnostics = false;
};
