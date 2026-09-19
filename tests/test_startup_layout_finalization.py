import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets

from launcher_lib.core.init_mixin import InitMixin
from launcher_lib.ui.demo128 import Ui_MainWindow


def _app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _assert_fixed_spacers(layout, indexes):
    for index in indexes:
        spacer = layout.itemAt(index).spacerItem()
        assert spacer is not None
        assert spacer.sizePolicy().horizontalPolicy() == QtWidgets.QSizePolicy.Fixed
        assert spacer.sizeHint().width() == 10


def test_setup_ui_installs_final_layout_policies():
    app = _app()
    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)

    assert not ui.splitter.childrenCollapsible()
    assert not ui.splitter.handle(1).isEnabled()
    _assert_fixed_spacers(ui.horizontalLayout_16, (0, 2, 4))
    _assert_fixed_spacers(ui.horizontalLayout_22, (0, 2))
    _assert_fixed_spacers(ui.horizontalLayout_30, (0, 2))
    assert ui.horizontalLayout_16.stretch(1) == 1
    assert ui.horizontalLayout_16.stretch(3) == 1
    assert ui.horizontalLayout_22.stretch(1) == 1
    assert ui.horizontalLayout_30.stretch(1) == 1
    assert app is not None


def test_layout_scaling_compatibility_hook_does_not_relayout():
    class Host(InitMixin):
        pass

    host = Host()
    host._fix_layout_scaling()
