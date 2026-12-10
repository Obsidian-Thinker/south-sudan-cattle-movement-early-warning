"""Render editable Markdown sources to research PDFs with explicit page breaks."""
import html,re
from pathlib import Path
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Table,TableStyle,Image,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor,white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/pdf';OUT.mkdir(parents=True,exist_ok=True)
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleCustom',fontName='Helvetica-Bold',fontSize=23,leading=27,textColor=HexColor('#102b3c'),spaceAfter=17))
styles.add(ParagraphStyle(name='SectionCustom',fontName='Helvetica-Bold',fontSize=13,leading=17,textColor=HexColor('#197a76'),spaceBefore=8,spaceAfter=9))
styles.add(ParagraphStyle(name='BodyCustom',fontName='Helvetica',fontSize=10.3,leading=14.5,spaceAfter=11,textColor=HexColor('#223846')))
styles.add(ParagraphStyle(name='CaptionCustom',fontName='Helvetica-Oblique',fontSize=8.3,leading=10.7,textColor=HexColor('#526571'),spaceAfter=9))
styles.add(ParagraphStyle(name='CellCustom',fontName='Helvetica',fontSize=8.6,leading=11,textColor=HexColor('#223846')))
styles.add(ParagraphStyle(name='CellNumber',parent=styles['CellCustom'],alignment=2))
styles.add(ParagraphStyle(name='CellHeader',fontName='Helvetica-Bold',fontSize=8.8,leading=11,textColor=white))
WIDTH=A4[0]-100

def inline(s):
    s=s.translate(str.maketrans({'–':'-','—':'-','−':'-','’':"'",'“':'"','”':'"'}))
    s=html.escape(s)
    s=re.sub(r'\[([^\]]+)\]\((https?://[^ )]+)\)',r'<link href="\2" color="#197a76">\1</link>',s)
    s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',s)
    return s.replace('`','')

def footer(canvas,doc):
    canvas.setFillColor(HexColor('#526571'));canvas.setFont('Helvetica',8)
    canvas.drawString(50,27,'South Sudan environmental indicators | Working paper | 10 December 2026')
    canvas.drawRightString(A4[0]-50,27,str(doc.page))

def render(source,filename):
    source=ROOT/source;lines=source.read_text().splitlines();story=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line=='---PAGE---':story.append(PageBreak());i+=1;continue
        if line.startswith('# '):story.append(Paragraph(inline(line[2:]),styles['TitleCustom']));i+=1;continue
        if line.startswith('## '):story.append(Paragraph(inline(line[3:]),styles['SectionCustom']));i+=1;continue
        if line.startswith('!['):
            match=re.match(r'!\[(.*?)\]\((.*?)\)',line);caption,relative=match.groups();p=(source.parent/relative).resolve()
            from reportlab.lib.utils import ImageReader
            w,h=ImageReader(str(p)).getSize();height=WIDTH*h/w
            cap=240 if 'state_differences' in str(p) else (165 if 'unknown_label' in str(p) else 245)
            if height>cap:w=WIDTH*cap/height;height=cap
            else:w=WIDTH
            story.append(KeepTogether([Image(str(p),width=w,height=height),Paragraph(inline(caption),styles['CaptionCustom'])]));i+=1;continue
        if line.startswith('|') and i+1<len(lines) and re.match(r'^\|[-: |]+\|$',lines[i+1].strip()):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                value=lines[i].strip();i+=1
                if re.match(r'^\|[-: |]+\|$',value):continue
                rows.append([x.strip() for x in value.strip('|').split('|')])
            cols=len(rows[0]);widths=([WIDTH*.18]+[WIDTH*.205]*4) if cols==5 else [WIDTH*.47]+[WIDTH*.53/(cols-1)]*(cols-1)
            data=[[Paragraph(inline(v),styles['CellHeader'] if ri==0 else (styles['CellNumber'] if re.fullmatch(r'[+0-9.,% -]+',v) else styles['CellCustom'])) for v in row] for ri,row in enumerate(rows)]
            t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#102b3c')),('ROWBACKGROUNDS',(0,1),(-1,-1),[HexColor('#eef3f3'),white]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
            story.extend([t,Spacer(1,11)]);continue
        bullet=line.startswith('- ')
        if bullet:story.append(Paragraph(inline(line[2:]),styles['BodyCustom'],bulletText='-'));i+=1;continue
        paragraph=[line];i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','![','|','- ','---PAGE---')):
            paragraph.append(lines[i].strip());i+=1
        story.append(Paragraph(inline(' '.join(paragraph)),styles['BodyCustom']))
    dest=OUT/filename
    SimpleDocTemplate(str(dest),pagesize=A4,rightMargin=50,leftMargin=50,topMargin=48,bottomMargin=47,title='Environmental Indicators and Conflict Prediction in South Sudan',author='Abyad Zaman',subject='Retrospective exploratory student research, prepared with AI assistance').build(story,onFirstPage=footer,onLaterPages=footer)
    return dest
if __name__=='__main__':
    print(render('docs/research/report.md','South Sudan Research Report.pdf'))
    print(render('docs/research/summary.md','South Sudan Research Summary.pdf'))
