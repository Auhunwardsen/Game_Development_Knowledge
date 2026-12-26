# Multiplayer and networking

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `multiplayer-networking`.

## Mechanisms and design intent
Authoritative game state, prediction/reconciliation, interpolation, replication relevancy, latency and session lifecycle.

## Implementation approach
Use explicit client commands and server ownership validation; state snapshots/revisions, event IDs, reconciliation and reconnect; test latency/loss without trusting client authority.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Key ownership to a persistent player ID. After a reconnect the transport peer ID changed, so ownership by peer ID was lost.
- Give each request a unique ID and commit once on the server: 20 competing requests produced exactly 1 commit.
- A small trained predictor cut position error 22% for walking and 38% for vehicles against straight-line prediction. The first version, trained only on walking, was 10 times worse on vehicles. Never apply it to a movement style it was not tested on. See lab/godot/remote_predictor.gd.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0004)
- Prediction cannot foresee sudden dashes; no model beat a straight line. Send dash and teleport events directly.
- Round 3 of the predictor is better for gliding movement, round 2 for walking. Batch 0006 below replaced both as the default.
Evidence: [batch 0004](../../training/suite/batches/0004/README.md).

## Tested guidance (batch 0006)
- The default predictor is now two trained networks and a gate that reads how shaky the last 8 snapshots are. It beat the round 2 model on 10 of 11 movement styles and tied on dashes, then beat it on all 11 in a larger repeat. Use lab/godot/gated_predictor.gd.
- It costs about 4 times as much per player (roughly 0.27 ms against 0.07 ms in GDScript here). Keep remote_predictor.gd for many players or slow devices.
- On sudden dashes a straight line is still 5 to 6% better. Send dashes as events.
- With a full connection, rank objects by priority times time since last sent, so nothing waits forever.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Session/player IDs, sequence/tick, object ownership, authoritative revision, bandwidth and replay state.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Two-player co-op door interaction; concurrent commands commit once, state converges after jitter, reconnect restores object state.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Create shots on the player side at once and match them to the server copy by owner and tick; remove those never confirmed.
- Refuse account changes based on an old version number.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Gameplay, props, AI, vehicles, save, UI. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Size the interpolation delay from measured packet gaps; a fixed 0.3 s fails when several packets in a row are lost. Test learned prediction with jittery positions as well as clean ones (batch 0005).
No real-world intrusion or exploits; validate with actual simulated or connected clients.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
