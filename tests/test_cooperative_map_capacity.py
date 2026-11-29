from launcher_lib.utils.map_capacity import cooperative_map_maxplayers


def test_cooperative_capacity_uses_scenario_maxplayer(tmp_path):
    (tmp_path / '1greatforce.map').write_text(
        '[Basic]\nMaxPlayer=5\n', encoding='utf-8')

    assert cooperative_map_maxplayers(tmp_path, '1greatforce', 8) == 5


def test_cooperative_capacity_uses_packet_value_when_scenario_missing(tmp_path):
    assert cooperative_map_maxplayers(tmp_path, 'missing_map', 8) == 8


def test_cooperative_capacity_ignores_invalid_scenario_value(tmp_path):
    (tmp_path / 'invalid.map').write_text(
        '[Basic]\nMaxPlayer=unknown\n', encoding='utf-8')

    assert cooperative_map_maxplayers(tmp_path, 'invalid', 8) == 8
