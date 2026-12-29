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
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_LOOK_CONFIG sensitivity=%.2f max_abs_pitch=%.1f pitch_sign=-1 yaw_sign=+1"),
		MouseLookSensitivity, MaxLookPitchDegrees);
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
		ApplyLookDelta(Value.Get<float>() * MouseLookSensitivity, 0.0f);
	}
}

void ATaoistWorldPlayerController::HandleLookPitch(const FInputActionValue& Value)
{
	if (bGameplayActive)
	{
		// Standard FPS convention: mouse up (negative raw UE MouseY delta) looks up.
		// Negating the raw delta fixes the inverted vertical look.
		ApplyLookDelta(0.0f, -Value.Get<float>() * MouseLookSensitivity);
	}
}

void ATaoistWorldPlayerController::ApplyLookDelta(float YawDeltaDegrees, float PitchDeltaDegrees)
{
	FRotator View = GetControlRotation();
	View.Yaw = FRotator::NormalizeAxis(View.Yaw + YawDeltaDegrees);
	View.Pitch = FMath::Clamp(
		FRotator::NormalizeAxis(View.Pitch) + PitchDeltaDegrees,
		-MaxLookPitchDegrees,
		MaxLookPitchDegrees
	);
	View.Roll = 0.0f;
	SetControlRotation(View);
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
			RequestSmokeScreenshot(TEXT("m11-menu.png"));
			SmokeStage = 20;
			SmokeStageStart = Now;
		}
		break;
	case 20:
		if (Elapsed >= 0.8f)
		{
			StartGameplayFromMenu();
			SmokeStage = 30;
			SmokeStageStart = Now;
		}
		break;
	case 30:
		if (Elapsed >= 0.30f)
		{
			// M1.1 mouse-look regression: inject raw Enhanced Input axis deltas
			// through the same player-controller path the OS mouse events use.
			SetControlRotation(FRotator::ZeroRotator);
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_TEST_BEGIN sensitivity=%.2f raw_x=40 raw_y=40"), MouseLookSensitivity);
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, 40.0f));
			SmokeStage = 31;
			SmokeStageStart = Now;
		}
		break;
	case 31:
		if (Elapsed >= 0.12f)
		{
			const float YawAfter = GetControlRotation().Yaw;
			// UE's default MouseX/BaseInput axis scale is 0.07 degrees per raw delta.
			const float ExpectedYaw = 40.0f * 0.07f * MouseLookSensitivity;
			bSmokeMouseXOk = FMath::Abs(YawAfter - ExpectedYaw) <= 0.25f;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_X raw=+40 engine_axis_scale=0.07 sensitivity=%.2f yaw_before=0.00 yaw_after=%.2f expected=+%.2f ok=%d"),
				MouseLookSensitivity, YawAfter, ExpectedYaw, bSmokeMouseXOk ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			// Opposite raw X delta must turn left (negative yaw): mouse right/left symmetry.
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, -40.0f));
			SmokeStage = 310;
			SmokeStageStart = Now;
		}
		break;
	case 310:
		if (Elapsed >= 0.12f)
		{
			const float YawLeftAfter = GetControlRotation().Yaw;
			const float ExpectedLeftYaw = -40.0f * 0.07f * MouseLookSensitivity;
			bSmokeMouseXLeftOk = FMath::Abs(YawLeftAfter - ExpectedLeftYaw) <= 0.25f;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_X_LEFT raw=-40 yaw_before=0.00 yaw_after=%.2f expected=%.2f normal_fps_look_left ok=%d"),
				YawLeftAfter, ExpectedLeftYaw, bSmokeMouseXLeftOk ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			// Raw MouseY increases as the mouse moves down; ordinary FPS look
			// must therefore pitch down (negative) for a positive raw delta.
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, 40.0f));
			SmokeStage = 32;
			SmokeStageStart = Now;
		}
		break;
	case 32:
		if (Elapsed >= 0.12f)
		{
			const float PitchAfter = GetControlRotation().Pitch;
			const float ExpectedPitch = -40.0f * 0.07f * MouseLookSensitivity;
			bSmokeMouseYOk = FMath::Abs(PitchAfter - ExpectedPitch) <= 0.25f;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_Y raw=+40 engine_axis_scale=0.07 sensitivity=%.2f pitch_before=0.00 pitch_after=%.2f expected=%.2f normal_fps_look_down ok=%d"),
				MouseLookSensitivity, PitchAfter, ExpectedPitch, bSmokeMouseYOk ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			// Opposite raw Y delta must pitch up (positive).
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, -40.0f));
			SmokeStage = 320;
			SmokeStageStart = Now;
		}
		break;
	case 320:
		if (Elapsed >= 0.12f)
		{
			const float PitchUpAfter = GetControlRotation().Pitch;
			const float ExpectedUpPitch = 40.0f * 0.07f * MouseLookSensitivity;
			bSmokeMouseYUpOk = FMath::Abs(PitchUpAfter - ExpectedUpPitch) <= 0.25f;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_Y_UP raw=-40 pitch_before=0.00 pitch_after=%.2f expected=+%.2f normal_fps_look_up ok=%d"),
				PitchUpAfter, ExpectedUpPitch, bSmokeMouseYUpOk ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, -6000.0f));
			SmokeStage = 33;
			SmokeStageStart = Now;
		}
		break;
	case 33:
		if (Elapsed >= 0.12f)
		{
			const float UpPitch = GetControlRotation().Pitch;
			bSmokePitchUpperClampOk = UpPitch <= 85.01f && UpPitch >= 84.0f;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_Y_UPPER_CLAMP raw=-6000 pitch=%.2f limit=85 ok=%d"),
				UpPitch, bSmokePitchUpperClampOk ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, 6000.0f));
			SmokeStage = 34;
			SmokeStageStart = Now;
		}
		break;
	case 34:
		if (Elapsed >= 0.12f)
		{
			const float DownPitch = GetControlRotation().Pitch;
			const bool bLowerClamp = DownPitch >= -85.01f && DownPitch <= -84.0f;
			bSmokePitchClampOk = bSmokePitchUpperClampOk && bLowerClamp;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_MOUSE_Y_LOWER_CLAMP raw=+6000 pitch=%.2f limit=85 ok=%d combined_clamp_ok=%d"),
				DownPitch, bLowerClamp ? 1 : 0, bSmokePitchClampOk ? 1 : 0);
			SetControlRotation(FRotator::ZeroRotator);
			if (TaoistCharacter)
			{
				SmokeJumpStartZ = TaoistCharacter->GetActorLocation().Z;
				bSmokeJumpRose = false;
				InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::SpaceBar, IE_Pressed, 1.0f));
			}
			SmokeStage = 35;
			SmokeStageStart = Now;
		}
		break;
	case 35:
		if (Elapsed >= 0.28f)
		{
			if (TaoistCharacter)
			{
				const float Z = TaoistCharacter->GetActorLocation().Z;
				bSmokeJumpRose = Z > SmokeJumpStartZ + 20.0f;
				UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_JUMP_RISE start_z=%.1f z=%.1f rise=%.1f ok=%d"),
					SmokeJumpStartZ, Z, Z - SmokeJumpStartZ, bSmokeJumpRose ? 1 : 0);
			}
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::SpaceBar, IE_Released, 0.0f));
			SmokeStage = 36;
			SmokeStageStart = Now;
		}
		break;
	case 36:
		if (Elapsed >= 1.0f)
		{
			if (TaoistCharacter)
			{
				const float Z = TaoistCharacter->GetActorLocation().Z;
				const bool bLanded = FMath::Abs(Z - SmokeJumpStartZ) <= 4.0f;
				bSmokeJumpOk = bSmokeJumpRose && bLanded;
				UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_JUMP_LAND start_z=%.1f z=%.1f landed=%d ok=%d"),
					SmokeJumpStartZ, Z, bLanded ? 1 : 0, bSmokeJumpOk ? 1 : 0);
			}
			SetControlRotation(FRotator(4.0f, 0.0f, 0.0f));
			RequestSmokeScreenshot(TEXT("m11-exterior-start.png"));
			SmokeStage = 37;
			SmokeStageStart = Now;
		}
		break;
	case 37:
		if (Elapsed >= 0.9f)
		{
			SetControlRotation(FRotator::ZeroRotator);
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
			// Preserve the original direct-call interaction regression.
			UpdateFocusedInteractable();
			const FString Prompt = GetFocusedPromptForTest();
			const FName FocusId = GetFocusedInteractionId();
			TryInteract();
			const FString Toast = HudWidget ? HudWidget->GetToastForTest() : FString();
			bSmokeInteractionOk = FocusId == FName(TEXT("M1_GuideSign")) && !Prompt.IsEmpty() && !Toast.IsEmpty();
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_INTERACTION ok=%d id=%s prompt_empty=%d toast_empty=%d"),
				bSmokeInteractionOk ? 1 : 0, *FocusId.ToString(), Prompt.IsEmpty() ? 1 : 0, Toast.IsEmpty() ? 1 : 0);

			// M1.1: then clear the toast and press the real E key mapping.
			if (HudWidget)
			{
				HudWidget->SetToastText(FText::GetEmpty());
			}
			ToastExpireTime = 0.0f;
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E, IE_Pressed, 1.0f));
			SmokeStage = 12;
			SmokeStageStart = Now;
		}
		break;
	case 12:
		if (Elapsed >= 0.15f)
		{
			const FString EToast = HudWidget ? HudWidget->GetToastForTest() : FString();
			const FName EFocus = GetFocusedInteractionId();
			bSmokeEKeyOk = EFocus == FName(TEXT("M1_GuideSign")) && !EToast.IsEmpty();
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_EKEY key=E focus=%s toast_empty=%d ok=%d"),
				*EFocus.ToString(), EToast.IsEmpty() ? 1 : 0, bSmokeEKeyOk ? 1 : 0);
			InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E, IE_Released, 0.0f));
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
			RequestSmokeScreenshot(TEXT("m11-exterior-walk.png"));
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

				RequestSmokeScreenshot(TEXT("m11-exterior-entrance.png"));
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

				// M1.1 lighting review: capture inside the still-unfurnished hall.
				TaoistCharacter->SetActorLocationAndRotation(
					FVector(1170.0f, 0.0f, 105.0f), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
				SetControlRotation(FRotator::ZeroRotator);
				SmokeStage = 39;
				SmokeStageStart = Now;
			}
			else
			{
				SmokeStage = 5;
				SmokeStageStart = Now;
			}
		}
		break;
	case 39:
		if (Elapsed >= 0.35f)
		{
			RequestSmokeScreenshot(TEXT("m11-interior-forward.png"));
			SmokeStage = 40;
			SmokeStageStart = Now;
		}
		break;
	case 40:
		if (Elapsed >= 1.0f)
		{
			SetControlRotation(FRotator(30.0f, 0.0f, 0.0f));
			SmokeStage = 45;
			SmokeStageStart = Now;
		}
		break;
	case 45:
		if (Elapsed >= 0.3f)
		{
			RequestSmokeScreenshot(TEXT("m11-interior-roof.png"));
			SmokeStage = 41;
			SmokeStageStart = Now;
		}
		break;
	case 41:
		if (Elapsed >= 1.0f)
		{
			SetControlRotation(FRotator(2.0f, 180.0f, 0.0f));
			SmokeStage = 46;
			SmokeStageStart = Now;
		}
		break;
	case 46:
		if (Elapsed >= 0.3f)
		{
			RequestSmokeScreenshot(TEXT("m11-interior-toward-door.png"));
			SmokeStage = 42;
			SmokeStageStart = Now;
		}
		break;
	case 42:
		if (Elapsed >= 1.3f)
		{
			SmokeStage = 5;
			SmokeStageStart = Now;
		}
		break;
	case 5:
		if (Elapsed >= 0.45f)
		{
			const bool bCoreOk = bSmokeMoveOk && bSmokeCollisionOk && bSmokeInteractionOk;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_SMOKE_%s move=%d collision=%d interaction=%d"),
				bCoreOk ? TEXT("OK") : TEXT("FAILED"),
				bSmokeMoveOk ? 1 : 0, bSmokeCollisionOk ? 1 : 0, bSmokeInteractionOk ? 1 : 0);

			const bool bAllOk = bCoreOk && bSmokeMouseXOk && bSmokeMouseXLeftOk && bSmokeMouseYOk && bSmokeMouseYUpOk
				&& bSmokePitchClampOk && bSmokeJumpOk && bSmokeEKeyOk;
			UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M11_SMOKE_%s move=%d collision=%d interaction=%d mouse_x=%d mouse_y=%d mouse_x_left=%d mouse_y_up=%d pitch_clamp=%d jump=%d ekey=%d"),
				bAllOk ? TEXT("OK") : TEXT("FAILED"),
				bSmokeMoveOk ? 1 : 0, bSmokeCollisionOk ? 1 : 0, bSmokeInteractionOk ? 1 : 0,
				bSmokeMouseXOk ? 1 : 0, bSmokeMouseYOk ? 1 : 0, bSmokeMouseXLeftOk ? 1 : 0, bSmokeMouseYUpOk ? 1 : 0,
				bSmokePitchClampOk ? 1 : 0,
				bSmokeJumpOk ? 1 : 0, bSmokeEKeyOk ? 1 : 0);
			bSmokeMode = false;
			FPlatformMisc::RequestExit(false);
		}
		break;
	default:
		break;
	}
}
