"""RA2 action playback using the launcher's SHP and sequence implementations."""
from PyQt5.QtGui import QImage
from collections import OrderedDict
from PyQt5.QtGui import QImage, QColor, qRgba
from launcher_lib.utils.formats.shp import parse_shp_newformat
from .sequence import sequence_frames, action_frame
from .weapons import SIMULATION_FPS


class Sprites:
    def __init__(self, store):
        self.store = store
        self.sheets = {}
        self.images = OrderedDict()
        # Keep the voxel palette separate from cameo/infantry palettes.  The
        # vehicle renderer consumes unittem.pal; cameo.pal is only for cards.
        raw = store.read('unittem.pal')
        self.palette = [(value & 63) << 2 for value in raw] if raw else None
        cameo_raw = store.read('cameo.pal')
        self.cameo_palette = [(value & 63) << 2 for value in cameo_raw] if cameo_raw else None

    def sheet(self, unit_id):
        if unit_id not in self.sheets:
            image = self.store.unit(unit_id).get('image', unit_id)
            art = self.store.art.get(image, {})
            raw = self.store.read(image + '.shp')
            parsed = parse_shp_newformat(raw) if raw else None
            if parsed is None:
                # Uploaded/converted packs may replace SHP with an RGBA sheet.
                for suffix in ('.png', '.webp'):
                    raw_sheet = self.store.read(image + suffix)
                    if raw_sheet:
                        sheet = QImage.fromData(bytes(bytearray(raw_sheet)))
                        if not sheet.isNull():
                            parsed = {'frames': [{'pixels': sheet.constBits().tobytes(),
                                                  'width': sheet.width(),
                                                  'height': sheet.height(),
                                                  'x': 0, 'y': 0}],
                                      'canvas_width': sheet.width(),
                                      'canvas_height': sheet.height()}
                        break
            sequence = self.store.art.get(art.get('sequence', ''), {})
            self.sheets[unit_id] = (parsed, sequence)
        return self.sheets[unit_id]

    def image(self, unit_id, action='ready', facing=2, elapsed=0., owner=0, turret_facing=None,
              body_angle=None, turret_angle=None):
        if self.store.heroes.get(unit_id, {}).get('kind') == 'vehicle':
            if body_angle is not None:
                facing = ((body_angle+1024)//2048 % 32)/4
            if turret_angle is not None:
                turret_facing = ((turret_angle+1024)//2048 % 32)/4
            return self.voxel(unit_id, facing, owner, turret_facing)
        sheet, sequence = self.sheet(unit_id)
        if not sheet or not self.palette:
            return None
        action_value = sequence.get(action, sequence.get('ready', '0,1,1'))
        # Infantry SHP starts at south; simulation heading zero is north.
        direction = (facing+4) % 8
        indices = sequence_frames(action_value, direction, len(sheet['frames']))
        if not indices:
            indices = sequence_frames(sequence.get('ready', '0,1,1'), direction,
                                      len(sheet['frames']))
        if not indices:
            return None
        frame_number = action_frame(action, elapsed, SIMULATION_FPS)
        index = indices[min(frame_number, len(indices)-1) if action in ('die1', 'fireup', 'secondaryfire')
                        else frame_number % len(indices)]
        key = (unit_id, index, owner)
        if key in self.images:
            self.images.move_to_end(key)
            return self.images[key]
        frame = sheet['frames'][index]
        if not frame:
            return None
        width, height = sheet['canvas_width'], sheet['canvas_height']
        image = QImage(width, height, QImage.Format_ARGB32)
        image.fill(0)
        team = QColor('#2684ff' if owner == 0 else '#f04356')
        colors = []
        for color in range(256):
            if color == 0:
                colors.append(0)
            elif 16 <= color < 32:
                strength = .25 + .75*(color-16)/15
                colors.append(qRgba(int(team.red()*strength), int(team.green()*strength),
                                    int(team.blue()*strength), 255))
            elif color == 1:
                colors.append(qRgba(0, 0, 0, 80))
            else:
                colors.append(qRgba(*self.palette[color*3:color*3+3], 255))
        indexed = QImage(frame['pixels'], frame['width'], frame['height'],
                         frame['width'], QImage.Format_Indexed8)
        indexed.setColorTable(colors)
        from PyQt5.QtGui import QPainter
        painter = QPainter(image)
        painter.drawImage(frame['x'], frame['y'], indexed)
        painter.end()
        self.images[key] = image
        if len(self.images) > 512:
            self.images.popitem(last=False)
        return image

    def voxel(self, unit_id, facing, owner, turret_facing=None):
        from launcher_lib.utils.basereader import MixReader
        from launcher_lib.utils.formats.palette import load_vpl_from_bytes
        if turret_facing is None or not self.store.heroes.get(unit_id, {}).get('turret'):
            turret_facing = facing
        key = ('vxl', unit_id, facing, turret_facing, owner)
        if key in self.images:
            self.images.move_to_end(key)
            return self.images[key]
        name = self.store.unit(unit_id).get('image', unit_id)
        if unit_id not in self.sheets:
            parts = []
            for suffix in ('', 'tur', 'barl'):
                raw = self.store.read(name+suffix+'.vxl')
                hva = self.store.read(name+suffix+'.hva')
                if raw:
                    parts.append((MixReader._parse_vxl(raw), MixReader._parse_hva(hva) if hva else None))
            self.sheets[unit_id] = parts
        parts = self.sheets[unit_id]
        if not parts:
            return None
        raw_vpl = self.store.read('voxels.vpl')
        rendered = MixReader.render_vxl(parts[0][0], canvas_size=128,
            rotation_deg=(225+facing*45)%360, hva_result=parts[0][1],
            turret_rotation_deg=(turret_facing-facing)*45, crop=False,
            extra_vxls=parts[1:], external_palette=self.palette,
            external_vpl=load_vpl_from_bytes(raw_vpl) if raw_vpl else None,
            remap_color='blue' if owner == 0 else 'red')
        if rendered is None:
            return None
        rendered = rendered.convert('RGBA')
        result = QImage(rendered.tobytes(), rendered.width, rendered.height,
                        rendered.width*4, QImage.Format_RGBA8888).copy()
        self.images[key] = result
        if len(self.images) > 512:
            self.images.popitem(last=False)
        return result

    def effect(self, name, elapsed, facing=0, projectile=False):
        art = self.store.art.get(name, {})
        image_name = art.get('image', name)
        key = ('effect', image_name)
        if key not in self.sheets:
            raw = self.store.read(image_name+'.shp')
            self.sheets[key] = parse_shp_newformat(raw) if raw else None
        sheet = self.sheets[key]
        if not sheet:
            return None
        frames = sheet['frames']
        index = (int(facing*len(frames)/8)%len(frames) if projectile
                 else int(elapsed*15))
        if index >= len(frames):
            return None
        frame = frames[index]
        if not frame:
            return None
        palette_name = art.get('custompalette', 'anim' if not projectile else 'unittem')
        raw = self.store.read(palette_name+'.pal') or self.store.read('unittem.pal')
        if not raw or len(raw) < 768:
            return None
        colors = [0] + [qRgba(*[(v & 63)<<2 for v in raw[i*3:i*3+3]], 255) for i in range(1,256)]
        indexed = QImage(frame['pixels'], frame['width'], frame['height'], frame['width'], QImage.Format_Indexed8)
        indexed.setColorTable(colors)
        result = QImage(sheet['canvas_width'], sheet['canvas_height'], QImage.Format_ARGB32)
        result.fill(0)
        from PyQt5.QtGui import QPainter
        painter = QPainter(result)
        painter.drawImage(frame['x'], frame['y'], indexed)
        painter.end()
        return result
