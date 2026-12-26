# Unreal automation lab

**Never built or run here.** No Unreal install was available. Treat the C++, the target files and these steps as a draft.

Two tests: `GdkLab.Pass` (engine cube is 100 cm) and `GdkLab.MustFail` (fails on purpose). A good setup passes the first and rejects the second.

Target: Unreal Engine 5.9. Needs that install, Visual Studio 2022 17.14 or newer on Windows, and `UE_ROOT` set to the folder that holds `Engine/`.

## Linux
```bash
export UE_ROOT=/opt/UnrealEngine
P="$PWD/GdkLab.uproject"
"$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" GdkLabEditor Linux Development -Project="$P"
OUT=$(mktemp -d)
"$UE_ROOT/Engine/Binaries/Linux/UnrealEditor-Cmd" "$P" -NullRHI -nosplash -unattended -nop4 \
  -ReportExportPath="$OUT" -ExecCmds="Automation RunTests GdkLab.Pass; Quit"
cat "$OUT/index.json"
```

## Windows (PowerShell)
```powershell
$env:UE_ROOT = "C:\Program Files\Epic Games\UE_5.9"
$P = "$PWD\GdkLab.uproject"
& "$env:UE_ROOT\Engine\Build\BatchFiles\Build.bat" GdkLabEditor Win64 Development "-Project=$P"
$OUT = Join-Path $env:TEMP ([guid]::NewGuid()); New-Item -ItemType Directory $OUT | Out-Null
& "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $P -NullRHI -nosplash -unattended -nop4 "-ReportExportPath=$OUT" '-ExecCmds=Automation RunTests GdkLab.Pass; Quit'
Get-Content "$OUT\index.json"
```

## Reading the result
Use a new empty report folder every run. Ignore the exit code. Pass needs `failed`, `notRun` and `inProcess` all 0 and at least 1 test counted in `succeeded` or `succeededWithWarnings`. A missing or unreadable `index.json` is a fail. The file can start with a UTF-8 byte order mark.

The grader does this itself: set `UE_ROOT` (and `UE_PROJECT` if this folder is elsewhere), then run `python3 exams/run.py --tier b`.
