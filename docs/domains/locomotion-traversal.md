# Locomotion and traversal

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `locomotion-traversal`.

## Mechanisms and design intent
Walk, run, stop, change direction, stairs, slopes and climb/crawl with appropriately scheduled support.

## Implementation approach
Trajectory prediction, motion matching or procedural gait phase; plant feet, solve root and IK, adjust stride, alternate stable supports; compute root and foot slip.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Naive velocity-then-move jumps lose height at low tick rates (1.19 m at 30 Hz against 1.28 m exact). Move with the average of old and new velocity to stay within 1 mm of each other.
- Test planted-foot drift after import: play the clip, add authored speed x time, and require under 1 cm.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Data contract
Requested speed, desired route, surface normal, phase, stride length, support anchors, collision capsule, rig dimensions.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Shift weight, step and stop on uneven virtual terrain; compare step length, slip, path error, joint limits, loop continuity, retargeted playback.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Set the hips from the lower foot on stairs. Climbing one 15 cm step at a time bends the hip about 30 and the knee 41 degrees; two at a time about 51 and 52 (20 young men, going up only).
- Scale hip travel by hip height when a clip moves to another body, or planted feet slide.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Vehicle boarding, navigation, terrain, physics. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Planar prototypes are not full multi-contact motion; require separate gait and terrain tests.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
