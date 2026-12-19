import struct
import pytest
from tools.savegame_visualizer import decode_contents, extract_world, decode_tmp


def test_decode_rejects_truncated_block():
    with pytest.raises(ValueError,match='truncated'):
        decode_contents(struct.pack('<II',100,65536)+b'bad')


def test_extract_requires_full_interface_signature():
    data=bytearray(2048)
    o=100
    struct.pack_into('<4I',data,o,0x7e4eec,0x7e4ed0,0x7e4ec8,0x7e4ec0)
    struct.pack_into('<hh',data,o+0x24,3,4)
    struct.pack_into('<i',data,o+0x38,17)
    data[o+0x11a]=2;data[o+0x11b]=5
    struct.pack_into('<I',data,1000,0x7e4eec)
    result=extract_world(bytes(data))
    assert len(result['cells'])==1
    assert result['cells'][0]['tile']==17
    assert result['cells'][0]['level']==5


def test_tmp_diamond_decodes_real_pixel_count():
    header=struct.pack('<4iI',1,1,60,30,20)
    data=header+bytes(52)+bytes([7])*900
    tile=decode_tmp(data,0,bytes(range(256))*3)
    assert tile.size==(60,30)
    assert sum(a>0 for *_,a in tile.getdata())==900


def test_tmp_extra_pixels_are_composited():
    header=struct.pack('<4iI',1,1,60,30,20)
    fields=struct.pack('<9iI',0,0,0,0,0,0,-2,2,2,1)+bytes(12)
    tile=decode_tmp(header+fields+bytes([7])*900+bytes([8])*4,0,bytes([20])*768)
    assert tile.height==32


def test_saved_theater_is_read_before_scenario_filename():
    from tools.savegame_visualizer import saved_theater
    raw=bytes(20)+struct.pack('<I',1)+b'8DIAMETER.MAP\0'+bytes(300)
    assert saved_theater(raw)=='snow'


def test_uniform_terrain_has_no_dark_seams_after_scaling(tmp_path,monkeypatch):
    from tools import savegame_visualizer as module
    from PIL import Image
    raw=struct.pack('<4iI',1,1,60,30,20)+bytes(52)+bytes([7])*900
    class Assets:
        root=tmp_path
        warnings=[]
        def get(self,name):
            if name.endswith('.pal'):return bytes([50])*768,'test'
            if name=='clear.tem':return raw,'test'
            return None,None
    monkeypatch.setattr(module,'tile_names',lambda *args:['clear.tem'])
    cells=[dict(x=x,y=y,level=0,tile=0,subtile=0) for x in range(5) for y in range(5)]
    module.render(dict(cells=cells,objects=[]),Assets(),tmp_path,scale=.5)
    image=Image.open(tmp_path/'snapshot.png')
    # Native center of the uniform diamond, far from external map boundaries.
    crop=image.crop((160,135,170,145))
    assert all(pixel==(200,200,200) for pixel in crop.getdata())
