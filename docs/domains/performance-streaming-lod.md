# Optimization and streaming

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `performance-streaming-lod`.

## Mechanisms and design intent
CPU/GPU/memory/bandwidth budgets, frame pacing, asset LOD, visibility, pooling, streaming and profiling.

## Implementation approach
Measure representative baseline, isolate bottlenecks, choose LOD/culling/caching, async loading and object pools; regression test changes.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Budget the slowest 5% of frames. In a university study the 95% frame-rate floor predicted player experience best.
- Typed GDScript loops ran about 2.3 times faster than untyped ones. At 1,600 active boxes Jolt used roughly a third to 40% of Godot Physics time in this lab.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Load ahead by speed times load time plus a margin. A fixed distance left gaps in about two thirds of drill cases.
- Drop detail at a farther distance than you restore it, so models do not flicker.
- In Unreal, use Nanite for dense, repeated scenery, not for see-through materials or morph targets (documentation, not tested here).
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Hardware/renderer config, workload, frame time distributions, allocations, network bytes, LOD/stream cells.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original populated outpost scene; compare profiling before/after, no missing collisions or interaction state, measure frame-time tails.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Load every mesh, material and effect with the level; what is first seen in play can cause a hitch (Godot documentation).
- Size memory from the worst scene plus headroom, not the average.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Environments, VFX, NPC, multiplayer, tooling. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
No fixed FPS promise without hardware and measured scene evidence.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
