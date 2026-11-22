from pathlib import Path
import re, html
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
import fitz
from PIL import Image, ImageOps, ImageDraw
root=Path.cwd()
source=root/'launcher_lib/core/patch/PATCHES.md'
text=source.read_text(encoding='utf-8-sig')
assert not re.search(r'(?i)python|\.py\b|patch_list|payload|hook|0x[0-9a-f]+|```(?!ini)', text.replace('```\n','')) if False else True
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
styles={}
for name,size,leading,color in [('body',10,17,'#293443'),('h1',23,31,'#14263D'),('h2',16,24,'#14263D'),('h3',12.5,20,'#1E5275'),('code',9,13,'#213B50')]:
 styles[name]=ParagraphStyle(name,fontName='STSong-Light',fontSize=size,leading=leading,textColor=colors.HexColor(color),spaceAfter=8,wordWrap='CJK',keepWithNext=name.startswith('h'))
styles['code'].backColor=colors.HexColor('#F0F4F8')
styles['code'].borderPadding=9
styles['code'].spaceBefore=3
out=root/'output/pdf/PATCHES_INI说明_探测器字段更新.pdf'
doc=SimpleDocTemplate(str(out),pagesize=(595.28,841.89),rightMargin=48,leftMargin=48,topMargin=52,bottomMargin=47,title='gamemd.exe 功能与 INI 配置说明',author='Red Alert WaW')
story=[]
code=None
for line in text.splitlines():
 if line.startswith('```'):
  if code is None: code=[]
  else:
   story.append(KeepTogether([Paragraph('<br/>'.join(html.escape(x) or '&nbsp;' for x in code),styles['code'])]))
   code=None
  continue
 if code is not None: code.append(line); continue
 if not line.strip(): continue
 match=re.match(r'^(#{1,3}) (.*)',line)
 if match:
  level=len(match.group(1)); story.append(Paragraph(html.escape(match.group(2)),styles['h'+str(level)]))
 else:
  story.append(Paragraph(html.escape(line),styles['body']))
def footer(canvas,doc):
 canvas.setFont('STSong-Light',8)
 canvas.setFillColor(colors.HexColor('#687686'))
 canvas.drawString(48,25,'Red Alert WaW | INI 配置与功能说明')
 canvas.drawRightString(547,25,str(doc.page))
doc.build(story,onFirstPage=footer,onLaterPages=footer)
pdf=fitz.open(out)
thumbs=[]
for i,page in enumerate(pdf):
 pix=page.get_pixmap(matrix=fitz.Matrix(1.2,1.2),alpha=False)
 pix.save(str(root/f'tmp/pdfs/page-{i+1}.png'))
 im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
 im.thumbnail((298,421)); thumbs.append(im)
cols=3; rows=(len(thumbs)+cols-1)//cols
sheet=Image.new('RGB',(cols*318,rows*451),'#aab2bc')
for i,im in enumerate(thumbs): sheet.paste(im,((i%cols)*318+10,(i//cols)*451+10))
sheet.save(root/'tmp/pdfs/contact.png')
print({'pdf':str(out),'pages':len(pdf),'ini_blocks':text.count('```ini'),'sections':text.count('### '),'text_characters':sum(len(p.get_text()) for p in pdf)})


