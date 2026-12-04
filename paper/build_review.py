"""Build the reviewed English Markdown into a PDF and page previews."""
from pathlib import Path
import hashlib
import json
import re
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                               Spacer, Table, TableStyle, PageBreak, Image as PDFImage,
                               KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents
import fitz

ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT))
OUT=ROOT/'tmp/publication'
FIG=ROOT/'paper/fig/review'
PDF=ROOT/'paper/Architecture_and_Evidence.pdf'
MD=ROOT/'paper/Architecture_and_Evidence.md'
PREVIEW=ROOT/'tmp/pdfs/architecture'
FONT=Path('C:/Windows/Fonts')
NAVY='#1a1a1a';BLUE='#333333';TEAL='#333333';GRAY='#606060';BG='#f7f7f5'


def font(size,bold=False):return ImageFont.truetype(str(FONT/('cambriab.ttf' if bold else 'cambria.ttc')),size)


def wrapped(draw,text,xy,width,size=28,fill=NAVY,bold=False):
    f=font(size,bold);x,y=xy;line=''
    for word in text.split():
        new=(line+' '+word).strip()
        if draw.textlength(new,font=f)>width and line:
            draw.text((x,y),line,font=f,fill=fill);y+=int(size*1.36);line=word
        else:line=new
    if line:draw.text((x,y),line,font=f,fill=fill);y+=int(size*1.36)
    return y


def arrow(draw,start,end,color=GRAY,width=5):
    draw.line([start,end],fill=color,width=width)
    x,y=end
    if x>start[0]:draw.polygon([(x,y),(x-14,y-9),(x-14,y+9)],fill=color)
    elif x<start[0]:draw.polygon([(x,y),(x+14,y-9),(x+14,y+9)],fill=color)
    elif y>start[1]:draw.polygon([(x,y),(x-9,y-14),(x+9,y-14)],fill=color)
    elif y<start[1]:draw.polygon([(x,y),(x-9,y+14),(x+9,y+14)],fill=color)


def box(draw,rect,title,body,color=BLUE):
    draw.rectangle(rect,fill='white',outline=color,width=2)
    x,y,x2,y2=rect
    h=wrapped(draw,title,(x+20,y+15),x2-x-40,29,color,True)
    wrapped(draw,body,(x+20,h+10),x2-x-40,23)


def figures():
    from paper.research_diagrams import build_figures
    build_figures(FIG)


def inline(s):
    s=escape(s)
    s=re.sub(r'`([^`]+)`',lambda m:'<font name="Code" size="8.6">'+m.group(1)+'</font>',s)
    s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',s)
    return s


class Doc(BaseDocTemplate):
    def afterFlowable(self,flowable):
        if isinstance(flowable,Paragraph) and flowable.style.name=='H2' and flowable.getPlainText()!='Contents':
            text=flowable.getPlainText()
            key='h'+hashlib.sha1(text.encode()).hexdigest()[:12]
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text,key,0,False)
            self.notify('TOCEntry',(0,text,self.page,key))


def build():
    PDF.parent.mkdir(parents=True,exist_ok=True);PREVIEW.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    for name,path in [('Body','cambria.ttc'),('Body-Bold','cambriab.ttf'),('Body-Italic','cambriai.ttf'),('Body-BoldItalic','cambriaz.ttf'),('Code','consola.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(FONT/path)))
    pdfmetrics.registerFontFamily('Body',normal='Body',bold='Body-Bold',italic='Body-Italic',boldItalic='Body-BoldItalic')
    width,height=595.276,841.89
    styles={
        'Body':ParagraphStyle('Body',fontName='Body',fontSize=10.4,leading=15.0,spaceAfter=6,alignment=TA_JUSTIFY,textColor=colors.HexColor(NAVY),splitLongWords=True),
        'H2':ParagraphStyle('H2',fontName='Body-Bold',fontSize=13.2,leading=17,spaceBefore=18,spaceAfter=8,textColor=colors.HexColor(NAVY),keepWithNext=True),
        'H3':ParagraphStyle('H3',fontName='Body-Bold',fontSize=11,leading=14,spaceBefore=12,spaceAfter=6,keepWithNext=True,textColor=colors.HexColor(TEAL)),
        'Cell':ParagraphStyle('Cell',fontName='Body',fontSize=8.5,leading=11.3,textColor=colors.HexColor(NAVY),splitLongWords=True),
        'Head':ParagraphStyle('Head',fontName='Body-Bold',fontSize=8.7,leading=12,textColor=colors.HexColor(NAVY)),
        'Code':ParagraphStyle('Code',fontName='Code',fontSize=8,leading=12,spaceAfter=8,backColor=colors.HexColor(BG),borderPadding=10,splitLongWords=True),
        'Caption':ParagraphStyle('Caption',fontName='Body-Italic',fontSize=8.5,leading=12,spaceAfter=12,textColor=colors.HexColor(GRAY)),
    }
    def footer(canvas,doc):
        if doc.page == 1: return
        canvas.saveState()
        canvas.setFont('Body',8);canvas.setFillColor(colors.HexColor(GRAY))
        canvas.drawCentredString(width/2,12*mm,str(doc.page))
        canvas.restoreState()
    doc=Doc(str(PDF),pagesize=(width,height),leftMargin=19*mm,rightMargin=19*mm,topMargin=20*mm,bottomMargin=22*mm,
            title='Substrate Math Lab - Architecture, Tests, and Evidence',author='Kevin T. N.',allowSplitting=True)
    frame=Frame(doc.leftMargin,doc.bottomMargin,doc.width,doc.height,id='normal',leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    doc.addPageTemplates(PageTemplate(id='normal',frames=frame,onPage=footer))
    lines=MD.read_text(encoding='utf-8').splitlines();story=[];i=0;intro=True
    story.append(Spacer(1,7*mm))
    story.append(Paragraph('Reality as Arbiter',ParagraphStyle('Cover',fontName='Body-Bold',fontSize=24,leading=29,alignment=TA_CENTER,textColor=colors.HexColor(NAVY),spaceAfter=8)))
    story.append(Paragraph('Substrate Math Lab: Architecture, Tests, and Evidence',ParagraphStyle('Subtitle',fontName='Body',fontSize=14,leading=19,alignment=TA_CENTER,textColor=colors.HexColor(NAVY),spaceAfter=10)))
    story.append(Paragraph('Kevin T. N.',ParagraphStyle('Author',fontName='Body',fontSize=12,leading=16,alignment=TA_CENTER,spaceAfter=6)))
    story.append(Paragraph('Technical review · 4 December 2026',ParagraphStyle('Date',fontName='Body-Italic',fontSize=10,alignment=TA_CENTER,textColor=colors.HexColor(GRAY),spaceAfter=18)))
    while i<len(lines):
        line=lines[i].strip()
        if not line or line.startswith('<!--') or line=='**Kevin T. N.**' or line.startswith('**Evidence review:'):i+=1;continue
        if line.startswith('# '):i+=1;continue
        if line.startswith('## '):
            title=line[3:]
            if title.startswith('1. '):
                story.append(PageBreak())
                story.append(Paragraph('Contents',styles['H2']))
                toc=TableOfContents();toc.levelStyles=[ParagraphStyle('TOC',fontName='Body',fontSize=10.4,leading=19,textColor=colors.HexColor(NAVY),leftIndent=0,rightIndent=20)]
                story.append(toc);story.append(PageBreak())
            if title == 'Full Architecture, Tests, and Evidence': title='Review scope'
            story.append(Paragraph(inline(title),styles['H2']));intro=False;i+=1;continue
        if line.startswith('### '):story.append(Paragraph(inline(line[4:]),styles['H3']));i+=1;continue
        if line.startswith('!['):
            m=re.match(r'!\[(.*?)\]\((.*?)\)',line);path=MD.parent/m.group(2)
            with Image.open(path) as im:w,h=im.size
            from paper.research_diagrams import DRAWINGS
            import copy
            if path.stem in DRAWINGS:
                figure=copy.deepcopy(DRAWINGS[path.stem]);factor=doc.width/figure.width
                figure.scale(factor,factor);figure.width*=factor;figure.height*=factor
            else:
                figure=PDFImage(str(path),width=doc.width,height=doc.width*h/w)
            story.append(KeepTogether([figure,Paragraph(inline(m.group(1)),styles['Caption'])]));i+=1;continue
        if line.startswith('```'):
            code=[];i+=1
            while i<len(lines) and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            story.append(Paragraph('<br/>'.join(escape(x) for x in code),styles['Code']));i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[-: ]+',c) for c in row):rows.append(row)
                i+=1
            cols=len(rows[0]);assert all(len(row)==cols for row in rows),(i,rows)
            ratios={2:[.35,.65],3:[.28,.34,.38],4:[.18,.27,.30,.25]}.get(cols,[1/cols]*cols)
            if rows[0][0]=='ID':ratios=[.08,.48,.44]
            if rows[0][0].startswith('Job /'):ratios=[.64,.16,.20]
            data=[[Paragraph(inline(cell),styles['Head'] if n==0 else styles['Cell']) for cell in row] for n,row in enumerate(rows)]
            table=Table(data,colWidths=[doc.width*r for r in ratios],repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('LINEABOVE',(0,0),(-1,0),.8,colors.HexColor(NAVY)),('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor(BG)]),('LINEBELOW',(0,0),(-1,0),.8,colors.HexColor(TEAL)),
                ('LINEBELOW',(0,-1),(-1,-1),.8,colors.HexColor(NAVY))]))
            # Short tables stay together, avoiding one orphaned row on a new page.
            story.append(KeepTogether([table]) if len(rows)<=13 else table)
            story.append(Spacer(1,10));continue
        para=[line];i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','```','![','<!--')):
            para.append(lines[i].strip());i+=1
        story.append(Paragraph(inline(' '.join(para)),styles['Body']))
    # A heading must not remain alone when a following table moves as a unit.
    paginated=[]
    for index, flow in enumerate(story):
        if isinstance(flow,Paragraph) and flow.style.name in ('H2','H3') and index+1<len(story):
            following=story[index+1]
            if isinstance(following,KeepTogether):
                required=sum(item.wrap(doc.width,doc.height)[1] for item in following._content)+55
                paginated.append(CondPageBreak(min(required,doc.height)))
            elif isinstance(following,Table):
                paginated.append(CondPageBreak(200))
        paginated.append(flow)
    doc.multiBuild(paginated)
    pdf=fitz.open(PDF);text='\n'.join(page.get_text() for page in pdf)
    defects=[];pages=[]
    for n,page in enumerate(pdf,1):
        target=PREVIEW/f'page-{n:02}.png';page.get_pixmap(matrix=fitz.Matrix(1.25,1.25),alpha=False).save(target)
        words=page.get_text('words')
        outside=[w for w in words if w[0]<0 or w[1]<0 or w[2]>page.rect.width+.5 or w[3]>page.rect.height+.5]
        if outside:defects.append({'page':n,'outside':outside[:3]})
        pages.append({'page':n,'characters':len(page.get_text()),'preview':str(target.relative_to(ROOT))})
    for marker in ['96.7146%','95.8465%','INCONCLUSIVE','Architecture','G85','G86']:
        if marker not in text:defects.append({'missing_text':marker})
    if '\ufffd' in text or '\u25a0' in text:defects.append({'bad_glyph':'replacement or black square'})
    (OUT/'pdf_text.txt').write_text(text,encoding='utf-8')
    thumbs=[]
    for n in range(1,len(pdf)+1):
        im=Image.open(PREVIEW/f'page-{n:02}.png');im.thumbnail((380,540));thumbs.append(im.copy())
    for first in range(0,len(thumbs),6):
        sheet=Image.new('RGB',(1200,1150),'#cbd5e1');d=ImageDraw.Draw(sheet)
        for j,im in enumerate(thumbs[first:first+6]):
            x=10+(j%3)*400;y=25+(j//3)*565
            sheet.paste(im,(x,y));d.text((x+5,y+im.height+1),f'Page {first+j+1}',font=font(17),fill=NAVY)
        sheet.save(PREVIEW/f'contact-{first//6+1:02}.png')
    validation=dict(pages=len(pdf),pdf_bytes=PDF.stat().st_size,markdown_sha256=hashlib.sha256(MD.read_bytes()).hexdigest(),
                    pdf_sha256=hashlib.sha256(PDF.read_bytes()).hexdigest(),fonts=sorted({f[3] for page in pdf for f in page.get_fonts()}),
                    text_and_bounds_defects=defects,page_details=pages,visual_review='PENDING')
    (OUT/'pdf_validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in validation.items() if k!='page_details'},ensure_ascii=True))
    assert not defects, defects


if __name__=='__main__':
    figures();build()
