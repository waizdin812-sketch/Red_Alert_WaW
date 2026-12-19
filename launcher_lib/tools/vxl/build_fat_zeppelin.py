"""Build a short, broad original airship with ZEP-derived materials."""
from pathlib import Path
from collections import defaultdict, Counter
import ast
import struct
import sys
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT = ROOT / 'extracted_mix'
reference = parse_vxl((OUT / 'zep.vxl').read_bytes())
ref = reference['limbs'][0]
# Read the very same normal table used by the renderer (no random normals).
tree = ast.parse((ROOT / 'launcher_lib/utils/render/vxl_render.py').read_text())
normals = next(ast.literal_eval(n.value) for n in ast.walk(tree)
               if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_GAME_NORMALS' for t in n.targets))
normal_tree = cKDTree(normals)
# Learn coherent gold/olive material variation from the reference hull in UV
# coordinates. Grey machinery and red fins are separate materials, not noise.
features, colors = [], []
for (x, y), column in ref['voxels'].items():
    for v in column:
        c = v['color']
        r, g, b = reference['palette'][c]
        # This stretch is uninterrupted fabric between ZEP's metal hoops.
        # Sampling the full length also transfers the old hoop shadows.
        if r > g > b and r > 45 and g > 40 and 80 <= x <= 94:
            theta = np.arctan2(v['z'] - 39, y - 29.5)
            features.append((x / 135 * 2, np.cos(theta), np.sin(theta)))
            colors.append(c)
material_tree = cKDTree(features)
# Facial markings need the complete palette: the hull-only gold filter
# discards the black eye outlines and mouth cavities.
face_features, face_colors = [], []
for (x, y), column in ref['voxels'].items():
    if x < 106:
        continue
    for v in column:
        theta = np.arctan2(v['z'] - 39, y - 29.5)
        face_features.append((x / 135 * 2, np.cos(theta), np.sin(theta)))
        face_colors.append(v['color'])
face_tree = cKDTree(face_features)
X, Y, Z = 108, 82, 82
model = {}

def put(points, directions, material):
    points = np.asarray(points, dtype=int)
    if not len(points):
        return
    directions = np.asarray(directions, dtype=float)
    directions /= np.maximum(np.linalg.norm(directions, axis=1, keepdims=True), 1e-9)
    ni = normal_tree.query(directions)[1]
    if isinstance(material, int):
        indices = np.full(len(points), material)
    else:
        indices = np.asarray(material)
    for p, c, n in zip(points, indices, ni):
        if all(0 <= p[i] < (X, Y, Z)[i] for i in range(3)):
            model[tuple(p)] = (int(c), int(n))

def ellipsoid(center, radii, material, shell=True):
    lo = np.maximum(np.floor(np.array(center) - radii - 1).astype(int), 0)
    hi = np.minimum(np.ceil(np.array(center) + radii + 1).astype(int), (X, Y, Z))
    pts = np.stack(np.meshgrid(*(np.arange(a,b) for a,b in zip(lo,hi)), indexing='ij'), axis=-1).reshape(-1,3)
    q = (pts - center) / radii
    inside = (q*q).sum(axis=1) <= 1
    if shell:
        # Retain only exterior voxels; all six exposed faces are covered.
        exterior = np.zeros(len(pts), dtype=bool)
        for axis in range(3):
            for sign in (-1,1):
                neighbor = q.copy(); neighbor[:,axis] += sign*2.5/radii[axis]
                exterior |= (neighbor*neighbor).sum(axis=1) > 1
        inside &= exterior
    pts=pts[inside]; q=q[inside]
    dirs=q / radii
    values = material(pts,q) if callable(material) else material
    put(pts,dirs,values)

def hull_material(pts,q):
    theta=np.arctan2(q[:,2],q[:,1])
    uv=np.column_stack(((q[:,0]+1),np.cos(theta),np.sin(theta)))
    fabric_uv=uv.copy()
    # Spread only clean source fabric over the entire new envelope.
    fabric_uv[:,0]=(80 + (q[:,0]+1)*7) / 135 * 2
    c=np.array(colors)[material_tree.query(fabric_uv)[1]]
    # Two steel hoops divide the envelope (x=4..104) into thirds.
    for x in (37,71):
        distance=np.abs(pts[:,0]-x)
        c[distance<=2]=55
        c[distance==2]=50
        c[distance==0]=58
    # Narrow longitudinal stringers divide the gold envelope into panels.
    seam=np.abs(np.sin(theta*6))<.045
    c[seam]=159
    # Apply the original face after structural seams, preserving its dark
    # eye contours, mouth background and individual bright teeth.
    face = uv[:,0] >= 110 / 135 * 2
    c[face] = np.array(face_colors)[face_tree.query(uv[face])[1]]
    return c

# New analytic geometry, not a scaled copy of ZEP occupancy.
# Occupied length 102 vs 136; envelope beam 60 vs ZEP's roughly 32.
ellipsoid(np.array((54,40.5,47)), np.array((50,30,27)), hull_material)
# Tail cruciform: swept red vanes clearly extend beyond the envelope.
for x in range(5,30):
    reach=int(17+17*np.sin((x-5)/25*np.pi))
    for r in range(9,reach+1):
        for t in (-1,0,1):
            for sign in (-1,1):
                color=24 if r<reach-2 else 28
                put([(x,40+t,47+sign*r)], [(0,1 if t>=0 else -1,.12*sign)], color)
                put([(x,40+sign*r,47+t)], [(0,.12*sign,1 if t>=0 else -1)], color)
# Tail hub. The bow remains the continuous hull surface.
ellipsoid(np.array((9,40.5,47)),np.array((7,8,8)),55)
# Low suspended gondola, metal keel and dark cockpit windows.
def gondola_material(p,q):
    c=np.full(len(p),55); c[q[:,2]<-.1]=58
    c[(q[:,0]>.4)&(q[:,2]>.1)]=61
    c[(q[:,0]>.48)&(q[:,2]>.3)&(np.abs(q[:,1])>.3)]=185
    return c
ellipsoid(np.array((62,40.5,14)),np.array((22,8,8)),gondola_material)
for x in (47,72):
    for y in (37,44):
        for z in range(17,27):
            put([(x,y,z)],[(0,-1 if y==37 else 1,0)],56)
# Outboard engine nacelles and red cowl rings.
for y in (8,73):
    ellipsoid(np.array((55,y,31)),np.array((16,6,6)),
              lambda p,q: np.where(p[:,0]<46,24,np.where(np.abs(p[:,0]-59)<2,50,55)))
    ellipsoid(np.array((70,y,31)),np.array((2,4,4)),61)
    for yy in range(min(y,40),max(y,40)+1):
        for z in (30,31):
            put([(55,yy,z)],[(0,0,1)],58)

# Encode canonical inclusive Westwood spans.
columns=defaultdict(list)
for (x,y,z),value in model.items():
    columns[x,y].append(z)
data=bytearray(); starts=[]; ends=[]
for y in range(Y):
    for x in range(X):
        zs=sorted(columns[x,y])
        if not zs:
            starts.append(-1); ends.append(-1); continue
        starts.append(len(data)); cursor=0; i=0
        while i<len(zs):
            a=zs[i]; b=a; i+=1
            while i<len(zs) and zs[i]==b+1:
                b=zs[i]; i+=1
            data+=bytes((a-cursor,b-a+1))
            for z in range(a,b+1): data+=bytes(model[x,y,z])
            data+=bytes((b-a+1,)); cursor=b+1
        ends.append(len(data)-1)
start_table=struct.pack(f'<{len(starts)}i',*starts)
end_table=struct.pack(f'<{len(ends)}i',*ends)
body=start_table+end_table+data
identity=(1,0,0,0,0,1,0,0,0,0,1,0)
raw=bytearray(b'Voxel Animation\0')
raw+=struct.pack('<IIIIBB',1,1,1,len(body),reference['start_palette_remap'],reference['end_palette_remap'])
raw+=b''.join(bytes(c) for c in reference['palette'])
raw+=b'BLIMP'.ljust(16,b'\0')+struct.pack('<III',0,1,2)+body
raw+=struct.pack('<IIIf12f3f3f4B',0,len(start_table),len(start_table)+len(end_table),ref['scale'],*identity,
                 -X/2,-Y/2,-Z/2,X/2,Y/2,Z/2,X,Y,Z,4)
hva=b'Blimp animation'.ljust(16,b'\0')+struct.pack('<II',1,1)+b'BLIMP'.ljust(16,b'\0')+struct.pack('<12f',*identity)
parsed=parse_vxl(raw); anim=parse_hva(hva)
decoded={(x,y,v['z']):(v['color'],v['normal']) for (x,y),col in parsed['limbs'][0]['voxels'].items() for v in col}
assert decoded==model and len(raw)==830+len(body)+92
(OUT/'blimp.vxl').write_bytes(raw); (OUT/'blimp.hva').write_bytes(hva)
# Render both models with identical palette, lighting and camera settings.
comparison=Image.new('RGB',(640,400),'#20252b'); draw=ImageDraw.Draw(comparison)
for row,angle in enumerate((0,90,180,270)):
    for col,(name,v,h) in enumerate((('ZEP',reference,parse_hva((OUT/'zep.hva').read_bytes())),('BLIMP',parsed,anim))):
        im=VxlRenderer.render_vxl(v,hva_result=h,rotation_deg=angle)
        assert im is not None and im.getchannel('A').getbbox()
        if name=='BLIMP':
            im.save(OUT/f'blimp_{angle}.png')
            if angle==0:
                preview=Image.new('RGB',(max(151,im.width+24),max(139,im.height+44)),'#20252b')
                preview.paste(im,((preview.width-im.width)//2,8),im)
                ImageDraw.Draw(preview).text((12,preview.height-30),'BLIMP side view',fill='#dddddd')
                preview.save(OUT/'blimp.png')
        comparison.paste(im,(col*320+100,row*100+8),im)
        draw.text((col*320+12,row*100+80),f'{name} {angle} deg',fill='white')
comparison.save(OUT/'blimp_zep_comparison.png')
comparison.crop((80,0,540,100)).resize((1380,300),Image.Resampling.NEAREST).save(OUT/'blimp_face_comparison.png')
print(f'Created {len(model)} voxels; grid {X}x{Y}x{Z}; VXL {len(raw)} bytes; exact round-trip passed')
print('Material counts:',Counter(c for c,n in model.values()).most_common(15))
