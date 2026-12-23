using UnrealBuildTool;
using System.IO;

public class FantisFactory : ModuleRules
{
	public FantisFactory(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		CppStandard = CppStandardVersion.Cpp20;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject",
			"Engine",
			"DeveloperSettings",
			"PhysicsCore",
			"InputCore",
			"AssetRegistry",
			"Projects",
			"SlateCore", "Slate", "UMG",
			"RenderCore",
			"NetCore",
			"GameplayTags",
			"Foliage",
			"Json", "JsonUtilities",
			"DummyHeaders",
			"FactoryGame",
			"SML",
			"AbstractInstance",
			"ChaosVehicles"
		});

		if (Target.Type != TargetRules.TargetType.Server)
		{
			PrivateDependencyModuleNames.AddRange(new string[] {
				"ApplicationCore",
				"ImageWrapper",
				"RHI",
				"MediaAssets",
				"LevelSequence",
				"MovieScene",
				"AkAudio",
				"Niagara"
			});
		}

		if (Target.Type == TargetRules.TargetType.Editor)
		{
			PublicDependencyModuleNames.AddRange(new string[] {
				"AnimGraph",
				"ImageCore"
			});
		}
	}
}
