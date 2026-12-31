# Unreal C++ and multiplayer overlay

Run python tools/concepts.py --brief "Unreal replication references" for focused craft context.

Applies to UE5 C++ or networked work only. Keep gameplay in C++ and Blueprint presentation separate. Mark owning reflected UObject references with UPROPERTY() and TObjectPtr<>. Use TWeakObjectPtr<> for non-owning access and check validity. Forward-declare types in Public headers when legal. Prefer delegates, timers or GAS to Tick().

For multiplayer use dedicated-server authority with HasAuthority() and ownership checks. Validate bounds, rate, state and caller before mutation. Use Server_ RPCs and WithValidation plus _Validate when supported by the target declaration. Implement GetLifetimeReplicatedProps with Super, DOREPLIFETIME and OnRep_ for replicated presentation. Test client prediction, loss, late joins and unauthorized requests.

Verify assets, sockets, tags, paths and channels through the live editor bridge or applicable configuration before use. Run one UnrealBuildTool target at a time with capped parallel actions. Record exact target, engine version, zero errors and zero warnings only from an actual clean build. A missing toolchain blocks build sign-off.
If no recorded concept covers the UE5/multiplayer issue you hit, record a `NEW under <parent path>` candidate (or a scoped `GDK_INBOX.md` line) before changing it; `source: observed only` is enough.
