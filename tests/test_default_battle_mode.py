from launcher_lib.core.mode_selection import find_default_battle_mode_id
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5.QtWidgets import QApplication, QComboBox


def test_default_battle_mode_selects_combat_hard_mode_by_display_name():
    modes = {
        '3': {'display_name': '标准遭遇战 简单', 'gui_key': 'gui:battleeasy'},
        '1': {'display_name': '作战 困难', 'gui_key': 'gui:battlehard'},
        '2': {'display_name': '作战 中等', 'gui_key': 'gui:battlenormal'},
    }

    assert find_default_battle_mode_id(modes) == '1'


def test_default_battle_mode_uses_hard_battle_metadata_when_translation_missing():
    modes = {
        '4': {'display_name': 'gui:battlehard', 'gui_key': 'gui:battlehard'},
        '5': {'display_name': '作战 简单', 'gui_key': 'gui:battleeasy'},
    }

    assert find_default_battle_mode_id(modes) == '4'


def test_default_battle_mode_has_stable_fallback_when_hard_mode_is_missing():
    assert find_default_battle_mode_id({'7': {'display_name': '模式'}}) == '7'
    assert find_default_battle_mode_id({}) is None


def test_mode_combo_has_no_all_entry_and_can_select_combat_hard_by_id():
    app = QApplication.instance() or QApplication([])
    combo = QComboBox()
    modes = {
        '3': {'display_name': '标准遭遇战 简单', 'gui_key': 'gui:battleeasy'},
        '1': {'display_name': '作战 困难', 'gui_key': 'gui:battlehard'},
    }
    for mode_id in sorted(modes, key=int):
        combo.addItem(modes[mode_id]['display_name'], mode_id)
    combo.setCurrentIndex(combo.findData(find_default_battle_mode_id(modes)))

    assert [combo.itemText(i) for i in range(combo.count())] == [
        '作战 困难', '标准遭遇战 简单']
    assert combo.currentData() == '1'
