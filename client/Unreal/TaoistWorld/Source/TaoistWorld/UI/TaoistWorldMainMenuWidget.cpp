#include "UI/TaoistWorldMainMenuWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/BorderSlot.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "M1/TaoistWorldPlayerController.h"

namespace
{
	const FLinearColor Ink(0.045f, 0.070f, 0.085f, 0.96f);
	const FLinearColor Ivory(0.90f, 0.86f, 0.75f, 1.0f);
	const FLinearColor Gold(0.78f, 0.60f, 0.32f, 1.0f);
	const FLinearColor Muted(0.66f, 0.69f, 0.68f, 1.0f);
	const FLinearColor ButtonTint(0.12f, 0.19f, 0.22f, 1.0f);
}

UTextBlock* UTaoistWorldMainMenuWidget::AddText(UVerticalBox* Parent, const FString& Text, int32 Size, const FLinearColor& Color, float TopPadding)
{
	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	Block->SetText(FText::FromString(Text));
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetJustification(ETextJustify::Center);
	FSlateFontInfo Font = Block->GetFont();
	Font.Size = Size;
	Block->SetFont(Font);
	if (UVerticalBoxSlot* WidgetSlot = Cast<UVerticalBoxSlot>(Parent->AddChildToVerticalBox(Block)))
	{
		WidgetSlot->SetHorizontalAlignment(HAlign_Center);
		WidgetSlot->SetPadding(FMargin(0.0f, TopPadding, 0.0f, 0.0f));
	}
	return Block;
}

UButton* UTaoistWorldMainMenuWidget::AddButton(UVerticalBox* Parent, const FString& Label, TObjectPtr<UTextBlock>* OutLabel)
{
	UButton* Button = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass());
	Button->SetBackgroundColor(ButtonTint);

	UTextBlock* Text = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	Text->SetText(FText::FromString(Label));
	Text->SetColorAndOpacity(FSlateColor(Ivory));
	Text->SetJustification(ETextJustify::Center);
	FSlateFontInfo Font = Text->GetFont();
	Font.Size = 19;
	Text->SetFont(Font);
	if (UButtonSlot* ButtonSlot = Cast<UButtonSlot>(Button->AddChild(Text)))
	{
		ButtonSlot->SetHorizontalAlignment(HAlign_Center);
		ButtonSlot->SetVerticalAlignment(VAlign_Center);
		ButtonSlot->SetPadding(FMargin(36.0f, 11.0f));
	}
	if (UVerticalBoxSlot* BoxSlot = Cast<UVerticalBoxSlot>(Parent->AddChildToVerticalBox(Button)))
	{
		BoxSlot->SetHorizontalAlignment(HAlign_Center);
		BoxSlot->SetPadding(FMargin(0.0f, 8.0f));
	}
	if (OutLabel)
	{
		*OutLabel = Text;
	}
	return Button;
}

void UTaoistWorldMainMenuWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);

	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("MainMenuRoot"));
	WidgetTree->RootWidget = Root;

	UBorder* Backdrop = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("MenuBackdrop"));
	Backdrop->SetBrushColor(Ink);
	if (UCanvasPanelSlot* BackdropSlot = Cast<UCanvasPanelSlot>(Root->AddChildToCanvas(Backdrop)))
	{
		BackdropSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		BackdropSlot->SetOffsets(FMargin(0.0f));
	}

	UVerticalBox* Menu = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("MenuColumn"));
	Backdrop->SetContent(Menu);
	if (UBorderSlot* ContentSlot = Cast<UBorderSlot>(Menu->Slot))
	{
		ContentSlot->SetHorizontalAlignment(HAlign_Center);
		ContentSlot->SetVerticalAlignment(VAlign_Center);
	}

	AddText(Menu, TEXT("TAOISTWORLD"), 44, Gold, 0.0f);
	AddText(Menu, TEXT("M1 · 道观前院可走动灰盒"), 19, Ivory, 10.0f);
	AddText(Menu, TEXT("这是工程验证场景，不是完整游戏内容。"), 12, Muted, 6.0f);
	AddText(Menu, TEXT("WASD 移动  ·  鼠标环视  ·  空格跳跃  ·  E 交互"), 12, Muted, 26.0f);

	UButton* EnterButton = AddButton(Menu, TEXT("进入测试世界"));
	EnterButton->OnClicked.AddDynamic(this, &UTaoistWorldMainMenuWidget::HandleEnterWorld);

	UButton* QualityButton = AddButton(Menu, TEXT("画质"), &QualityText);
	QualityButton->OnClicked.AddDynamic(this, &UTaoistWorldMainMenuWidget::HandleCycleQuality);

	UButton* QuitButton = AddButton(Menu, TEXT("退出游戏"));
	QuitButton->OnClicked.AddDynamic(this, &UTaoistWorldMainMenuWidget::HandleQuit);

	AddText(Menu, TEXT("M1 验收目标：进入世界 → 由前院走到殿堂入口 → 查看导览牌提示"), 11, Muted, 24.0f);
	AddText(Menu, TEXT("空白地图与全部陈设均为灰盒；上香、道长对话与八字功能尚未实现。"), 11, Muted, 4.0f);

	if (UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		CurrentQuality = Settings->GetOverallScalabilityLevel();
		if (CurrentQuality < 0 || CurrentQuality > 3)
		{
			CurrentQuality = 1;
		}
	}
	RefreshQualityLabel();
}

FString UTaoistWorldMainMenuWidget::GetQualityLabelText() const
{
	const TCHAR* Names[] = {TEXT("低"), TEXT("中"), TEXT("高"), TEXT("极高")};
	const int32 Index = FMath::Clamp(CurrentQuality, 0, 3);
	return FString::Printf(TEXT("画质：%s  ·  点击切换"), Names[Index]);
}

void UTaoistWorldMainMenuWidget::RefreshQualityLabel()
{
	if (QualityText)
	{
		QualityText->SetText(FText::FromString(GetQualityLabelText()));
	}
}

void UTaoistWorldMainMenuWidget::HandleEnterWorld()
{
	if (ATaoistWorldPlayerController* PC = Cast<ATaoistWorldPlayerController>(GetOwningPlayer()))
	{
		PC->StartGameplayFromMenu();
	}
}

void UTaoistWorldMainMenuWidget::HandleCycleQuality()
{
	if (UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		CurrentQuality = (FMath::Clamp(CurrentQuality, 0, 3) + 1) % 4;
		Settings->SetOverallScalabilityLevel(CurrentQuality);
		Settings->ApplySettings(false);
		Settings->SaveSettings();
		RefreshQualityLabel();
		UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_QUALITY_CHANGED level=%d"), CurrentQuality);
	}
}

void UTaoistWorldMainMenuWidget::HandleQuit()
{
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M1_QUIT_REQUESTED"));
	FPlatformMisc::RequestExit(false);
}
