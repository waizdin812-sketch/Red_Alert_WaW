"""Render an actual visible homing projectile following a moving ground target."""
import json
import argparse
from math import hypot

from PIL import Image
from PyQt5.QtCore import QRectF
from PyQt5.QtGui import QImage, QPainter
from PyQt5.QtWidgets import QApplication

from zizouqi.assets import AssetStore, ROOT
from zizouqi.battle import Battle
from zizouqi.desktop import DesktopWindow
from zizouqi.flight import HomingFlight
from zizouqi.weapons import total_damage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--unit', choices=('hmum', 'fv'), default='hmum')
    unit_id = parser.parse_args().unit
    app = QApplication.instance() or QApplication([])
    store = AssetStore()
    window = DesktopWindow(store)
    window.timer.stop()
    battle = Battle()
    info = store.heroes[unit_id]
    battle.deploy(0, unit_id, 7.5, 8.5, turret=info.get('turret', False),
                  facing=2, turret_facing=2, weapons=[info['weapon']],
                  weapon_index=info.get('weapon_index'), speed=0)
    battle.deploy(1, 'mtnk', 11.5, 8.5, hp=10000, armor='heavy', weapons=[], speed=0)
    window.game.battle = battle
    window.game.phase = 'combat'
    frames, records, visual_frames = [], [], 0
    for frame in range(240):
        if frame == 4:
            battle.units[1].x, battle.units[1].y = 11.5, 12.5
        battle.tick(1/60)
        battle.units[0].cooldown = 999
        window._render()
        app.processEvents()
        snapshot = battle.snapshot()
        records.append(dict(frame=frame, projectiles=snapshot['projectiles'], events=snapshot['events']))
        if frame == 0:
            assert isinstance(battle.projectiles[0]['_flight'], HomingFlight), info['weapon']
        for shot in snapshot['projectiles']:
            item = window.flight_tokens.get(shot['id'])
            assert item is not None and not item.pixmap().isNull()
            sprite = item.pixmap().toImage().convertToFormat(QImage.Format_RGBA8888)
            pixels = sprite.bits()
            pixels.setsize(sprite.byteCount())
            assert any(bytes(pixels)[3::4]), 'transparent projectile sprite'
            assert item.pos().x() == shot['position'][0]*32/256
            visual_frames += 1
        image = QImage(576, 384, QImage.Format_RGBA8888)
        image.fill(0)
        painter = QPainter(image)
        window.scene.render(painter, QRectF(0, 0, 576, 384), QRectF(160, 160, 384, 256))
        painter.end()
        bits = image.bits()
        bits.setsize(image.byteCount())
        frames.append(Image.frombytes('RGBA', (576, 384), bytes(bits)))
        if any(event['type'] == 'impact' for event in battle.events):
            break
    assert visual_frames > 8
    assert records[-1]['events'][-1]['type'] == 'impact'
    impact = records[-1]['events'][-1]
    target = battle.units[1]
    distance = hypot(target.x-impact['tx'], target.y-impact['ty'])
    weapon = info['weapon']
    damage = (total_damage(weapon['damage'], weapon['modifiers']['heavy'], int(distance*256),
        weapon['cell_spread'], weapon['percent_at_max'], weapon['maximum'])
        if distance <= weapon['cell_spread'] else 0)
    assert target.hp == 10000-damage
    facings = {shot['facing'] for record in records for shot in record['projectiles']}
    assert len(facings) > 1
    folder = ROOT/'zizouqi/evidence'
    suffix = '-fv' if unit_id == 'fv' else ''
    frames[len(frames)//2].save(folder/('homing'+suffix+'-midpoint.png'))
    frames[0].save(folder/('homing'+suffix+'-path.gif'), save_all=True, append_images=frames[1:],
                   duration=80, loop=0, disposal=2)
    (folder/('engine/homing'+suffix+'-check.json')).write_text(json.dumps(dict(
        unit=unit_id, scope='Live autochess flat-ground guided projectile with real INI/VXL/SHP; '
              'moving target; not original-game capture equivalence',
        target_hp=battle.units[1].hp, visual_frames=visual_frames, records=records), indent=2)+'\n', encoding='utf-8')
    window.close()
    print(f'{len(frames)} live homing frames rendered; damage {10000-battle.units[1].hp}')


if __name__ == '__main__':
    main()
