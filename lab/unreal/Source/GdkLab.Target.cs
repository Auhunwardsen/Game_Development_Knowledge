// Never compiled here.
using UnrealBuildTool;
public class GdkLabTarget : TargetRules
{
	public GdkLabTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("GdkLab");
	}
}
