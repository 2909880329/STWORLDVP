#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "TaoistWorldHudWidget.generated.h"

class UCanvasPanel;
class UTextBlock;

/** M1 HUD: crosshair, interaction prompt and transient response text. */
UCLASS()
class UTaoistWorldHudWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetPromptText(const FText& Text);
	void SetToastText(const FText& Text);
	FString GetPromptForTest() const;
	FString GetToastForTest() const;

protected:
	virtual void NativeOnInitialized() override;

private:
	UTextBlock* AddOverlayText(UCanvasPanel* Root, const FAnchors& Anchors, int32 Size, const FLinearColor& Color);

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> PromptText;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ToastText;
};
