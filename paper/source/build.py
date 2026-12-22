"""Numbers the references, strips the traceability tags and writes MANUSCRIPT.docx/.pdf and SUPPLEMENT_ADDITIONS.docx/.pdf.
   python3 build.py   (needs pandoc and LibreOffice)"""
import json,re,subprocess,sys
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path
H=Path(__file__).resolve().parent; OUT=H.parent
CITE=re.compile(r"\[(R-[A-Za-z]+(?:[;,]\s*R-[A-Za-z]+)*)\]"); TAG=re.compile(r"\s*\[(?:N|A)\d+[^\]]*\]")
def polish(path,lines=False):
    d=Document(path)
    for sec in d.sections:
        sec.page_width,sec.page_height=Cm(21),Cm(29.7); sec.left_margin=sec.right_margin=Cm(2.2); sec.top_margin=sec.bottom_margin=Cm(2.2)
        if lines:
            e=OxmlElement('w:lnNumType'); e.set(qn('w:countBy'),'1'); e.set(qn('w:restart'),'continuous'); sec._sectPr.append(e)
    for st in d.styles:
        if st.type==1:
            st.font.name='Times New Roman'; rp=st.element.get_or_add_rPr(); f=rp.find(qn('w:rFonts'))
            if f is None: f=OxmlElement('w:rFonts'); rp.append(f)
            for a in ('w:ascii','w:hAnsi','w:cs','w:eastAsia'): f.set(qn(a),'Times New Roman')
            for a in ('w:asciiTheme','w:hAnsiTheme','w:cstheme','w:eastAsiaTheme'):
                if f.get(qn(a)) is not None: del f.attrib[qn(a)]
            st.font.color.rgb=RGBColor(0,0,0)
            z={'Heading 1':16,'Heading 2':13,'Heading 3':11.5}.get(st.name)
            st.font.size=Pt(z or 11)
    for t in d.tables:
        w=[max(len(c.text) for c in col.cells) for col in t.columns]; w=[min(max(x,14),46) for x in w]; w=[max(x,int(2.0*max(len(q) for q in col.cells[0].text.split() or ['']))) for x,col in zip(w,t.columns)] if len(w)>7 else w; tot=sum(w); t.autofit=False
        pr=t._tbl.tblPr; bd=OxmlElement('w:tblBorders')
        for a in ('top','bottom','insideH'):
            e=OxmlElement('w:'+a); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'999999' if a!='insideH' else 'DDDDDD'); bd.append(e)
        pr.append(bd); lay=OxmlElement('w:tblLayout'); lay.set(qn('w:type'),'fixed'); pr.append(lay)
        for g,x in zip(t._tbl.tblGrid.findall(qn('w:gridCol')),w): g.set(qn('w:w'),str(int(16.6*x/tot*567)))
        for i,row in enumerate(t.rows):
            if i==0:
                e=OxmlElement('w:tblHeader'); row._tr.get_or_add_trPr().append(e)
            e=OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(e)
            for c,x in zip(row.cells,w):
                c.width=Cm(16.6*x/tot)
                for p in c.paragraphs:
                    p.paragraph_format.space_after=p.paragraph_format.space_before=Pt(1.5)
                    for r in p.runs: r.font.size=Pt(8.5); r.font.bold=True if i==0 else r.font.bold
    for q_ in d.paragraphs:
        if q_._p.findall('.//'+qn('w:drawing')): q_.paragraph_format.keep_with_next=True
    for s_ in d.inline_shapes:
        m=Cm(16.4)
        if s_.width!=m: s_.height=int(s_.height*m/s_.width); s_.width=m
    d.save(path)
refs=json.loads((H/'references.json').read_text()); order=[]
def num(m):
    k=[x.strip()[2:] for x in re.split(r"[;,]",m.group(1))]
    for x in k:
        if x not in refs: raise SystemExit('missing '+x)
        if x not in order: order.append(x)
    return '['+', '.join(map(str,sorted(order.index(x)+1 for x in k)))+']'
s=(H/'MANUSCRIPT.src.md').read_text()
assert '@@' not in s,'unfilled'
t=CITE.sub(num,s).rstrip()+"\n\n"+"\n".join(f"{i+1}. {refs[k]}." for i,k in enumerate(order))+"\n"
(H/'MANUSCRIPT.md').write_text(t); c=TAG.sub('',t); (H/'_m.md').write_text(c.replace('## Introduction\n\n','---\n\n',1))   # the introduction carries no heading
main=re.sub(r"\|.*|!\[\].*|\*\*(?:Figure|Table) \d.*",'',c.split('## Data availability')[0].split('## Introduction')[1]); ab=c.split('## Abstract')[1].split('**Keywords')[0]
print('references',len(order),'unused',[k for k in refs if k not in order]); print('abstract words',len(ab.split()),'main words',len(main.split()))
for src,dst in (('_m.md','OSCC_manuscript_revised'),('SUPPLEMENT_ADDITIONS.md','OSCC_supplement_additions')):
    if not (H/src).exists(): continue
    subprocess.run(['pandoc',str(H/src),'-f','markdown-implicit_figures','-o',str(OUT/(dst+'.docx')),'--resource-path',str(H)]+(['--reference-doc',str(H/'reference.docx')] if (H/'reference.docx').exists() else []),check=True)
    polish(OUT/(dst+'.docx'),dst=='OSCC_manuscript_revised')
    subprocess.run(['soffice','--headless','--convert-to','pdf','--outdir',str(OUT),str(OUT/(dst+'.docx'))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
(H/'_m.md').unlink()
