"""Petrov episode | self-contained Skia plate. Coordinates in world pixels."""
import skia
import random
import math

def _draw(c,o):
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
    kind=o.get('kind','map')
    bg(navy)
    if kind in ('map','chart','meter'):
        for x in range(0,1921,60):L([(x,0),(x,1080)],'#18353c',2)
        for y in range(0,1081,60):L([(0,y),(1920,y)],'#18353c',2)
        if kind=='map':
            usa(261,140,1398,804,max(0,min(5,int(o.get('count',0)))))
            for x,y,label in o.get('labels',[]):T(x,y,label,32,mint,True,510)
        if kind=='chart':
            vals=o.get('values',[.14,.11,.21,.23,.17,.27,.25,.78,.85])
            L([(200,129),(200,904),(1740,904)],mint,5)
            pts=[(210+i*1500/max(1,len(vals)-1),900-740*v) for i,v in enumerate(vals)]
            L(pts,mint,6)
            for x,y in pts:E(x,y,11,11,mint,0)
            L([(200,360),(1740,360)],red,5)
        if kind=='meter':
            def radial(i,r):return 960-r*math.cos(math.pi*i),850-r*math.sin(math.pi*i)
            for j in range(101):
                L([radial(j/100,663),radial(j/100,580 if j%10==0 else 630)],red if j>=85 else mint,5)
            L([(960,850),radial(o.get('value',.88),565)],mint,9)
            E(960,850,33,33,mint)
    elif kind=='orbit':
        bg('#000000')
        white='#f4f4ee'
        for x,w,h in [(488,127,127),(960,787,396)]:
            L([(x+w*math.cos(j*.01),540+h*math.sin(j*.01)) for j in range(630)],white,3)
        E(1747,540,12,12,white,0)
        L([(1747,540),(501,414),(249,388)],white,2)
    else:
        press=kind in ['kommersant','ieee','bbc']
        paper='#e5e0cc' if not press else '#f0eee3'
        R(368,56,1200,1000,ink)
        R(350,38,1200,1000,paper)
        for j in range(760):
            x,y=rng.randrange(357,1538),rng.randrange(44,1033)
            L([(x,y),(x+6,y)],'#806f58',1,.15)
        if press:
            source=(__import__('os').environ.get('RM_P83ACT5_OLD')!='1' and o.get('source')) or {'kommersant':'Kommersant 1998','ieee':'IEEE Spectrum 2000','bbc':'BBC 2013'}[kind]  # 18. 12. (act 5): source= names another press page
            T(950,139,source,32,ink,True)
            L([(414,170),(1486,170)],ink,3)
            T(950,265,o.get('headline','Stanislav Petrov'),66,ink,False,1060)
        else:
            title={'order':'ПРИКАЗ','reprimand':'ВЫГОВОР','findings':'ЗАКЛЮЧЕНИЕ КОМИССИИ'}[kind]
            T(950,205,title,47,ink,True)
            for r in (100,87,62):L([(1258+r*math.cos(i*.02),855+r*math.sin(i*.02)) for i in range(316)],'#735483',4,.78)
        lines=o.get("lines",[])
        cols={'kommersant':3,'ieee':2}.get(kind,1)
        for j in range(cols):
            w=1060/cols
            for i in range(22 if press else 14):
                if not lines and i%7==6:continue
                x=431+j*w
                if lines:
                    ix=j*22+i
                    if ix<len(lines):T(x+(w-29)/2,337+29*i,lines[ix],20,ink,True,w-32)
                    continue
                R(x,325+29*i,w*rng.uniform(.48 if i%7==5 else .84,.93),9,'#77756b',0)
    return dict(kind=kind)

def draw_look(c,o):
    return _draw(c,o)
