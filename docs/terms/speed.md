# Speed terms
How to read the columns: [README](README.md). Source: [PSO precaching](https://dev.epicgames.com/documentation/en-us/unreal-engine/pso-precaching-for-unreal-engine). Budgets: [optimization guide](../domains/performance-streaming-lod.md).

Measure first. Change one thing. Measure again in the packaged build.

| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Frame Budget | 16.7 ms at 60 fps for everything, 33.3 ms at 30. Give each part its share | Average is fine, the worst frames are not. Check: slowest 1% | no |
| GPU Profiling | Tells which pass is slow | Cutting triangles when fog is the cost. Check: lower the resolution; if it gets faster, pixels are the cost | engine |
| Draw Call Batching; Bindless Rendering | Fewer changes between draws. Bindless lets one draw reach any texture | Thirty materials on one character. Check: count materials per thing | no |
| Overdraw Reduction | The same pixel painted many times by smoke, leaves and glass | An effect that fills the screen up close. Check: overdraw view at the closest camera | no |
| Shader Caching; PSO Precaching | Builds graphics state before it is needed. On by default in 5.9, but not for everything; `stat PSOPrecache` shows misses [D] | First fireball freezes the game, never again on that PC. Check: run with `-clearPSODriverCache` | engine |
| Memory Streaming | Loads and frees by distance | Memory climbs on each retry. Check: retry 20 times | engine |
| Async Compute; Render Graph; Variable Rate Shading | Work side by side; an order the engine plans; less work in blurred or dark areas | Blocky shading on faces. Check: picture difference on and off | engine |
