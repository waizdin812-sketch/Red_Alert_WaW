"""Build BLIMP2: an IS2-inspired plated armoured derivative of BLIMP."""
from pathlib import Path
from collections import defaultdict, Counter
import ast
import struct
import sys
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT = ROOT / 'extracted_mix'
armor_reference = parse_vxl((OUT / 'is2.vxl').read_bytes())
armor_colors = Counter(v['color'] for limb in armor_reference['limbs'] for col in limb['voxels'].values() for v in col)
assert all(c in armor_colors for c in (73,74,75,76,55,61))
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
    if material is hull_material:
        theta=np.arctan2(q[:,2],q[:,1])
        angle=(np.floor((theta+np.pi)/(np.pi/6))+.5)*(np.pi/6)-np.pi
        radial=np.sqrt(q[:,1]**2+q[:,2]**2)
        dirs[:,1]=np.cos(angle)*radial/radii[1]
        dirs[:,2]=np.sin(angle)*radial/radii[2]
        # Axial plate facets catch the light as separate hard steel panels.
        dirs[:,0]=np.round(dirs[:,0]*150)/150
    values = material(pts,q) if callable(material) else material
    put(pts,dirs,values)

def hull_material(pts,q):
    theta=np.arctan2(q[:,2],q[:,1])
    # IS2's olive armour colours, laid out as large overlapping steel plates.
    # Stagger the axial joints on alternating circumferential rows.
    sector=np.floor((theta+np.pi)/(np.pi/6)).astype(int)
    shifted=pts[:,0]+(sector%2)*7
    plate=np.floor(shifted/14).astype(int)
    phase=shifted%14
    angular=(theta+np.pi)%(np.pi/6)
    c=np.array((73,74,75,74,76,73))[(plate+sector*3)%6]
    # Dark recessed joints with a thin lighter bevel alongside each plate.
    c[(phase<=1)|(angular<.035)]=59
    c[(phase==2)|((angular>=.035)&(angular<.075))]=72
    # Steel fasteners are discrete pairs, not randomly scattered highlights.
    rivet=((phase==3)|(phase==11)) & ((angular>.11)&(angular<.15))
    c[rivet]=55
    # Keep BLIMP's two broad structural hoops, now reinforced metal frames.
    for x in (37,71):
        d=np.abs(pts[:,0]-x)
        c[d<=2]=55
        c[d==2]=73
        c[d==0]=59
    # Small Soviet red identification panels on the dorsal plates.
    red=(pts[:,0]>44)&(pts[:,0]<61)&(q[:,2]>.92)&(np.abs(q[:,1])<.19)
    c[red]=27
    # Retain the established face only where it defines eyes or teeth;
    # the surrounding bow stays armour rather than gold fabric.
    uv=np.column_stack(((q[:,0]+1),np.cos(theta),np.sin(theta)))
    face=uv[:,0]>=110/135*2
    fc=np.array(face_colors)[face_tree.query(uv[face])[1]]
    keep=(fc==61)|((fc>=185)&(fc<=190))
    indices=np.flatnonzero(face)
    c[indices[keep]]=fc[keep]
    return c

# New analytic geometry, not a scaled copy of ZEP occupancy.
# Occupied length 102 vs 136; envelope beam 60 vs ZEP's roughly 32.
ellipsoid(np.array((54,40.5,47)), np.array((50,30,27)), hull_material)
# Tail cruciform: swept red vanes clearly extend beyond the envelope.
for x in range(5,30):
    # Swept triangular red fins with a thick root and a knife-like edge.
    reach=int(np.interp(x,(5,14,29),(18,35,18)))
    for r in range(9,reach+1):
        half_thickness=max(1,int(round(6-4*(r-9)/max(1,reach-9))))
        for t in range(-half_thickness,half_thickness+1):
            for sign in (-1,1):
                color=24 if r<reach-2 else 28
                put([(x,40+t,47+sign*r)], [(0,1 if t>=0 else -1,.18*sign)], color)
                put([(x,40+sign*r,47+t)], [(0,.18*sign,1 if t>=0 else -1)], color)
# Tail hub. The bow remains the continuous hull surface.
ellipsoid(np.array((9,40.5,47)),np.array((7,8,8)),55)
# Low suspended gondola, metal keel and dark cockpit windows.
def gondola_material(p,q):
    c=np.full(len(p),74); c[q[:,2]<-.1]=59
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
              lambda p,q: np.where(p[:,0]<46,27,np.where(np.abs(p[:,0]-59)<2,55,75)))
    ellipsoid(np.array((70,y,31)),np.array((2,4,4)),61)
    for yy in range(min(y,40),max(y,40)+1):
        for z in (30,31):
            put([(55,yy,z)],[(0,0,1)],58)

# Three-voxel external armour shell, including structural hoops. Fill each
# extrusion step so the plate has solid, visible sidewalls at the bare bow.
plate_cent=np.array((54,40.5,47))
plate_radii=np.array((50,30,27))
raised={}
for point,(color,normal) in list(model.items()):
    if color not in (72,73,74,75,76,55,59,27):
        continue
    q=(np.array(point)-plate_cent)/plate_radii
    if np.dot(q,q)<.93 or point[2]<22 or point[0]>=82:
        continue
    direction=q/plate_radii
    direction/=np.linalg.norm(direction)
    thickness=2 if color==59 else 3
    for depth in np.arange(.5,thickness+.25,.5):
        target=tuple(np.array(point)+np.rint(direction*depth).astype(int))
        if target[0]<82 and all(0<=target[i]<(X,Y,Z)[i] for i in range(3)):
            raised[target]=(color,normal)
for point,value in raised.items():
    if point not in model:
        model[point]=value

# Restore the complete original rounded head, including material and normals.
# Remove raised plate geometry too, so no armour remains on the face.
HEAD_START=82
base_head=parse_vxl((OUT/'blimp.vxl').read_bytes())
model={point:value for point,value in model.items() if point[0]<HEAD_START}
for limb in base_head['limbs']:
    for (x,y),column in limb['voxels'].items():
        if x>=HEAD_START:
            for voxel in column:
                model[x,y,voxel['z']]=(voxel['color'],voxel['normal'])

# Dark-gray cut edge at the exposed armour/bare-head junction. Only the
# protruding section is painted; the original head remains untouched.
cut_normal=int(normal_tree.query((1.,0.,0.))[1])
cut_edge=[]
for point in list(model):
    x,y,z=point
    if x==HEAD_START-1 and z>=22 and (x+1,y,z) not in model:
        model[point]=(58,cut_normal)
        cut_edge.append(point)
assert cut_edge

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
raw+=b'BLIMP2'.ljust(16,b'\0')+struct.pack('<III',0,1,2)+body
raw+=struct.pack('<IIIf12f3f3f4B',0,len(start_table),len(start_table)+len(end_table),ref['scale'],*identity,
                 -X/2,-Y/2,-Z/2,X/2,Y/2,Z/2,X,Y,Z,4)
hva=b'Blimp2 armor'.ljust(16,b'\0')+struct.pack('<II',1,1)+b'BLIMP2'.ljust(16,b'\0')+struct.pack('<12f',*identity)
parsed=parse_vxl(raw); anim=parse_hva(hva)
decoded={(x,y,v['z']):(v['color'],v['normal']) for (x,y),col in parsed['limbs'][0]['voxels'].items() for v in col}
assert decoded==model and len(raw)==830+len(body)+92
(OUT/'blimp2.vxl').write_bytes(raw); (OUT/'blimp2.hva').write_bytes(hva)
# Compare the base airship, armoured derivative and its tank reference.
base=parse_vxl((OUT/'blimp.vxl').read_bytes())
base_hva=parse_hva((OUT/'blimp.hva').read_bytes())
comparison=Image.new('RGB',(720,480),'#20252b'); draw=ImageDraw.Draw(comparison)
labels=['基洛夫空艇二型','装甲基洛夫空艇','基洛夫空艇']
label_font=ImageFont.truetype(str(Path.home()/'.local/share/fonts/NotoSansSC.ttf'),18)
models=[('BLIMP',base,base_hva,None),('BLIMP2',parsed,anim,None)]
extra=[]
for suffix in ('tur','barl'):
    p=OUT/f'is2{suffix}.vxl'
    if p.exists():
        extra.append((parse_vxl(p.read_bytes()),parse_hva((OUT/f'is2{suffix}.hva').read_bytes())))
models.append(('ZEP',parse_vxl((OUT/'zep.vxl').read_bytes()),parse_hva((OUT/'zep.hva').read_bytes()),None))
for row,angle in enumerate((0,90,180,270)):
    for col,(name,v,h,extras) in enumerate(models):
        im=VxlRenderer.render_vxl(v,hva_result=h,extra_vxls=extras,rotation_deg=angle,
             remap_color='red',pal_path=str(OUT/'unittem.pal'),vpl_path=str(OUT/'voxels.vpl'))
        assert im is not None and im.getchannel('A').getbbox()
        if name=='BLIMP2':
            im.save(OUT/f'blimp2_{angle}.png')
            if angle==0:
                preview=Image.new('RGB',(max(180,im.width+24),max(150,im.height+44)),'#20252b')
                preview.paste(im,((preview.width-im.width)//2,8),im)
                ImageDraw.Draw(preview).text((12,preview.height-25),'BLIMP2 - Armored airship',fill='#dddddd')
                preview.save(OUT/'blimp2.png')
        comparison.paste(im,(col*240+(240-im.width)//2,row*120+8),im)
for col,label in enumerate(labels):
    width=draw.textlength(label,font=label_font)
    draw.text((col*240+(240-width)/2,450),label,font=label_font,fill='white')
comparison.save(OUT/'blimp2_comparison.png')
comparison.resize((1440,960),Image.Resampling.NEAREST).save(OUT/'blimp2_comparison_2x.png')
print(f'Created BLIMP2: {len(model)} voxels; grid {X}x{Y}x{Z}; VXL {len(raw)} bytes; exact round-trip passed')
print('Material counts:',Counter(c for c,n in model.values()).most_common(15))
