"""Generate indexed TS SHP and a 50% translucent animation definition."""
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

def generate(palette):
    colors = [tuple(min(255, c * 4) for c in palette[i:i+3]) for i in range(0, 768, 3)]
    def nearest(rgb):
        return min(range(2, 256), key=lambda i: sum((a-b)**2 for a,b in zip(colors[i],rgb)))
    indexes = [nearest(c) for c in [(75,175,220),(125,220,255),(210,245,255)]]
    w,h,n=48,64,16
    frames=[]
    for frame in range(n):
        pixels=bytearray(w*h)
        for y in range(h):
            for x in range(w):
                nx,ny=(x-23.5)/18,(y-31.5)/27
                r=nx*nx+ny*ny
                if r>1: continue
                edge=r>0.85
                longitude=abs(nx-math.sin(frame*2*math.pi/n)*math.sqrt(max(0,1-ny*ny)))<0.045
                latitude=abs(ny+0.12)<0.025 and abs(nx)<0.95
                pixels[y*w+x]=indexes[2 if edge else 1 if longitude or latitude else 0]
        frames.append(bytes(pixels))
    offset=8+n*24
    headers=[]
    for pixels in frames:
        headers.append(struct.pack('<4H4I',0,0,w,h,0,0,0,offset))
        offset+=len(pixels)
    return struct.pack('<4H',0,w,h,n)+b''.join(headers)+b''.join(frames)

ART = '''[WAWSHLD]
Image=WAWSHLD
Rate=4
Start=0
End=15
LoopStart=0
LoopEnd=15
LoopCount=-1
Translucency=50
UseNormalLight=yes
Layer=air
Shadow=no
Damage=0
YDrawOffset=-15
'''

def main():
    from zizouqi.assets import AssetStore
    from launcher_lib.utils.formats.shp import parse_shp_newformat
    store=AssetStore(ROOT,load_rules=False)
    palette=store.read('anim.pal')
    if not palette or len(palette)!=768: raise RuntimeError('anim.pal missing')
    out=ROOT/'launcher_lib/core/patch/infantry_shield_assets'
    out.mkdir(exist_ok=True)
    shp=generate(palette)
    decoded=parse_shp_newformat(shp)
    assert len(decoded['frames'])==16 and all(f and len(f['pixels'])==48*64 for f in decoded['frames'])
    (out/'WAWSHLD.shp').write_bytes(shp)
    (out/'art.ini').write_text(ART,encoding='ascii')
    (out/'anim.pal').write_bytes(palette)
    print('Generated',len(shp),'bytes;',out)

if __name__=='__main__':main()
