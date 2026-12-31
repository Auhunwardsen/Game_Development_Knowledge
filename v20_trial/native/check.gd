extends SceneTree
func _initialize():
    call_deferred("check")
func check():
    var report = {}
    for name in ["crate", "rotation"]:
        var d = GLTFDocument.new()
        var state = GLTFState.new()
        if d.append_from_file("res://" + name + ".glb", state) != OK:
            printerr("Import failed: " + name)
            quit(1)
            return
        var model = d.generate_scene(state)
        root.add_child(model)
        var players = model.find_children("*", "AnimationPlayer", true, false)
        if players.size() != 1:
            printerr("Missing AnimationPlayer " + name)
            quit(1)
            return
        var a = players[0].get_animation(players[0].get_animation_list()[0])
        var rotations = 0
        for i in range(a.get_track_count()):
            if a.track_get_type(i) == Animation.TYPE_ROTATION_3D:
                rotations += 1
        report[name] = {"duration_s":a.length,"tracks":a.get_track_count(),"rotation_tracks":rotations,"mesh_nodes":model.find_children("*","MeshInstance3D",true,false).size()}
        model.queue_free()
    var passed = report.rotation.rotation_tracks > 0 and report.crate.mesh_nodes == 15
    report["pass"] = passed
    print(JSON.stringify(report))
    quit(0 if passed else 1)
