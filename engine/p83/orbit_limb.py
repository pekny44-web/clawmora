"""Petrov episode | self-contained Skia plate. Coordinates in world pixels."""
import skia
import random
import math

def set_orbit_limb(c,o):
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
    bg('#02050a')
    side=o.get('view','side')=='side'
    for _ in range(510):
        x,y=rng.uniform(-900,2820),rng.uniform(0,1040)
        E(x,y,1.4,1.4,'#c7e0ed',0,rng.uniform(.25,.9))
    def limb(x):return (739 if side else 709)+(x-960)**2/(8500 if side else 13700)
    edge=[(x,limb(x)) for x in range(-900,2821,10)]
    P(edge+[(2820,1190),(-900,1190)],'#154363',0)
    L(edge,'#216991',22)
    L(edge,'#87d5fc',7)
    L(edge,'#e3f7ff',2)
    land=[(-420,214),(0,92),(233,44),(516,23),(840,28),(1180,49),(1370,82),(1570,57),(1810,76),(1930,125),(1720,142),(1530,211),(1630,291),(1450,243),(1300,208),(1130,230),(956,327),(602,229),(295,201)]
    P([(x,limb(x)+y) for x,y in land],'#496967',3)
    for j in range(75):
        x=rng.randint(-740,2600)
        y=limb(x)+rng.randint(34,295)
        w=rng.randint(35,192)
        P([(x-w,y+9),(x-25,y-9),(x+w,y-14),(x+18,y+3)],'#c6e2df',0,.54)
    gx=1180 if side else 960
    gy=limb(gx)-4
    for i in range(-4,5):E(gx+i*16,gy,31,16-abs(i)*3,'#ecf6ef',0)
    if o.get('glint'):
        glow(gx,gy,128,'#ffb84c',.97)
        E(gx,gy,35,10,'#fffada',0)
        P([(gx-103,gy),(gx,gy-6),(gx+104,gy),(gx,gy+6)],'#ffffff',0)
    if o.get('dot'):
        glow(gx,gy-102,38,'#ff9147',1)
        E(gx,gy-102,6,8,'#fff6ca',0)
    sx,sy=(463,374) if side else (1530,345)
    if o.get('sat',1 if side else 0):
        c.save()
        c.translate(sx,sy)
        c.rotate(math.degrees(math.atan2(gy-sy,gx-sx)))
        for s in [-1,1]:
            R(-27,min(0,s*355),35,355,'#929790')
            y=92 if s>0 else -353
            R(-103,y,185,261,'#334e70',6)
            for i in range(6):L([(-95+i*34,y),(-95+i*34,y+261)],'#7893a9',2)
            for i in range(12):L([(-103,y+i*23),(82,y+i*23)],'#8296ae',2)
        R(-157,-91,284,182,'#98998c',5,24)
        R(-143,-77,259,44,'#e3d6b7',0,12)
        R(-145,46,249,37,'#535e65',0,10)
        for x in [-120,-75,54,93]:R(x,-93,15,186,'#606967')
        E(121,0,34,90,'#656e70')
        R(121,-40,130,80,'#8e928a')
        R(126,-35,117,15,'#dedac5',0)
        E(250,0,17,42,ink)
        E(252,0,10,31,'#255071')
        c.restore()
    return meta('#081528',True,sat=(sx,sy),glint=(gx,gy),limb_y=limb(960))
