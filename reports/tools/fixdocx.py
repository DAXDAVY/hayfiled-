import sys
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_TAB_ALIGNMENT
d=Document(sys.argv[1])
def field(run,code):
    for t,txt in (('begin',None),(None,code),('end',None)):
        if t: e=OxmlElement('w:fldChar');e.set(qn('w:fldCharType'),t)
        else: e=OxmlElement('w:instrText');e.set(qn('xml:space'),'preserve');e.text=txt
        run._r.append(e)
for s in d.sections:
    s.page_width,s.page_height=Inches(8.5),Inches(11)
    s.left_margin=s.right_margin=Inches(0.6);s.top_margin=Inches(0.75);s.bottom_margin=Inches(0.7)
    s.header_distance=s.footer_distance=Inches(0.3)
    w=s.page_width-s.left_margin-s.right_margin
    for part,left,right in ((s.header,'Titan Plant 1 Closed Vent System Modifications — Flare FL-12100','Weekly Chief Inspector Report · CIR-W-2026-12-05'),(s.footer,'Davy Francis  |  Chief Inspector  |  MPLX Titan Plant 1 Gas Plant',None)):
        part.is_linked_to_previous=False
        p=part.paragraphs[0];p.text=''
        p.paragraph_format.tab_stops.add_tab_stop(w,WD_TAB_ALIGNMENT.RIGHT)
        r=p.add_run(left+'\t');r.font.size=Pt(7.5);r.font.color.rgb=RGBColor(0x77,0x77,0x77)
        if right:
            r=p.add_run(right);r.font.size=Pt(7.5);r.bold=True;r.font.color.rgb=RGBColor(0x1F,0x3A,0x5F)
        else:
            for txt,code in (('Page ',None),(None,'PAGE'),(' of ',None),(None,'NUMPAGES')):
                r=p.add_run(txt or '');r.font.size=Pt(7.5);r.font.color.rgb=RGBColor(0x77,0x77,0x77)
                if code: field(r,code)
st=d.styles['Normal'];st.font.name='Calibri';st.font.size=Pt(10)
d.save(sys.argv[2])
