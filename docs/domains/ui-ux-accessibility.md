# UI, UX, accessibility

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `ui-ux-accessibility`.

## Mechanisms and design intent
Navigation, input alternatives, information hierarchy, captions, readable feedback, reduced motion and scalable layouts.

## Implementation approach
Use state-derived UI, focus order, remapping, contrast and screen size tests; user agency for visual/sound intensity; report error clearly.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Automatic controller focus missed 1 of 15 buttons in a simple menu. Test reachability and set neighbors explicitly.
- Text grew 1.8 times in a pseudo-translation. Use flexible containers.
- Contrast: 4.5:1 standard text, 3:1 large text, 7:1 high contrast mode. Remapping, subtitles and text size are the most used options in a study of 230 disabled players.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Subtitles: at most two lines of about 40 characters, speaker named at each change, size up to 200%.
- Effects: at most about 3 flashes a second or 20% of the screen, counting brightness swings of 10% or more. Shake, blur and head bob each need a slider that reaches zero.
- In Godot, focus moved from an open dialog to all 6 buttons behind it. Turning off recursive focus on the background fixed it.
- Let players change difficulty at any time without losing progress.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Action bindings, accessible labels, focus map, UI state, scale/contrast settings, feedback events.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original inventory interface using mouse, keyboard and controller; test focus, remapping, layout, screen-reader semantics where available.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Add a view that prints what the screen reader would say (Ren’Py documentation).
- Fake translations 30% longer cover most languages.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Gameplay, audio, networking, narrative. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Do not copy exact proprietary interfaces; accessibility compliance requires actual audit.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
