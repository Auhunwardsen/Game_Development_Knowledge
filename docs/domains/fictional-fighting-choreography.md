# Fictional fighting choreography

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `fictional-fighting-choreography`.

## Mechanisms and design intent
Stage performance, readable intent, anticipation, contact-free choreography and recovery; distinguish character pose from real-world fighting technique.

## Implementation approach
Create original phase sequences and partner timing, check safe virtual separation; use event markers for fictional feedback and transition back to locomotion.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Data contract
Character rig, action phase, virtual target zone, inter-character transforms, contact proxy, interruption/recovery.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Noncontact theatrical duel or dance-like exchange; test timing, interpenetration, posed silhouette, interruption and loop reset.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Cross-category links
Human movement, camera, fictional equipment, VFX. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
No real-world attack or training instructions; game-only visual choreography.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
