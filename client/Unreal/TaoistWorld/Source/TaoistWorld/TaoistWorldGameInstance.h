#pragma once

#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "TaoistWorldGameInstance.generated.h"

/**
 * M0 baseline game instance.
 *
 * The only behavior in M0 is an opt-in smoke-test exit switch (-M0SmokeExit).
 * It lets a packaged Windows build prove it reached normal game initialization
 * and then exit cleanly. It is inert unless that switch is explicitly passed;
 * no menu, input, world, NPC, UI or Bazi behavior belongs here.
 */
UCLASS()
class UTaoistWorldGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	virtual void Init() override;

private:
	bool RequestSmokeExit(float DeltaSeconds);
};
