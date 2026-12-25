extends Node
## Server-authoritative door and single reward. Clients only send requests with a unique command ID.
var open := false
var reward_owner := 0
var revision := 0
var seen := {}
var commits := 0
@rpc("any_peer", "reliable")
func request_take(command_id: int) -> void:
	if not multiplayer.is_server(): return
	var who := multiplayer.get_remote_sender_id()
	var key := "%d:%d" % [who, command_id]
	if seen.has(key): return
	seen[key] = true
	if reward_owner != 0: return
	reward_owner = who; open = true; revision += 1; commits += 1
	apply_state.rpc(open, reward_owner, revision)
@rpc("any_peer", "reliable")
func request_snapshot() -> void:
	if multiplayer.is_server(): apply_state.rpc_id(multiplayer.get_remote_sender_id(), open, reward_owner, revision)
@rpc("authority", "reliable")
func apply_state(o: bool, r: int, rev: int) -> void:
	if rev >= revision: open = o; reward_owner = r; revision = rev
