#include "UI/FantisMainMenuVideoPatcher.h"

#include "Configuration/ConfigManager.h"
#include "Configuration/Properties/ConfigPropertyBool.h"
#include "Configuration/Properties/ConfigPropertySection.h"
#include "FFModConfiguration.h"
#include "FantisFactoryModule.h"
#include "UI/FantisMainMenuVideoCore.h"

#if !UE_SERVER
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/CriticalSection.h"
#include "HAL/Event.h"
#include "HAL/PlatformProcess.h"
#include "HAL/Runnable.h"
#include "HAL/RunnableThread.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"
#include "Modules/ModuleManager.h"
#include "RHI.h"
#include "RenderingThread.h"
#include "Styling/SlateBrush.h"
#include "TextureResource.h"
#include "Components/Image.h"
#include "UObject/GCObject.h"
#include "UObject/UObjectIterator.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SOverlay.h"
#endif

namespace
{
bool GMainMenuVideoEnabled = true;

#if !UE_SERVER

constexpr int32 kMainMenuVideoViewportZOrder = -100;
constexpr int32 kRingBufferSlots = 6;

struct FDecodedVideoFrame
{
	uint32 FrameIndex = UINT32_MAX;
	TSharedPtr<TArray<uint8>, ESPMode::ThreadSafe> BgraData;
};

class FMainMenuVideoDecoderWorker final : public FRunnable
{
public:
	FMainMenuVideoDecoderWorker(
		IImageWrapperModule* InImageWrapperModule,
		const FString& InFramesDir,
		uint32 InWidth,
		uint32 InHeight,
		uint32 InFrameCount)
		: ImageWrapperModule(InImageWrapperModule)
		, FramesDir(InFramesDir)
		, ExpectedWidth(InWidth)
		, ExpectedHeight(InHeight)
		, FrameCount(InFrameCount)
	{
		WakeEvent = FPlatformProcess::GetSynchEventFromPool(false);
		Ring.SetNum(kRingBufferSlots);
	}

	virtual ~FMainMenuVideoDecoderWorker() override
	{
		Shutdown();
		if (WakeEvent)
		{
			FPlatformProcess::ReturnSynchEventToPool(WakeEvent);
			WakeEvent = nullptr;
		}
	}

	void Start()
	{
		bStopRequested.Store(false);
		Thread = FRunnableThread::Create(this, TEXT("FFMainMenuVideoDecoder"), 0, TPri_BelowNormal);
	}

	void Shutdown()
	{
		bStopRequested.Store(true);
		if (WakeEvent)
		{
			WakeEvent->Trigger();
		}
		if (Thread)
		{
			Thread->WaitForCompletion();
			delete Thread;
			Thread = nullptr;
		}
	}

	void SetPaused(bool bInPaused)
	{
		bPaused.Store(bInPaused);
		if (!bInPaused && WakeEvent)
		{
			WakeEvent->Trigger();
		}
	}

	/** Tries to fetch the decoded BGRA buffer for TargetFrame, advancing decode ahead. */
	bool TryAcquireFrame(uint32 TargetFrame, TSharedPtr<TArray<uint8>, ESPMode::ThreadSafe>& OutData, uint32& OutActualFrame)
	{
		FScopeLock Lock(&RingMutex);
		int32 BestSlot = INDEX_NONE;
		for (int32 i = 0; i < Ring.Num(); ++i)
		{
			if (Ring[i].BgraData.IsValid() && Ring[i].FrameIndex == TargetFrame)
			{
				BestSlot = i;
				break;
			}
		}

		// If the exact frame isn't decoded yet, request the worker to jump near TargetFrame.
		if (BestSlot == INDEX_NONE)
		{
			const uint32 CurHead = NextDecodeFrame.Load();
			const uint32 ForwardDist = (TargetFrame + FrameCount - CurHead) % FrameCount;
			if (ForwardDist > static_cast<uint32>(kRingBufferSlots))
			{
				NextDecodeFrame.Store(TargetFrame);
			}
			if (WakeEvent)
			{
				WakeEvent->Trigger();
			}
			return false;
		}

		OutData = Ring[BestSlot].BgraData;
		OutActualFrame = Ring[BestSlot].FrameIndex;
		LastConsumedFrame.Store(TargetFrame);
		if (WakeEvent)
		{
			WakeEvent->Trigger();
		}
		return true;
	}

	virtual uint32 Run() override
	{
		TArray<uint8> CompressedBytes;
		TSharedPtr<IImageWrapper> Wrapper = ImageWrapperModule
			? ImageWrapperModule->CreateImageWrapper(EImageFormat::JPEG)
			: nullptr;
		if (!Wrapper.IsValid())
		{
			return 0;
		}

		const uint64 ExpectedByteSize = static_cast<uint64>(ExpectedWidth) * static_cast<uint64>(ExpectedHeight) * 4ull;
		uint32 ConsecutiveFailures = 0;

		while (!bStopRequested.Load())
		{
			if (bPaused.Load())
			{
				if (WakeEvent)
				{
					WakeEvent->Wait(100);
				}
				continue;
			}

			// Check if we already have kRingBufferSlots - 1 frames queued ahead of LastConsumedFrame.
			uint32 FrameToDecode = UINT32_MAX;
			{
				FScopeLock Lock(&RingMutex);
				const uint32 Consumed = LastConsumedFrame.Load();
				const uint32 Candidate = NextDecodeFrame.Load();
				const uint32 Ahead = (Candidate + FrameCount - Consumed) % FrameCount;
				bool bAlreadyInRing = false;
				for (const FDecodedVideoFrame& Slot : Ring)
				{
					if (Slot.BgraData.IsValid() && Slot.FrameIndex == Candidate)
					{
						bAlreadyInRing = true;
						break;
					}
				}
				if (!bAlreadyInRing && Ahead < static_cast<uint32>(kRingBufferSlots - 1))
				{
					FrameToDecode = Candidate;
					NextDecodeFrame.Store((Candidate + 1u) % FrameCount);
				}
			}

			if (FrameToDecode == UINT32_MAX)
			{
				if (WakeEvent)
				{
					WakeEvent->Wait(12);
				}
				continue;
			}

			const std::string FileNameUtf8 = FantisMainMenuVideoCore::FormatFrameFilename(FrameToDecode);
			const FString FilePath = FPaths::Combine(FramesDir, UTF8_TO_TCHAR(FileNameUtf8.c_str()));

			auto HandleDecodeFailure = [&]()
			{
				++ConsecutiveFailures;
				if (WakeEvent)
				{
					WakeEvent->Wait(ConsecutiveFailures > 10u ? 500u : 50u);
				}
			};

			CompressedBytes.Reset();
			if (!FFileHelper::LoadFileToArray(CompressedBytes, *FilePath) || CompressedBytes.Num() == 0)
			{
				HandleDecodeFailure();
				continue;
			}

			if (!Wrapper->SetCompressed(CompressedBytes.GetData(), CompressedBytes.Num()))
			{
				HandleDecodeFailure();
				continue;
			}
			if (static_cast<uint32>(Wrapper->GetWidth()) != ExpectedWidth
				|| static_cast<uint32>(Wrapper->GetHeight()) != ExpectedHeight)
			{
				HandleDecodeFailure();
				continue;
			}

			TSharedPtr<TArray<uint8>, ESPMode::ThreadSafe> RawBgra = MakeShared<TArray<uint8>, ESPMode::ThreadSafe>();
			if (!Wrapper->GetRaw(ERGBFormat::BGRA, 8, *RawBgra) || static_cast<uint64>(RawBgra->Num()) != ExpectedByteSize)
			{
				HandleDecodeFailure();
				continue;
			}

			ConsecutiveFailures = 0;
			{
				FScopeLock Lock(&RingMutex);
				const int32 SlotIdx = WriteCursor % kRingBufferSlots;
				WriteCursor = (WriteCursor + 1) % kRingBufferSlots;
				Ring[SlotIdx].FrameIndex = FrameToDecode;
				Ring[SlotIdx].BgraData = MoveTemp(RawBgra);
			}
		}

		return 0;
	}

	virtual void Stop() override
	{
		bStopRequested.Store(true);
		if (WakeEvent)
		{
			WakeEvent->Trigger();
		}
	}

private:
	IImageWrapperModule* ImageWrapperModule = nullptr;
	FString FramesDir;
	uint32 ExpectedWidth = 1920;
	uint32 ExpectedHeight = 1080;
	uint32 FrameCount = 0;

	FRunnableThread* Thread = nullptr;
	FEvent* WakeEvent = nullptr;
	TAtomic<bool> bStopRequested{ false };
	TAtomic<bool> bPaused{ false };
	TAtomic<uint32> NextDecodeFrame{ 1 };
	TAtomic<uint32> LastConsumedFrame{ 0 };

	FCriticalSection RingMutex;
	TArray<FDecodedVideoFrame> Ring;
	int32 WriteCursor = 0;
};

class FMainMenuVideoSession final : public FGCObject
{
public:
	virtual ~FMainMenuVideoSession() override
	{
		Stop();
	}

	virtual void AddReferencedObjects(FReferenceCollector& Collector) override
	{
		if (FrameTexture)
		{
			Collector.AddReferencedObject(FrameTexture);
		}
		if (LogoTexture)
		{
			Collector.AddReferencedObject(LogoTexture);
		}
	}

	virtual FString GetReferencerName() const override
	{
		return TEXT("FFantisMainMenuVideoSession");
	}

	bool IsActive() const
	{
		return bSessionActive;
	}

	bool StartForWorld(UWorld* World)
	{
		if (!IsValid(World) || !FApp::CanEverRender() || IsRunningDedicatedServer())
		{
			return false;
		}
		if (bSessionActive && ActiveWorld.Get() == World)
		{
			ApplyEnabledState(GMainMenuVideoEnabled);
			return true;
		}
		Stop();

		CachedFramesDir = ResolveMainMenuFramesDir();
		if (CachedFramesDir.IsEmpty())
		{
			UE_LOG(LogFantisFactory, Log, TEXT("[MainMenuVideo] MainMenuFrames directory not present; keeping 3D Main Menu."));
			return false;
		}

		ActiveWorld = World;
		bSessionActive = true;

		IImageWrapperModule& ImageWrapperModule = FModuleManager::LoadModuleChecked<IImageWrapperModule>(FName(TEXT("ImageWrapper")));

		// Always load & apply the optional FantisFactory Main Menu title logo independently of video playback.
		LoadMainMenuLogoTexture(ImageWrapperModule, CachedFramesDir);
		LogoPollAccumSec = 0.0;
		PatchMainMenuLogoWidgets();

		// Lightweight 4 Hz logo-only ticker when video is disabled; upgraded to per-frame ticker only while video plays.
		if (LogoTexture && !LogoTickerHandle.IsValid())
		{
			LogoTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
				FTickerDelegate::CreateRaw(this, &FMainMenuVideoSession::HandleLogoTick),
				0.25f);
		}

		if (GMainMenuVideoEnabled)
		{
			StartVideoPlayback();
		}
		else
		{
			UE_LOG(LogFantisFactory, Log, TEXT("[MainMenuVideo] Main Menu video disabled in Mod Options; skipping video allocation & decode thread (keeping logo)."));
		}
		return true;
	}

	bool StartVideoPlayback()
	{
		if (!bSessionActive || !ActiveWorld.IsValid() || CachedFramesDir.IsEmpty())
		{
			return false;
		}
		if (bVideoRunning)
		{
			return true;
		}

		FString MetaJsonText;
		const FString MetaPath = FPaths::Combine(CachedFramesDir, TEXT("meta.json"));
		if (!FFileHelper::LoadFileToString(MetaJsonText, *MetaPath))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[MainMenuVideo] Missing '%s'; keeping 3D Main Menu."), *MetaPath);
			return false;
		}

		FantisMainMenuVideoCore::FMainMenuVideoMeta ParsedMeta;
		const FTCHARToUTF8 MetaUtf8(*MetaJsonText);
		if (!FantisMainMenuVideoCore::ParseMainMenuVideoMeta(std::string_view(MetaUtf8.Get(), MetaUtf8.Length()), ParsedMeta))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[MainMenuVideo] Invalid meta.json at '%s'; keeping 3D Main Menu."), *MetaPath);
			return false;
		}

		IImageWrapperModule& ImageWrapperModule = FModuleManager::LoadModuleChecked<IImageWrapperModule>(FName(TEXT("ImageWrapper")));

		// Decode frame_0000.jpg synchronously once so the first rendered frame has zero black flash.
		const FString FirstFramePath = FPaths::Combine(
			CachedFramesDir,
			UTF8_TO_TCHAR(FantisMainMenuVideoCore::FormatFrameFilename(0).c_str()));
		TArray<uint8> FirstCompressed;
		TArray<uint8> FirstBgra;
		if (!FFileHelper::LoadFileToArray(FirstCompressed, *FirstFramePath) || FirstCompressed.Num() == 0)
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[MainMenuVideo] Missing first frame '%s'; keeping 3D Main Menu."), *FirstFramePath);
			return false;
		}
		TSharedPtr<IImageWrapper> FirstWrapper = ImageWrapperModule.CreateImageWrapper(EImageFormat::JPEG);
		if (!FirstWrapper.IsValid()
			|| !FirstWrapper->SetCompressed(FirstCompressed.GetData(), FirstCompressed.Num())
			|| static_cast<uint32>(FirstWrapper->GetWidth()) != ParsedMeta.Width
			|| static_cast<uint32>(FirstWrapper->GetHeight()) != ParsedMeta.Height
			|| !FirstWrapper->GetRaw(ERGBFormat::BGRA, 8, FirstBgra))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[MainMenuVideo] Failed to decode first frame '%s'."), *FirstFramePath);
			return false;
		}

		UTexture2D* Tex = UTexture2D::CreateTransient(
			static_cast<int32>(ParsedMeta.Width),
			static_cast<int32>(ParsedMeta.Height),
			PF_B8G8R8A8,
			NAME_None);
		if (!IsValid(Tex))
		{
			return false;
		}
		Tex->SRGB = true;
		Tex->NeverStream = true;
		Tex->LODGroup = TEXTUREGROUP_UI;
		Tex->Filter = TF_Bilinear;
		Tex->AddressX = TA_Clamp;
		Tex->AddressY = TA_Clamp;

		if (FTexturePlatformData* PlatformData = Tex->GetPlatformData())
		{
			if (PlatformData->Mips.Num() > 0)
			{
				void* MipData = PlatformData->Mips[0].BulkData.Lock(LOCK_READ_WRITE);
				if (MipData)
				{
					const int64 ExpectedBytes = static_cast<int64>(ParsedMeta.Width) * static_cast<int64>(ParsedMeta.Height) * 4ll;
					if (FirstBgra.Num() >= ExpectedBytes)
					{
						FMemory::Memcpy(MipData, FirstBgra.GetData(), ExpectedBytes);
					}
					PlatformData->Mips[0].BulkData.Unlock();
				}
			}
		}
		Tex->UpdateResource();

		FrameTexture = Tex;
		Meta = ParsedMeta;
		ElapsedSeconds = 0.0;
		LastUploadedFrame = 0;

		VideoBrush = MakeShared<FSlateBrush>();
		VideoBrush->SetResourceObject(FrameTexture);
		VideoBrush->ImageSize = FVector2D(static_cast<float>(Meta.Width), static_cast<float>(Meta.Height));
		VideoBrush->DrawAs = ESlateBrushDrawType::Image;
		VideoBrush->Tiling = ESlateBrushTileType::NoTile;

		SAssignNew(RootWidget, SOverlay)
			.Visibility(EVisibility::HitTestInvisible)
			+ SOverlay::Slot()
			.HAlign(HAlign_Fill)
			.VAlign(VAlign_Fill)
			[
				SNew(SScaleBox)
				.Stretch(EStretch::ScaleToFill)
				.StretchDirection(EStretchDirection::Both)
				[
					SNew(SImage)
					.Image(VideoBrush.Get())
				]
			];

		bWidgetMounted = false;
		TryMountViewportWidget();

		Worker = MakeUnique<FMainMenuVideoDecoderWorker>(
			&ImageWrapperModule,
			CachedFramesDir,
			Meta.Width,
			Meta.Height,
			Meta.FrameCount);
		Worker->SetPaused(false);
		Worker->Start();

		TickerHandle = FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateRaw(this, &FMainMenuVideoSession::HandleTick),
			0.0f);

		bVideoRunning = true;
		UE_LOG(
			LogFantisFactory,
			Log,
			TEXT("[MainMenuVideo] Started seamless Main Menu video (%ux%u @ %.1f fps, %u frames, dir='%s')."),
			Meta.Width,
			Meta.Height,
			Meta.Fps,
			Meta.FrameCount,
			*CachedFramesDir);
		return true;
	}

	void StopVideoPlayback()
	{
		if (TickerHandle.IsValid())
		{
			FTSTicker::GetCoreTicker().RemoveTicker(TickerHandle);
			TickerHandle.Reset();
		}

		if (Worker)
		{
			Worker->Shutdown();
			Worker.Reset();
		}

		if (bWidgetMounted && RootWidget.IsValid() && GEngine && GEngine->GameViewport)
		{
			GEngine->GameViewport->RemoveViewportWidgetContent(RootWidget.ToSharedRef());
		}
		bWidgetMounted = false;
		RootWidget.Reset();
		VideoBrush.Reset();

		if (FrameTexture)
		{
			// Ensure no pending RHIUpdateTexture2D render command references FrameTexture before unrooting.
			FlushRenderingCommands();
			FrameTexture = nullptr;
		}
		bVideoRunning = false;
	}

	void ApplyEnabledState(bool bEnabled)
	{
		if (!bSessionActive)
		{
			return;
		}
		if (bEnabled)
		{
			StartVideoPlayback();
		}
		else
		{
			StopVideoPlayback();
		}
	}

	void Stop()
	{
		StopVideoPlayback();

		if (LogoTickerHandle.IsValid())
		{
			FTSTicker::GetCoreTicker().RemoveTicker(LogoTickerHandle);
			LogoTickerHandle.Reset();
		}
		// Keep LogoTexture cached across Main Menu visits (rooted via AddReferencedObjects/KeepAssetAlive)
		// so returning to Main Menu reuses it safely without recreating a transient texture while Slate draws it.

		CachedFramesDir.Empty();
		ActiveWorld.Reset();
		bSessionActive = false;
	}

private:
	static FString ResolveMainMenuFramesDir()
	{
		for (const TCHAR* PluginName : { TEXT("FantisFactoryMedia"), TEXT("FantisFactory") })
		{
			if (const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(PluginName))
			{
				const FString Candidate = FPaths::ConvertRelativePathToFull(
					FPaths::Combine(Plugin->GetBaseDir(), TEXT("Movies/MainMenuFrames")));
				if (FPaths::DirectoryExists(Candidate))
				{
					return Candidate;
				}
			}
		}
		return FString();
	}

	void TryMountViewportWidget()
	{
		if (bWidgetMounted || !RootWidget.IsValid() || !GEngine || !GEngine->GameViewport)
		{
			return;
		}
		GEngine->GameViewport->AddViewportWidgetContent(RootWidget.ToSharedRef(), kMainMenuVideoViewportZOrder);
		bWidgetMounted = true;
		UE_LOG(LogFantisFactory, Log, TEXT("[MainMenuVideo] Mounted fullscreen Slate video widget at viewport ZOrder=%d."), kMainMenuVideoViewportZOrder);
	}

	bool HandleLogoTick(float /*DeltaTime*/)
	{
		if (!bSessionActive)
		{
			return false;
		}
		if (!ActiveWorld.IsValid())
		{
			Stop();
			return false;
		}
		if (LogoTexture)
		{
			PatchMainMenuLogoWidgets();
		}
		return true;
	}

	bool HandleTick(float DeltaTime)
	{
		if (!bSessionActive || !bVideoRunning)
		{
			return false;
		}

		UWorld* World = ActiveWorld.Get();
		if (!IsValid(World))
		{
			Stop();
			return false;
		}

		if (!bWidgetMounted)
		{
			TryMountViewportWidget();
		}

		if (!GMainMenuVideoEnabled || !FrameTexture || !Worker)
		{
			return false;
		}

		const double ClampedDt = FMath::Clamp(static_cast<double>(DeltaTime), 0.0, 0.1);
		ElapsedSeconds += ClampedDt;
		const uint32 TargetFrame = FantisMainMenuVideoCore::ComputeLoopedFrameIndex(
			ElapsedSeconds,
			Meta.Fps,
			Meta.FrameCount);

		if (TargetFrame == LastUploadedFrame)
		{
			return true;
		}

		TSharedPtr<TArray<uint8>, ESPMode::ThreadSafe> FrameBgra;
		uint32 ActualFrame = TargetFrame;
		if (!Worker->TryAcquireFrame(TargetFrame, FrameBgra, ActualFrame) || !FrameBgra.IsValid())
		{
			return true;
		}

		LastUploadedFrame = ActualFrame;
		UTexture2D* TexPtr = FrameTexture;
		const uint32 W = Meta.Width;
		const uint32 H = Meta.Height;

		ENQUEUE_RENDER_COMMAND(FFUpdateMainMenuVideoFrame)(
			[TexPtr, FrameBgra, W, H](FRHICommandListImmediate& RHICmdList)
			{
				if (!TexPtr || !FrameBgra.IsValid())
				{
					return;
				}
				FTextureResource* Res = TexPtr->GetResource();
				if (!Res)
				{
					return;
				}
				FRHITexture* RhiTex = Res->GetTexture2DRHI();
				if (!RhiTex)
				{
					return;
				}
				const FUpdateTextureRegion2D Region(0, 0, 0, 0, W, H);
				RHICmdList.UpdateTexture2D(RhiTex, 0, Region, W * 4u, FrameBgra->GetData());
			});

		return true;
	}

	void LoadMainMenuLogoTexture(IImageWrapperModule& ImageWrapperModule, const FString& FramesDir)
	{
		if (IsValid(LogoTexture))
		{
			return;
		}
		const FString LogoPath = FPaths::Combine(FramesDir, TEXT("logo_fantisfactory.png"));
		TArray<uint8> PngBytes;
		if (!FFileHelper::LoadFileToArray(PngBytes, *LogoPath) || PngBytes.Num() == 0)
		{
			return;
		}
		TSharedPtr<IImageWrapper> Wrapper = ImageWrapperModule.CreateImageWrapper(EImageFormat::PNG);
		TArray<uint8> Bgra;
		if (!Wrapper.IsValid()
			|| !Wrapper->SetCompressed(PngBytes.GetData(), PngBytes.Num())
			|| !Wrapper->GetRaw(ERGBFormat::BGRA, 8, Bgra))
		{
			UE_LOG(LogFantisFactory, Warning, TEXT("[MainMenuVideo] Failed to decode Main Menu logo PNG '%s'."), *LogoPath);
			return;
		}
		const int32 W = Wrapper->GetWidth();
		const int32 H = Wrapper->GetHeight();
		if (W <= 0 || H <= 0 || Bgra.Num() < W * H * 4)
		{
			return;
		}
		UTexture2D* Tex = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8, NAME_None);
		if (!IsValid(Tex))
		{
			return;
		}
		Tex->SRGB = true;
		Tex->NeverStream = true;
		Tex->LODGroup = TEXTUREGROUP_UI;
		Tex->Filter = TF_Bilinear;
		Tex->AddressX = TA_Clamp;
		Tex->AddressY = TA_Clamp;
		if (FTexturePlatformData* PlatformData = Tex->GetPlatformData())
		{
			if (PlatformData->Mips.Num() > 0)
			{
				if (void* MipData = PlatformData->Mips[0].BulkData.Lock(LOCK_READ_WRITE))
				{
					FMemory::Memcpy(MipData, Bgra.GetData(), static_cast<int64>(W) * static_cast<int64>(H) * 4ll);
					PlatformData->Mips[0].BulkData.Unlock();
				}
			}
		}
		Tex->UpdateResource();
		FFantisFactoryModule::KeepAssetAlive(Tex);
		LogoTexture = Tex;
		UE_LOG(LogFantisFactory, Log, TEXT("[MainMenuVideo] Loaded FantisFactory Main Menu title logo (%dx%d) from '%s'."), W, H, *LogoPath);
	}

	void PatchMainMenuLogoWidgets()
	{
		if (!IsValid(LogoTexture))
		{
			return;
		}
		for (TObjectIterator<UImage> It; It; ++It)
		{
			UImage* Img = *It;
			if (!IsValid(Img) || Img->HasAnyFlags(RF_ClassDefaultObject | RF_ArchetypeObject) || Img->IsTemplate())
			{
				continue;
			}
			const FSlateBrush& CurBrush = Img->GetBrush();
			if (CurBrush.GetResourceObject() == LogoTexture)
			{
				continue;
			}
			const FString WidgetName = Img->GetName();
			const UObject* ResObj = CurBrush.GetResourceObject();
			const FString ResName = IsValid(ResObj) ? ResObj->GetName() : FString();
			if (WidgetName.Equals(TEXT("SatisfactoryLogo"), ESearchCase::IgnoreCase)
				|| ResName.Equals(TEXT("TXUI_SatisfactoryLogo"), ESearchCase::IgnoreCase))
			{
				FSlateBrush NewBrush = CurBrush;
				NewBrush.SetResourceObject(LogoTexture);
				NewBrush.ImageSize = FVector2D(512.0f, 128.0f);
				NewBrush.DrawAs = ESlateBrushDrawType::Image;
				Img->SetBrush(NewBrush);
				UE_LOG(
					LogFantisFactory,
					Log,
					TEXT("[MainMenuVideo] Replaced '%s' (%s) with FantisFactory Main Menu title logo."),
					*WidgetName,
					*ResName);
			}
		}
	}

	TObjectPtr<UTexture2D> FrameTexture = nullptr;
	TObjectPtr<UTexture2D> LogoTexture = nullptr;
	FString CachedFramesDir;
	double LogoPollAccumSec = 0.0;
	FantisMainMenuVideoCore::FMainMenuVideoMeta Meta;
	TWeakObjectPtr<UWorld> ActiveWorld;
	TSharedPtr<FSlateBrush> VideoBrush;
	TSharedPtr<SOverlay> RootWidget;
	TUniquePtr<FMainMenuVideoDecoderWorker> Worker;
	FTSTicker::FDelegateHandle TickerHandle;
	FTSTicker::FDelegateHandle LogoTickerHandle;
	double ElapsedSeconds = 0.0;
	uint32 LastUploadedFrame = UINT32_MAX;
	bool bWidgetMounted = false;
	bool bVideoRunning = false;
	bool bSessionActive = false;
};

TUniquePtr<FMainMenuVideoSession> GMainMenuVideoSession;
FDelegateHandle GMainMenuVideoPostWorldInitHandle;
FDelegateHandle GMainMenuVideoWorldCleanupHandle;

bool IsMainMenuVideoWorld(const UWorld* World)
{
	if (!IsValid(World))
	{
		return false;
	}
	if (World->WorldType != EWorldType::Game && World->WorldType != EWorldType::PIE)
	{
		return false;
	}
	const FString MapName = World->GetMapName();
	const FTCHARToUTF8 Utf8(*MapName);
	return FantisMainMenuVideoCore::IsMainMenuMapName(std::string_view(Utf8.Get(), Utf8.Length()));
}

void HandleMainMenuVideoPostWorldInit(UWorld* World, const UWorld::InitializationValues /*IVS*/)
{
	if (!IsValid(World) || IsRunningDedicatedServer() || !FApp::CanEverRender())
	{
		return;
	}

	if (IsMainMenuVideoWorld(World))
	{
		if (UGameInstance* GI = World->GetGameInstance())
		{
			FFantisMainMenuVideoPatcher::SyncConfigFromManager(GI->GetSubsystem<UConfigManager>());
		}
		if (!GMainMenuVideoSession)
		{
			GMainMenuVideoSession = MakeUnique<FMainMenuVideoSession>();
		}
		GMainMenuVideoSession->StartForWorld(World);
	}
	else if (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE)
	{
		if (GMainMenuVideoSession && GMainMenuVideoSession->IsActive())
		{
			UE_LOG(LogFantisFactory, Log, TEXT("[MainMenuVideo] Entering playable world '%s'; stopping Main Menu video streamer."), *World->GetMapName());
			GMainMenuVideoSession->Stop();
		}
	}
}

void HandleMainMenuVideoWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
{
	if (GMainMenuVideoSession && GMainMenuVideoSession->IsActive() && IsMainMenuVideoWorld(World))
	{
		UE_LOG(LogFantisFactory, Log, TEXT("[MainMenuVideo] Cleaning up Main Menu world '%s'; releasing video streamer."), *GetNameSafe(World));
		GMainMenuVideoSession->Stop();
	}
}

#endif // !UE_SERVER
} // namespace

void FFantisMainMenuVideoPatcher::InstallRuntimeHooks()
{
#if !UE_SERVER
	constexpr bool bIsEditorBuild = (WITH_EDITOR != 0);
	if (bIsEditorBuild || GIsEditor || IsRunningCommandlet() || IsRunningDedicatedServer())
	{
		return;
	}
	if (!GMainMenuVideoPostWorldInitHandle.IsValid())
	{
		GMainMenuVideoPostWorldInitHandle = FWorldDelegates::OnPostWorldInitialization.AddStatic(&HandleMainMenuVideoPostWorldInit);
	}
	if (!GMainMenuVideoWorldCleanupHandle.IsValid())
	{
		GMainMenuVideoWorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&HandleMainMenuVideoWorldCleanup);
	}
#endif
}

void FFantisMainMenuVideoPatcher::UninstallRuntimeHooks()
{
#if !UE_SERVER
	if (GMainMenuVideoPostWorldInitHandle.IsValid())
	{
		FWorldDelegates::OnPostWorldInitialization.Remove(GMainMenuVideoPostWorldInitHandle);
		GMainMenuVideoPostWorldInitHandle.Reset();
	}
	if (GMainMenuVideoWorldCleanupHandle.IsValid())
	{
		FWorldDelegates::OnWorldCleanup.Remove(GMainMenuVideoWorldCleanupHandle);
		GMainMenuVideoWorldCleanupHandle.Reset();
	}
	if (GMainMenuVideoSession)
	{
		GMainMenuVideoSession->Stop();
		GMainMenuVideoSession.Reset();
	}
#endif
}

bool FFantisMainMenuVideoPatcher::IsMainMenuVideoEnabled()
{
	return GMainMenuVideoEnabled;
}

void FFantisMainMenuVideoPatcher::SetMainMenuVideoEnabled(bool bEnabled)
{
	GMainMenuVideoEnabled = bEnabled;
#if !UE_SERVER
	if (GMainMenuVideoSession && GMainMenuVideoSession->IsActive())
	{
		GMainMenuVideoSession->ApplyEnabledState(bEnabled);
	}
#endif
}

void FFantisMainMenuVideoPatcher::SyncConfigFromManager(const UConfigManager* ConfigManager)
{
	if (!IsValid(ConfigManager))
	{
		return;
	}
	const FConfigId ConfigId{ TEXT("FantisFactory"), TEXT("") };
	UConfigPropertySection* RootSection = ConfigManager->GetConfigurationRootSection(ConfigId);
	if (!IsValid(RootSection))
	{
		return;
	}
	bool bEnabled = true;
	if (const TObjectPtr<UConfigProperty>* FoundProp = RootSection->SectionProperties.Find(UFFModConfiguration::kEnableCustomMainMenuVideoKey))
	{
		if (const UConfigPropertyBool* BoolProp = Cast<UConfigPropertyBool>(FoundProp->Get()))
		{
			bEnabled = BoolProp->Value;
		}
	}
	SetMainMenuVideoEnabled(bEnabled);
}
