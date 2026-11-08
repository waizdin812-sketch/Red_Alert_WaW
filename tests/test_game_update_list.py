from types import SimpleNamespace

from launcher_lib.core.game_update_mixin import GameUpdateMixin


def test_update_list_accumulates_deltas_and_replaces_obsolete_mix_format(tmp_path):
    test_cache = tmp_path / "test"
    test_cache.mkdir()
    (test_cache / "update_list.txt").write_text(
        "\n".join((
            "#1.9.4.4_test",
            "#1.9.4.5_test",
            "expandmd93.zip 100",
            "expandmd95.zip 200",
            "other.dat 10",
            "#1.9.4.6_test",
            "expandmd93_1.mix 30",
            "expandmd93_2.mix 40",
            "expandmd95_1.mix 50",
            "#1.9.4.7_test",
            "other.dat 12",
        )),
        encoding="utf-8",
    )

    game = GameUpdateMixin.__new__(GameUpdateMixin)
    game.paths = SimpleNamespace(temp_dir=str(tmp_path), update_list_filename="update_list.txt")

    files = game._game_update_get_all_list("test", "1.9.4.4_test", "1.9.4.7_test")

    assert files == {
        "expandmd93_1.mix": 30,
        "expandmd93_2.mix": 40,
        "expandmd95_1.mix": 50,
        "other.dat": 12,
    }


def test_update_list_uses_only_target_delta_when_already_on_previous_version(tmp_path):
    test_cache = tmp_path / "test"
    test_cache.mkdir()
    (test_cache / "update_list.txt").write_text(
        "#1.9.4.6_test\nexpandmd93_1.mix 30\n#1.9.4.7_test\nother.dat 12\n",
        encoding="utf-8",
    )

    game = GameUpdateMixin.__new__(GameUpdateMixin)
    game.paths = SimpleNamespace(temp_dir=str(tmp_path), update_list_filename="update_list.txt")

    assert game._game_update_get_all_list(
        "test", "1.9.4.6_test", "1.9.4.7_test") == {"other.dat": 12}
