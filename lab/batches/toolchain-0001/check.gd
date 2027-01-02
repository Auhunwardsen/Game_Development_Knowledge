extends SceneTree
func _initialize():
    var document = GLTFDocument.new()
    var state = GLTFState.new()
    var err = document.append_from_file("res://utility_case.glb", state)
    if err != OK:
        printerr("GLB parse failed: ", err)
        quit(1)
        return
    var node = document.generate_scene(state)
    if node == null:
        printerr("No generated scene")
        quit(2)
        return
    var count = node.find_children("*", "MeshInstance3D", true, false).size()
    print("MESH_COUNT=", count)
    node.free()
    quit(0 if count >= 3 else 3)
