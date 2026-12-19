import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5 import QtWidgets
from launcher_lib.ui.kanbanniang_style import HeroCard, Ui_Dialog


def test_style_lists_three_rows_with_only_package_buttons():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = QtWidgets.QDialog()
    ui = Ui_Dialog()
    ui.setupUi(page)
    for row, hero in enumerate(('tany', 'ldml', 'yuripr')):
        card = HeroCard('heros', hero)
        for key in ('idle_breath', 'happy', 'talk', 'angry'):
            card.addAnimation(key, key)
        ui.heros_layout.addWidget(card)
        assert list(card.anim_buttons) == ['idle_breath']
        assert card.anim_buttons['idle_breath'].text() == '动画包1'
        calls = []
        card.animationClicked.connect(lambda *args: calls.append(args))
        card.anim_buttons['idle_breath'].click()
        assert calls == [('heros', hero, 'idle_breath')]
        card.setAnimSelected('happy')
        assert card.anim_buttons['idle_breath'].property('_selected')
        assert ui.heros_layout._grid.getItemPosition(row)[:2] == (row, 0)
    page.resize(850, 500)
    page.show()
    app.processEvents()
    page.grab().save('.temp/kbn-style-packages.png')
    page.close()
