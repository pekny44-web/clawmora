"""Petrov episode | self-contained Skia plate. Coordinates in world pixels."""
import skia
import random
import math

def set_us_field(c,o):
    ink='#101a21'
    navy='#071927'
    mint='#87edb2'
    red='#fc483b'
    rng=random.Random(o.get('seed',15))
    def paint(col,w=0,a=1):
        p=skia.Paint(Color=0xff000000|int(col[1:],16),AntiAlias=True)
        p.setAlphaf(a)
        if w:
            p.setStyle(skia.Paint.kStroke_Style)
            p.setStrokeWidth(w)
            p.setStrokeJoin(skia.Paint.kRound_Join)
        return p
    def shape(fn,col,b,a):
        if col: fn(paint(col,0,a))
        if b: fn(paint(ink,b,a))
    def R(x,y,w,h,col,b=4,t=0,a=1):
        shape(lambda p:c.drawRoundRect(skia.Rect.MakeXYWH(x,y,w,h),t,t,p),col,b,a)
    def E(x,y,w,h,col,b=4,a=1):
        shape(lambda p:c.drawOval(skia.Rect.MakeXYWH(x-w,y-h,2*w,2*h),p),col,b,a)
    def L(points,col=ink,w=4,a=1,fill=False):
        path=skia.Path()
        path.moveTo(*points[0])
        for pt in points[1:]: path.lineTo(*pt)
        if fill: path.close()
        c.drawPath(path,paint(col,0 if fill else w,a))
    def P(points,col,b=4,a=1):
        L(points,col,a=a,fill=True)
        if b:L(points+[points[0]],ink,b,a)
    def T(x,y,s,size,col,mono=False,maxw=1400):
        face=skia.Typeface.MakeFromName('DejaVu Sans Mono' if mono else 'DejaVu Sans',skia.FontStyle.Normal() if mono else skia.FontStyle.Bold())
        f=skia.Font(face,size)
        f.setSize(size*min(1,maxw/max(1,f.measureText(s))))
        c.drawString(s,x-f.measureText(s)/2,y,f,paint(col))
    def glow(x,y,r,col,a=.6):
        for i in range(24,0,-1): E(x,y,r*i/24,r*i/24,col,0,a/19)
    def bg(col):R(-900,0,3720,1090,col,0)
    def chair(x,f=1050,col='#503932'):
        for j in [-67,49]:R(x+j,f-335,18,335,'#382e2a')
        R(x-80,f-348,160,169,col,5,15)
        R(x-66,f-332,132,137,None,3,12)
        R(x-88,f-160,176,25,col,4,8)
    def phone(x,y,col=ink):
        P([(x,y),(x+6,y-30),(x+64,y-30),(x+70.4,y)],col)
        L([(x+5,y-30),(x+10,y-42),(x+60,y-42),(x+65,y-30)],ink,16)
        E(x+35,y-16,15,11,'#aaad9f',2)
        E(x+35,y-16,7,5,ink,0)
    def meta(ambient,out=False,spots=(),exit_x=-200,**kw):
        return dict(floor=1050,ambient=ambient,outdoor=out,exit_x=exit_x,
                    spots=[(x,1050) for x in spots],windows=[],lights=[],bulbs=[],**kw)
    alt=float(o.get('sun_alt',20))
    bg('#aac2c6')
    for j,col in enumerate(['#707e78','#89916d','#b0a269','#c7ac6e','#aa945f']):
        pts=[(x,245+j*125+60*math.sin(x/303+j)+31*math.sin(x/147)) for x in range(-900,2821,30)]
        P(pts+[(2820,1100),(-900,1100)],col,3)
    for x in range(-900,2820,360):
        P([(x,694),(x+335,659),(x+622,1090),(x+229,1090)],rng.choice(['#ac9254','#d4b674','#988a55']),0)
        for i in range(11):L([(x+i*29,697-i*3),(x+232+i*34,1090)],'#756539',2,.38)
    road=[(-900,806),(260,707),(960,796),(1660,724),(2820,848)]
    L(road,'#685944',25)
    L(road,'#dacba5',17)
    sites=[(-590,578),(260,555),(960,932),(1660,595),(2460,977)]
    for (x,y),ry in zip(sites,[779,707,796,724,810]):
        L([(x,y),(x,ry)],'#dbcca6',13)
        corners=[(x-83,y+43),(x-61,y-42),(x+76,y-42),(x+55,y+43)]
        P(corners,'#c6bda8',3)
        for u,v in corners:L([(u,v),(u,v-18)],ink,3)
        L([(u,v-16) for u,v in corners+[corners[0]]],ink,2)
        R(x-29,y-13,55,26,'#928f81',3)
        R(x-30,y-18,55,26,'#dfd9bd',3)
        L([(x+42,y),(x+42,y-57)],ink,4)
        L([(x+42,y),(x+42+min(160,34/math.tan(math.radians(max(1,min(89,alt))))),y+11)],ink,4,.45)
    gx,gy=1140,214
    for i in range(42):
        x=rng.randint(-900,2820)
        y=203+55*math.sin(x/228)+rng.randint(-90,105)
        E(x,y,rng.randint(96,271),rng.randint(12,48),'#e9eee5',0,.53)
    for j in range(8):E(890+65*j,gy+8*math.sin(j),112,24,'#edf2e8',0,.85)
    if o.get('glint'):
        glow(gx,gy,175,'#ffdc80',.89)
        E(gx,gy,89,13,'#fffdec',0)
    return meta('#c3b693',True,glint=(gx,gy),sites=sites)
