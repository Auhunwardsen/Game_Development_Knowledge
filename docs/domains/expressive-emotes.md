# Expressive emotes

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `expressive-emotes`.

## Mechanisms and design intent
Attention, anticipation, natural asymmetry, timing, gesture beats, gaze, body and facial secondary motion.

## Implementation approach
Layer intent-conditioned posture/gaze/hand gestures with smooth weight transfer; preserve locomotion contacts; use blendshape curves and viseme timing where appropriate.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Data contract
Action affect label, style controls, gaze target, hand pose, facial channels, phase cues, additive mask.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Wave then nod, shrug then relax; verify distinct gesture, pose limits, no hand-body penetration, facial continuity and readability.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Cross-category links
NPC behavior, UI, audio, cinematics. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Visible expressions don't prove actual emotion; simplified rigs omit hands/face.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
