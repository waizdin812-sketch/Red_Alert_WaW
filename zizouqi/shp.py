"""SHP adapter using the launcher's tested RA2 parser."""
from launcher_lib.utils.formats.shp import parse_shp_newformat


class ShpImage:
    def __init__(self, data):
        parsed = parse_shp_newformat(data)
        if not parsed:
            raise ValueError('invalid SHP')
        self.width = parsed['canvas_width']
        self.height = parsed['canvas_height']
        self.frames = parsed['frames']
        self.count = len(self.frames)

    def frame(self, index):
        frame = self.frames[index]
        canvas = bytearray(self.width * self.height)
        if frame:
            for row in range(frame['height']):
                y = frame['y'] + row
                if y >= self.height:
                    break
                x = frame['x']
                count = min(frame['width'], self.width - x)
                if count > 0:
                    start = row * frame['width']
                    canvas[y*self.width+x:y*self.width+x+count] = frame['pixels'][start:start+count]
        return bytes(canvas)


def load_palette(data):
    if len(data) != 768:
        raise ValueError('invalid palette')
    return bytes((v & 63) << 2 for v in data)


def to_qimage(pixels, width, height, palette):
    from PyQt5.QtGui import QImage, qRgb
    image = QImage(pixels, width, height, width, QImage.Format_Indexed8)
    image.setColorTable([qRgb(*palette[i:i+3]) for i in range(0,768,3)])
    return image.copy()


def qimage_from_store(store, name, index=0):
    data = store.read(name)
    if data is None or store.palette is None:
        return None
    image = ShpImage(data)
    return to_qimage(image.frame(index), image.width, image.height, store.palette)
