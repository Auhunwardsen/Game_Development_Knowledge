# NPC AI and navigation

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `npc-ai-navigation`.

## Mechanisms and design intent
Goal selection, sensing, navigation, reservations, path following, interaction failure.

## Implementation approach
Behavior tree or utility selection with intent arbitration; navmesh/graph for routes, obstacle updates, arrival tests and reservations; bounded ticks and fallback state.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- After changing a navigation mesh, wait for the map iteration to advance before querying. An early query returned nothing or the old route.
- A sealed goal returns a partial path. Compare the last point with the goal.
- Baking took about 6 times longer at 0.10 m cells than at 0.25 m, and about 20 times longer at 0.05 m.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Straighten paths by jumping to the farthest point in clear line. Skipping points blindly cut through walls.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Agent footprint, nav area, goals/priority, observed state, path, action ID, cooldown/reservation.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
NPC retrieves fictional object and returns when obstacle changes; check path reachability, fairness, deadlocks, interruption and scalability.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Check "target is alive" on every tick, not only when the action starts.
- Give full simulation to a fixed number of nearest characters with a margin, not to everyone within a distance.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Props, world simulation, animation, networking. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Do not assume true human cognition; behavior evaluated by scenario outcomes.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
