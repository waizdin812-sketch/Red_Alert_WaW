"""Reduce ZEP6 armour bevel normal strength without changing colours or geometry."""
from pathlib import Path
import sys,struct,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
# Reconstruct the original per-plate normal field with 65% bevel slope.
source=(ROOT/'tools/vxl/build_zep5_plate_normals.py').read_text(encoding='utf-8-sig').split('result=bytearray(raw);')[0]
source=source.replace('direction=face-sx*axial-st*tangent','direction=face-.65*sx*axial-.65*st*tangent')
exec(compile(source,'plate_normal_field','exec'))
backup=OUT/'backup_before_reduced_armor_relief';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw);model=decode(before)
replacements={p:n for p,n in replacements.items() if p in model}
result=bytearray(raw);ss,se,sd=struct.unpack_from('<III',raw,len(raw)-92);X,Y,Z=raw[-4:-1]
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,830+ss+j*4)[0];end=struct.unpack_from('<i',raw,830+se+j*4)[0]
 if start<0:continue
 pos=830+sd+start;stop=830+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for _ in range(count):
   p=(j%X,j//X,z)
   if p in replacements:result[pos+1]=replacements[p]
   pos+=2;z+=1
  pos+=1
fixed=parse_vxl(result);after=decode(fixed)
assert after.keys()==model.keys() and all(after[p][0]==v[0] for p,v in model.items())
assert all(after[p]==v for p,v in model.items() if p not in replacements)
assert result[:830]==raw[:830] and result[-92:]==raw[-92:]
(OUT/'zep6.vxl').write_bytes(result)
hva=parse_hva((OUT/'zep6.hva').read_bytes());rd=OUT/'zep6_八方向渲染'
sheet=Image.new('RGB',(1920,880),'#20252b');draw=ImageDraw.Draw(sheet);comp=sheet.copy();cd=ImageDraw.Draw(comp)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep6_{angle:03d}.png');pic=im.crop(bb);pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);col=i%4;row=i//4
 sheet.paste(pic,(col*480+(480-pic.width)//2,row*440+(410-pic.height)//2),pic);draw.text((col*480+12,row*440+416),f'ZEP6 {angle:03d} deg / reduced bevel',fill='white')
 if angle in (0,90,180,270):
  col=angle//90
  for row,version in enumerate((before,fixed)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);comp.paste(pic,(col*480+(480-pic.width)//2,row*440+(410-pic.height)//2),pic);cd.text((col*480+12,row*440+416),f'{"BEFORE" if row==0 else "AFTER"} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep6_装甲低凸起八方向总览.png');comp.save(OUT/'zep6_装甲凸起减弱对比.png')
report={'bevel_slope_multiplier':.65,'changed_normal_voxels':sum(after[p][1]!=v[1] for p,v in model.items()),'geometry_all_colors_black_seams_and_fin_preserved':True,'sha256':hashlib.sha256(result).hexdigest()}
(OUT/'zep6_reduced_relief_report.json').write_text(json.dumps(report,indent=2));print(report)
