"""Exercise animated draft, purchase, deployment and narrow desktop layout."""
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

from zizouqi.assets import AssetStore, ROOT
from zizouqi.desktop import DesktopWindow


def main():
    app = QApplication([])
    window = DesktopWindow(AssetStore())
    window.show()
    app.processEvents()
    folder = ROOT/'zizouqi/evidence'
    QTest.qWait(240)
    assert any(0 < card.progress < 1 for card in window.shop_buttons.values())
    assert window.grab().save(str(folder/'cards-reveal.png'))
    QTest.qWait(1600)
    assert len(window.shop_buttons) == 5
    assert all(card.progress == 1 for card in window.shop_buttons.values())
    offer = next(item for item in window.game.shop[0]
                 if window.shop_buttons[item['id']].isEnabled())
    QTest.mouseClick(window.shop_buttons[offer['id']], Qt.LeftButton)
    QTest.qWait(60)
    assert window.game.library[0][offer['unit_id']] == 1
    assert all(card.progress == 1 for card in window.shop_buttons.values())
    window.game.deploy(0, offer['unit_id'], 5.5, 5.5)
    window._render()
    assert window.grab().save(str(folder/'cards-grass-desktop.png'))
    window.resize(820, 960)
    QTest.qWait(120)
    # Five cards fit one row in the narrow layout.
    assert window.shop_grid.getItemPosition(4)[:2] == (0, 4)
    assert window.grab().save(str(folder/'cards-grass-narrow.png'))
    window._reset()
    assert any(card.progress < 1 for card in window.shop_buttons.values())
    window.close()
    print('5 staggered flips, purchase without replay, deployment, narrow layout and reset passed')


if __name__ == '__main__':
    main()
