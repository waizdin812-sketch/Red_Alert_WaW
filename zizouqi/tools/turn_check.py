"""Exercise real INI tank rotation, delayed firing and 32-facing presentation."""
import hashlib
import json
from time import perf_counter
from PIL import Image, ImageDraw
from PyQt5.QtGui import QImage
from zizouqi.assets import AssetStore, ROOT
from zizouqi.battle import Battle
from zizouqi.facing import can_fire_angle
from zizouqi.presentation import Sprites


def main():
    store = AssetStore()
    info = store.heroes['mtnk']
    assert info['rot'] > 0 and info['turret_rot'] > 0 and info['turret']
    battle = Battle()
    battle.deploy(0, 'mtnk', 0, 0, facing=2, turret=True, rot=info['rot'],
        turret_rot=info['turret_rot'], weapons=info['weapons'], armor=info['armor'])
    battle.deploy(1, 'target', 0, -2, hp=10000, weapons=[], armor='heavy')
    sprites = Sprites(store)
    frames, records, shots = [], [], []
    began = perf_counter()
    for frame in range(32):
        battle.tick(1/60)
        unit = battle.units[0]
        rendered = sprites.image('mtnk', facing=unit.facing, turret_facing=unit.turret_facing,
            body_angle=unit.body_angle, turret_angle=unit.turret_angle)
        assert rendered is not None and rendered.width() == rendered.height() == 128
        rendered = rendered.convertToFormat(QImage.Format_RGBA8888)
        bits = rendered.bits()
        bits.setsize(rendered.byteCount())
        image = Image.frombytes('RGBA', (128, 128), bytes(bits))
        box = image.getbbox()
        assert box and all(0 < v < 128 for v in box)
        cell = Image.new('RGBA', (128, 156), '#edf0f1')
        cell.alpha_composite(image)
        ImageDraw.Draw(cell).text((3, 128), f'frame {frame+1}: {unit.turret_angle}', fill='black')
        frames.append(cell)
        records.append(dict(frame=frame+1, body=unit.body_angle, turret=unit.turret_angle,
                            bbox=box, sha256=hashlib.sha256(bytes(bits)).hexdigest()))
        for event in battle.events:
            if event['type'] == 'attack' and event['source'] == unit.uid:
                assert can_fire_angle(unit.turret_angle, 0, event['weapon'])
                shots.append(dict(frame=frame+1, weapon=event['weapon']['id'],
                                  turret=unit.turret_angle, damage=event['damage']))
    elapsed = perf_counter()-began
    assert all(record['body'] == 16384 for record in records)
    assert len({record['sha256'] for record in records}) >= 5
    assert shots and shots[0]['frame'] > 1
    atlas = Image.new('RGBA', (1024, 624), '#edf0f1')
    for index, image in enumerate(frames):
        atlas.alpha_composite(image, ((index%8)*128, (index//8)*156))
    atlas.save(ROOT/'zizouqi/evidence/turret-turn.png')
    frames[0].save(ROOT/'zizouqi/evidence/turret-turn.gif', save_all=True,
                   append_images=frames[1:], duration=50, loop=0, disposal=2)
    (ROOT/'zizouqi/evidence/engine/turn-check.json').write_text(json.dumps(dict(
        unit='mtnk', rot=info['rot'], turret_rot=info['turret_rot'],
        shots=shots, frames=records, rendering_seconds=elapsed,
        scope='Current simulation with real INI/VXL; not original-game runtime comparison'),
        indent=2)+'\n', encoding='utf-8')
    print(f'Real MTNK turn: ROT={info["rot"]}, TurretROT={info["turret_rot"]}, '
          f'first shot frame={shots[0]["frame"]}, 32 rendered frames in {elapsed:.3f}s')


if __name__ == '__main__':
    main()
