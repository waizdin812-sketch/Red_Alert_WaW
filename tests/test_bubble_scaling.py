import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtGui, QtWidgets

from launcher_lib.ui.dialog import BubbleWidget
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.mark.parametrize('embedded', [True, False])
def test_bubble_scales_rich_text_and_image_without_compounding(tmp_path, embedded):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    image = QtGui.QImage(120, 60, QtGui.QImage.Format_RGB32)
    image.fill(QtGui.QColor('red'))
    path = tmp_path / 'tip.png'
    assert image.save(str(path))
    parent = QtWidgets.QWidget()
    bubble = BubbleWidget(parent, embedded)
    bubble.setText('<p><span style="font-size:18pt;color:#ff0000">Tip</span></p>'
                   '<img src="%s">' % path.as_posix())
    original = bubble._text
    baseline = None
    for factor in (1, 0.5, 1.5, 1, 1):
        bubble.apply_visual_metrics(ThemeMetrics(VisualScale(1600 / 1.5 * factor)))
        assert bubble._font.pointSizeF() == pytest.approx(13 * factor)
        assert bubble._text == original
        doc = bubble._cached_doc
        block = doc.begin()
        images, sizes = [], []
        while block.isValid():
            iterator = block.begin()
            while not iterator.atEnd():
                fmt = iterator.fragment().charFormat()
                if fmt.isImageFormat():
                    images.append((fmt.toImageFormat().width(), fmt.toImageFormat().height()))
                elif fmt.fontPointSize() > 0:
                    sizes.append(fmt.fontPointSize())
                iterator += 1
            block = block.next()
        assert images == [(96 * factor, 48 * factor)]
        assert 18 * 0.85 * factor in sizes
        if factor == 1:
            baseline = baseline or bubble.size()
            assert bubble.size() == baseline
        bubble.grab()
    bubble.close()
    parent.close()
