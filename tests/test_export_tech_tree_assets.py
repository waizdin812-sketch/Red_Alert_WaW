import pytest
from tools.export_tech_tree_assets import safe_name

def test_filename_preserves_unit_name_and_blocks_paths():
    assert safe_name('灰熊/坦克') == '灰熊_坦克'

def test_static_shp_renders_visible_pixels_and_crops():
    from tools.export_tech_tree_assets import render_shp_frame
    sheet = {'canvas_width': 4, 'canvas_height': 3, 'frames': [
        {'x': 1, 'y': 1, 'width': 2, 'height': 1, 'pixels': bytes([0, 2])}]}
    palette = [0] * 768
    palette[6:9] = [100, 150, 200]
    image = render_shp_frame(sheet, 0, palette)
    assert image.size == (1, 1)
    assert image.getpixel((0, 0)) == (100, 150, 200, 255)

def test_empty_static_shp_is_skipped():
    from tools.export_tech_tree_assets import render_shp_frame
    sheet = {'canvas_width': 2, 'canvas_height': 2, 'frames': [None]}
    assert render_shp_frame(sheet, 0, [0] * 768) is None
