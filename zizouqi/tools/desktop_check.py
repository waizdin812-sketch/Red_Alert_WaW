"""Render a real-resource desktop smoke check and exit."""
from PyQt5.QtWidgets import QApplication
from zizouqi.assets import AssetStore
from zizouqi.desktop import DesktopWindow


def main():
    app = QApplication([])
    window = DesktopWindow(AssetStore())
    window.show()
    app.processEvents()
    window.grab().save('zizouqi/evidence/desktop.png')
    offer = next(item for item in window.game.shop[0]
                 if window.store.heroes[item['unit_id']]['cost'] <= window.game.gold[0])
    hero = window.game.buy(0, offer['id'])
    window.game.deploy(0, hero, 3.5, 3.5)
    window._start()
    for _ in range(1201):
        window._tick()
        if window.game.battle.done:
            break
    assert window.game.battle.done
    window._reset()
    window.close()
    print('desktop render, combat and reset passed')


if __name__ == '__main__':
    main()
