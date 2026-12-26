# World simulation and persistence

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `world-simulation-persistence`.

## Mechanisms and design intent
Time, weather, ecosystems, persistent objects, unload/reload, state migration and event scheduling.

## Implementation approach
Separate deterministic time/tick from rendering; event queues and bounded AI; version save schema, atomic snapshots and migrations; restore ownership and progression.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- JSON turned integers into floats and corrupted a 64-bit ID. Store large IDs as strings or use a binary format.
- Write to a temporary file, keep the previous save, store a checksum, and test recovery from a truncated file.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Data contract
World state, clock/seed, layer IDs, persistent object keys, event queue, weather mix and schema version.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Rain starts in original station, changes surface/VFX/audio, save and restore with NPC state; verify consistency after streaming/reconnect.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Save only what differs from the original level, so later level fixes still appear.
- Derive day and night from one server clock. Clients counting their own frames drift apart.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Weather, materials, audio, vehicles, networking, narrative. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Environment simulation is game abstraction; weather/physics realism only with domain evidence.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
