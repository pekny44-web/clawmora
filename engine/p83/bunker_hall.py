"""Petrov episode | self-contained Skia plate. Coordinates in world pixels."""
import os
import skia
import random
import math

def set_bunker_hall(c,o):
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
    def usa(x,y,w,h,count=0):
        def xy(i,j):return x+i*w/100,y+j*h/100
        coast=[(6,5),(13,10),(15,6),(44,11),(51,10),(60,20),(68,17),(72,28),(82,21),(90,4),(94,2),(98,16),(90,27),(92,32),(86,36),(83,49),(77,62),(82,88),(79,95),(71,72),(65,69),(59,76),(52,72),(47,81),(46,94),(40,89),(35,73),(31,79),(25,65),(18,66),(7,55),(2,29)]
        pts=[xy(*p) for p in coast]
        P(pts,'#123c42',0)
        L(pts+[pts[0]],mint,max(1,w/390))
        for i,j in [(21,16),(30,24),(39,18),(43,29),(34,39),(26,45),(45,51),(56,44),(64,56)]:
            E(*xy(i,j),w*.011,w*.011,mint,0)
        for i,j in [(21,16),(30,24),(39,18),(43,29),(34,39)][:count]:
            u,v=xy(i,j)
            E(u,v,.027*w,.027*w,red,0)
            E(u,v,.010*w,.010*w,'#fff2cb',0)
    view=o.get('view','wide')
    alarm=bool(o.get('alarm',0))
    n=max(0,min(5,int(o.get('count',0))))
    rev=view=='reverse'
    steel='#435359'
    bg('#243037')
    for x in range(-900,2820,155):
        R(x,0,155,1050,'#2b393f',3)
        R(x+12,888,131,105,'#233038',3)
    R(-900,1050,3720,40,steel)
    door=347 if rev else -390
    R(door-152,394,304,656,steel,6)
    R(door-131,417,262,633,'#304047')
    R(door+70,727,46,15,'#949991')
    X=800 if rev else 672
    F=1129.6 if rev else 720
    seats=[]
    m=meta('#27363e',False,[32,537,1310,1840],door,desk=(X,714),phone=(F,714),chair=983 if rev else 937,seats=seats)
    def console(x,f,s=1):
        c.save()
        c.translate(x,f)
        c.scale(s,s)
        R(14,-248,356,248,'#29383f')
        for k in range(7):R(37,-109+k*9,111,4,ink,0)
        P([(0,-240),(17,-368),(367,-368),(384,-240)],steel)
        for j in range(3):
            u=29+j*112
            R(u,-354,100,74,navy,5,10)
            for k in range(5):R(u+10,-340+k*10,12+rng.randrange(65),3,mint,0)
        for j in range(21):R(17+j*17,-265,10,9,mint if j%5 else '#f7be69',0)
        R(-3,-241,390,13,'#738078')
        glow(192,-303,135,mint,.14)
        c.restore()
        m['lights'].append(('pool',x+192*s,f-310*s,160*s,.24))
    if view=='wide':
        R(96,58,1728,672,'#36454b',6)
        for j in range(6):
            for y in [364,537]:
                x=132+j*280
                R(x,y,254,166,steel,4,7)
                R(x+10,y+9,205,147,navy,5,18)
                usa(x+16,y+17,191,131,n if j==2 and y==364 else 0)
                for k in [42,78]:E(x+234,y+k,10,10,'#657370')
                R(x+228,y+133,11,7,mint,0)
        E(256,202,56,56,'#dad8bb',6)
        for j in range(12):
            t=j*math.pi/6
            L([(256+r*math.cos(t),202+r*math.sin(t)) for r in [38,46]],ink,3)
        L([(260,174),(256,202),(297,202)],ink,5)
        R(758,96,404,148,ink,4,8)
        pan=alarm and (o.get('panel',1) not in (0,'0',0.0) or os.environ.get('RM_PANEL_OLD')=='1')  # ReachMora 18 Dec: panel=0 = siren on, СТАРТ still dark (Astra's note: dark until row 3)
        R(768,106,384,128,'#df2119' if pan else '#411e22',0)
        if pan:T(960,204,'СТАРТ',94,'#fff6dd')
        R(1673,111,78,54,red if alarm else '#61292a',4,17)
        R(1664,158,96,14,ink)
        if alarm:
            for x,y,r in ([(960,170,286)] if pan else [])+[(1712,138,130)]:
                glow(x,y,r,red,.38)
                m['bulbs'].append((x,y,r,red,.65))
    elif view=='side':
        for x in range(-90,2780,260):
            R(x,410,256,640,steel,6)
            R(x+11,423,234,225,'#27353e')
            for u in [x+66,x+190]:
                E(u,515,48,48,'#a4aaa2')
                for j in range(3):
                    t=j*2.094
                    E(u+25*math.cos(t),515+25*math.sin(t),12,12,ink,0)
                E(u,515,9,9,'#929986')
            L([(x+20,521),(x+73,622),(x+183,622),(x+236,521)],'#bf986d',4)
            for j in range(11):R(x+24+j*19,676,11,12,mint if j%4 else ink,0)
            for j in range(19):R(x+28,737+12*j,200,5,ink,0)
    if view!='side':
        for x in ([-855,-600,2090,2345] if not rev else [545,821,1097,1373]):
            console(x,805,.66)
            seats.append(x+127)
            R(x+79,625,96,109,'#273335',4,10)
        for x in ([144,1456] if rev else [80,1392]):
            console(x,1050)
            seats.append((x-78 if x>960 else x+462) if rev else x+192+(-95 if x>960 else 95))
    R(608,954,704,96,steel,5)
    R(608,954,704,12,'#8e9b97')
    if rev:

        chair(983,954,'#334446')
    R(X+9,732,430,222,'#463c36')
    R(X+26,751,396,158,'#59493c')
    R(X,714,448,23,'#856754')
    phone(F,714)
    if not rev:chair(937,954,'#29383d')
    for u in seats[-2:]:
        chair(u,1050,"#283739")
    if alarm:
        m['lights'].append(('pool',960,713,435,.45))
        if view=="side":glow(930,525,410,red,.32)
        if rev:
            P([(800,714),(1248,714),(1248,738),(1090,876),(810,831)],red,0,.32)
            glow(1010,718,290,red,.32)
    return m
