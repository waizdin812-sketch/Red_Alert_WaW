"""Render real MTNK VXL and gunfire from live battle muzzle events."""
import json
import math

from PyQt5.QtGui import QColor, QImage, QPainter
from PyQt5.QtWidgets import QApplication

from zizouqi.assets import AssetStore, ROOT
from zizouqi.battle import Battle
from zizouqi.desktop import CELL, WeaponEffect
from zizouqi.presentation import Sprites


def main():
    app = QApplication.instance() or QApplication([])
    store = AssetStore()
    info = store.heroes['mtnk']
    sprites = Sprites(store)
    atlas = QImage(4*192, 2*192, QImage.Format_ARGB32)
    atlas.fill(QColor('#edf0f1'))
    painter = QPainter(atlas)
    records = []
    for facing in range(8):
        battle = Battle()
        battle.deploy(0, 'mtnk', 6, 6, turret=True, facing=2, turret_facing=facing,
            rot=info['rot'], turret_rot=info['turret_rot'], weapons=info['weapons'], speed=0)
        battle.deploy(1, 'target', 6+3*math.sin(facing*math.pi/4),
            6-3*math.cos(facing*math.pi/4), hp=10000, armor='heavy', weapons=[], speed=0)
        battle.tick(1/60)
        shot = next(e for e in battle.events if e['type'] == 'attack')
        assert shot['muzzle'] is not None
        tank = battle.units[0]
        rendered = sprites.image('mtnk', facing=tank.facing, turret_facing=tank.turret_facing,
                                 body_angle=tank.body_angle, turret_angle=tank.turret_angle)
        assert rendered is not None and not rendered.isNull()
        panel_x, panel_y = facing % 4*192, facing//4*192
        painter.drawImage(panel_x+96-rendered.width()//2, panel_y+96-rendered.height()//2, rendered)
        effect = WeaponEffect(shot, sprites)
        assert effect.advance_effect(0)
        image = effect.pixmap().toImage().copy(6*CELL-96, 6*CELL-96, 192, 192)
        painter.drawImage(panel_x, panel_y, image)
        mx, my, mz = shot['muzzle']
        x, y = panel_x+96+mx*CELL/256-6*CELL, panel_y+96+(my-mz)*CELL/256-6*CELL
        painter.setPen(QColor('#dc334b'))
        painter.drawLine(int(x)-3, int(y), int(x)+3, int(y))
        painter.drawLine(int(x), int(y)-3, int(x), int(y)+3)
        painter.setPen(QColor('#20282c'))
        painter.drawText(panel_x+8, panel_y+180, f'heading {facing*8192}')
        records.append(dict(body_angle=tank.body_angle, turret_angle=tank.turret_angle,
                            muzzle=shot['muzzle'], weapon=shot['weapon']['id']))
    painter.end()
    assert atlas.save(str(ROOT/'zizouqi/evidence/muzzle-flh.png'))
    (ROOT/'zizouqi/evidence/engine/muzzle-check.json').write_text(json.dumps(dict(
        scope='Current flat-board rendering using real INI/VXL/SHP and live muzzle events; '
              'cross marks event projection; not original-game screenshot equivalence',
        records=records), indent=2)+'\n', encoding='utf-8')
    assert app is not None
    print('8 real MTNK muzzle directions rendered from battle events')


if __name__ == '__main__':
    main()
