from tools.fuck_re_config import read_object_filter


def test_object_filter_accepts_only_rules_sections(tmp_path):
    rules = tmp_path / "rulesmd.ini"
    rules.write_text("[HIND]\nStrength=200\n[VehicleTypes]\n", encoding="utf-8")
    config = tmp_path / ".temp" / "RE_Object.txt"
    config.parent.mkdir()
    config.write_text("# comment\n hind \nNOT_A_UNIT\nHIND\n", encoding="utf-8")
    assert read_object_filter(config, rules) == ["HIND"]


def test_object_filter_missing_files_is_safe(tmp_path):
    assert read_object_filter(tmp_path / "missing.txt", tmp_path / "missing.ini") == []
