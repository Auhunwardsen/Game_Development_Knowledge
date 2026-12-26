# Lighting, camera, cinematics

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `lighting-camera-cinematics`.

## Mechanisms and design intent
Light readability, exposure, camera framing, obstacle avoidance, cuts and player control.

## Implementation approach
Use scene light hierarchy and camera state machine, damping/time-based interpolation, collision query, cutscene ownership and skip/recover path.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Use a swept-shape camera arm with a margin so the camera pulls in before a wall, and test both blocked and clear lengths.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Data contract
Transform, lens, target, lighting layer, exposure, camera collision, sequence timing, accessibility flags.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original station approach cinematic then player camera; test obstruction, no abrupt discontinuities, skip and return, reduced motion.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Smooth a camera with 1 - exp(-speed * time). A fixed blend per frame changes with frame rate.
- Keep both cameras on one side of the action so people keep their screen direction.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Environments, animation, narrative, VFX. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
No specific existing film/game shot recreation; performance differs per render path.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
