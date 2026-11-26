using UnrealBuildTool;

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
			"SlateCore", "Slate", "UMG",
			"RenderCore",
			"NetCore",
			"GameplayTags",
			"Foliage",
			"Json", "JsonUtilities",
			"DummyHeaders",
			"FactoryGame",
			"SML",
			"AbstractInstance"
		});

		if (Target.Type == TargetRules.TargetType.Editor)
		{
			PublicDependencyModuleNames.Add("AnimGraph");
		}
	}
}
