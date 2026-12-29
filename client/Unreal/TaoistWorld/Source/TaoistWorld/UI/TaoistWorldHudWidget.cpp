#include "UI/TaoistWorldHudWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"

void UTaoistWorldHudWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetVisibility(ESlateVisibility::HitTestInvisible);

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("HudRoot"));
	WidgetTree->RootWidget = Root;

	AddOverlayText(Root, FAnchors(0.5f, 0.5f), 22, FLinearColor(0.96f, 0.88f, 0.62f, 0.92f))->SetText(FText::FromString(TEXT("+")));
	PromptText = AddOverlayText(Root, FAnchors(0.5f, 0.78f), 18, FLinearColor(0.96f, 0.95f, 0.90f, 1.0f));
	ToastText = AddOverlayText(Root, FAnchors(0.5f, 0.69f), 16, FLinearColor(0.90f, 0.78f, 0.46f, 0.98f));
}

UTextBlock* UTaoistWorldHudWidget::AddOverlayText(UCanvasPanel* Root, const FAnchors& Anchors, int32 Size, const FLinearColor& Color)
{
	UTextBlock* Text = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	Text->SetColorAndOpacity(FSlateColor(Color));
	Text->SetJustification(ETextJustify::Center);
	FSlateFontInfo Font = Text->GetFont();
	Font.Size = Size;
	Text->SetFont(Font);
	if (UCanvasPanelSlot* WidgetSlot = Cast<UCanvasPanelSlot>(Root->AddChildToCanvas(Text)))
	{
		WidgetSlot->SetAnchors(Anchors);
		WidgetSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		WidgetSlot->SetAutoSize(true);
	}
	return Text;
}

void UTaoistWorldHudWidget::SetPromptText(const FText& Text)
{
	if (PromptText)
	{
		PromptText->SetText(Text);
	}
}

void UTaoistWorldHudWidget::SetToastText(const FText& Text)
{
	if (ToastText)
	{
		ToastText->SetText(Text);
	}
}

FString UTaoistWorldHudWidget::GetPromptForTest() const
{
	return PromptText ? PromptText->GetText().ToString() : FString();
}

FString UTaoistWorldHudWidget::GetToastForTest() const
{
	return ToastText ? ToastText->GetText().ToString() : FString();
}
