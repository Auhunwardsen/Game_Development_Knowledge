// NEVER COMPILED OR RUN HERE: no Unreal install was available.
#include "Misc/AutomationTest.h"
#include "Modules/ModuleManager.h"
#include "Engine/StaticMesh.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, GdkLab, "GdkLab");

#if WITH_DEV_AUTOMATION_TESTS
// The engine's own cube is 100 cm on a side, so this checks the unit is centimeters.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGdkCubeSizeTest, "GdkLab.Pass.CubeIsOneHundredCentimeters",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FGdkCubeSizeTest::RunTest(const FString& Parameters)
{
	const UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!TestNotNull(TEXT("engine cube loads"), Cube)) { return false; }
	TestEqual(TEXT("cube width in cm"), static_cast<float>(Cube->GetBoundingBox().GetSize().X), 100.0f, 0.1f);
	return true;
}

// Fails on purpose: proves that a failing run is reported and rejected.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGdkMustFailTest, "GdkLab.MustFail.OneIsNotTwo",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FGdkMustFailTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("planted failure"), 1, 2);
	return true;
}
#endif
