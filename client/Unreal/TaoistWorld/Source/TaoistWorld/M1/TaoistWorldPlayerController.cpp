#include "M1/TaoistWorldPlayerController.h"

#include "Camera/CameraComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/PlatformMisc.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "InputKeyEventArgs.h"
#include "Misc/Paths.h"
#include "M1/TaoistWorldFirstPersonCharacter.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UI/TaoistWorldHudWidget.h"
#include "UI/TaoistWorldMainMenuWidget.h"
#include "UnrealClient.h"
#include "World/TaoistWorldInteractable.h"
#include "World/TaoistWorldYard.h"

namespace
{
	UInputAction* MakeAxisAction(UObject* Outer, const TCHAR* Name)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, Name);
		Action->ValueType = EInputActionValueType::Axis1D;
		return Action;
	}

	UInputAction* MakeBooleanAction(UObject* Outer, const TCHAR* Name)
	{
		UInputAction* Action = NewObject<UInputAction>(Outer, Name);
		Action->ValueType = EInputActionValueType::Boolean;
		return Action;
	}

	void AddNegateModifier(UInputMappingContext* Context, UObject* Outer, UInputAction* Action, const FKey& Key)
	{
		FEnhancedActionKeyMapping& Mapping = Context->MapKey(Action, Key);
		Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Outer));
	}
}

ATaoistWorldPlayerController::ATaoistWorldPlayerController()
{
	PrimaryActorTick.bCanEverTick = true;
	bShowMouseCursor = true;
}

void ATaoistWorldPlayerController::EnsureInputAssets()
{
	if (MappingContext)
	{
		return;
	}

	ForwardAction = MakeAxisAction(this, TEXT("IA_M1_Forward"));
	RightAction = MakeAxisAction(this, TEXT("IA_M1_Right"));
	LookYawAction = MakeAxisAction(this, TEXT("IA_M1_LookYaw"));
	LookPitchAction = MakeAxisAction(this, TEXT("IA_M1_LookPitch"));
	JumpAction = MakeBooleanAction(this, TEXT("IA_M1_Jump"));
	InteractAction = MakeBooleanAction(this, TEXT("IA_M1_Interact"));

	MappingContext = NewObject<UInputMappingContext>(this, TEXT("IMC_M1_FirstPerson"));
	MappingContext->MapKey(ForwardAction, EKeys::W);
	AddNegateModifier(MappingContext, this, ForwardAction, EKeys::S);
	MappingContext->MapKey(RightAction, EKeys::D);
	AddNegateModifier(MappingContext, this, RightAction, EKeys::A);
	MappingContext->MapKey(LookYawAction, EKeys::MouseX);
	MappingContext->MapKey(LookPitchAction, EKeys::MouseY);
	MappingContext->MapKey(JumpAction, EKeys::SpaceBar);
	MappingContext->MapKey(InteractAction, EKeys::E);
}

void ATaoistWorldPlayerController::BindEnhancedInput()
{
	if (bInputAssetsBound)
	{
		return;
	}
	UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(InputComponent);
	if (!EnhancedInput)
	{
		UE_LOG(LogTemp, Error, TEXT("TAOISTWORLD_M1_INPUT_COMPONENT_INVALID class=%s"),
			InputComponent ? *InputComponent->GetClass()->GetName() : TEXT("None"));
		return;
	}
	EnsureInputAssets();
	EnhancedInput->BindAction(ForwardAction, ETriggerEvent::Triggered, this, &ATaoistWorldPlayerController::HandleForward);
	EnhancedInput->BindAction(RightAction, ETriggerEvent::Triggered, this, &ATaoistWorldPlayerController::HandleRight);
	EnhancedInput->BindAction(LookYawAction, ETriggerEvent::Triggered, this, &ATaoistWorldPlayerController::HandleLookYaw);
	EnhancedInput->BindAction(LookPitchAction, ETriggerEvent::Triggered, this, &ATaoistWorldPlayerController::HandleLookPitch);
	EnhancedInput->BindAction(JumpAction, ETriggerEvent::Started, this, &ATaoistWorldPlayerController::HandleJumpStarted);
	EnhancedInput->BindAction(JumpAction, ETriggerEvent::Completed, this, &ATaoistWorldPlayerController::HandleJumpCompleted);
	EnhancedInput->BindAction(InteractAction, ETriggerEvent::Started, this, &ATaoistWorldPlayerController::HandleInteract);
	bInputAssetsBound = true;
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_INPUT_BOUND component=%s actions=6"), *EnhancedInput->GetClass()->GetName());
}

void ATaoistWorldPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	EnsureInputAssets();
	BindEnhancedInput();
}

void ATaoistWorldPlayerController::AddMappingContext()
{
	if (bMappingContextAdded || !MappingContext)
	{
		return;
	}
	if (ULocalPlayer* LocalPlayer = GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(LocalPlayer))
		{
			Subsystem->AddMappingContext(MappingContext, 0);
			bMappingContextAdded = true;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_INPUT_CONTEXT_ADDED ok=%d"), bMappingContextAdded ? 1 : 0);
		}
	}
}

void ATaoistWorldPlayerController::BeginPlay()
{
	Super::BeginPlay();
	EnsureInputAssets();
	AddMappingContext();
}

void ATaoistWorldPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (MainMenuWidget)
	{
		MainMenuWidget->RemoveFromParent();
		MainMenuWidget = nullptr;
	}
	if (HudWidget)
	{
		HudWidget->RemoveFromParent();
		HudWidget = nullptr;
	}
	Super::EndPlay(EndPlayReason);
}

ATaoistWorldFirstPersonCharacter* ATaoistWorldPlayerController::GetTaoistCharacter() const
{
	return Cast<ATaoistWorldFirstPersonCharacter>(GetPawn());
}

void ATaoistWorldPlayerController::InitializeM1(ATaoistWorldYard* InYard)
{
	Yard = InYard;
	if (!Yard)
	{
		UE_LOG(LogTemp, Error, TEXT("TAOISTWORLD_M1_INIT_FAILED yard_missing"));
		return;
	}

	ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter();
	if (!TaoistCharacter)
	{
		if (APawn* ExistingPawn = GetPawn())
		{
			ExistingPawn->Destroy();
		}
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		TaoistCharacter = GetWorld()->SpawnActor<ATaoistWorldFirstPersonCharacter>(
			ATaoistWorldYard::PlayerStartLocation(),
			ATaoistWorldYard::PlayerStartRotation(),
			SpawnParameters
		);
		if (TaoistCharacter)
		{
			Possess(TaoistCharacter);
		}
	}

	if (TaoistCharacter)
	{
		TaoistCharacter->SetActorLocationAndRotation(
			ATaoistWorldYard::PlayerStartLocation(),
			ATaoistWorldYard::PlayerStartRotation(),
			false,
			nullptr,
			ETeleportType::TeleportPhysics
		);
		SetControlRotation(ATaoistWorldYard::PlayerStartRotation());
		SetViewTarget(TaoistCharacter);
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("TAOISTWORLD_M1_INIT_FAILED character_missing"));
		return;
	}

	AddMappingContext();
	MainMenuWidget = CreateWidget<UTaoistWorldMainMenuWidget>(this, UTaoistWorldMainMenuWidget::StaticClass());
	if (MainMenuWidget)
	{
		MainMenuWidget->AddToViewport(10);
		FInputModeUIOnly InputMode;
		InputMode.SetWidgetToFocus(MainMenuWidget->TakeWidget());
		InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		SetInputMode(InputMode);
		SetShowMouseCursor(true);
		MainMenuWidget->SetKeyboardFocus();
	}
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_MENU_CREATED ok=%d blocks=%d guide_sign=%d quality=%s"),
		MainMenuWidget ? 1 : 0,
		Yard->GetBlockCount(),
		Yard->GetGuideSign() ? 1 : 0,
		MainMenuWidget ? *MainMenuWidget->GetQualityLabelText() : TEXT("None"));
	BeginSmokeIfRequested();
}

void ATaoistWorldPlayerController::StartGameplayFromMenu()
{
	if (bGameplayActive)
	{
		return;
	}
	if (MainMenuWidget)
	{
		MainMenuWidget->RemoveFromParent();
		MainMenuWidget = nullptr;
	}
	HudWidget = CreateWidget<UTaoistWorldHudWidget>(this, UTaoistWorldHudWidget::StaticClass());
	if (HudWidget)
	{
		HudWidget->AddToViewport(5);
	}
	SetInputMode(FInputModeGameOnly());
	SetShowMouseCursor(false);
	bGameplayActive = true;
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	ShowToast(FText::FromString(TEXT("M1 灰盒：沿石板路走到三清殿入口")), 4.0f);
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_ENTER_WORLD active=1"));
}

void ATaoistWorldPlayerController::ShowToast(const FText& Text, float DurationSeconds)
{
	if (HudWidget)
	{
		HudWidget->SetToastText(Text);
	}
	ToastExpireTime = GetWorld() ? GetWorld()->GetTimeSeconds() + DurationSeconds : 0.0f;
}

void ATaoistWorldPlayerController::UpdateFocusedInteractable()
{
	ATaoistWorldInteractableActor* NewFocus = nullptr;
	FVector CameraLocation;
	FRotator CameraRotation;
	GetPlayerViewPoint(CameraLocation, CameraRotation);
	FHitResult Hit;
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(TaoistWorldM1Interaction), false, GetPawn());
	if (GetWorld()->LineTraceSingleByChannel(
		Hit,
		CameraLocation,
		CameraLocation + CameraRotation.Vector() * InteractionDistance,
		ECC_Visibility,
		QueryParams
	))
	{
		NewFocus = Cast<ATaoistWorldInteractableActor>(Hit.GetActor());
	}

	ATaoistWorldInteractableActor* OldFocus = FocusedInteractable.Get();
	if (NewFocus != OldFocus)
	{
		FocusedInteractable = NewFocus;
		if (HudWidget)
		{
			HudWidget->SetPromptText(NewFocus ? NewFocus->GetInteractionPrompt() : FText::GetEmpty());
		}
		if (NewFocus)
		{
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_FOCUS id=%s"), *NewFocus->GetInteractionId().ToString());
		}
	}
}

FName ATaoistWorldPlayerController::GetFocusedInteractionId() const
{
	return FocusedInteractable.IsValid() ? FocusedInteractable->GetInteractionId() : NAME_None;
}

FString ATaoistWorldPlayerController::GetFocusedPromptForTest() const
{
	return HudWidget ? HudWidget->GetPromptForTest() : FString();
}

void ATaoistWorldPlayerController::TryInteract()
{
	if (!bGameplayActive)
	{
		return;
	}
	UpdateFocusedInteractable();
	if (ATaoistWorldInteractableActor* Target = FocusedInteractable.Get())
	{
		UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_INTERACT_PROMPT id=%s"), *Target->GetInteractionId().ToString());
		Target->Interact(this);
	}
	else
	{
		UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_INTERACT_NONE"));
	}
}

void ATaoistWorldPlayerController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// The opt-in smoke driver starts at the menu (before gameplay is active),
	// so it must run before the gameplay-only guard below.
	if (bSmokeMode)
	{
		TickSmoke(DeltaSeconds);
	}
	if (!bGameplayActive)
	{
		return;
	}
	UpdateFocusedInteractable();
	if (HudWidget && ToastExpireTime > 0.0f && GetWorld()->GetTimeSeconds() >= ToastExpireTime)
	{
		HudWidget->SetToastText(FText::GetEmpty());
		ToastExpireTime = 0.0f;
	}
}

void ATaoistWorldPlayerController::HandleForward(const FInputActionValue& Value)
{
	if (!bGameplayActive)
	{
		return;
	}
	if (ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter())
	{
		TaoistCharacter->AddMovementInput(TaoistCharacter->GetActorForwardVector(), Value.Get<float>());
	}
}

void ATaoistWorldPlayerController::HandleRight(const FInputActionValue& Value)
{
	if (!bGameplayActive)
	{
		return;
	}
	if (ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter())
	{
		TaoistCharacter->AddMovementInput(TaoistCharacter->GetActorRightVector(), Value.Get<float>());
	}
}

void ATaoistWorldPlayerController::HandleLookYaw(const FInputActionValue& Value)
{
	if (bGameplayActive)
	{
		AddYawInput(Value.Get<float>());
	}
}

void ATaoistWorldPlayerController::HandleLookPitch(const FInputActionValue& Value)
{
	if (bGameplayActive)
	{
		AddPitchInput(Value.Get<float>());
	}
}

void ATaoistWorldPlayerController::HandleJumpStarted(const FInputActionValue& Value)
{
	if (bGameplayActive)
	{
		if (ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter())
		{
			TaoistCharacter->Jump();
		}
	}
}

void ATaoistWorldPlayerController::HandleJumpCompleted(const FInputActionValue& Value)
{
	if (ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter())
	{
		TaoistCharacter->StopJumping();
	}
}

void ATaoistWorldPlayerController::HandleInteract(const FInputActionValue& Value)
{
	TryInteract();
}

void ATaoistWorldPlayerController::BeginSmokeIfRequested()
{
	FParse::Value(FCommandLine::Get(), TEXT("M1ScreenshotDir="), SmokeScreenshotDir);
	if (FParse::Param(FCommandLine::Get(), TEXT("M1SmokeExit")))
	{
		bSmokeMode = true;
		SmokeStage = 0;
		SmokeStageStart = GetWorld()->GetTimeSeconds();
		UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_SCHEDULED"));
	}
}

void ATaoistWorldPlayerController::RequestSmokeScreenshot(const FString& FileName)
{
	if (!SmokeScreenshotDir.IsEmpty())
	{
		const FString OutputPath = FPaths::Combine(SmokeScreenshotDir, FileName);
		FScreenshotRequest::RequestScreenshot(OutputPath, true, false);
		UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_SCREENSHOT_REQUESTED file=%s"), *OutputPath);
	}
}

void ATaoistWorldPlayerController::PrepareSmokeCollisionTest(float Now)
{
	if (ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter())
	{
		// Place the player off the doorway axis, facing a solid wall, and hold forward.
		TaoistCharacter->SetActorLocationAndRotation(
			FVector(850.0f, -300.0f, 100.0f), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
		SetControlRotation(FRotator::ZeroRotator);
		SmokeStartPosition = TaoistCharacter->GetActorLocation();
		SmokeStage = 3;
		SmokeStageStart = Now;
	}
	else
	{
		SmokeStage = 5;
		SmokeStageStart = Now;
	}
}

void ATaoistWorldPlayerController::TickSmoke(float DeltaSeconds)
{
	if (!bSmokeMode || !GetWorld())
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();
	const float Elapsed = Now - SmokeStageStart;
	ATaoistWorldFirstPersonCharacter* TaoistCharacter = GetTaoistCharacter();

	switch (SmokeStage)
	{
	case 0:
		if (Elapsed >= 0.35f)
		{
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_MENU_READY menu=%d gameplay=%d"),
				MainMenuWidget ? 1 : 0, bGameplayActive ? 1 : 0);
			RequestSmokeScreenshot(TEXT("m1-menu.png"));
			SmokeStage = 20;
			SmokeStageStart = Now;
		}
		break;
	case 20:
		if (Elapsed >= 0.8f)
		{
			StartGameplayFromMenu();
			SmokeStage = 1;
			SmokeStageStart = Now;
		}
		break;
	case 1:
		if (Elapsed >= 0.35f)
		{
			// Aim first, then let the player camera update on following frames.
			if (TaoistCharacter && Yard && Yard->GetGuideSign())
			{
				const FVector CameraLocation = TaoistCharacter->GetFirstPersonCamera()->GetComponentLocation();
				const FVector TargetLocation = Yard->GetGuideSign()->GetActorLocation() + FVector(0.0f, 0.0f, 160.0f);
				SetControlRotation((TargetLocation - CameraLocation).Rotation());
			}
			SmokeStage = 10;
			SmokeStageStart = Now;
		}
		break;
	case 10:
		if (Elapsed >= 0.2f)
		{
			// Validate the generic interaction path with the updated first-person camera.
			UpdateFocusedInteractable();
			const FString Prompt = GetFocusedPromptForTest();
			const FName FocusId = GetFocusedInteractionId();
			TryInteract();
			const FString Toast = HudWidget ? HudWidget->GetToastForTest() : FString();
			bSmokeInteractionOk = FocusId == FName(TEXT("M1_GuideSign")) && !Prompt.IsEmpty() && !Toast.IsEmpty();
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_INTERACTION ok=%d id=%s prompt_empty=%d toast_empty=%d"),
				bSmokeInteractionOk ? 1 : 0, *FocusId.ToString(), Prompt.IsEmpty() ? 1 : 0, Toast.IsEmpty() ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			SmokeStage = 11;
			SmokeStageStart = Now;
		}
		break;
	case 11:
		if (Elapsed >= 0.25f)
		{
			if (TaoistCharacter)
			{
				SmokeStartPosition = TaoistCharacter->GetActorLocation();
				UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_MOVE_START position=(%.1f,%.1f,%.1f)"),
					SmokeStartPosition.X, SmokeStartPosition.Y, SmokeStartPosition.Z);
				InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W, IE_Pressed, 1.0f));
			}
			SmokeStage = 2;
			SmokeStageStart = Now;
		}
		break;
	case 2:
		if (Elapsed >= 2.35f && !bSmokeCourtyardShotRequested)
		{
			bSmokeCourtyardShotRequested = true;
			RequestSmokeScreenshot(TEXT("m1-courtyard-approach.png"));
		}
		if (Elapsed >= 4.1f)
		{
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W, IE_Released, 0.0f));
			if (TaoistCharacter)
			{
				const FVector End = TaoistCharacter->GetActorLocation();
				SmokeForwardDistance = FVector::Dist2D(SmokeStartPosition, End);
				bSmokeMoveOk = SmokeForwardDistance >= 1100.0f && End.X >= 850.0f && End.Y > -100.0f && End.Y < 100.0f;
				UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_MOVE_END position=(%.1f,%.1f,%.1f) distance=%.1f ok=%d"),
					End.X, End.Y, End.Z, SmokeForwardDistance, bSmokeMoveOk ? 1 : 0);

				RequestSmokeScreenshot(TEXT("m1-hall-approach.png"));
				SmokeStage = 22;
				SmokeStageStart = Now;
			}
			else
			{
				SmokeStage = 5;
			}
		}
		break;
	case 22:
		if (Elapsed >= 0.8f)
		{
			PrepareSmokeCollisionTest(Now);
		}
		break;
	case 3:
		if (Elapsed >= 0.45f)
		{
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W, IE_Pressed, 1.0f));
			SmokeStage = 4;
			SmokeStageStart = Now;
		}
		break;
	case 4:
		if (Elapsed >= 1.15f)
		{
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W, IE_Released, 0.0f));
			if (TaoistCharacter)
			{
				const FVector End = TaoistCharacter->GetActorLocation();
				// Hall front wall occupies Y in [-650,-110] at X=1050 with a 40 cm thickness.
				// Capsule radius is 34 cm, so collision must stop the center before X=1010.
				bSmokeCollisionOk = End.X >= 850.0f && End.X <= 1012.0f;
				UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_COLLISION position=(%.1f,%.1f,%.1f) delta=%.1f ok=%d"),
					End.X, End.Y, End.Z, End.X - SmokeStartPosition.X, bSmokeCollisionOk ? 1 : 0);
			}
			SmokeStage = 5;
			SmokeStageStart = Now;
		}
		break;
	case 5:
		if (Elapsed >= 0.45f)
		{
			const bool bAllOk = bSmokeMoveOk && bSmokeCollisionOk && bSmokeInteractionOk;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_%s move=%d collision=%d interaction=%d"),
				bAllOk ? TEXT("OK") : TEXT("FAILED"),
				bSmokeMoveOk ? 1 : 0, bSmokeCollisionOk ? 1 : 0, bSmokeInteractionOk ? 1 : 0);
			bSmokeMode = false;
			FPlatformMisc::RequestExit(false);
		}
		break;
	default:
		break;
	}
}
