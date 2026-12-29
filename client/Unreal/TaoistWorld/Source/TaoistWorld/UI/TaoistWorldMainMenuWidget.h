#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "TaoistWorldMainMenuWidget.generated.h"

class UButton;
class UTextBlock;
class UVerticalBox;

/** M1 in-game main menu built from native UMG widgets (no Blueprint asset). */
UCLASS()
class UTaoistWorldMainMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	int32 GetCurrentQualityLevel() const { return CurrentQuality; }
	FString GetQualityLabelText() const;

protected:
	virtual void NativeOnInitialized() override;

private:
	UTextBlock* AddText(UVerticalBox* Parent, const FString& Text, int32 Size, const FLinearColor& Color, float TopPadding);
	UButton* AddButton(UVerticalBox* Parent, const FString& Label, TObjectPtr<UTextBlock>* OutLabel = nullptr);
	void RefreshQualityLabel();

	UFUNCTION()
	void HandleEnterWorld();

	UFUNCTION()
	void HandleCycleQuality();

	UFUNCTION()
	void HandleQuit();

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> QualityText;

	int32 CurrentQuality = 1;
};
