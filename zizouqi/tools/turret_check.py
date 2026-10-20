"""Real VXL direction atlas and static current-executable rotation evidence."""
import hashlib
import json
from PIL import Image, ImageDraw
from PyQt5.QtGui import QImage
from zizouqi.assets import AssetStore, ROOT
from zizouqi.presentation import Sprites


def main():
    import pefile
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    raw = (ROOT/'gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba':
        raise ValueError('Unverified executable build')
    store = AssetStore()
    assert store.heroes['mtnk']['turret']
    sprites = Sprites(store)
    atlas = Image.new('RGBA', (1024, 4*148), '#eceff0')
    draw = ImageDraw.Draw(atlas)
    records = []
    for row in range(4):
        for column in range(8):
            owner = row % 2
            body, turret = (2, column) if row < 2 else (column, column)
            image = sprites.image('mtnk', facing=body, owner=owner, turret_facing=turret)
            assert image is not None and image.size().width() == 128 and image.height() == 128
            image = image.convertToFormat(QImage.Format_RGBA8888)
            bits = image.bits()
            bits.setsize(image.byteCount())
            frame = Image.frombytes('RGBA', (128, 128), bytes(bits))
            box = frame.getbbox()
            assert box and box[0] > 0 and box[1] > 0 and box[2] < 128 and box[3] < 128
            atlas.alpha_composite(frame, (column*128, row*148))
            draw.text((column*128+4, row*148+130), f'body={body} turret={turret}', fill='black')
            records.append(dict(body=body, turret=turret, owner=owner, bbox=box,
                                sha256=hashlib.sha256(bytes(bits)).hexdigest()))
    for row in range(2):
        assert len({r['sha256'] for r in records[row*8:row*8+8]}) == 8
    atlas.save(ROOT/'zizouqi/evidence/turret-directions.png')
    pe = pefile.PE(data=raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
        ('unit_rotation', 0x736990, 0x200),
        ('unit_rotation_rates', 0x735566, 0x2C),
        ('turret_rate_fallback', 0xC2D4AF, 0x18),
        ('turret_rot_ini_read', 0x713732, 0x1A),
        ('facing_set_desired', 0x4C9220, 0xDD),
        ('facing_current', 0x4C93D0, 0x97),
        ('facing_set_rot', 0x4C9680, 0x19),
        ('unit_fire_angle_gate', 0x74125C, 0xA4)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
            instruction=i.mnemonic+' '+i.op_str) for i in decoder.disasm(
                pe.get_data(address-pe.OPTIONAL_HEADER.ImageBase, length), address)]
    (ROOT/'zizouqi/evidence/engine/turret-check.json').write_text(json.dumps(dict(
        sha256=digest, instructions=instructions, frames=records,
        scope='Static Unit rotation function; real-resource software-rendered atlas. '
              'Not a comparison against original engine frames or turn-speed equivalence.'),
        indent=2)+'\n', encoding='utf-8')
    print('32 real VXL body/turret frames nonblank, distinct and unclipped')


if __name__ == '__main__':
    main()
