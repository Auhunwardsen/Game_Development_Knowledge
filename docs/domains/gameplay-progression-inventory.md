# Gameplay progression/inventory

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `gameplay-progression-inventory`.

## Mechanisms and design intent
Game-only resources, inventory ownership, ability cooldowns, progression, economy balance and transactions.

## Implementation approach
Use atomic state changes, idempotent command IDs, invariants and validation, deterministic scenario tests; expose UI projection only.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Fuzz trades with repeated request IDs and check total value never changes. 20,000 random requests passed.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Log every gain and loss of a resource. The log finds the exact step of a leak; the total only shows there is one.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Item/ability IDs, counts/caps, cost and award rules, event IDs, state version, balance metrics.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Craft original utility component and exchange through co-op inventory; test duplication, rollback, insufficient resources and accessibility.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Price crafted items from the full raw material cost. Pricing from already marked-up parts let players craft for profit in 72 of 100 random recipe sets.
- Work out the odds you display after luck bonuses.
- Keep catch-up help small: 1.5% kept the better racer ahead, 15% made results a coin toss.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Networking, narrative, props, animation. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Virtual game system only; not real-world financial or gambling advice.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
