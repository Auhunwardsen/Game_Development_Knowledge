// Never compiled here.
using UnrealBuildTool;
public class GdkLabEditorTarget : TargetRules
{
	public GdkLabEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("GdkLab");
	}
}
