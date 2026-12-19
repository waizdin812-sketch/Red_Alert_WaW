"""Closing the launcher must not destroy a live update installer."""

from launcher_lib.core.game_update_mixin import GameUpdateMixin


def test_close_is_rejected_while_install_worker_is_running():
    class Worker:
        def isRunning(self):
            return True

    game = GameUpdateMixin.__new__(GameUpdateMixin)
    game._game_update_install_worker = Worker()
    game._game_update_downloading = False

    assert game._game_update_closing_cleanup() is False
