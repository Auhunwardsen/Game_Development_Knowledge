# Creatures and character rigs

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `creatures-character-rigs`.

## Mechanisms and design intent
Original morphology, skeletal hierarchy, skin weights, scale, DOFs, gait and contact.

## Implementation approach
Define canonical skeleton, rest transforms and limits; bind mesh weights, retarget by joint mapping; evaluate FK/IK and procedural gait on terrain.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Gate every skinned mesh: at most 4 influences, weights sum to 1, no unweighted vertices, closed mesh, applied scale, loop seam under 2 mm.
- Blender to Unreal can add a root bone at scale 100. One community report fixed it by converting the FBX to centimeters and naming the armature `Armature`. Check bone count and scale after import.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Blending bone matrices thins a twisted limb. Spread twist over helper bones or blend rotations.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Rig map, bones, offsets, bind matrices, skin weights, morphs, contact labels, collision proxy.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original quadruped rig and walk; check bone length, weights sum, broken joints, foot contact, performance and retarget.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- In Unreal, IK solvers run in list order: limbs last, and every goal must be connected to a solver (documentation, not tested here).
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Animation, NPC, physics, VFX. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
No protected character likeness or specific proprietary model reproduction; morphology estimates are guidance until tested.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
