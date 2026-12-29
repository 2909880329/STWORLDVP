#include "TaoistWorldGameInstance.h"

#include "Containers/Ticker.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

void UTaoistWorldGameInstance::Init()
{
	Super::Init();

	if (FParse::Param(FCommandLine::Get(), TEXT("M0SmokeExit")))
	{
		UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M0_SMOKE_STARTED"));
		FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateUObject(this, &UTaoistWorldGameInstance::RequestSmokeExit),
			0.5f
		);
	}
}

bool UTaoistWorldGameInstance::RequestSmokeExit(float DeltaSeconds)
{
	UE_LOG(LogTemp, Display, TEXT("TAOISTWORLD_M0_SMOKE_EXIT_REQUEST"));
	FPlatformMisc::RequestExit(false);
	return false;
}
