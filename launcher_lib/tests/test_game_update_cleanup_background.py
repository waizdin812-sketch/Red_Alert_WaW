"""Update cache cleanup runs outside the GUI thread."""

import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication

from launcher_lib.core.game_update_mixin import GameUpdateMixin


def test_remove_extra_cleanup_keeps_gui_events_running(tmp_path):
    app = QApplication.instance() or QApplication([])
    game = GameUpdateMixin.__new__(GameUpdateMixin)
    names = ["rules.ini"]
    (tmp_path / "rules.ini_1.0.0.0").write_text("new", encoding="utf-8")
    (tmp_path / "rules.ini").write_text("old", encoding="utf-8")

    events = []
    QTimer.singleShot(0, lambda: events.append("processed"))
    original = game._game_update_remove_extra

    def slow_cleanup(*args):
        time.sleep(0.05)
        return original(*args)

    game._game_update_remove_extra = slow_cleanup
    game._game_update_run_file_operation(
        game._game_update_remove_extra, names, str(tmp_path), "1.0.0.0")

    assert events == ["processed"]
    assert (tmp_path / "rules.ini_1.0.0.0").exists()
    assert not (tmp_path / "rules.ini").exists()
