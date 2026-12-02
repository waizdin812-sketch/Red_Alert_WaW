import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from types import SimpleNamespace
import pytest
from PyQt5 import QtWidgets, QtCore
from launcher_lib.core.game_mixin import GameMixin


@pytest.fixture
def setting(tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    path = tmp_path / 'ra2md.ini'
    path.write_text('ScreenWidth=800\nScreenHeight=600\n')
    combo = QtWidgets.QComboBox()
    combo.addItems(['2560x1528（最大分辨率）', '800x600', '1920x1080', '1344x768'])
    saved = {}
    obj = SimpleNamespace(
        inifile_path=str(path), screen_x=800, screen_y=600,
        fixed_resolusion=['800x600','1920x1080'], ui=SimpleNamespace(comboBox=combo),
        user_config=SimpleNamespace(set=lambda k,v:saved.update({k:v}), save_if_dirty=lambda:None),
        read_file=lambda p: path.read_text().splitlines(keepends=True),
        get_screen_wh=lambda data: (800,600,0,1,data),
        _available_game_resolution=lambda:(2560,1528))
    obj.resolusion_setting_window = SimpleNamespace(ui=SimpleNamespace(
        lineEdit=QtWidgets.QLineEdit(), lineEdit_2=QtWidgets.QLineEdit(),
        label_2=QtWidgets.QLabel()), close=lambda:None)
    return app,obj,path,saved


def test_auto_does_not_mark_manual(setting):
    _,obj,path,saved=setting
    assert GameMixin.modify_resolusion(obj,'2560x1528',False,False)
    assert 'ScreenHeight=1528' in path.read_text()
    assert saved == {}
    assert obj.ui.comboBox.currentText() == '2560x1528（最大分辨率）'


@pytest.mark.parametrize('choice,width,height', [
    ('1920x1080', 1920, 1080),
    ('1344x768', 1344, 768),
    ('2560x1528（最大分辨率）', 2560, 1528),
])
def test_manual_choice_is_preserved(setting, choice, width, height):
    _,obj,path,saved=setting
    assert GameMixin.modify_resolusion(obj, choice, False)
    assert path.read_text().splitlines() == [f'ScreenWidth={width}', f'ScreenHeight={height}']
    assert obj.ui.comboBox.currentText() == choice
    assert saved['resolution_user_selected'] is True


@pytest.mark.parametrize('width,height',[('2560','1529'),('0','600'),('abc','800'),('600','400')])
def test_invalid_input_does_not_write(setting,width,height):
    _,obj,path,saved=setting
    before=path.read_text()
    obj.resolusion_setting_window.ui.lineEdit.setText(width)
    obj.resolusion_setting_window.ui.lineEdit_2.setText(height)
    assert not GameMixin.modify_resolusion(obj)
    assert path.read_text() == before
    assert obj.resolusion_setting_window.ui.label_2.text()
    assert saved == {}


def test_desktop_resolution_uses_physical_pixels():
    screen=SimpleNamespace(geometry=lambda:QtCore.QRect(0,0,1720,1080),
                           availableGeometry=lambda:QtCore.QRect(0,0,1700,1000),devicePixelRatio=lambda:1.5)
    obj=SimpleNamespace(screen=lambda:screen)
    assert GameMixin._available_game_resolution(obj) == (2580,1500)


@pytest.mark.parametrize('desktop,available,dpr,expected', [
    ((0,0,1920,1080), (0,0,1920,1040), 1, (1920,1040)),
    ((0,0,1280,720), (0,0,1280,680), 1.5, (1920,1020)),
    ((0,0,1280,800), (0,0,1280,775), 2, (2560,1550)),
    ((0,0,1080,1920), (0,0,1080,1880), 1, (1080,1880)),
    ((0,0,1920,1080), (0,40,1920,1040), 1, (1920,1080)),
    ((0,0,1920,1080), (40,0,1880,1080), 1, (1920,1080)),
    ((0,0,1920,1080), (0,0,1920,1080), 1, (1920,1080)),
    ((-1920,-200,1920,1080), (-1920,-200,1920,1040), 1, (1920,1040)),
])
def test_max_resolution_excludes_only_bottom_inset(desktop, available, dpr, expected):
    screen = SimpleNamespace(
        geometry=lambda: QtCore.QRect(*desktop),
        availableGeometry=lambda: QtCore.QRect(*available),
        devicePixelRatio=lambda:dpr)
    assert GameMixin._available_game_resolution(SimpleNamespace(screen=lambda:screen)) == expected
