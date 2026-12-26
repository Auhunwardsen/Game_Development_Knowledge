# Vehicle simulation

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `vehicles`.

## Mechanisms and design intent
Arcade or physical control, wheel/surface contact, damping, inertia, steering, water or air game abstractions, entry/exit.

## Implementation approach
Fixed timestep game vehicle simulation; separate driver input, body dynamics, suspension and presentation; clamp constraints and interpolate presentation.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Verified guidance (batch 0002)
- Author suspension as frequency and damping ratio, then derive stiffness k = m (2 pi f)^2 and damping c = 2 z m (2 pi f) from the sprung mass at each wheel.
- Check the step limit in [physics](physics-destruction.md) for the stiffest spring, including tire contact, before tuning feel.
- Unreal Chaos Vehicles: enable the plugin, set wheel class and bone per wheel, and share a wheel Blueprint only when dimensions and suspension limits match. Unreal lengths are in centimeters; convert once.
Evidence: [batch 0002](../../training/suite/batches/0002/README.md). Not yet tested in Unreal.

## Engine-tested guidance (batch 0003)
- Velocity-only tire friction creeps downhill: a parked rover slid 0.42 m in 5 s on a 15 degree slope. Hold each parked wheel to a contact anchor and creep is zero. See lab/godot/rover.gd.
- Ride height should equal rest length + wheel radius - g / (2 pi f)^2 plus the mount offset. Use that as an automatic test.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Data contract
Vehicle mesh, mass/inertia proxy, wheel/hover anchors, steering and suspension bounds, seat sockets, state and controls.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original rover traverses slope and parks; verify bounded state, frame-rate independence, contact, camera, boarding and multiplayer ownership.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Cross-category links
Terrain, human rig, physics, audio, networking. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Game simulation not real vehicle engineering; no performance claim absent measured tests.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
