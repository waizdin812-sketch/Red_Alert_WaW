"""Record real-resource MTNK flight from battle state and its Qt scene."""
import json

from PIL import Image
from PyQt5.QtCore import QRectF
from PyQt5.QtGui import QImage, QPainter
from PyQt5.QtWidgets import QApplication

from zizouqi.assets import AssetStore, ROOT
from zizouqi.battle import Battle
from zizouqi.desktop import DesktopWindow


def main():
    app = QApplication.instance() or QApplication([])
    store = AssetStore()
    window = DesktopWindow(store)
    window.timer.stop()
    battle = Battle()
    info = store.heroes['mtnk']
    battle.deploy(0, 'mtnk', 7.5, 8.5, turret=True, facing=2, turret_facing=2,
                  weapons=info['weapons'], speed=0)
    battle.deploy(1, 'mtnk', 11.5, 8.5, hp=10000, armor='heavy', weapons=[], speed=0)
    window.game.battle = battle
    window.game.phase = 'combat'
    frames, records = [], []
    for frame in range(80):
        battle.tick(1/60)
        battle.units[0].cooldown = 999
        window._render()
        snapshot = battle.snapshot()
        records.append(dict(frame=frame, projectiles=snapshot['projectiles'], events=snapshot['events']))
        image = QImage(576, 384, QImage.Format_RGBA8888)
        image.fill(0)
        painter = QPainter(image)
        window.scene.render(painter, QRectF(0, 0, 576, 384), QRectF(160, 128, 384, 256))
        painter.end()
        bits = image.bits()
        bits.setsize(image.byteCount())
        frames.append(Image.frombytes('RGBA', (576, 384), bytes(bits)))
        if any(e['type'] == 'impact' for e in battle.events):
            break
    assert records[0]['events'][0]['ballistic']
    assert records[-1]['events'][-1]['type'] == 'impact'
    assert battle.units[1].hp < 10000
    folder = ROOT/'zizouqi/evidence'
    frames[0].save(folder/'flight-start.png')
    frames[len(frames)//2].save(folder/'flight-midpoint.png')
    frames[0].save(folder/'flight-path.gif', save_all=True, append_images=frames[1:],
                   duration=80, loop=0, disposal=2)
    (folder/'engine/flight-check.json').write_text(json.dumps(dict(
        scope='Live flat-arena MTNK flight with real INI/VXL/SHP; '
              'not original-game capture equivalence; playback slowed for inspection',
        target_hp=battle.units[1].hp, records=records), indent=2)+'\n', encoding='utf-8')
    window.close()
    assert app is not None
    print(f'{len(frames)} MTNK flight frames rendered; impact damage {10000-battle.units[1].hp}')


if __name__ == '__main__':
    main()
