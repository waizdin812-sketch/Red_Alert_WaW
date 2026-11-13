from launcher_lib.utils.map_preview import build_map_thumbnail_command


def test_thumbnail_command_doubles_dimensions_from_map_preview_size():
    command = build_map_thumbnail_command(
        renderer_exe="renderer.exe",
        map_path="/tmp/map.yrm",
        output_name="map",
        output_dir="/tmp/out",
        mix_dir="/game",
        preview_size=(320, 180),
    )

    assert command[command.index("-z") + 1] == "(640,360)"
    assert "-p" not in command
    assert "--thumb-png" in command
