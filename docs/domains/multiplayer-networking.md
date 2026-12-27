# Multiplayer and networking
Authority, transport, prediction and sessions. Primary category: `multiplayer-networking`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "multiplayer networking"`

## Rules and budgets
- The server owns authoritative state; clients send commands, which it validates for range, rate (30 per s) and ownership. Rate value [S].
- Key ownership to a persistent player ID: the transport peer ID changed after reconnect. [T] ([0003](../../training/suite/batches/0003/README.md))
- Give each request a unique ID: 20 competing requests gave 1 commit. [T] (0003)
- Send snapshots at 20 to 30 Hz and render remote objects about 2 to 3 intervals behind. Size the delay from measured packet gaps: a fixed 0.3 s failed on bursts of loss. Rates [S]; failure [T] ([0005](../../training/suite/batches/0005/README.md)).
- Lag compensation: rewind targets by the shooter's delay with a cap (about 200 ms). [S]
- Send dashes and teleports as events; on sudden dashes a straight line beat every model by 5 to 6%. [T] ([0006](../../training/suite/batches/0006/README.md))
- On a full connection rank objects by priority x time since last sent. [T] (0006)
- Test with delay, jitter, loss and reorder; in Unreal script `NetEmulation.PktLag`, `PktJitter`, `PktLoss`, `PktOrder`. [D] ([UE](https://dev.epicgames.com/documentation/unreal-engine/console-commands-for-network-debugging-in-unreal-engine?lang=en-US))
- Create shots on the player side at once and match them to the server copy by owner and tick; remove those never confirmed. [T] ([0009](../../training/suite/batches/0009/README.md))
- Refuse account changes based on an old version number. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| Choice | Facts |
|---|---|
| ENet | UDP with optional reliability, fragmentation, independently sequenced channels [D] ([features](http://enet.bespin.org/Features.html)); add encryption and NAT traversal yourself [S] |
| GameNetworkingSockets | Reliable and unreliable messages, AES-GCM-256, ICE traversal; the Steam relay is not part of the open library [D] ([README](https://raw.githubusercontent.com/ValveSoftware/GameNetworkingSockets/master/README.md)) |
| WebRTC | Data channels for browsers; needs a signaling server and usually a TURN fallback [S] |
| Protobuf / FlatBuffers | Protobuf field numbers must never be reused; reserve deleted ones [D] ([proto3](https://protobuf.dev/programming-guides/proto3/)). FlatBuffers reads without unpacking; append fields only [S] |
| Rollback (GGPO) | Needs full state save/load and identical advance from equal state and inputs; RNG inside the state, no wall clock; run the sync test. Input delay about 1 frame for fighting games, 4 to 5 tolerable for puzzles [D] ([guide](https://raw.githubusercontent.com/pond3r/ggpo/master/doc/DeveloperGuide.md)) |
| Godot / Unreal / Unity | Godot: high-level RPC and synchronizers over ENet, WebSocket or WebRTC. Unreal: server replication, centimeters. Unity: Netcode packages; convert units on any cross-engine protocol [S] |

Exact cross-machine sync needs fixed or integer math and a fixed order; float sums depend on order. [S]

## Common failures
- Item duplicated -> retry applied twice -> idempotent request IDs.
- Player loses belongings on rejoin -> keyed by peer ID -> persistent ID and a state snapshot.
- Rubber-banding -> client predicts with other rules or step -> share fixed-step code, replay unacknowledged inputs.
- Remote actors stutter -> interpolation buffer shorter than packet gaps -> adapt the delay.
- Rollback desync -> state outside the save (RNG, timers) -> sync test and per-frame checksum.

## Checks
`session/server_owns_state`, `session/save_round_trip`, `replay/hash_matches` (Tier A). Engine lab `t_network` ([`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`) covers contention and reconnect on localhost ENet, with no added loss.

## Predictor (tested in Godot)
- A small trained predictor cut position error 22% walking and 38% on vehicles against a straight line; the walk-only first version was 10 times worse on vehicles. Never use it on untested movement. [T] (0003, [`remote_predictor.gd`](../../lab/godot/remote_predictor.gd))
- Round 3 was better at gliding, round 2 at walking; no model foresaw dashes. [T] ([0004](../../training/suite/batches/0004/README.md))
- Default now: two networks and a gate on the last 8 snapshots ([`gated_predictor.gd`](../../lab/godot/gated_predictor.gd)). It beat round 2 on 10 of 11 styles (tied dashes), then all 11 in a larger repeat. Cost about 0.27 against 0.07 ms per player in GDScript; keep the small one for many players. [T] (0006)
- Test learned prediction on jittery positions too. [T] (0005)
- Round 14 adds a third network for rough movement only: about 1 to 2% better on dashes, circling and hits, unchanged on smooth paths. It is not in the Godot script yet. [T] ([0015](../../training/suite/batches/0015/README.md))
- **[D]** Keep [lobby](https://dev.epicgames.com/documentation/en-us/unreal-engine/lobbies-interface-in-unreal-engine) and match apart: the group stays, and the leader posts the ID of each new match. A sudden host loss costs everything since the last [snapshot](https://docs.unity.com/lobby/host-migration.html), 3 s by default in Unity.
- The Godot predictor now has the third network for rough movement, 0.04 mm from the training code, about 0.3 ms per player. Two attempts to learn how far off it may be were refused. [T] ([0016](../../training/suite/batches/0016/README.md))
- Version check: each side names its oldest and newest message version; use the newest both know. [T, simulated] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [physics](physics-destruction.md), [persistence](world-simulation-persistence.md). Others need: player IDs, tick, event IDs, ownership.

## Limits
Predictor data is simulated movement, not real players or networks. No internet, NAT or Unreal test. No real-world intrusion or exploits; test only your own clients and servers.
