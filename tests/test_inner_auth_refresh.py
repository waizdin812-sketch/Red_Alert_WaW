"""Inner-test authentication updates the current session immediately."""
import os
import builtins
import io
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets

from launcher_lib.core.game_update_mixin import GameUpdateMixin
from launcher_lib.core.version_mixin import VersionMixin
from launcher_lib.ui.update_game import create_embeddable_widget


class AuthHost(GameUpdateMixin, VersionMixin, QtWidgets.QMainWindow):
    def check_launcher_version(self, local_launcher_version):
        pass


def test_new_auth_shows_test_update_without_restart(monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = AuthHost()
    page, host.update_game_ui = create_embeddable_widget(host)
    host.ui = SimpleNamespace(label_78=QtWidgets.QLabel())
    auth_path = '__inner_auth_test__.lst'
    host.paths = SimpleNamespace(inner_member_lst=auth_path, launcher_version='1.0')
    host._game_update_user_name = 'tester'
    host._game_update_inner_people_list = ['valid-code']
    host.is_inner = False
    host.current_version = '1.9.4.1'
    host.release_version = '1.9.4.1'
    host.test_version = '1.9.4.2_test'
    host.release_version_history = '1.9.4.1'
    host.test_version_history = None
    host.update_game_ui.lineEdit.setText('valid-code')
    shown = []
    saved = []
    real_open = builtins.open

    class AuthFile(io.StringIO):
        def close(self):
            saved.append(self.getvalue())
            super().close()

    def open_auth_file(path, mode='r', *args, **kwargs):
        if path == auth_path and mode == 'w':
            return AuthFile()
        return real_open(path, mode, *args, **kwargs)

    def capture_message(_parent, title, message):
        shown.append((title, message, host.is_inner, host.newest_version,
                      host.update_game_ui.label.text()))

    monkeypatch.setattr(QtWidgets.QMessageBox, 'information', capture_message)
    monkeypatch.setattr(builtins, 'open', open_auth_file)
    host._game_update_inner_test_validate()

    assert host.is_inner
    assert host.newest_version == '1.9.4.2_test'
    assert '1.9.4.2_test' in host.update_game_ui.label.text()
    assert shown[0][2:4] == (True, '1.9.4.2_test')
    assert shown[0][1] == '您已认证成功，即可查看内测更新。'
    assert saved == ['valid-code#tester']
    page.deleteLater()
    host.deleteLater()
    app.processEvents()
