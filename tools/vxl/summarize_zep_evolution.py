from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
BASE=ROOT/'extracted_mix'/'\u57fa\u6d1b\u592b\u7d20\u6750\u5236\u4f5c';REF=BASE/'reference'
OUT=ROOT/'output'/'zep-evolution';OUT.mkdir(parents=True,exist_ok=True)
W,H=2800,2520
im=Image.new('RGB',(W,H),'#101820');d=ImageDraw.Draw(im)
font='C:/Windows/Fonts/msyh.ttc';bold='C:/Windows/Fonts/msyhbd.ttc'
def txt(x,y,t,size=28,color='#d5dfe8',b=False):d.text((x,y),t,font=ImageFont.truetype(bold if b else font,size),fill=color)
def card(box,fill='#1a2631'):d.rounded_rectangle(box,18,fill=fill,outline='#344655',width=2)
def model(path,hva,box,angle=0):
 v=parse_vxl(path.read_bytes());h=parse_hva(hva.read_bytes())
 r=VxlRenderer.render_vxl(v,hva_result=h,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=512,crop=False)
 bb=r.getchannel('A').getbbox();r=r.crop(bb);x,y,w,h=box;s=min(w/r.width,h/r.height);r=r.resize((int(r.width*s),int(r.height*s)),Image.Resampling.NEAREST);im.paste(r,(int(x+(w-r.width)/2),int(y+(h-r.height)/2)),r)
txt(70,45,'\u57fa\u6d1b\u592b\u6539\u9020\u6f14\u53d8',64,b=True,color='#ffffff');txt(74,130,'ZEP2 \u2192 ZEP3 \u2192 ZEP4 \u2192 ZEP5 \u2192 ZEP6',36,color='#e6b95f')
txt(74,190,'\u57fa\u4e8e\u73b0\u5b58 VXL / HVA\u3001\u4fee\u6539\u811a\u672c\u4e0e\u4e2d\u95f4\u5907\u4efd\u6574\u7406 \u00b7 \u6a21\u578b\u5b9e\u6e32\u67d3 \u00b7 2026.11.21',25,color='#93a6b6')
versions=[('ZEP2','\u88c5\u7532\u5316\u57fa\u7840\u7248',['\u8986\u76d6\u5206\u5757\u88c5\u7532\u3001\u51f8\u8d77\u8fb9\u7f18','\u79fb\u9664\u5c3e\u6bb5\u7a81\u51fa\u7684\u73af\u5f62\u531d\u5e26']),('ZEP3','\u5149\u7167\u4e0e\u6cd5\u7ebf\u5e73\u6ed1',['\u4ece\u539f\u7248\u8247\u8eab\u8fc1\u79fb\u5e73\u6ed1\u6cd5\u7ebf','\u4fdd\u6301\u6a21\u578b\u5f62\u72b6\u3001\u914d\u8272\u4e0d\u53d8']),('ZEP4','\u88c5\u7532\u6e10\u6df1\u4e0e\u63a5\u7f1d',['\u88c5\u7532\u6cbf\u8f74\u5411\u9010\u5757\u5411\u8247\u9996\u538b\u6697','\u7ec6\u5316\u677f\u7f1d\u4e0e\u8fb9\u7f18\u8272\u5f69']),('ZEP5','\u88c5\u7532\u539a\u5ea6\u5851\u9020',['\u4e3a\u5404\u5757\u88c5\u7532\u5efa\u7acb\u72ec\u7acb\u9762\u6cd5\u7ebf','\u51f9\u7f1d\u3001\u5012\u89d2\u3001\u677f\u9762\u5206\u5c42\u53d7\u5149']),('ZEP6','\u7ed3\u6784\u91cd\u5851\u4e0e\u53cd\u590d\u7cbe\u4fee',['\u52a0\u5165\u80cc\u9ccd\u3001\u653e\u5927\u5e76\u5bf9\u79f0\u6da1\u6247','\u52a0\u5165\u5c16\u89d2\uff0c\u5b8c\u5584\u8fb9\u754c\u548c\u6750\u8d28'])]
for i,(name,title,notes) in enumerate(versions):
 x=70+i*540;card((x,260,x+510,1080));txt(x+25,285,name,45,'#e6b95f',True);txt(x+25,350,title,27,b=True)
 p=BASE/(name.lower()+'.vxl');hv=BASE/(name.lower()+'.hva')
 model(p,hv,(x+20,415,470,235),0);model(p,hv,(x+20,680,470,205),135)
 txt(x+25,920,notes[0],23);txt(x+25,965,notes[1],23)
 txt(x+25,1030,'\u659c\u89c6 / \u4fa7\u89c6 \u00b7 \u540c\u89c6\u89d2\u5bf9\u7167',19,'#859ba9')
txt(70,1125,'ZEP6 \u7684\u7ec6\u5316\u8fc7\u7a0b',42,b=True,color='#ffffff');txt(72,1185,'\u6309\u4fee\u6539\u811a\u672c\u4e0e\u5907\u4efd\u987a\u5e8f\u5f52\u7eb3\uff1b\u540c\u4e00\u7248\u672c\u5185\u4fdd\u7559\u591a\u8f6e\u8bd5\u6539\u548c\u56de\u8c03\u3002',25,color='#93a6b6')
steps=[('01','\u80cc\u9ccd\u91cd\u505a','\u9876\u90e8\u706f\u5ea7\u66ff\u6362\u4e3a\u7ea2\u8272\u80cc\u9ccd','\u7ee7\u7eed\u6539\u4e3a\u76f4\u89d2\u8f6e\u5ed3\u3001\u6839\u90e8\u6e10\u539a'),('02','\u8247\u8eab\u4e0e\u5c3e\u90e8','\u88c5\u7532\u5012\u89d2\u5f3a\u5ea6\u964d\u81f3\u539f\u6765\u7684 65%','\u9876\u90e8\u63a5\u7f1d\u538b\u9ed1\uff0c\u5c3e\u7ffc\u52a0\u539a\u5e76\u6062\u590d\u5c3e\u90e8\u8247\u8eab'),('03','\u524d\u7f18\u4e0e\u6da1\u6247','\u589e\u52a0\u6df1\u7070\u88c5\u7532\u524d\u7f18\uff0c\u653e\u5927\u6da1\u6247','\u7f29\u77ed\u652f\u67b6\uff0c\u4fee\u6b63\u5de6\u53f3\u6da1\u6247\u5bf9\u79f0\u6027'),('04','\u5c16\u89d2\u521d\u7a3f','\u5728\u8247\u9996\u4e0a\u65b9\u52a0\u5165\u5f2f\u66f2\u7280\u725b\u89d2','\u5c1d\u8bd5\u88c5\u7532\u914d\u8272\uff0c\u5e76\u6cbf\u8f74\u5411\u52a0\u957f'),('05','\u5c16\u89d2\u8f6e\u5ed3\u8fed\u4ee3','\u5f2f\u5706\u9020\u578b\u6539\u4e3a\u786c\u6717\u4e09\u89d2\u8f6e\u5ed3','\u52a0\u5bbd\u3001\u4fee\u6b63\u951a\u70b9\uff0c\u518d\u540e\u79fb\u5c16\u7aef'),('06','\u6839\u90e8\u4e0e\u53d7\u5149\u6536\u5c3e','\u4fee\u6b63\u88c5\u7532\u8fb9\u754c\uff0c\u8865\u9ed1\u4e0b\u7f18\u3001\u538b\u6697\u4fa7\u9762','\u4f18\u5316\u6cd5\u7ebf\uff0c\u6362\u70b8\u5f39\u6750\u8d28\u5e76\u52a0\u539a\u6839\u90e8\u5305\u8fb9')]
for i,(n,title,a,b) in enumerate(steps):
 col=i%3;row=i//3;x=70+col*900;y=1250+row*205;card((x,y,x+860,y+180));txt(x+22,y+18,n,35,'#e6b95f',True);txt(x+95,y+22,title,31,b=True);txt(x+25,y+80,a,24);txt(x+25,y+122,b,24)
card((70,1700,2730,2380),'#17232b');txt(100,1730,'ZEP6 \u5f53\u524d\u6210\u54c1',37,b=True,color='#e6b95f')
for j,angle in enumerate([0,90,135,270]):model(BASE/'zep6.vxl',BASE/'zep6.hva',(110+j*650,1830,610,330),angle)
txt(110,2210,'\u7ea2\u8272\u80cc\u9ccd',28,b=True);txt(770,2210,'\u5927\u6da1\u6247\u4e0e\u5bf9\u79f0\u5e03\u5c40',28,b=True);txt(1420,2210,'\u4e09\u89d2\u5c16\u89d2\u4e0e\u91d1\u5c5e\u53d7\u5149',28,b=True);txt(2070,2210,'\u88c5\u7532\u5c42\u6b21\u4e0e\u6839\u90e8\u5305\u8fb9',28,b=True)
txt(110,2290,'\u4ece\u88c5\u7532\u8986\u76d6 \u2192 \u5149\u7167\u5e73\u6ed1 \u2192 \u6e10\u6df1\u63a5\u7f1d \u2192 \u677f\u9762\u539a\u5ea6 \u2192 \u7ed3\u6784\u4e0e\u6750\u8d28\u7cbe\u4fee',29,color='#c4d3de')
txt(74,2430,'\u8bf4\u660e\uff1a\u6cd5\u7ebf\u63a7\u5236\u53d7\u5149\uff1bZEP3 / ZEP5 \u7684\u7acb\u4f53\u611f\u6539\u8fdb\u4e3b\u8981\u6765\u81ea\u6cd5\u7ebf\uff0c\u800c\u975e\u6574\u4f53\u653e\u5927\u6216\u52a0\u539a\u6a21\u578b\u3002',24,color='#93a6b6')
im.save(OUT/'zep2-zep6-summary.png');print(OUT/'zep2-zep6-summary.png')
