"""Petrov episode | self-contained Skia plate. Coordinates in world pixels."""
import skia
import random
import math

def set_fryazino_flat(c,o):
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
    entry=o.get('variant')=='door'
    late=int(o.get('year',1998))==2013
    wood='#71432f'
    dx=969 if entry else -391
    bg('#c5b495')
    R(-900,1050,3720,40,'#6b5444')
    if entry:
        R(-900,525,3720,525,'#497577')
        R(-900,517,3720,12,'#264345')
        for x in [-349,1934,2442]:
            R(x,393,312,657,'#54483e')
            R(x+22,424,268,598,'#615547')
        for i in range(125):
            x,y=rng.randint(-900,2810),rng.randint(561,1039)
            P([(x,y),(x+18,y-5),(x+7,y+6)],'#b2a987',0,.52)
        for x in [237,272,310,1674]:
            R(x,0,20,1050,'#677673')
            for y in [303,890]:R(x-5,y,30,26,'#404a47')
        R(1322,405,226,340,'#7c8984',6)
        for y in [433,571]:
            R(1346,y,178,119,'#6a7470')
            for x in [1391,1477]:R(x-25,y+21,50,45,'#2b3637')
        L([(969,0),(969,171)],ink,6)
        R(947,157,44,55,'#48433a')
        E(969,231,31,38,'#fff2b3')
        glow(969,231,228,'#ffe094')
        m=meta('#928d73',False,[599,969,1261],dx,door_x=dx,chairs=[],table=None)
        m['lights']=[('pool',969,231,450,.62)]
        m['bulbs']=[(969,231,29,'#ffe8a6',.9)]
    else:
        for i in range(-10,30):
            for j in range(11):
                x,y=i*98,97*j+48*(i%2)
                L([(x-21,y+30),(x,y+9),(x+21,y+30)],'#a58b73',3)
                for s in [-1,1]:E(x+s*9,y,8,15,'#af947b',0)
        R(47,111,450,602,'#b3c9ce',6)
        for x,y in [(51,283),(280,212)]:
            R(x,y,213,470,'#a9a89a')
            for j in range(6):
                for i in range(3):
                    u,v=x+7+i*68,y+14+j*73
                    R(u,v,49,44,rng.choice(['#5f737b','#7b8985','#b4b6a4']),3)
                    L([(u+18,v),(u+18,v+43)],'#ddd3bd',3)
                    if i==1:R(u-6,v+28,67,30,'#818d8d',3)
                L([(x,y+67+j*73),(x+211,y+67+j*73)],'#7e847c',2)
        for x in [47,192,476]:R(x,111,21,602,'#e1d8bd')
        R(47,246,450,18,'#e1d8bd')
        R(16,702,509,22,'#eee0c0')
        for i in range(13):R(86+29*i,766,29,235,'#c7c0a8',3,10)
        for x in [12,441]:
            for j in range(4):R(x+j*19,67,26,848-j%2*17,'#eae2ca',2,9,.78)
        R(0,53,554,16,wood)
        R(557,137,744,478,'#642f32',5)
        for j,col in enumerate(['#c38f5c','#492f30','#c49568','#8f4439']):
            q=10+12*j
            R(557+q,137+q,744-2*q,478-2*q,col,3)
        def gem(x,y,w,h,col):
            P([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],col,3)
        for i in range(19):
            for y in [166,586]:gem(605+i*36,y,13,10,'#d7ad71')
        for x in [707,929,1151]:
            for j,col in enumerate(['#442938','#c19359','#5b3632','#cfb88b','#884338']):
                gem(x,376,(128 if x==929 else 81)-j*15,(172 if x==929 else 104)-j*20,col)
        for x in [1339,1630,1921,2212,2503,2794]:
            R(x,95,291,955,wood,6)
            R(x+16,116,259,437,'#3f3933')
            for y in [261,400,536]:
                for i in range(3):
                    u=x+66+80*i
                    E(u,y-54,36,49,'#eee4c6',3)
                    E(u,y-54,26,37,'#a2adac',2)
                    E(u,y-54,21,32,'#eee4c6',0)
                R(x+16,y-7,259,9,'#b59977',2)
            P([(x+20,121),(x+137,121),(x+59,531),(x+20,531)],'#adcee1',0,.2)
            R(x+139,115,12,435,wood)
            for u in [x+14,x+151]:R(u,805,128,220,'#875637')
            R(x+15,572,261,218,'#392b26')
        if late:
            R(1529,727,118,60,ink)
            R(1386,536,406,228,'#303639',6,7)
            R(1397,548,384,203,'#1b262f')
        else:
            R(1359,580,256,207,'#564c3e',5,9)
            R(1371,593,182,168,'#344346',5,25)
            for y in [621,683]:E(1582,y,18,18,'#848274')
        for x in [549,1159]:chair(x)
        for x in [630,1060]:R(x,812,31,238,wood)
        P([(569,810),(1151,810),(1178,941),(1111,923),(991,943),(727,925),(552,946)],'#e5d6b7')
        for y in [873,888]:L([(565,y),(1160,y)],'#a54f3e',6)
        for x in range(593,1140,41):gem(x,881,13,14,'#984637')
        m=meta('#c9b896',False,[321,550,1160,1290],dx,door_x=dx,chairs=[549,1159],table=(569,810))
        m['windows']=[(47,111,497,713)]
        m['lights']=[('pool',257,400,510,.44)]
    R(dx-176,377,352,673,'#333839',6)
    R(dx-152,398,304,652,'#554138' if not late else '#403f3c')
    for s in [-1,1]:
        for y in range(423,1042,43):E(dx+138*s,y,5,5,'#ac9774',2)
    E(dx,559,11,11,'#aba690')
    R(dx+95,696,30,107,'#9b9481')
    R(dx+48,724,71,15,'#bcb59f')
    if late:R(dx+186,609,33,57,'#ccc9b6')
    return m
