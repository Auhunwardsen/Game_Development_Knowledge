# Everyday movement

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `everyday-human-motion`.

## Mechanisms and design intent
Reach, carry, sit, stand, look, open, manipulate and social timing.

## Implementation approach
Resolve affordance, contact and support; sequence gaze, posture, wrist reach and grip; object ownership transition; replan on target movement.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Tested guidance (batch 0006)
- Plan the body first, then correct hands onto the object. In one study this raised hand contact from 61% to 100% of the time.
- No single number predicted how real a clip looked to 48 viewers. Combine several measures with a viewer check.
- Mood shows mostly in hip bob, head bob and arm reach; speed and sway belong to the person.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Target transform, approximate size/weight, affordance anchors, stance, hand occupancy, trajectory.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Seat approach and sit; lift imaginary object then return; test foot and hand anchors, support, object state, anatomical range and visual playback.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Carrying a heavy pack at a steady speed leaves step length alone and raises the time with both feet down from about 29 to 38%. One-handed loads add sideways sway (8 and 19 people).
- Aim each eye at the target separately; one shared direction looks past near objects.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Props, NPC, environments, physics. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Toy skeleton approximates anatomy; actual objects and grasp need separate collision tests.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
