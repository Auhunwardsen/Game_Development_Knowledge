# Physics and destruction

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `physics-destruction`.

## Mechanisms and design intent
Fixed timestep, rigid body constraints, contact event semantics, stable game-only breakage and resource budgets.

## Implementation approach
Integrate using engine solver; collision filtering, substeps, sleep/activation, constraint/impulse limits; pool fragments and persist abstract breakage state.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Verified guidance (batch 0002)
- Step physics at a fixed rate, cap catch-up steps per frame and interpolate rendering. Use semi-implicit Euler or the engine solver, never explicit Euler, for springs.
- Tune springs by frequency and damping ratio. With explicitly evaluated damping, semi-implicit Euler needs more than pi / (sqrt(1 + z^2) - z) steps per period: 3.1 undamped, 4.2 at z = 0.3, 6.0 at z = 0.7. Add margin, or use an implicit/soft constraint.
- Discrete collision is safe only while speed / tick rate is at most wall thickness + body diameter. Beyond that use continuous or swept collision; a higher tick rate alone may not be enough.
- Continuous collision is not complete: check fast-spinning long bodies, joints and moving-vs-moving pairs. Avoid extreme mass ratios.
- With sub-stepping, treat collision callbacks as repeatable and dedupe by event ID.
Evidence: [batch 0002](../../training/suite/batches/0002/README.md). Idealized checks, not engine tests.

## Engine-tested guidance (batch 0003)
- Confirmed in two engines: a 14 Hz spring at 60 Hz physics with damping ratio 0.7 explodes, as the step limit predicts; at 240 Hz it is exact.
- Discrete balls at 30 m/s passed a 10 cm wall 75-85% of the time at 60 Hz. Continuous collision stopped all of them.
- A stack of 8 boxes with a top box 100 times heavier collapsed in both engines. See the measured limits in batch 0004 below.
- Spend budget on sub-steps before solver iterations.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0004)
- For equal cost, sub-steps left roughly 10 to 40 times less stretch than extra iterations.
- Stack limits, 8 boxes, heavier top box: at 60 Hz Jolt held 20 times and Godot Physics 10 times. At 240 Hz Jolt held 100 times and Godot Physics 20 times.
Evidence: [batch 0004](../../training/suite/batches/0004/README.md).

## Tested guidance (batch 0006)
- Removing pieces one second after they settle cleared 80 of 80 pieces in Godot and none that were moving; without the rule all 80 stayed.
- For custom rotation, store angular momentum and renormalize the quaternion each step. A fixed turn rate is wrong for uneven shapes.
- In Unreal, merge tiny pieces and draw chips as particles. This part is from the documentation, not tested here.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Body shapes, mass proxy, inertia, friction, collision group, constraint, fixed step, event ID.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original breakaway crate or pendulum; bounded state, no tunneling under tested timestep, performance, authoritative event dedupe.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Hash every body position at the end of a fixed scene and compare it in each build; a change of one part in ten million shows.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Vehicles, props, NPC, environment, network. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Simulation parameters not structural engineering advice; actual tests engine-specific.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
