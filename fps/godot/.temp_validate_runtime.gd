extends SceneTree

func _initialize():
    var view_model_script = load("res://viewmodel.gd")
    var view_model = view_model_script.new()
    root.add_child(view_model)
    view_model.configure("e1", "ak47", {})
    print("meshes=", view_model.csol_meshes.size(), " bones=", view_model.csol_skeleton.get_bone_count(), " anims=", view_model.csol_animation.size())
    view_model.play_csol_action("shoot")
    for i in 15:
        await process_frame
    print("sequence=", view_model.csol_sequence_id, " frame=", view_model.csol_animation_frame)
    quit()
