#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "TaoistWorldFirstPersonCharacter.generated.h"

class UCameraComponent;

/** M1 first-person body: movement only; interaction/dialogue are not in the pawn. */
UCLASS()
class ATaoistWorldFirstPersonCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ATaoistWorldFirstPersonCharacter();

	UCameraComponent* GetFirstPersonCamera() const { return FirstPersonCamera; }

private:
	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> FirstPersonCamera;
};
