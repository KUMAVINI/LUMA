from PIL import Image,ImageDraw,ImageFilter,ImageFont
import math,random
from math import sin,cos,atan2,hypot,exp
from pathlib import Path
random.seed(7)
base=Path('design');base.mkdir(exist_ok=True)
def mix(a,b,t):
    t=min(1,max(0,t))
    return tuple(int(x+(y-x)*t) for x,y in zip(a,b))
def grad(size,colors):
    img=Image.new('RGB',size)
    d=ImageDraw.Draw(img)
    for i in range(size[1]):
        t=i*(len(colors)-1)/size[1];k=int(t)
        d.line((0,i,size[0],i),fill=mix(colors[k],colors[k+1],t-k))
    return img
def grain(im,n):
    return Image.composite(im,Image.effect_noise(im.size,35).convert('RGB'),Image.new('L',im.size,255-n))
a=grad((800,800),[(98,43,79),(235,93,79),(255,178,113),(254,189,128),(242,110,68)])
d=ImageDraw.Draw(a)
d.ellipse((284,151,584,451),fill='#fff0b7')
for k in range(10):
    y0=346+k*47
    pt=[(0,800)];f=0
    for i in range(801):
        f=.93*f+random.uniform(-3,3)
        y=y0+sin(i/152+2*k)*59+sin(i/73+k)*18+sin(i/25+k)*6+f
        pt.append((i,int(y)))
    d.polygon(pt+[(800,800)],fill=mix((234,128,99),(19,15,38),(k/9)**.78))
a=grain(a,27)
a.crop((225,0,643,800)).save(Path('installer')/'side.png')
d=ImageDraw.Draw(a)
d.text((42,36),'L U M A     /     S T E R E O',font=ImageFont.truetype('seguisb.ttf',20),fill='white')
d.text((42,691),'Afterglow',font=ImageFont.truetype('georgiai.ttf',60),fill='#fff3de')
d.text((690,730),'01',font=ImageFont.truetype('segoeui.ttf',24),fill='#fff3de')
a.save(base/'sleeve.png')
disc=Image.new('RGBA',(780,780))
pix=disc.load()
for y in range(780):
    for x in range(780):
        r=hypot(x-390,y-390)
        if r>389:continue
        t=atan2(y-390,x-390)
        v=11+43*abs(cos(t+1.08))**10+24*abs(cos(t-1.38))**35+random.random()*5
        if 135<r<378:v*=.72+.23*sin(r*2.41)+.11*sin(r*.6)
        if 387<r or int(r) in (140,203,274,341,378):v+=26
        v=int(v)
        pix[x,y]=(v,v+1,v+6,255)
d=ImageDraw.Draw(disc)
d.ellipse((262,262,518,518),fill='#ff774b');d.ellipse((285,285,495,495),outline='#ed5b36',width=3)
d.ellipse((379,379,401,401),fill='#280f27')
im=Image.new('RGBA',(1440,1100))
for img,xy,rot in [(disc,(616,180),0),(a,(30,35),9)]:
    obj=img.convert('RGBA').rotate(rot,Image.Resampling.BICUBIC,expand=True)
    sh=Image.new('RGBA',im.size)
    sh.paste((14,2,18,180),(xy[0]+12,xy[1]+36,xy[0]+12+obj.width,xy[1]+36+obj.height),obj.getchannel('A'))
    im=Image.alpha_composite(im,sh.filter(ImageFilter.GaussianBlur(28)))
    im.alpha_composite(obj,xy)
im.save(base/'hero.png')
for k,colors in enumerate([['#251c26','#863c47','#ed8059'],['#282033','#584a86','#b790de'],['#0d2326','#22625f','#68c5ac']]):
    im=Image.new('RGB',(650,320),colors[0]);d=ImageDraw.Draw(im)
    for i in range(70):
        col=mix(tuple(bytes.fromhex(colors[1][1:])),tuple(bytes.fromhex(colors[2][1:])),i/69)
        if k==0:
            d.ellipse((245+3*i,-130+i*3,805-i,455-i*3),outline=col,width=2)
        elif k==1:
            d.line([(x,155+i*3+90*sin(x*.009+i*.044)+34*cos(x*.012)) for x in range(0,660,3)],fill=col,width=2)
        else:
            d.rounded_rectangle((244+i*6,155-(h:=int(15+110*abs(sin(i*.128))*abs(cos(i*.039)))) ,247+i*6,155+h),2,fill=col)
    im.save(base/(str(k)+'.png'))
def icon(n):
    img=Image.new('RGBA',(n,n))
    dr=ImageDraw.Draw(img);dr.rounded_rectangle((0,0,n-1,n-1),n*.25,fill='#ff714c')
    for i,h in enumerate([.24,.49,.71,.39,.21]):
        x=n*(.21+i*.128);dr.rounded_rectangle((x,n*(.5-h/2),x+n*.076,n*(.5+h/2)),n*.038,fill='white')
    return img
icon(256).save(base/'luma.ico',sizes=[(i,i) for i in [16,24,32,48,64,128,256]])
icon(128).save(base/'mark.png')
space=Image.new('RGBA',(200,200));space.alpha_composite(icon(128),(36,36));space.save(Path('installer')/'mark.png')
