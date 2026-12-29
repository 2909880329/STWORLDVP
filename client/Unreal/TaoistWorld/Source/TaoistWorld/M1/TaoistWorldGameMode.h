#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "TaoistWorldGameMode.generated.h"

class ATaoistWorldYard;

/** M1 bootstrap: runtime greybox yard + first-person controller. No M2+ systems. */
UCLASS()
class ATaoistWorldGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ATaoistWorldGameMode();
	virtual void StartPlay() override;

	ATaoistWorldYard* GetYard() const { return Yard; }

private:
	UPROPERTY(Transient)
	TObjectPtr<ATaoistWorldYard> Yard;
};
