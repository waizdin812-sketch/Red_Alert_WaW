"""DesktopWindow headless flows: cards, deploy, battle end."""
import pytest

from .assets import AssetStore


pytest.importorskip('PyQt5.QtWidgets')


@pytest.fixture(scope='module')
def qapp():
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def test_full_flow(qapp):
    from PyQt5.QtCore import QPointF, Qt
    from PyQt5.QtTest import QTest
    from .desktop import CELL, DesktopWindow
    win = DesktopWindow(AssetStore())
    win.show()
    qapp.processEvents()
    assert not win.card_buttons and not win.game.library[0]
    assert len(win.shop_buttons) == 10
    offer = next(item for item in win.game.shop[0]
                 if win.store.heroes[item['unit_id']]['cost'] <= win.game.gold[0])
    first = offer['unit_id']
    QTest.mouseClick(win.shop_buttons[offer['id']], Qt.LeftButton)
    assert win.game.library[0][first] == 1
    assert all(button.isVisible() for button in win.shop_buttons.values())
    assert win.shop_buttons[offer['id']].text().endswith('已购入')
    point = win.view.mapFromScene(QPointF(3.5*CELL, 3.5*CELL))
    QTest.mouseClick(win.view.viewport(), Qt.LeftButton, pos=point)
    assert win.game.rosters[0] == [first]
    assert win.game.gold[0] == 12500-win.store.heroes[first]['cost']
    QTest.mouseClick(win.view.viewport(), Qt.RightButton, pos=point)
    assert not win.game.rosters[0]
    assert win.game.gold[0] == 12500-win.store.heroes[first]['cost']
    assert win.game.library[0][first] == 1
    QTest.mouseClick(win.view.viewport(), Qt.LeftButton, pos=point)
    win._start()
    assert win.phase == 'combat'
    for _ in range(1201):
        win._tick()
        if win.game.battle.done:
            break
    assert win.game.battle.done
    assert win.game.battle.winner in (0, 1, None)
    win._reset()
    assert not win.game.rosters[0]
    win.close()
