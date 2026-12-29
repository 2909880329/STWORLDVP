#include "M1/TaoistWorldGameMode.h"

#include "Engine/World.h"
#include "M1/TaoistWorldFirstPersonCharacter.h"
#include "M1/TaoistWorldPlayerController.h"
#include "World/TaoistWorldYard.h"

ATaoistWorldGameMode::ATaoistWorldGameMode()
{
	DefaultPawnClass = ATaoistWorldFirstPersonCharacter::StaticClass();
	PlayerControllerClass = ATaoistWorldPlayerController::StaticClass();
}

void ATaoistWorldGameMode::StartPlay()
{
	if (!Yard && GetWorld())
	{
		FActorSpawnParameters SpawnParameters;
		SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Yard = GetWorld()->SpawnActor<ATaoistWorldYard>(
			FVector::ZeroVector,
			FRotator::ZeroRotator,
			SpawnParameters
		);
	}

	Super::StartPlay();

	if (ATaoistWorldPlayerController* PC = Cast<ATaoistWorldPlayerController>(GetWorld()->GetFirstPlayerController()))
	{
		PC->InitializeM1(Yard);
	}
	else
	{
		UE_LOG(LogTemp, Error, TEXT("TAOISTWORLD_M1_INIT_FAILED controller_missing"));
	}
}
