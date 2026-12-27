# Tools, builds and QA
Reproducible builds, version control, asset validation, tests, crash data and release. Primary category: `tooling-build-qa`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "quality assurance"` and `--brief "build"`

## Rules and budgets
- Two builds of one commit should give identical hashes; make it a release check. [S] The lab's glTF export gave the same bytes twice. [T] ([report](../../lab/report_tools.json))
- Run gameplay checks headless on every change with `lab/run_lab.sh`; 0 new failures. [T] (0003)
- Compare sorted geometry, not file hashes: Blender wrote 1 beveled model with the same triangles in another order. [T] ([0006](../../training/suite/batches/0006/README.md))
- Rebuild from content hashes, not dates, and put a checksum in every save. [T] (0006)
- Reject unapplied scale, open meshes and missing UVs before export with [`lab/tool_checks.py`](../../lab/tool_checks.py). [T] (0006)
- Git LFS: `git lfs migrate` rewrites history, so track patterns in `.gitattributes` (`*.psd`, `*.fbx`, `*.glb`, `*.png`, `*.wav`, `*.uasset`, `*.umap`) before the first binary; in CI run `git lfs fsck --pointers`. [D] ([LFS FAQ](https://raw.githubusercontent.com/git-lfs/git-lfs/main/docs/man/git-lfs-faq.adoc)) Lock unmergeable files. [S]
- Soak a build for at least 4 hours of bot play; memory after loop 10 within 5% of loop 2. [S]
- Crash reports carry build ID, symbols, OS, GPU and last 50 log lines; no personal data, ask consent. [S]
- Pin exact engine, tool and dependency versions (1 lock file). [S]
- Check the finished package: names, contents list, leftovers, every language, credits and private paths. [T] ([0009](../../training/suite/batches/0009/README.md))
- Test from a fresh clone. Files you forgot to add still work on your own machine. [T] ([0009](../../training/suite/batches/0009/README.md))
- Link build targets by name; a raw linker flag failed from an empty folder. [T] ([0009](../../training/suite/batches/0009/README.md))
- `godot --headless --import` returned 0 with a broken `.glb`; load each scene and fail on null. [T] ([0012](../../training/suite/batches/0012/README.md))
- Zero glTF validator errors only means a well-formed file: it passed models that were inside out or in centimeters. [T] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
| Engine | Build and repo notes |
|---|---|
| Godot | `--headless` with `--export-release` or `-s script.gd`; commit `.import` and `.uid` files, ignore `.godot/`; engine extensions build with SCons [S] |
| Unreal | BuildCookRun for CI; ignore `Intermediate/`, `Saved/`, `DerivedDataCache/`; assets are binary, so lock them [S] |
| Unity | `-batchmode` builds; commit `.meta` files, ignore `Library/` [S] |
| Native C++ | CMake with presets or SCons; keep debug symbols for every shipped build [S] |

Profilers: [Tracy](https://raw.githubusercontent.com/wolfpld/tracy/HEAD/README.md), [Perfetto](https://perfetto.dev/docs/), [RenderDoc](https://renderdoc.org/docs/getting_started/quick_start.html) [D]; Superluminal on Windows [S]. Capture only your own programs.

For CPU parity in Unity, Burst `FloatMode.Deterministic` targets equal results on 64-bit platforms and covers only Burst-compiled code; default is Strict. [D] ([Burst](https://docs.unity3d.com/Packages/com.unity.burst@1.8/manual/compilation-burstcompile.html)) Before porting a loop to Jobs, Burst or ECS, assert the same outputs as the old code on recorded inputs. [S]

## Common failures
- Works on one machine -> unpinned tool or ignored file -> clean-clone build in CI.
- Repository balloons -> binaries committed before LFS tracking -> migrate, then enforce in CI.
- Crash stack unreadable -> symbols not kept -> archive per build ID.
- Flaky test -> real time or random order -> fixed step, fixed seed.
- Missing assets only in export -> path loaded by string -> run the exported build.

## Checks
All Tier A exams (`python3 exams/run.py`), Tier B with `--tier b` (SKIPPED when a tool is missing, never PASS), `runtime/effects_clean_up` for leaks. Lab: [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`.

- **[T]** Watch live numbers against the usual value for that hour, not a fixed limit, which fails at night.
- **[D]** Unreal patches need the [named release version](https://dev.epicgames.com/documentation/unreal-engine/using-the-project-launcher-in-unreal-engine) of the shipped build, so create and keep it.
- Decide rebuilds from file content, not dates: restored files keep old dates. [T, simulated] ([0015](../../training/suite/batches/0015/README.md))
- Uneven screen recordings: convert by time stamps (`-vf fps=60`) before cutting. Spreading frames evenly moved picture and sound 0.4 to 0.9 s apart. [T] ([0015](../../training/suite/batches/0015/README.md))
- Record in MKV or hybrid MP4: after a killed recording plain MP4 kept nothing, the others all but the last 1 to 4 s. Remux for editing, never encode again. [T] ([0016](../../training/suite/batches/0016/README.md))
- Play logs: nothing before a yes, whole sessions instead of drawn events, minors off by default (`exams/run.py --file event_log FILE BRIEF.json`). [T] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). All areas depend on build IDs and test reports. Related: [performance](performance-streaming-lod.md), [persistence](world-simulation-persistence.md).

## Limits
No soak test, crash service, console build or Unreal or Unity pipeline was run here. Do not imply CI or an engine test ran when only local checks did.
