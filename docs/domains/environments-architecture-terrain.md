# Environment systems

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `environments-architecture-terrain`.

## Mechanisms and design intent
Terrain topology, modular architecture, occlusion, traversal, collision, navigation, environmental storytelling and streaming.

## Implementation approach
Design consistent grid/scale; combine terrain heightfield and meshes, collision proxies, semantic layers, navigation and streaming cells; use LOD.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Tested guidance (batch 0006)
- For Lumen, keep walls at least 10 cm thick and make walls, floors and ceilings separate meshes (Unreal documentation, not tested here).
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Mesh/heightfield, bounds, material IDs, collision layers, door/interaction anchors, nav and cell IDs.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original modular research outpost in valley; verify seam continuity, collision/navigation, visual readability, lighting and streaming.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Ground color maps must share one size and format, and so must normal maps, when a terrain stores them as arrays (Terrain3D documentation).
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Level design, vehicles, NPC, lighting, weather. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
No recreation of proprietary level layouts; measure actual engine import/performance.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
