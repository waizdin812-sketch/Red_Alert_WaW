from pathlib import Path


INVENTORY = Path(__file__).parents[1] / "docs/superpowers/task-a-page-inventory.md"


def test_task_a_inventory_lists_all_target_pages_and_constraints():
    text = INVENTORY.read_text(encoding="utf-8")
    for page in ("多人大厅", "多人房间", "单人游戏", "战绩系统", "成就奖励",
                 "WAW 数据库", "WAW 总体数据", "今日推荐", "检查更新", "游戏说明"):
        assert page in text
    for marker in ("82%", "SCALE_FACTOR", "setFixedSize", "Qt High DPI"):
        assert marker in text


def test_task_a_inventory_preserves_verified_test_references():
    text = INVENTORY.read_text(encoding="utf-8")
    assert "test_launcher_dpi_scaling.py" in text
    assert "test_game_help_scaling.py" in text
