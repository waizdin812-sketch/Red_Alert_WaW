import os
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets

from launcher_lib.core.user_config import UserConfig
from launcher_lib.ui.singleplayer_settings import SinglePlayerSettings


def _settings_page(user_config):
    return SinglePlayerSettings(
        country_mapping={'Alpha': {'id': 0}, 'Beta': {'id': 1}},
        country_side_map={'allies': ['Alpha', 'Beta']},
        country_id_to_name={0: 'Alpha', 1: 'Beta'},
        max_country_id=99,
        user_config=user_config,
    )


def test_random_settings_survive_user_config_reload(tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    paths = SimpleNamespace(src_dir=str(tmp_path))
    user_config = UserConfig(paths)
    first = _settings_page(user_config)

    first._map_radios['2'].setChecked(True)
    first._country_radios['custom'].setChecked(True)
    first._custom_country_cbs['Alpha'].setChecked(True)

    reloaded_config = UserConfig(paths)
    assert reloaded_config.load()
    second = _settings_page(reloaded_config)

    assert second.map_random_mode == '2'
    assert second._map_radios['2'].isChecked()
    assert second.country_random_mode == 'custom'
    assert second._country_radios['custom'].isChecked()
    assert second.country_random_custom_pool == ['Alpha']
    assert second._custom_country_cbs['Alpha'].isChecked()

    first.deleteLater()
    second.deleteLater()
    app.processEvents()
