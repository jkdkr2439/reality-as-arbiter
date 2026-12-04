"""Native vector research figures; no reference artwork is copied.

Design workflow: plbbl/academic-diagram-skill. References inspected: Janus
(branch alignment), CUT3R (state/feedback). All scientific content is local.
"""
from pathlib import Path
from math import atan2, cos, sin
from reportlab.graphics.shapes import Drawing, Rect, String, Polygon, Circle, PolyLine
from reportlab.graphics import renderPDF, renderSVG
from reportlab.lib.colors import HexColor
import fitz

DRAWINGS={}
INK='#26333D';MUTE='#64717B';LINE='#A9B5BE';WHITE='#FFFFFF'
BLUE='#DCE9F4';BLUE_D='#4B7294';GREEN='#E2EEDF';GREEN_D='#51784C'
PURPLE='#E8E1F1';PURPLE_D='#78618F';GOLD='#F8EBCD';GOLD_D='#A88032'
RED='#F4DEDA';RED_D='#A65B50'


class Scene:
    def __init__(self,w,h):self.w=w;self.h=h;self.d=Drawing(w,h)
    def rect(self,x,y,w,h,fill=WHITE,stroke=LINE,r=4,dash=None,lw=1):
        self.d.add(Rect(x,self.h-y-h,w,h,rx=r,ry=r,fillColor=HexColor(fill) if fill else None,
                        strokeColor=HexColor(stroke) if stroke else None,strokeWidth=lw,strokeDashArray=dash))
    def text(self,x,y,s,size=17,bold=False,color=INK,anchor='start'):
        self.d.add(String(x,self.h-y,s,fontName='Helvetica-Bold' if bold else 'Helvetica',
                          fontSize=size,fillColor=HexColor(color),textAnchor=anchor))
    def lines(self,x,y,lines,size=16,step=21,**kw):
        for i,s in enumerate(lines):self.text(x,y+i*step,s,size,**kw)
    def path(self,pts,color=INK,lw=1.5,dash=None,head=True):
        self.d.add(PolyLine([v for x,y in pts for v in (x,self.h-y)],strokeColor=HexColor(color),
                           strokeWidth=lw,fillColor=None,strokeDashArray=dash))
        if head:
            x,y=pts[-1];a,b=pts[-2];ang=atan2(y-b,x-a)
            p=[x,y,x-8*cos(ang)+3.4*sin(ang),y-8*sin(ang)-3.4*cos(ang),
               x-8*cos(ang)-3.4*sin(ang),y-8*sin(ang)+3.4*cos(ang)]
            self.d.add(Polygon([v for i in range(0,6,2) for v in (p[i],self.h-p[i+1])],fillColor=HexColor(color),strokeColor=None))
    def dot(self,x,y,color=INK):self.d.add(Circle(x,self.h-y,2.4,fillColor=HexColor(color),strokeColor=None))
    def block(self,x,y,w,h,label,fill=BLUE,stroke=BLUE_D,size=17):
        self.rect(x,y,w,h,fill,stroke)
        rows=label.split('\n');self.lines(x+w/2,y+h/2-(len(rows)-1)*10+6,rows,size=size,anchor='middle')
    def document(self,x,y,w=52,h=56,color=BLUE_D,fill=BLUE,stack=False,mark=None):
        if stack:
            for off in [8,4]:self.rect(x+off,y-off,w,h,WHITE,LINE,r=1)
        self.rect(x,y,w,h,fill,color,r=1)
        for j,length in enumerate([.68,.48] if mark else [.68,.48,.61]):
            self.path([(x+9,y+13+j*9),(x+w*length,y+13+j*9)],color=color,lw=1.3,head=False)
        if mark:self.text(x+w/2,y+h-9,mark,14,True,color,anchor='middle')
    def store(self,x,y,w,label):
        for off in [6,3]:self.rect(x+off,y-off,w,42,WHITE,PURPLE_D,r=2)
        self.rect(x,y,w,42,PURPLE,PURPLE_D,r=2);self.text(x+w/2,y+26,label,16,anchor='middle')
    def panel(self,x,y,label):self.text(x,y,label,19,True)
    def save(self,out,name):
        DRAWINGS[name]=self.d
        renderSVG.drawToFile(self.d,str(out/f'{name}.svg'))
        renderPDF.drawToFile(self.d,str(out/f'{name}.pdf'))
        pdf=fitz.open(out/f'{name}.pdf');pdf[0].get_pixmap(matrix=fitz.Matrix(2.8,2.8),alpha=False).save(out/f'{name}.png');pdf.close()


def overview(out):
    s=Scene(960,555)
    s.rect(674,29,273,494,'#FCF8F6',None,r=10)
    s.path([(665,35),(665,515)],LINE,1,[5,5],head=False)
    s.text(798,24,'EXTERNAL CHECKING',14,True,RED_D,anchor='middle')
    for y in [194,371]:s.path([(12,y),(947,y)],'#DEE4E8',.8,head=False)
    s.panel(12,28,'(a) IPOD: observation tasks')
    for j,h in enumerate([18,31,24,42,34]):s.rect(22+j*10,92-h,5,h,BLUE_D,None,r=0)
    s.text(48,116,'Observations',15,anchor='middle')
    s.block(123,54,111,51,'Reader',BLUE,BLUE_D)
    s.block(265,54,111,51,'Belief',BLUE,BLUE_D)
    s.block(407,54,133,51,'Read / test',GREEN,GREEN_D)
    s.path([(79,80),(123,80)]);s.path([(234,80),(265,80)]);s.path([(376,80),(407,80)])
    s.path([(540,80),(701,80)],RED_D);s.text(610,65,'chosen action',14,color=MUTE,anchor='middle')
    s.block(701,54,118,51,'Substrate',RED,RED_D)
    s.path([(819,80),(870,80)],RED_D);s.document(879,51,42,56,GREEN_D,GREEN,mark='ok')
    s.text(900,132,'Receipt',15,anchor='middle')
    s.store(280,135,184,'Memory / calibration')
    s.path([(760,105),(760,158),(472,158)],PURPLE_D)
    s.path([(280,156),(179,156),(179,105)],PURPLE_D)

    s.panel(12,223,'(b) smodel: finite sums')
    for j in range(4):
        for i in range(j+1):s.d.add(Circle(23+i*11,s.h-(276-j*11),2.7,fillColor=HexColor(BLUE_D),strokeColor=None))
    s.text(46,303,'Layer counts',15,anchor='middle')
    s.block(123,242,132,57,'Class reader',BLUE,BLUE_D)
    s.block(286,242,144,57,'Structure\nmatching',GREEN,GREEN_D)
    s.block(463,242,154,57,'Propose / fit /\nsearch',GOLD,GOLD_D,16)
    s.path([(78,270),(123,270)]);s.path([(255,270),(286,270)])
    s.path([(430,270),(463,270)],GOLD_D,dash=[4,3]);s.text(447,290,'miss',13,color=GOLD_D,anchor='middle')
    s.path([(358,242),(358,230),(637,230),(637,270)],GREEN_D)
    s.path([(617,270),(693,270)],RED_D);s.dot(637,270,RED_D)
    s.block(693,244,92,52,'Counts',RED,RED_D,16);s.block(812,244,92,52,'Lean',RED,RED_D,16)
    s.path([(785,270),(812,270)],RED_D)
    s.store(279,319,186,'Verified structures')
    s.path([(858,296),(858,340),(474,340)],PURPLE_D)
    s.path([(279,340),(270,340),(270,310),(358,310),(358,299)],PURPLE_D)
    s.text(713,362,'Negative control required',13,color=MUTE,anchor='middle')

    s.panel(12,400,'(c) Olympiad: Lean proof search')
    s.document(24,429,45,51,BLUE_D,BLUE,mark='goal');s.text(47,503,'Statement',15,anchor='middle')
    s.block(123,429,137,54,'Retrieve',BLUE,BLUE_D);s.block(291,429,137,54,'Instantiate',GREEN,GREEN_D)
    s.document(493,432,48,49,GOLD_D,GOLD,stack=True);s.text(520,504,'Candidates',15,anchor='middle')
    s.path([(78,456),(123,456)]);s.path([(260,456),(291,456)]);s.path([(428,456),(486,456)])
    s.path([(550,456),(701,456)],RED_D);s.block(701,429,119,54,'Lean + guard',RED,RED_D,16)
    s.path([(820,456),(870,456)],RED_D);s.document(879,429,42,54,GREEN_D,GREEN,mark='ok')
    s.text(901,504,'Receipt',15,anchor='middle')
    s.store(158,505,220,'Corpus + accepted proofs');s.path([(190,505),(190,483)],PURPLE_D)
    s.path([(760,483),(760,528),(386,528)],PURPLE_D,dash=[5,3])
    s.text(565,548,'Optional growth between rounds',13,color=PURPLE_D,anchor='middle')
    s.save(out,'system_map')


def phase19(out):
    s=Scene(960,565)
    s.panel(12,25,'(a) A bounded round: propose, check, retain')
    s.rect(160,49,330,150,'#F2F6FA',None,r=8)
    s.document(22,87,50,57,BLUE_D,BLUE,stack=True);s.text(48,172,'Open events',15,anchor='middle')
    s.path([(81,116),(177,116)])
    s.block(177,86,129,59,'Retrieve /\ninstantiate',BLUE,BLUE_D,16)
    s.block(335,86,131,59,'Route filter',GREEN,GREEN_D,16);s.path([(306,116),(335,116)])
    s.text(324,179,'Corpus, receipts, learned conditions',14,color=MUTE,anchor='middle')
    s.document(519,91,48,51,GOLD_D,GOLD,stack=True);s.path([(466,116),(510,116)])
    s.text(545,172,'Candidates',15,anchor='middle')
    s.block(635,86,133,59,'Lean + guard',RED,RED_D,17);s.path([(578,116),(635,116)],RED_D)
    s.document(858,88,48,55,GREEN_D,GREEN,mark='ok');s.path([(768,116),(849,116)],GREEN_D)
    s.text(811,102,'accept',14,color=GREEN_D,anchor='middle');s.text(884,171,'Receipts',15,anchor='middle')
    s.path([(882,88),(882,47),(242,47),(242,86)],PURPLE_D,dash=[5,3])
    s.rect(470,34,251,25,WHITE,None,r=0);s.text(595,52,'optional store rebuild: next round',14,color=PURPLE_D,anchor='middle')
    s.path([(701,145),(701,209),(463,209)],RED_D);s.text(576,202,'proof errors',14,color=RED_D,anchor='middle')
    s.text(455,214,'to (b)',14,True,RED_D,anchor='end')
    s.path([(768,131),(808,131),(808,211),(857,211)],MUTE,dash=[3,3])
    s.text(868,216,'UNKNOWN',14,True,MUTE);s.text(786,238,'resource / backend error',13,color=MUTE,anchor='middle')
    s.path([(12,255),(948,255)],LINE,.8,head=False)

    s.panel(12,285,'(b) Repair and composition');s.rect(12,304,564,238,'#F7F9FA',None,r=8)
    s.document(32,337,45,52,RED_D,RED);s.text(53,415,'Failed proof',14,anchor='middle')
    s.path([(77,363),(112,363),(112,333),(146,333)],RED_D)
    s.path([(112,363),(112,426),(146,426)],RED_D);s.dot(112,363,RED_D)
    s.block(146,311,137,44,'Residual goals',BLUE,BLUE_D,15)
    s.block(146,404,137,44,'Prefix candidate',GOLD,GOLD_D,15)
    s.path([(283,333),(321,333)]);s.document(329,313,30,39,BLUE_D,BLUE,mark='g1')
    s.document(373,313,30,39,BLUE_D,BLUE,mark='g2');s.text(367,375,'Solve as subproblems',14,color=MUTE,anchor='middle')
    s.path([(403,333),(445,333)],GREEN_D);s.block(445,311,109,44,'Compose',GREEN,GREEN_D,15)
    s.path([(500,355),(500,426),(323,426)],GREEN_D);s.text(429,399,'all children accepted',13,color=GREEN_D,anchor='middle')
    s.path([(283,426),(323,426)],GOLD_D);s.dot(323,426)
    s.block(147,465,120,34,'Next round',BLUE,BLUE_D,15)
    s.path([(323,426),(323,482),(267,482)])
    s.text(388,491,'recheck candidates',14,color=MUTE,anchor='middle')
    s.text(296,531,'Composition is a new candidate, not automatic acceptance.',13,color=MUTE,anchor='middle')

    s.panel(606,285,'(c) Learn a route condition');s.rect(606,304,342,238,'#F7F5FA',None,r=8)
    s.text(626,332,'Root outcomes',15,True);s.text(626,353,'success + proof/check failure',13,color=MUTE)
    s.rect(628,367,96,59,WHITE,LINE,r=0)
    s.rect(634,373,84,21,GREEN,None,r=0);s.text(676,388,'success',13,color=GREEN_D,anchor='middle')
    s.rect(634,400,84,20,RED,None,r=0);s.text(676,415,'failure',13,color=RED_D,anchor='middle')
    s.path([(724,395),(758,395)],PURPLE_D)
    s.block(758,367,167,59,'Contrast:\nfeature x route',PURPLE,PURPLE_D,15)
    s.path([(842,426),(842,457)],PURPLE_D);s.block(674,457,250,39,'Condition -> route filter',PURPLE,PURPLE_D,15)
    s.text(775,523,'Backend UNKNOWN is excluded.',14,True,MUTE,anchor='middle')
    s.text(480,558,'Schematic grouping of gates; execution remains round-based (see Section 7).',13,color=MUTE,anchor='middle')
    s.save(out,'phase19_loop')


def comparison(out):
    s=Scene(960,280)
    s.panel(12,26,'(a) Solved roots');s.panel(510,26,'(b) Candidate attempts')
    for i,(label,count,attempts,color) in enumerate(zip(['Fixed','Grown + filtered','Grown unfiltered'],[413,416,416],[38791,35121,35759],[MUTE,GREEN_D,PURPLE_D])):
        y=65+i*61;s.text(12,y+20,label,16)
        s.rect(180,y,230*count/500,26,color,None,r=0);s.text(190+230*count/500,y+20,str(count),16,True,color)
        s.rect(510,y,337*attempts/40000,26,color,None,r=0);s.text(520+337*attempts/40000,y+20,f'{attempts:,}',16,True,color)
    for origin,width,maxn in [(180,230,500),(510,337,40000)]:
        s.path([(origin,231),(origin+width,231)],LINE,1,head=False)
        for ratio in [0,.5,1]:s.text(origin+width*ratio,251,f'{int(maxn*ratio):,}',14,color=MUTE,anchor='middle')
    s.text(480,278,'Same 500 roots, five complete rounds, identical checking policy.',15,color=MUTE,anchor='middle')
    s.save(out,'comparison')


def build_figures(destination):
    out=Path(destination);out.mkdir(parents=True,exist_ok=True)
    overview(out);phase19(out);comparison(out)


if __name__=='__main__':build_figures(Path(__file__).resolve().parent/'fig/review')
