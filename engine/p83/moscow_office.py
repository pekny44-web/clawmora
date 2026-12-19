"""Petrov episode | self-contained Skia plate. Coordinates in world pixels."""
import skia
import random
import math

def set_moscow_office(c,o):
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
        if not o.get('chairs', 0): return  # ReachMora 18 Dec: the engine draws chairs for sitters (profile); chairs=1 = Astra's chairs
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
    com=o.get('variant')=='commission'
    wood='#754532'
    cloth='#305c49'
    bg('#c5b99c')
    for x in range(-900,2820,155):
        R(x,410,155,640,wood)
        R(x+12,441,131,557,'#613c31',3)
        R(x+20,451,114,535,'#814e38',3)
        L([(x+27,972),(x+27,459),(x+122,459)],'#ac7352',4)
    R(-900,410,3720,21,'#492d26')
    R(-900,1021,3720,29,'#442d26')
    R(-900,1050,3720,40,'#916648')
    for x in [-493,195,2235]:
        R(x,17,342,733,'#d7e4dc',6)
        for u in [x,x+181,x+324]:R(u,20,17,726,'#eee5ca')
        R(x,219,342,18,'#eee5ca')
        R(x-21,748,384,27,'#eee5ca')
        for u in [x-84,x+291]:
            for j in range(5):
                v=u+j*28
                P([(v,0),(v+41,0),(v+50,1006-j%2*17),(v-10,1006-j%2*17)],['#514439','#796046'][j%2],3)
    R(725,91,715,488,wood,6)
    for j in range(14):
        x=738+j*49
        P([(x,101),(x+50,101),(x+54,553+9*(j%3)),(x,559+7*(j%2))],['#807f65','#959375'][j%2],0)
    R(703,77,759,26,'#543928')
    R(1595,337,302,713,'#535d59',6,8)
    R(1614,361,264,657,'#67716c',5)
    E(1745,603,52,52,'#394344')
    for j in range(3):
        t=j*2.094
        L([(1745,603),(1745+73*math.cos(t),603+73*math.sin(t))],'#abb3a9',10)
    E(1745,603,16,16,'#a8b0a8')
    for x in [1632,1857]:
        for y in [405,948]:R(x-8,y,16,50,'#3b4341')
    def table(x,y,w):
        for u in [x+14,x+w-65]:R(u,y,51,1050-y,wood)
        R(x,y,w,106,wood,5)
        R(x+11,y+38,w-22,53,'#552f26',3)
        R(x-7,y,w+14,32,cloth,5)
        L([(x+4,y+6),(x+w-5,y+6)],'#aab884',3)
    table(-24,810,432)
    for j in range(4):phone(0+j*101,810,[ink,'#6e2923','#b7ae8c',ink][j])
    chairs=[490,711,932,1153,1374,1595,1816] if com else [802,1290,1598]
    for u in chairs:
        chair(u,1050,'#392b26')
        if u==chairs[0]:R(u-88,625,176,208,'#46312a',6,21)
    if com:
        table(552,797,1210)
        R(1097,778,145,19,wood)
        R(1161,705,13,71,'#a69b83')
        R(1032,681,270,42,'#46627a')
        for u in range(1040,1300,20):L([(u,684),(u,720)],'#c0bfa5',2)
        R(1134,648,67,103,'#b4ab92',4,15)
        E(1167,652,30,10,'#ede2c6')
        R(1153,624,30,22,'#686d68')
        desk=(552,797)
    else:
        table(451,798,680)
        for x in [473,912]:
            R(x,859,194,191,wood)
            for i in range(3):
                R(x+6,863+i*59,182,56,'#653928')
                R(x+78,882+i*59,42,9,'#c29e60',2)
        table(993,837,658)
        phone(493,798)
        desk=(451,798)
    m=meta('#c9b797',False,[427,1195,1530,2020],desk=desk,chairs=chairs,head_chair=chairs[0])
    m['windows']=[(x,17,x+342,750) for x in [-493,195,2235]]
    m['lights']=[('pool',370,394,550,.4)]
    return m
