"""Cached scaling for the shared full-page background pixmap.

Several embedded pages paint the same large background image on every
``paintEvent`` using ``QPainter.SmoothPixmapTransform``.  Smooth-scaling a
full-window pixmap on every repaint is a measurable cost while scrolling or
resizing, so the scaled result is cached per widget and only recomputed when
the target size (or the source pixmap) changes.
"""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap


def cached_scaled_pixmap(widget, source, width, height):
    """Return ``source`` scaled to ``width``x``height``, cached on ``widget``.

    Returns a null ``QPixmap`` when scaling is not possible (no source or a
    non-positive target size); callers should fall back to a direct draw.
    """
    if source is None or source.isNull() or width <= 0 or height <= 0:
        return QPixmap()
    cache = getattr(widget, '_bg_scaled_cache', None)
    if cache is None:
        cache = {}
        widget._bg_scaled_cache = cache
    key = (id(source), width, height)
    scaled = cache.get(key)
    if scaled is None:
        scaled = source.scaled(
            width, height, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        # Only the current size is useful; drop older entries.
        cache.clear()
        cache[key] = scaled
    return scaled
