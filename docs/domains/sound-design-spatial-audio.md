# Sound and spatial audio

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `sound-design-spatial-audio`.

## Mechanisms and design intent
Event effects, footsteps, environmental layers, distance attenuation, occlusion, voice and original adaptive music.

## Implementation approach
Route sound event IDs through mixer buses; apply location/attenuation and listener transform; use pools and priority, dynamic range and accessible captions; original music through permitted sound workflow.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Pick footstep variations so none repeats back to back, cap voices, and check oversampled peaks, not only sample peaks.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Fold the reverb tail that runs past the loop end back onto the start.
- Soften the jumps in synthesized saw and square waves; plain ones fold high tones back as sour low ones.
- Give music, voice, effects, ambience and chat separate volume sliders, plus mono.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Audio event, licensed source, position, attenuation, bus, max concurrency, loop metadata, subtitle.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original ambient machine and footsteps; test repeated events, location, clipping, mixing, mute/caption and playback.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- For rhythm, add the time since the last audio mix and subtract the output delay from the reported position.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Animation, environment, UI, VFX, network. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
No copyrighted music reproduction; no audio claim without rendered and reviewed asset.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
