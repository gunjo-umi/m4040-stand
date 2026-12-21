"""Joint map from STEP screw axes, no cut templates. Units mm."""
from PIL import Image, ImageDraw, ImageFont
import json
import sys
from mini import STEP, ROOT, a, cq, local, PILOT_D

s={k:v[0] for k,v in a.parts(cq.Assembly.importStep(str(STEP))).items()}
im=Image.new('RGB',(1840,1450),'#F5F6F3')
d=ImageDraw.Draw(im)
ink='#1E333A'
green='#007D58'
blue='#235A9B'
gray='#CFDAD9'
def label(x,y,t,size=28,c=ink,bold=False,anchor='lm'):
    ft=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    d.text((x,y),t,fill=c,font=ft,anchor=anchor)

def silhouette(name,point,col):
    vertices,faces=s[name].tessellate(.05,.2)
    pts=[tuple(round(x) for x in point(p)) for p in vertices]
    for face in faces:
        d.polygon([pts[i] for i in face],fill=col)

def hole(name,xy,offset):
    x,y=xy
    u,v=x+offset[0],y+offset[1]
    col=blue if name[0] in 'FH' else green
    d.line((x,y,u,v),fill=col,width=3)
    d.ellipse((x-11,y-11,x+11,y+11),fill=col,outline='white',width=2)
    d.rounded_rectangle((u-34,v-21,u+34,v+21),6,col)
    label(u,v,name,23,'white',True,'mm')

label(58,62,'A2    /    连接位置',42,ink,True)
label(975,65,'M3 × 8    4 颗',29,blue,True)
label(1230,65,'M3 × 12    12 颗',29,green,True)
label(1530,65,'六角螺母    12 颗',26)
d.line((58,115,1782,115),fill=ink,width=2)
label(58,168,'01    底座仰视',32,ink,True)
label(336,168,'前拱在图上方，杯头从底面装入',23)
base=lambda p:(553+p.x*3.55,437+p.y*3.55)
for name,col in [('Cradle_L',gray),('Cradle_R','#B9CCCA'),('Arch_R','#AABBC1'),('Arch_L','#91A6AC')]:
    silhouette(name,base,col)
for k in ('L1','L2','R1','R2','F1','F2','H1','H2'):
    pos=s[('M3x8_' if k[0] in 'FH' else 'M3x12_')+k].Center()
    h,v=base(pos)
    sign=1 if pos.x>0 else -1
    offset=(sign*105,0) if k[0] in 'FH' else (sign*(63 if k[1]=='2' else -63),80)
    hole(k,(h,v),(-28,-81) if k=='H1' else offset)
for k in ('CL1','CL2','CR1','CR2'):
    h,v=base(s['M3x12_'+k].Center())
    hole(k,(h,v),(-81,0))
label(550,554,f'L / R 四孔 Ø{PILOT_D:g}，M3×12 从前拱底部拧入，免螺母',22,ink,False,'mm')
label(1120,168,'02    立仓底脚俯视',32,ink,True)
label(1120,216,'仓内放螺母，螺钉从底部向上穿，孔距 14.5 mm',23)
top=lambda p:(1440+p.x*4.8,270-p.y*4.8)
for side in (-1,1):
    x=1440+side*32*4.8
    d.rounded_rectangle((x-40,246,x+40,407),8,gray)
for k in ('CL1','CL2','CR1','CR2'):
    pos=local(s['M3x12_'+k]).Center()
    hole(k,top(pos),(115 if pos.x>0 else -115,0))
label(1440,442,'靠机盖侧',21,ink,False,'mm')
label(1120,511,'03    绕线筒后视',32,ink,True)
label(1120,557,'螺母在仓内，杯头从挡圈一侧装入',23)
for y,k in [(668,'T'),(855,'B')]:
    d.ellipse((1354,y-86,1526,y+86),fill=gray)
    for n in ('1','2'):
        key=k+n
        pos=local(s['M3x12_'+key]).Center()
        hole(key,(1440-pos.x*2.7,y),(-130 if pos.x>0 else 130,0))
d.line((58,976,1782,976),fill=ink,width=2)
label(58,1028,'04    饰板背面局部',31,ink,True)
label(415,1028,'下边对齐，背视时 P4 在左，P3 在右',24)
back=lambda p:(559-4.65*p.x,1725-4.65*p.z-195)
for name in ['P3','P4']:
    silhouette(name,lambda p:(back(p)[0],max(1096,back(p)[1])),gray)
for x in [-87,87]:
    xc=559-4.65*x
    d.rectangle((xc-27,1390-28*4.65,xc+27,1389),fill=green)
for z in (44,72):
    y=1530-z*4.65
    d.rounded_rectangle((465,y-36,653,y+36),7,outline=ink,width=3)
    for x in [-10.5,10.5]:
        u=559-4.65*x
        d.rounded_rectangle((u-39,y-30,u+39,y+30),5,green)
for x,t in [(314,'P4'),(804,'P3')]:
    label(x,1235,t,32,ink,True,'mm')
label(1110,1113,'绿色示意可粘区域',28,green,True)
for j,t in enumerate(['中间四块是 W 胶台，每块约 220 mm²。','两端竖条贴托座，按压方向朝机身。','同色嵌片另粘在正面浅槽内。','只少量点胶，避开接缝、低槽和外缘。']):
    label(1110,1178+j*60,t,24)
im.save(ROOT/'connections.png')

# Optional comparison against the unmodified assembly from 371504e.
if '--baseline' in sys.argv:
    from mini_check import root_face
    baseline = sys.argv[sys.argv.index('--baseline')+1]
    old = {k:v[0] for k,v in a.parts(cq.Assembly.importStep(baseline)).items()}
    windows = json.loads((ROOT/'checks.json').read_text())['root_sections']
    im = Image.new('RGB',(1450,1000),'#F5F6F3')
    d = ImageDraw.Draw(im)
    label(42,55,'A2    /    托座根部截面对比',39,ink,True)
    label(42,117,'俯视，机盖方向朝上。色块为座面上下连续相接的实体，细框为取样范围。',23)
    cols = [('前挡柱','L','front'),('侧翼','L','wing'),('左后挡柱','L','rear'),('右后挡柱','R','rear')]
    for col,(title,side,key) in enumerate(cols):
        u = 342+col*305
        entry = windows[side][key]
        x,y,w,h = entry['window_xywh']
        z = entry['z']
        label(u,193,title,28,ink,True,'mm')
        label(u,234,f'Z = {z} mm',20,ink,False,'mm')
        for j,(parts,color) in enumerate([(old,'#667E89'),(s,green)]):
            v = 405+j*338
            if not col:
                label(46,v,'原版' if not j else '加固版',29,color,True)
            scale = 6.2
            d.rectangle((u-w*scale/2,v-h*scale/2,u+w*scale/2,v+h*scale/2),'white','#BDCAC8',2)
            face = root_face(parts['Cradle_'+side],x,y,w,h,z)
            if j:
                assert abs(face.Area()-entry['area_mm2'])<.001
            points,tris = face.tessellate(.01,.1)
            pixels = [(round(u+(p.x-x)*scale),round(v-(p.y-y)*scale)) for p in points]
            for tri in tris:
                d.polygon([pixels[i] for i in tri],fill=color)
            label(u,v+157,f'{face.Area():.1f} mm²',26,color,True,'mm')
    d.line((42,604,1408,604),fill=gray,width=2)
    label(42,960,'前挡柱和侧翼取左件，右件同面积。截面均按相同比例绘制，面积变化不能直接换算成承载能力。',22)
    im.save(ROOT/'roots.png')
